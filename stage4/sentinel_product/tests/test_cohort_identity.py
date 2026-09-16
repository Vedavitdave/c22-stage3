"""Prior appearance: linked by email, and only claimed as far as the history actually reaches.

Three facts drive this suite, and C22 supplied all three.

1. `account_id` is simply the renamed `account` -- one field, two spellings.
2. Account IDs are RANDOMLY REASSIGNED each campaign, so an ID cannot carry identity across
   one. The only honest cross-campaign link is the normalised email.
3. The observable history begins at campaign 33.

From (3) comes the rule this suite exists to enforce. The VALIDATED cohort --
`returning participant` versus `first appearance` -- is defined against the complete
observable history: every campaign from 33 through C-1. "First appearance" is a claim about
all of it. Absence from whichever files somebody happened to supply is a far weaker
statement, and if campaign 40 is missing and the participant traded in campaign 40, the
claim is simply false. So an incomplete window gets its own, weaker pair of labels, and the
validated cohort -- with its 0.6170 / 0.5628 evidence -- is withheld entirely.

All data is synthetic: SYNTH- account ids and RFC 2606 documentation domains only.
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
    small_campaign, write_user_data,
)

MARKET = PRODUCT / "demo" / "synthetic_campaign" / "M1_XAUUSD_synthetic.csv"

RETURNER = "returner@example.com"
NEWCOMER = "newcomer@example.net"
STRANGER = "stranger@example.org"
LATE = "quenneville@example.net"   # distinctive local-part: the leak test greps for it

# The validated cohort needs EVERY campaign from 33 through C-1, so these tests score a low
# campaign number: current campaign 36 needs 33, 34 and 35 -- a complete window a reader can
# hold in their head.
CURRENT = 36
FULL_HISTORY = [33, 34, 35]


@pytest.fixture
def world(tmp_path):
    """Campaign 36 now, with campaigns 33-35 available as history.

    SYNTH-P-01 is `returner@`, who traded in campaign 33 under a COMPLETELY DIFFERENT
    account id -- exactly the reassignment C22 described.
    SYNTH-P-02 is `newcomer@`, who appears in none of 33-35.
    Campaign 34 reuses the literal account id `SYNTH-P-01` for a different person.
    Campaign 35 carries `quenneville@`, held back in the incomplete-window tests.
    """
    trades = small_campaign(tmp_path, CURRENT, ("SYNTH-P-01", "SYNTH-P-02"))
    cur = write_user_data([("SYNTH-P-01", RETURNER), ("SYNTH-P-02", NEWCOMER)],
                          tmp_path, CURRENT)
    hist = {
        33: write_user_data([("SYNTH-OLD-3301", RETURNER)], tmp_path, 33),
        34: write_user_data([("SYNTH-P-01", STRANGER)], tmp_path, 34),
        35: write_user_data([("SYNTH-OLD-3501", LATE)], tmp_path, 35),
    }
    return dict(trades=trades, cur=cur, hist=hist, dir=tmp_path,
                full=[hist[c] for c in FULL_HISTORY])


def _labels(world, campaigns):
    return E.resolve_participant_cohorts(
        world["cur"], [world["hist"][c] for c in campaigns], CURRENT)


def _cohort(r, name):
    m = r.cohorts[r.cohorts["cohort"] == name]
    return int(m["accounts"].iloc[0]) if len(m) else 0


# =============================================================================
# A1 / A2. completeness decides which vocabulary the product is allowed to use
# =============================================================================

def test_the_resolver_reports_the_whole_window(world):
    w = E.resolve_history_files([world["hist"][33], world["hist"][35]], CURRENT)
    assert w["expected"] == [33, 34, 35]
    assert w["supplied"] == [33, 35]
    assert w["missing"] == [34]
    assert w["history_start"] == 33 and w["history_end"] == 35
    assert w["complete"] is False
    assert w["duplicates"] == [] and w["current_or_future"] == []


def test_a_complete_window_is_reported_complete(world):
    w = E.resolve_history_files(world["full"], CURRENT)
    assert w["expected"] == w["supplied"] == [33, 34, 35]
    assert w["missing"] == []
    assert w["complete"] is True


def test_missing_one_earlier_campaign_prevents_first_appearance(world):
    """A2.1 -- the requirement in one test."""
    labels, status = _labels(world, [33, 35])          # 34 withheld
    assert E.COHORT_FIRST not in labels.values(), (
        "absence from an incomplete window was presented as a first appearance")
    assert E.COHORT_RETURNING not in labels.values()
    assert labels["SYNTH-P-02"] == E.COHORT_UNKNOWN_PARTIAL
    assert status["validated_cohort_available"] is False
    assert status["missing_campaigns"] == [34]
    assert "34" in status["reason"]


def test_a_person_found_in_partial_history_is_observed_not_returning(world):
    """A2.2 -- recognised, but not dressed up as the validated cohort."""
    labels, status = _labels(world, [33, 35])
    assert labels["SYNTH-P-01"] == E.COHORT_SEEN_IN_PARTIAL
    assert status["status"] == "history incomplete -- validated cohort withheld"
    assert "does not apply" in status["reason"]


def test_complete_history_enables_the_validated_labels(world):
    """A2.3."""
    labels, status = _labels(world, FULL_HISTORY)
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING
    assert labels["SYNTH-P-02"] == E.COHORT_FIRST
    assert status["validated_cohort_available"] is True
    assert status["history_complete"] is True
    assert status["missing_campaigns"] == []


def test_supplying_the_omitted_campaign_turns_unknown_into_returning(tmp_path):
    """A2.4 -- the person was there all along; only our view of them changed."""
    cur = write_user_data([("SYNTH-Q-01", LATE)], tmp_path, CURRENT)
    h = {c: write_user_data([(f"SYNTH-OLD-{c}", STRANGER)], tmp_path, c)
         for c in (33, 34)}
    h[35] = write_user_data([("SYNTH-OLD-3501", LATE)], tmp_path, 35)

    partial, st1 = E.resolve_participant_cohorts(cur, [h[33], h[34]], CURRENT)
    assert partial["SYNTH-Q-01"] == E.COHORT_UNKNOWN_PARTIAL
    assert st1["missing_campaigns"] == [35]

    full, st2 = E.resolve_participant_cohorts(cur, [h[33], h[34], h[35]], CURRENT)
    assert full["SYNTH-Q-01"] == E.COHORT_RETURNING
    assert st2["validated_cohort_available"] is True


def test_the_partial_cohort_rows_disclaim_the_validated_evidence(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"],
                       user_data_history=[world["hist"][33], world["hist"][35]])
    sub = r.cohorts[r.cohorts["cohort"].isin(
        [E.COHORT_SEEN_IN_PARTIAL, E.COHORT_UNKNOWN_PARTIAL])]
    assert len(sub) == 2
    assert (sub["basis"].str.contains("NOT the validated cohort")).all()
    assert (sub["basis"].str.contains("0.6170")).all(), (
        "the row must name the evidence it does NOT license")
    assert not _cohort(r, E.COHORT_RETURNING) and not _cohort(r, E.COHORT_FIRST)


def test_the_summary_names_the_missing_campaigns(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"],
                       user_data_history=[world["hist"][33], world["hist"][35]])
    st = r.summary["cohort_identity_status"]
    assert st["missing_campaigns"] == [34]
    assert st["expected_campaigns"] == [33, 34, 35]
    assert st["supplied_campaigns"] == [33, 35]
    assert st["observable_history_starts_at"] == 33


# =============================================================================
# classification, on a complete window
# =============================================================================

def test_the_same_email_under_a_different_account_id_is_returning(world):
    labels, _ = _labels(world, FULL_HISTORY)
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


def test_account_id_reuse_never_creates_persistence(world, tmp_path):
    """A4.9 -- campaign 34 used the id SYNTH-P-01 for `stranger@`."""
    cur = write_user_data([("SYNTH-P-01", NEWCOMER)], tmp_path, CURRENT)
    labels, status = E.resolve_participant_cohorts(cur, world["full"], CURRENT)
    assert status["validated_cohort_available"] is True
    assert labels["SYNTH-P-01"] == E.COHORT_FIRST, (
        "identity was carried by the account id, which C22 reassigns every campaign")


def test_the_account_id_alias_is_accepted(world, tmp_path):
    df = pd.read_csv(world["hist"][33]).rename(columns={"account": "account_id"})
    alias = tmp_path / "aliased"
    alias.mkdir()
    out = alias / "Campaign 33 Data 06 Apr 2026 Traders only (1D).csv"
    df.to_csv(out, index=False)
    labels, _ = E.resolve_participant_cohorts(
        world["cur"], [out, world["hist"][34], world["hist"][35]], CURRENT)
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


def test_email_matching_is_normalised(world, tmp_path):
    d = tmp_path / "norm"
    d.mkdir()
    pd.DataFrame([("SYNTH-OLD-3399", f"  {RETURNER.upper()}  ")],
                 columns=["account", "email"]).to_csv(
        d / "Campaign 33 Data 06 Apr 2026 Traders only (1D).csv", index=False)
    labels, _ = E.resolve_participant_cohorts(
        world["cur"], [d / "Campaign 33 Data 06 Apr 2026 Traders only (1D).csv",
                       world["hist"][34], world["hist"][35]], CURRENT)
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


# =============================================================================
# A3. account-to-email ambiguity
# =============================================================================

def test_the_same_account_mapped_to_two_emails_fails_closed(world, tmp_path):
    """A4.7 -- 'last row wins' would pick a person's identity by row order."""
    bad = write_user_data([("SYNTH-P-01", RETURNER), ("SYNTH-P-01", STRANGER)],
                          tmp_path, CURRENT, tag=" conflict")
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(bad, world["full"], CURRENT)
    assert "AMBIGUOUS ACCOUNT IDENTITY" in str(e.value)
    assert "row order" in str(e.value)


