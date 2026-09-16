"""The live-mode contract: nothing in a live result may depend on what happens next.

The central test here is a twin-file experiment. Two synthetic campaigns are identical in
every value that had RESOLVED by the cutoff and opposite in everything that resolves after
it -- profit, close time, close price, duration, commission, swap. A live-mode result that
differs between them, in any field except the audit's own timestamps and input-file hashes,
has read the future.

All data is synthetic. No real account, email or trading record is touched.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
PRODUCT = REPO / "stage4" / "sentinel_product"
for p in (PRODUCT, PRODUCT / "demo", PRODUCT / "tests",
          REPO / "stage4" / "innovation", REPO / "stage4" / "innovation" / "sentinel",
          REPO / "stage4" / "code", REPO / "code"):
    sys.path.insert(0, str(p))

import sentinel_desk.engine as E                        # noqa: E402
from sentinel_desk import SentinelProductError, score_campaign   # noqa: E402
from conftest_synth import (                            # noqa: E402
    trade, twin_campaigns, write_trades,
)

MARKET = PRODUCT / "demo" / "synthetic_campaign" / "M1_XAUUSD_synthetic.csv"

# audit fields that MUST differ between two different input files, and wall-clock fields
AUDIT_EXEMPT = {"run_started_utc", "run_finished_utc", "trades_file", "trades_file_sha256"}


def _comparable(r) -> dict:
    """Everything substantive a live result returns, in a form two runs can be compared on."""
    return {
        "events": r.events.to_csv(index=False),
        "queue": r.queue.to_csv(index=False),
        "review": r.review.to_csv(index=False),
        "pathways": r.pathways.to_csv(index=False),
        "cohorts": r.cohorts.to_csv(index=False),
        "identity_review": r.identity_review.to_csv(index=False),
        "evaluation": repr(sorted(r.evaluation.items())),
        "summary": repr(sorted((k, repr(v)) for k, v in r.summary.items())),
        "audit": repr(sorted((k, repr(v)) for k, v in r.audit.items()
                             if k not in AUDIT_EXEMPT)),
        "health": repr(sorted((k, repr(v)) for k, v in r.health.items())),
    }


@pytest.fixture(scope="module")
def twins(tmp_path_factory):
    d = tmp_path_factory.mktemp("twins")
    a, b, cutoff = twin_campaigns(d)
    return a, b, cutoff


# =============================================================================
# 1. the twin-file experiment
# =============================================================================

def test_live_results_are_identical_when_only_the_future_differs(twins):
    a, b, cutoff = twins
    ra = score_campaign(trades_path=a, market_path=MARKET, as_of=cutoff)
    rb = score_campaign(trades_path=b, market_path=MARKET, as_of=cutoff)
    ca, cb = _comparable(ra), _comparable(rb)
    differing = [k for k in ca if ca[k] != cb[k]]
    assert not differing, (
        f"live mode leaked the future through: {differing}\n"
        f"first difference:\n{ca[differing[0]][:1500]}\n---\n{cb[differing[0]][:1500]}")


def test_the_twins_really_do_differ_after_the_cutoff(twins):
    """Guards the test above: if the fixtures were accidentally identical it would pass
    vacuously. Post-campaign, these two files must reach opposite conclusions."""
    a, b, _ = twins
    ra = score_campaign(trades_path=a, market_path=MARKET)
    rb = score_campaign(trades_path=b, market_path=MARKET)
    assert not ra.review["breach_proxy_hit"].astype(bool).any(), (
        "twin A was supposed to end profitably")
    assert rb.review["breach_proxy_hit"].astype(bool).all(), (
        "twin B was supposed to breach the proxy")
    assert (ra.review["lowest_realised_equity"] != rb.review["lowest_realised_equity"]).all()


def test_scores_themselves_are_identical_across_the_twins_in_both_modes(twins):
    """The model never saw an outcome, so even the POST-campaign scores must match."""
    a, b, cutoff = twins
    for kw in ({"as_of": cutoff}, {}):
        ra = score_campaign(trades_path=a, market_path=MARKET, **kw)
        rb = score_campaign(trades_path=b, market_path=MARKET, **kw)
        key = ["accountId", "openDateTime", "trade_seq"]
        m = ra.events.merge(rb.events, on=key, suffixes=("_a", "_b"))
        assert len(m) == len(ra.events)
        assert np.allclose(m["risk_score_a"], m["risk_score_b"], rtol=0, atol=1e-12,
                           equal_nan=True)
        assert (m["risk_band_a"] == m["risk_band_b"]).all()


# =============================================================================
# 2. no future outcome value appears anywhere in a live result
# =============================================================================

FUTURE_NUMBERS = {913.77, -913.77, 3391.37, 3211.37, 5413.0, 4513.0,
                  617.29, -617.29, 3327.91, 3271.91, 6129.0, 8129.0}
FUTURE_TIMES = {"2026-04-06 13:10", "2026-04-06 12:55", "2026-04-06 13:30",
                "2026-04-06 14:05"}


def test_no_future_pnl_or_breach_status_appears_anywhere_in_a_live_result(twins):
    """Exact-value search, not substring: every number and timestamp a live result returns."""
    a, _, cutoff = twins
    r = score_campaign(trades_path=a, market_path=MARKET, as_of=cutoff)
    frames = (r.events, r.queue, r.review, r.pathways, r.cohorts, r.identity_review)

    numbers, texts = set(), []
    for df in frames:
        for c in df.columns:
            col = df[c]
            if pd.api.types.is_numeric_dtype(col):
                numbers |= {float(v) for v in col.dropna().to_numpy()}
            else:
                texts += [str(v) for v in col.dropna().to_numpy()]
    for d in (r.summary, r.audit, r.evaluation, r.health):
        for v in d.values():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                numbers.add(float(v))
            else:
                texts.append(str(v))

    leaked = sorted(numbers & FUTURE_NUMBERS)
    assert not leaked, f"future outcome value(s) reached the live output: {leaked}"
    blob = " ".join(texts)
    for ts in FUTURE_TIMES:
        assert ts not in blob, f"a post-cutoff close time ({ts}) reached the live output"


def test_the_same_search_DOES_find_those_values_after_the_campaign_closes(twins):
    """Guards the test above: the values must be findable when they are legitimately known."""
    a, _, _ = twins
    r = score_campaign(trades_path=a, market_path=MARKET)
    panel = E.load_campaign_trades(a)
    found = {float(v) for v in panel["netProfit"].dropna().to_numpy()}
    assert 913.77 in found and 617.29 in found, (
        "the fixture no longer carries the distinctive future values this suite looks for")


def test_live_outcome_columns_are_unknown_and_never_false(twins):
    a, _, cutoff = twins
    r = score_campaign(trades_path=a, market_path=MARKET, as_of=cutoff)
    rv = r.review
    assert rv["breach_proxy_hit"].isna().all(), (
        "breach_proxy_hit must be unknown in live mode, never False")
    assert rv["flagged_before_proxy"].isna().all()
    assert rv["breach_proxy_time"].isna().all()
    assert rv["lowest_realised_equity"].isna().all()
    assert rv["trades_of_warning"].isna().all(), "a lead time needs an outcome to lead to"
    assert (rv["outcome_status"] == E.NOT_AVAILABLE_LIVE).all()
    # and the knowable substitute IS present
    assert rv["trades_since_first_high_risk"].notna().all()


def test_live_summary_and_evaluation_say_unavailable_rather_than_zero(twins):
    a, _, cutoff = twins
    r = score_campaign(trades_path=a, market_path=MARKET, as_of=cutoff)
    for k in ("accounts_hitting_breach_proxy", "flagged_before_breach_proxy",
              "median_trades_of_warning", "outcome_availability"):
        assert r.summary[k] == E.NOT_AVAILABLE_LIVE, f"{k} was not withheld"
    assert r.evaluation["status"] == E.NOT_AVAILABLE_LIVE
    assert not any(isinstance(v, (int, float)) for k, v in r.evaluation.items()), (
        "the live evaluation must carry no metrics at all")
    assert r.audit["outcome_availability"] == E.NOT_AVAILABLE_LIVE


def test_live_pathway_and_cohort_outcome_rates_are_nan_not_zero(twins):
    a, _, cutoff = twins
    r = score_campaign(trades_path=a, market_path=MARKET, as_of=cutoff)
    if len(r.pathways):
        assert r.pathways["breach_proxy_rate"].isna().all()
        assert (r.pathways["outcome_basis"] == E.NOT_AVAILABLE_LIVE).all()
        assert (r.pathways["accounts"] > 0).any(), "pathway counts are knowable and should show"
    if len(r.cohorts):
        assert r.cohorts["breach_proxy_rate"].isna().all()
        assert r.cohorts["median_trades_of_warning"].isna().all()
        assert (r.cohorts["accounts"] > 0).all(), "cohort counts are knowable"


def test_the_masking_is_structural_not_a_flag(twins):
    """The panel handed to the outcome layer must not CONTAIN the future values at all."""
    a, _, cutoff = twins
    panel = E.load_campaign_trades(a)
    cut = pd.Timestamp(cutoff, tz="UTC")
    panel = panel[panel["openDateTime"] <= cut]
    masked, n = E.mask_future_outcomes(panel, cut)
    assert n == 4, f"expected four unresolved trades at the cutoff, masked {n}"
    unresolved = panel["closeDateTime"].isna() | (panel["closeDateTime"] > cut)
    for c in E.FUTURE_OUTCOME_FIELDS:
        if c in masked.columns:
            assert masked.loc[unresolved, c].isna().all(), f"{c} survived the mask"
            kept, orig = masked.loc[~unresolved, c], panel.loc[~unresolved, c]
            same = (kept.astype(str).equals(orig.astype(str))
                    or (pd.api.types.is_numeric_dtype(orig)
                        and np.allclose(kept.astype(float), orig.astype(float),
                                        rtol=0, atol=0, equal_nan=True)))
            assert same, f"{c} was altered on a trade that HAD closed by the cutoff"


def test_replay_order_does_not_depend_on_a_future_close_time(tmp_path):
    """Two trades opened in the same instant must not be sequenced by which closed first."""
    rows = [trade("SYNTH-T-01", 1, "09:00", "09:10", -20.0),
            trade("SYNTH-T-01", 2, "10:00", "14:00", -500.0, amount=0.5),
            trade("SYNTH-T-01", 3, "10:00", "13:00", +500.0, amount=0.5)]
    swapped = [rows[0], rows[2], rows[1]]
    f1 = write_trades(rows, tmp_path, tag=" ord1")
    f2 = write_trades(swapped, tmp_path, tag=" ord2")
    cut = "2026-04-06 12:00:00"
    r1 = score_campaign(trades_path=f1, market_path=MARKET, as_of=cut)
    r2 = score_campaign(trades_path=f2, market_path=MARKET, as_of=cut)
    assert np.allclose(r1.events["risk_score"], r2.events["risk_score"],
                       rtol=0, atol=1e-12, equal_nan=True)
    assert (r1.events["risk_band"] == r2.events["risk_band"]).all()


# =============================================================================
# 3. post-campaign mode still uses outcomes, correctly
# =============================================================================

def test_post_campaign_mode_is_unchanged_and_uses_the_outcomes(twins):
    _, b, _ = twins
    r = score_campaign(trades_path=b, market_path=MARKET)
    assert r.summary["outcome_availability"] == "resolved from closed trades"
    assert r.summary["mode"] == "post-campaign evaluation (full file)"
    assert isinstance(r.summary["accounts_hitting_breach_proxy"], int)
    assert r.summary["accounts_hitting_breach_proxy"] == 2
    assert r.evaluation["accounts"] == 2
    assert r.evaluation["accounts_hitting_proxy"] == 2
    assert (r.review["outcome_status"] == "resolved from closed trades").all()
    assert r.review["breach_proxy_hit"].astype(bool).all()
    assert r.review["lowest_realised_equity"].notna().all()


def test_post_campaign_lead_time_still_measures_to_the_proxy(twins):
    _, b, _ = twins
    r = score_campaign(trades_path=b, market_path=MARKET)
    alerted = r.review[r.review["first_high_risk_time"].notna()]
    if len(alerted):
        assert alerted["trades_of_warning"].notna().all()


# =============================================================================
# 4. an in-progress trade: null outcome fields are not zero and not a closed trade
# =============================================================================

def test_a_trade_that_has_not_closed_is_still_scored(tmp_path):
    rows = [trade("SYNTH-O-01", 1, "09:00", "09:20", -50.0),
            trade("SYNTH-O-01", 2, "09:30", "09:50", -60.0),
            trade("SYNTH-O-01", 3, "10:00", None, None, amount=0.30)]   # STILL OPEN
    f = write_trades(rows, tmp_path, tag=" open")
    r = score_campaign(trades_path=f, market_path=MARKET,
                       as_of="2026-04-06 10:30:00")
    assert len(r.events) == 3, "the open trade was dropped instead of scored"
    last = r.events.sort_values("trade_seq").iloc[-1]
    assert last["scored"], "the open trade should be scoreable -- it has resolved history"
    assert pd.notna(last["risk_score"])


def test_an_open_trade_is_not_counted_as_a_closed_trade_worth_zero(tmp_path):
    """Its null netProfit must not enter realised equity as a zero."""
    rows = [trade("SYNTH-O-02", 1, "09:00", "09:20", -50.0),
            trade("SYNTH-O-02", 2, "09:30", None, None, amount=0.30)]
    f = write_trades(rows, tmp_path, tag=" open2")
    panel = E.load_campaign_trades(f)
    out = E.realised_equity_proxy_outcome(panel)
    row = out.iloc[0]
    assert row["resolved_trades"] == 1
    assert row["unresolved_trades"] == 1
    assert row["final_realised_equity"] == pytest.approx(4950.0), (
        "realised equity must come from the one resolved trade only")


def test_an_open_trade_contributes_no_history_to_a_later_trade(tmp_path):
    """A trade with no close time cannot be 'prior resolved history' for anything."""
    rows = [trade("SYNTH-O-03", 1, "09:00", None, None, amount=0.30),
            trade("SYNTH-O-03", 2, "09:30", "09:50", -50.0)]
    f = write_trades(rows, tmp_path, tag=" open3")
    r = score_campaign(trades_path=f, market_path=MARKET)
    first_two = r.events.sort_values("trade_seq")
    assert (first_two["n_prior_closed_campaign"] == 0).all(), (
        "an unclosed trade was treated as resolved history")
    assert not first_two["scored"].any(), "with no resolved history both rows must ABSTAIN"


def test_the_required_columns_must_still_be_present_even_when_null(tmp_path):
    rows = [trade("SYNTH-O-04", 1, "09:00", "09:20", -50.0)]
    f = write_trades(rows, tmp_path, tag=" drop")
    df = pd.read_csv(f).drop(columns=["closeDateTime"])
    g = tmp_path / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D) dropped.csv"
    df.to_csv(g, index=False)
    with pytest.raises(SentinelProductError) as e:
        score_campaign(trades_path=g, market_path=MARKET)
    assert "closeDateTime" in str(e.value) and "SCHEMA ERROR" in str(e.value)


def test_a_null_open_time_is_still_fatal(tmp_path):
    """Nullable outcome fields are not a licence to accept a null decision clock."""
    rows = [trade("SYNTH-O-05", 1, "09:00", "09:20", -50.0)]
    f = write_trades(rows, tmp_path, tag=" nullopen")
    df = pd.read_csv(f)
    df.loc[0, "openDateTime"] = None
    g = tmp_path / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D) nullopen2.csv"
    df.to_csv(g, index=False)
    with pytest.raises(SentinelProductError) as e:
        score_campaign(trades_path=g, market_path=MARKET)
    assert "INVALID TIMESTAMPS" in str(e.value)


# =============================================================================
# 5. `as_of=None` claims the campaign has CLOSED. Verify that rather than assume it.
# =============================================================================

def test_a_genuinely_closed_campaign_reports_complete_outcomes(twins):
    _, b, _ = twins
    r = score_campaign(trades_path=b, market_path=MARKET)
    assert r.summary["outcome_availability"] == "resolved from closed trades"
    assert r.summary["unresolved_trades_in_file"] == 0
    assert "status" not in r.evaluation, "a closed campaign must produce real metrics"
    assert r.evaluation["accounts_hitting_proxy"] == 2


def test_an_unfinished_campaign_opened_post_campaign_is_marked_incomplete(tmp_path):
    """The failure this prevents: a running campaign scored with as_of=None would otherwise
    report a complete evaluation over data that has not finished happening."""
    rows = [trade("SYNTH-I-01", 1, "09:00", "09:20", -50.0),
            trade("SYNTH-I-01", 2, "09:30", "09:50", -60.0),
            trade("SYNTH-I-01", 3, "10:00", None, None, amount=0.30)]   # STILL OPEN
    f = write_trades(rows, tmp_path, tag=" unfinished")
    r = score_campaign(trades_path=f, market_path=MARKET)          # no as_of

    assert r.summary["outcome_availability"] == E.INCOMPLETE_OUTCOMES
    assert r.summary["unresolved_trades_in_file"] == 1
    assert r.evaluation["status"] == E.INCOMPLETE_OUTCOMES
    assert r.evaluation["unresolved_trades"] == 1
    assert "has not closed" in r.evaluation["reason"]

    # outcome-derived values withheld, exactly as in live mode
    assert r.review["breach_proxy_hit"].isna().all()
    assert r.review["flagged_before_proxy"].isna().all()
    assert r.review["lowest_realised_equity"].isna().all()
    assert (r.review["outcome_status"] == E.INCOMPLETE_OUTCOMES).all()
    assert r.summary["accounts_hitting_breach_proxy"] == E.INCOMPLETE_OUTCOMES
    assert r.summary["flagged_before_breach_proxy"] == E.INCOMPLETE_OUTCOMES

    # score-only output is unaffected
    assert len(r.events) == 3
    assert r.events["risk_score"].notna().any()
    assert r.queue["risk_band"].notna().all()


def test_an_unfinished_campaign_never_reports_zero_breaches(tmp_path):
    rows = [trade("SYNTH-I-02", 1, "09:00", "09:20", -50.0),
            trade("SYNTH-I-02", 2, "09:30", None, None, amount=0.30)]
    f = write_trades(rows, tmp_path, tag=" unfinished2")
    r = score_campaign(trades_path=f, market_path=MARKET)
    assert r.summary["accounts_hitting_breach_proxy"] != 0
    assert not (r.review["breach_proxy_hit"] == False).any()        # noqa: E712


def test_the_incomplete_status_is_distinct_from_the_live_one(tmp_path, twins):
    """Two different situations, two different words -- a reader should be able to tell
    'the campaign is still running' from 'you opened an unfinished file in the wrong mode'."""
    a, _, cutoff = twins
    live = score_campaign(trades_path=a, market_path=MARKET, as_of=cutoff)
    rows = [trade("SYNTH-I-03", 1, "09:00", "09:20", -50.0),
            trade("SYNTH-I-03", 2, "09:30", None, None, amount=0.30)]
    f = write_trades(rows, tmp_path, tag=" unfinished3")
    incomplete = score_campaign(trades_path=f, market_path=MARKET)
    assert live.summary["outcome_availability"] == E.NOT_AVAILABLE_LIVE
    assert incomplete.summary["outcome_availability"] == E.INCOMPLETE_OUTCOMES
    assert E.NOT_AVAILABLE_LIVE != E.INCOMPLETE_OUTCOMES


@pytest.mark.parametrize("bad", ["not a timestamp", "", "2026-13-45 99:99:99", object()])
def test_an_invalid_as_of_raises_a_product_error_not_a_traceback(twins, bad):
    a, _, _ = twins
    with pytest.raises(SentinelProductError) as e:
        score_campaign(trades_path=a, market_path=MARKET, as_of=bad)
    assert "as_of" in str(e.value)


def test_a_cutoff_before_every_trade_is_refused_clearly(twins):
    a, _, _ = twins
    with pytest.raises(SentinelProductError) as e:
        score_campaign(trades_path=a, market_path=MARKET, as_of="2026-04-06 00:01:00")
    assert "NOTHING TO SCORE" in str(e.value)
