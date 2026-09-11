"""Compliance guards on the locked one-look runner (protocol v1.3 section A).

Four things must be true of the official run and are checked here rather than
trusted: the campaign denominator cannot shrink, the bootstrap cannot be
retuned, rejected candidates cannot be browsed on the sealed outcomes, and the
risk evaluation loads frozen constants instead of fitting new ones.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import walkforward as wf
from s4config import CAMPAIGN_SIGN_MIN, N_BOOT, N_HOLDOUT_CAMPAIGNS, SEED
from validate import campaign_positivity, per_campaign, verdict

RUNNER = Path(__file__).resolve().parents[1] / "run_holdout.py"
SRC = RUNNER.read_text()
HOLDOUT = list(range(67, 83))


# ---------------------------------------------------------------------------
# 1. The campaign-consistency denominator is always 16, and 11 is always required
# ---------------------------------------------------------------------------

def _scored(campaigns, selected_per_campaign, effect_sign=+1.0, seed=0):
    """Build a scored frame where some campaigns select ZERO trades."""
    rng = np.random.default_rng(seed)
    rows = []
    for c in campaigns:
        for i in range(selected_per_campaign.get(c, 0)):
            rows.append(dict(accountId=f"D#17{c:02d}{i % 7:02d}", campaign=c,
                             amount=1.0,
                             reverseProfit=effect_sign * abs(rng.normal(40, 5)),
                             sel_P4_GATE=True))
        for i in range(3):                       # unselected filler
            rows.append(dict(accountId=f"D#18{c:02d}{i:02d}", campaign=c, amount=1.0,
                             reverseProfit=0.0, sel_P4_GATE=False))
    return pd.DataFrame(rows)


def test_zero_selection_campaigns_stay_in_the_denominator():
    """Three campaigns select nothing. The requirement must remain 11 of 16.

    This is the bug v1.3 fixes: dropping non-estimable campaigns would have made
    the denominator 13 and the requirement 9, so a rule that fired on NOTHING in
    three campaigns would have found the consistency criterion EASIER to pass.
    """
    per = {c: (0 if c in (70, 75, 80) else 12) for c in HOLDOUT}
    scored = _scored(HOLDOUT, per)
    res = wf.evaluate(scored, "P4_GATE", HOLDOUT, n_boot=60, confirmatory=True)
    assert res["n_campaigns_official"] == 16
    assert res["campaign_sign_required"] == 11
    assert res["campaigns_zero_selection"] == 3
    assert res["campaigns_with_estimate"] == 13
    assert len(res["per_campaign"]) == 16          # all 16 reported, including the empty
    assert set(res["per_campaign"].campaign) == set(HOLDOUT)


def test_a_zero_selection_campaign_counts_as_not_positive():
    """13 positive, 3 empty. 13 >= 11 so it passes -- but on 16, never on 13."""
    per = {c: (0 if c in (70, 75, 80) else 12) for c in HOLDOUT}
    res = wf.evaluate(_scored(HOLDOUT, per), "P4_GATE", HOLDOUT, n_boot=60,
                      confirmatory=True)
    assert res["campaigns_positive"] == 13
    assert res["consistent"] is True
    assert res["campaign_denominator"] == 16


def test_ten_positive_of_sixteen_is_not_consistent_even_with_empties():
    """10 positive, 4 empty, 2 negative. Under the old bug the denominator would
    have been 12 and the requirement 8, so this would have passed. It must not."""
    per = {c: (0 if c in (68, 72, 76, 80) else 12) for c in HOLDOUT}
    scored = _scored(HOLDOUT, per)
    neg = scored.campaign.isin([69, 73]) & scored.sel_P4_GATE
    scored.loc[neg, "reverseProfit"] = -50.0
    res = wf.evaluate(scored, "P4_GATE", HOLDOUT, n_boot=60, confirmatory=True)
    assert res["campaigns_positive"] == 10
    assert res["campaign_sign_required"] == 11
    assert res["consistent"] is False


def test_every_campaign_selecting_zero_is_non_estimable_not_fail():
    res = wf.evaluate(_scored(HOLDOUT, {c: 0 for c in HOLDOUT}), "P4_GATE", HOLDOUT,
                      n_boot=60, confirmatory=True)
    assert res["verdict"] == "NON-ESTIMABLE"
    assert res["campaigns_positive"] == 0
    assert res["n_campaigns_official"] == 16


def test_official_verdict_refuses_a_denominator_other_than_sixteen():
    with pytest.raises(AssertionError, match="denominator"):
        verdict(500, 0.12, 40.0, 0.01, 11, 15, official=True)


def test_official_verdict_refuses_a_required_count_other_than_eleven():
    with pytest.raises(AssertionError, match="sign_min"):
        verdict(500, 0.12, 40.0, 0.01, 11, 16, sign_min=9, official=True)


def test_campaign_positivity_refuses_a_short_table():
    pc = pd.DataFrame(dict(campaign=HOLDOUT[:15], n=1, accounts=1, lots=1.0,
                           effect_per_lot=1.0, contribution_per_lot=1.0))
    with pytest.raises(AssertionError, match="official denominator"):
        campaign_positivity(pc, 16)


# ---------------------------------------------------------------------------
# 2. The bootstrap settings cannot be changed for the official run
# ---------------------------------------------------------------------------

def test_the_runner_refuses_a_bootstrap_size_other_than_the_locked_one(tmp_path):
    import subprocess
    import sys
    r = subprocess.run(
        [sys.executable, str(RUNNER), "--trades-dir", str(tmp_path),
         "--artifact", "x.json", "--out-dir", str(tmp_path), "--n-boot", "500"],
        capture_output=True, text=True)
    assert r.returncode != 0
    assert "LOCKED SETTING VIOLATION" in (r.stdout + r.stderr)


def test_the_locked_bootstrap_constants_are_what_the_protocol_declares():
    assert N_BOOT == 2000
    assert SEED == 42
    assert CAMPAIGN_SIGN_MIN == 11
    assert N_HOLDOUT_CAMPAIGNS == 16


def test_the_runner_hard_codes_the_locked_values_rather_than_defaulting():
    assert "n_boot, seed = LOCKED_N_BOOT, LOCKED_SEED" in SRC
    assert "LOCKED SETTING VIOLATION" in SRC
    # no call site passes anything but the pinned value
    assert "n_boot=a.n_boot" not in SRC


# ---------------------------------------------------------------------------
# 3. Rejected candidates are not evaluated on the sealed outcomes
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("rejected", ["P4_SCORE", "P4_COMBO"])
def test_the_runner_never_evaluates_a_rejected_candidate(rejected):
    """They lost on development. Scoring them on 67-82 would be browsing the
    sealed outcomes for a better answer, which is the whole thing this protocol
    exists to prevent."""
    assert rejected not in SRC


def test_the_runner_evaluates_exactly_one_candidate():
    calls = re.findall(r'wf\.evaluate\([^)]*"([A-Z0-9_]+)"', SRC)
    assert set(calls) == {"P4_GATE"}, calls


# ---------------------------------------------------------------------------
# 4. The holdout risk path loads frozen constants and cannot fit them
# ---------------------------------------------------------------------------

def test_the_runner_never_calls_fit_constants():
    import io
    import tokenize
    toks = [t.string for t in tokenize.generate_tokens(io.StringIO(SRC).readline)
            if t.type not in (tokenize.STRING, tokenize.COMMENT)]
    # a CALL is the identifier immediately followed by "("
    calls = {toks[i] for i in range(len(toks) - 1) if toks[i + 1] == "("}
    assert "fit_constants" not in calls, "the runner must LOAD frozen constants, not fit them"
    assert "fit_constants" not in toks, toks


def test_the_runner_loads_the_frozen_constants_file():
    assert "breach_score_constants.json" in SRC
    assert "json.loads(Path(const_path).read_text())" in SRC


def test_the_frozen_constants_file_carries_every_governing_value():
    p = Path(__file__).resolve().parents[2] / "prototype" / "breach_score_constants.json"
    const = json.loads(p.read_text())
    for k in ["size_threshold", "size_threshold_high", "no_stop_habit_cut",
              "wide_stop_ell_cut", "vol_cut", "points", "score_cap", "tiers"]:
        assert k in const, k
    assert const["size_threshold"] == 1.3
    assert len(const["points"]) == 9


def test_the_runner_asserts_fade_eligibility_is_unchanged_by_the_risk_tier():
    assert "the engine altered fade eligibility" in SRC
    assert 'dec["fade_eligible"].to_numpy() == gate_series.to_numpy()' in SRC


def test_the_runner_computes_no_combined_fade_plus_risk_profit():
    """An operational integration, not a second result."""
    risk_section = SRC[SRC.index("9. PRE-REGISTERED RISK-PROTOTYPE"):SRC.index("11. RESULT RECORD")]
    for forbidden in ["stat_lot_weighted", "account_clustered_boot", "boot_pvalue",
                      "theta(", "effect_per_lot"]:
        assert forbidden not in risk_section, forbidden


def test_the_runner_writes_no_account_keyed_holdout_output():
    assert "accountId" not in SRC.split("9. PRE-REGISTERED RISK-PROTOTYPE")[1]


def test_the_runner_uses_the_frozen_stage3_cohort_basis():
    assert "hist_all.campaign <= 52" in SRC
    assert "fit_cohort" in SRC


# ---------------------------------------------------------------------------
# 5. The rehearsal path cannot reach the holdout
# ---------------------------------------------------------------------------

def test_the_rehearsal_is_capped_at_campaign_66():
    assert "REHEARSAL_CAMPAIGNS = list(range(51, 67))" in SRC
    assert "rehearsal may not exceed campaign 66" in SRC
    assert "load_development(a.trades_dir)" in SRC


def test_the_rehearsal_does_not_produce_a_confirmatory_verdict():
    assert "confirmatory=not rehearsing" in SRC