def test_a_conflicting_mapping_in_a_HISTORICAL_file_also_fails(world, tmp_path):
    d = tmp_path / "badhist"
    d.mkdir()
    pd.DataFrame([("SYNTH-OLD-1", RETURNER), ("SYNTH-OLD-1", STRANGER)],
                 columns=["account", "email"]).to_csv(
        d / "Campaign 33 Data 06 Apr 2026 Traders only (1D).csv", index=False)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(
            world["cur"], [d / "Campaign 33 Data 06 Apr 2026 Traders only (1D).csv",
                           world["hist"][34], world["hist"][35]], CURRENT)
    assert "AMBIGUOUS ACCOUNT IDENTITY" in str(e.value)


def test_identical_duplicate_rows_are_collapsed_and_counted(world, tmp_path):
    """A4.8 -- the same person listed twice is an artefact, not an ambiguity."""
    dup = write_user_data([("SYNTH-P-01", RETURNER), ("SYNTH-P-01", RETURNER),
                           ("SYNTH-P-02", NEWCOMER)], tmp_path, CURRENT, tag=" dup")
    labels, status = E.resolve_participant_cohorts(dup, world["full"], CURRENT)
    assert labels == {"SYNTH-P-01": E.COHORT_RETURNING, "SYNTH-P-02": E.COHORT_FIRST}
    assert status["identity_rows_read"] == 3
    assert status["duplicate_identity_rows_collapsed"] == 1
    again, _ = E.resolve_participant_cohorts(dup, world["full"], CURRENT)
    assert again == labels, "duplicate handling must be deterministic"


# =============================================================================
# what the historical input is not allowed to be
# =============================================================================

def test_the_current_campaign_cannot_be_its_own_history(world):
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [world["cur"]], CURRENT)
    assert "STRICTLY EARLIER" in str(e.value)


def test_a_future_campaign_cannot_enter_historical_identity(world, tmp_path):
    f = write_user_data([("SYNTH-X-01", RETURNER)], tmp_path, 40)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [f], CURRENT)
    assert "campaign 40" in str(e.value) and "STRICTLY EARLIER" in str(e.value)


def test_a_duplicated_historical_campaign_is_refused(world, tmp_path):
    d = tmp_path / "copies"
    d.mkdir()
    dup = write_user_data([("SYNTH-OLD-99", RETURNER)], d, 33)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [world["hist"][33], dup], CURRENT)
    assert "DUPLICATE HISTORICAL CAMPAIGN" in str(e.value)


def test_a_campaign_before_the_observable_history_is_refused(world, tmp_path):
    f = write_user_data([("SYNTH-OLD-32", RETURNER)], tmp_path, 32)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [f], CURRENT)
    assert "observable history start" in str(e.value)


def test_a_file_with_no_inferable_campaign_is_refused(world, tmp_path):
    f = tmp_path / "traders_history.csv"
    pd.read_csv(world["hist"][33]).to_csv(f, index=False)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [f], CURRENT)
    assert "USER DATA CAMPAIGN UNKNOWN" in str(e.value)


def test_a_missing_history_file_is_refused(world):
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], ["/nope/Campaign 34 x.csv"], CURRENT)
    assert "USER DATA HISTORY MISSING" in str(e.value)


def test_a_directory_of_history_files_is_accepted(world, tmp_path):
    d = tmp_path / "hist"
    d.mkdir()
    for c, mail in ((33, RETURNER), (34, STRANGER), (35, LATE)):
        write_user_data([(f"SYNTH-OLD-{c}", mail)], d, c)
    labels, status = E.resolve_participant_cohorts(world["cur"], d, CURRENT)
    assert status["supplied_campaigns"] == [33, 34, 35]
    assert status["validated_cohort_available"] is True
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


def test_the_current_user_data_must_be_the_same_campaign_as_the_trades(world, tmp_path):
    wrong = write_user_data([("SYNTH-P-01", RETURNER)], tmp_path, 34, tag=" wrong")
    with pytest.raises(SentinelProductError) as e:
        score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=wrong)
    assert "USER DATA CAMPAIGN MISMATCH" in str(e.value)


def test_without_history_the_cohort_is_unavailable_not_guessed(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"])
    assert r.summary["cohort_identity_status"]["status"] == E.COHORT_UNAVAILABLE
    for name in (E.COHORT_RETURNING, E.COHORT_FIRST, E.COHORT_SEEN_IN_PARTIAL,
                 E.COHORT_UNKNOWN_PARTIAL):
        assert _cohort(r, name) == 0
    assert len(r.cohorts), "the band and coverage cohorts must still be reported"


# =============================================================================
# identity must not touch the model, and must not leak
# =============================================================================

def test_identity_files_change_no_score_band_driver_or_transition(world):
    """A4.10."""
    plain = score_campaign(trades_path=world["trades"], market_path=MARKET)
    withid = score_campaign(trades_path=world["trades"], market_path=MARKET,
                            user_data_path=world["cur"], user_data_history=world["full"])
    a, b = plain.events, withid.events
    assert np.allclose(a["risk_score"], b["risk_score"], rtol=0, atol=0, equal_nan=True)
    for c in ("risk_band", "model_drivers_up", "model_drivers_down", "context_flags",
              "new_alert_transition", "scored", "coverage_flag"):
        assert a[c].fillna("").equals(b[c].fillna("")), f"identity moved {c}"
    assert plain.queue.to_csv(index=False) == withid.queue.to_csv(index=False)


def test_no_raw_email_or_persistent_person_hash_appears_in_any_output(world):
    """A4.11."""
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"], user_data_history=world["full"])
    blob = " ".join(df.to_csv(index=False) for df in
                    (r.events, r.queue, r.review, r.pathways, r.cohorts, r.identity_review))
    blob += repr(r.summary) + repr(r.audit) + repr(r.evaluation) + repr(r.health)
    low = blob.lower()
    for mail in (RETURNER, NEWCOMER, STRANGER, LATE):
        assert mail not in low, f"a raw email address reached the output: {mail}"
        assert mail.split("@")[0] not in low, "an email local-part reached the output"
    assert "@" not in blob.replace("@example", ""), "an address-shaped value reached output"
    # a 64-hex sha256 of an email would be a reusable person hash; the only long hex strings
    # allowed in the output are the model and input-file hashes
    import re as _re
    allowed = {r.audit["trades_file_sha256"], r.audit["model_sha256"],
               r.audit["artifact_sha256"], r.audit["scorer_file_sha256"],
               r.health["artefact_file_sha256"], r.health["scorer_file_sha256"],
               r.health["model_sha256"], r.health["artifact_sha256"]}
    for h in _re.findall(r"\b[0-9a-f]{64}\b", low):
        assert h in allowed, f"an unexplained 64-hex value reached the output: {h[:16]}…"


def test_the_cohort_labels_are_stable_and_carry_no_key_material(world):
    l1, _ = E.resolve_participant_cohorts(world["cur"], world["full"], CURRENT)
    l2, _ = E.resolve_participant_cohorts(world["cur"], world["full"], CURRENT)
    assert l1 == l2, "the LABELS must be stable across runs"
    assert set(l1.values()) <= {E.COHORT_RETURNING, E.COHORT_FIRST}
    assert all(k.startswith("SYNTH-") for k in l1), (
        "labels must be keyed by the CURRENT campaign's own account ids")


# =============================================================================
# cohorts across the two modes
# =============================================================================

def test_live_mode_shows_cohort_counts_but_withholds_outcome_rates(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"], as_of="2026-04-06 10:15:00",
                       user_data_history=world["full"])
    assert _cohort(r, E.COHORT_RETURNING) == 1
    assert _cohort(r, E.COHORT_FIRST) == 1
    sub = r.cohorts[r.cohorts["cohort"].isin([E.COHORT_RETURNING, E.COHORT_FIRST])]
    assert sub["breach_proxy_rate"].isna().all(), "a cohort outcome rate leaked into live mode"
    assert sub["median_trades_of_warning"].isna().all()
    assert (sub["outcome_basis"] == E.NOT_AVAILABLE_LIVE).all()


def test_post_campaign_mode_reports_cohort_counts_and_outcome_metrics(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"], user_data_history=world["full"])
    sub = r.cohorts[r.cohorts["cohort"].isin([E.COHORT_RETURNING, E.COHORT_FIRST])]
    assert len(sub) == 2
    assert (sub["accounts"] == 1).all()
    assert sub["breach_proxy_rate"].notna().all()
    assert (sub["basis"].str.contains("validated cohort")).all()
