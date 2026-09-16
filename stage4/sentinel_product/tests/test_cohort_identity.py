"""Returning vs first appearance: linked by email across campaigns, never by account ID.

C22 confirmed two facts that this suite encodes. `account_id` is simply the renamed
`account` -- one field, two spellings. And account IDs are RANDOMLY REASSIGNED each campaign,
so an account ID cannot carry identity across campaigns; only the normalised email can.

One current-campaign User Data file therefore cannot establish that anybody appeared before.
Without historical files the cohort is reported unavailable, and these tests hold the product
to that rather than letting it guess.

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
from conftest_synth import trade, write_trades, write_user_data  # noqa: E402

MARKET = PRODUCT / "demo" / "synthetic_campaign" / "M1_XAUUSD_synthetic.csv"

RETURNER = "returner@example.com"
NEWCOMER = "newcomer@example.net"
STRANGER = "stranger@example.org"


def _campaign_99(tmp_path, accounts=("SYNTH-P-01", "SYNTH-P-02")):
    """A small closed campaign 99 with two accounts and enough history to score."""
    rows, s = [], 0
    for a in accounts:
        for i, (o, c, net) in enumerate([("09:00", "09:20", -30.0),
                                         ("09:30", "09:50", -40.0),
                                         ("10:00", "10:20", -35.0),
                                         ("10:30", "10:50", -25.0)]):
            s += 1
            rows.append(trade(a, s, o, c, net, amount=0.10 + 0.03 * i))
    return write_trades(rows, tmp_path, campaign=99, tag=" cohort")


@pytest.fixture
def world(tmp_path):
    """Campaign 99 now; campaigns 97 and 98 as history.

    SYNTH-P-01 is `returner@example.com`, who traded in campaign 97 under a COMPLETELY
    DIFFERENT account id -- exactly the reassignment C22 described.
    SYNTH-P-02 is `newcomer@example.net`, never seen before.
    Campaign 98 reuses the literal account id `SYNTH-P-01` for a different person, which must
    not make anybody returning.
    """
    trades = _campaign_99(tmp_path)
    cur = write_user_data([("SYNTH-P-01", RETURNER), ("SYNTH-P-02", NEWCOMER)],
                          tmp_path, 99)
    h97 = write_user_data([("SYNTH-OLD-77", RETURNER)], tmp_path, 97)
    h98 = write_user_data([("SYNTH-P-01", STRANGER)], tmp_path, 98)
    return dict(trades=trades, cur=cur, h97=h97, h98=h98, dir=tmp_path)


def _cohort(r, name):
    m = r.cohorts[r.cohorts["cohort"] == name]
    return int(m["accounts"].iloc[0]) if len(m) else 0


# =============================================================================
# classification
# =============================================================================

def test_the_same_email_under_a_different_account_id_is_returning(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"],
                       user_data_history=[world["h97"], world["h98"]])
    assert _cohort(r, E.COHORT_RETURNING) == 1
    assert _cohort(r, E.COHORT_FIRST) == 1


def test_an_email_never_seen_before_is_a_first_appearance(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"], user_data_history=[world["h97"]])
    labels, status = E.resolve_participant_cohorts(
        world["cur"], [world["h97"]], 99)
    assert labels["SYNTH-P-02"] == E.COHORT_FIRST
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING
    assert status["history_campaigns"] == [97]


def test_a_reused_account_id_with_a_different_email_is_not_the_same_person(world):
    """Campaign 98 used the id SYNTH-P-01 for `stranger@`. That must not make our
    SYNTH-P-01 -- who is `returner@` -- returning BY ID."""
    labels, _ = E.resolve_participant_cohorts(world["cur"], [world["h98"]], 99)
    assert labels["SYNTH-P-01"] == E.COHORT_FIRST, (
        "identity was carried by the account id, which C22 reassigns every campaign")
    assert labels["SYNTH-P-02"] == E.COHORT_FIRST


def test_the_account_id_alias_is_accepted(world, tmp_path):
    """C22 renamed `account` to `account_id`; it is one field, not two."""
    df = pd.read_csv(world["h97"]).rename(columns={"account": "account_id"})
    alias = tmp_path / "Campaign 96 Data 06 Apr 2026 Traders only (1D).csv"
    df.to_csv(alias, index=False)
    labels, _ = E.resolve_participant_cohorts(world["cur"], [alias], 99)
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


def test_email_matching_is_normalised(world, tmp_path):
    df = pd.DataFrame([("SYNTH-OLD-88", f"  {RETURNER.upper()}  ")],
                      columns=["account", "email"])
    f = tmp_path / "Campaign 95 Data 06 Apr 2026 Traders only (1D).csv"
    df.to_csv(f, index=False)
    labels, _ = E.resolve_participant_cohorts(world["cur"], [f], 99)
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


# =============================================================================
# what the historical input is not allowed to be
# =============================================================================

def test_the_current_campaign_cannot_be_its_own_history(world):
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [world["cur"]], 99)
    assert "STRICTLY EARLIER" in str(e.value)


def test_a_future_campaign_cannot_enter_historical_identity(world, tmp_path):
    f = write_user_data([("SYNTH-X-01", RETURNER)], tmp_path, 105)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [f], 99)
    assert "campaign 105" in str(e.value) and "STRICTLY EARLIER" in str(e.value)


def test_a_duplicated_historical_campaign_is_refused(world, tmp_path):
    copy = tmp_path / "copies"
    copy.mkdir()
    dup = write_user_data([("SYNTH-OLD-99", RETURNER)], copy, 97)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [world["h97"], dup], 99)
    assert "DUPLICATE HISTORICAL CAMPAIGN" in str(e.value)


def test_a_file_with_no_inferable_campaign_is_refused(world, tmp_path):
    df = pd.read_csv(world["h97"])
    f = tmp_path / "traders_history.csv"
    df.to_csv(f, index=False)
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], [f], 99)
    assert "USER DATA CAMPAIGN UNKNOWN" in str(e.value)


def test_a_missing_history_file_is_refused(world):
    with pytest.raises(SentinelProductError) as e:
        E.resolve_participant_cohorts(world["cur"], ["/nope/Campaign 90 x.csv"], 99)
    assert "USER DATA HISTORY MISSING" in str(e.value)


def test_a_directory_of_history_files_is_accepted(world, tmp_path):
    d = tmp_path / "hist"
    d.mkdir()
    for c, mail in ((93, RETURNER), (94, STRANGER)):
        write_user_data([(f"SYNTH-OLD-{c}", mail)], d, c)
    labels, status = E.resolve_participant_cohorts(world["cur"], d, 99)
    assert status["history_campaigns"] == [93, 94]
    assert labels["SYNTH-P-01"] == E.COHORT_RETURNING


def test_the_current_user_data_must_be_the_same_campaign_as_the_trades(world, tmp_path):
    wrong = write_user_data([("SYNTH-P-01", RETURNER)], tmp_path, 87)
    with pytest.raises(SentinelProductError) as e:
        score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=wrong)
    assert "USER DATA CAMPAIGN MISMATCH" in str(e.value)


def test_without_history_the_cohort_is_unavailable_not_guessed(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"])
    assert r.summary["cohort_identity_status"]["status"] == E.COHORT_UNAVAILABLE
    assert _cohort(r, E.COHORT_RETURNING) == 0
    assert _cohort(r, E.COHORT_FIRST) == 0
    assert len(r.cohorts), "the band and coverage cohorts must still be reported"


# =============================================================================
# identity must not touch the model, and must not leak
# =============================================================================

def test_identity_files_change_no_score_band_driver_or_transition(world):
    plain = score_campaign(trades_path=world["trades"], market_path=MARKET)
    withid = score_campaign(trades_path=world["trades"], market_path=MARKET,
                            user_data_path=world["cur"],
                            user_data_history=[world["h97"], world["h98"]])
    a, b = plain.events, withid.events
    assert np.allclose(a["risk_score"], b["risk_score"], rtol=0, atol=0, equal_nan=True)
    for c in ("risk_band", "model_drivers_up", "model_drivers_down", "context_flags",
              "new_alert_transition", "scored", "coverage_flag"):
        assert a[c].fillna("").equals(b[c].fillna("")), f"identity moved {c}"
    assert plain.queue.drop(columns=[]).to_csv(index=False) == \
           withid.queue.to_csv(index=False)


def test_no_raw_email_or_persistent_person_hash_appears_in_any_output(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"],
                       user_data_history=[world["h97"], world["h98"]])
    blob = " ".join(df.to_csv(index=False) for df in
                    (r.events, r.queue, r.review, r.pathways, r.cohorts, r.identity_review))
    blob += repr(r.summary) + repr(r.audit) + repr(r.evaluation) + repr(r.health)
    low = blob.lower()
    for mail in (RETURNER, NEWCOMER, STRANGER):
        assert mail not in low, f"a raw email address reached the output: {mail}"
        assert mail.split("@")[0] not in low, "an email local-part reached the output"
    assert "@" not in blob.replace("@example", ""), "an address-shaped value reached output"


def test_the_cohort_hash_is_not_reusable_across_runs(world):
    """A per-run salt means nothing this function produces can be matched to another run."""
    kw = dict(user_data_path=world["cur"], user_data_history=[world["h97"]])
    l1, _ = E.resolve_participant_cohorts(kw["user_data_path"], kw["user_data_history"], 99)
    l2, _ = E.resolve_participant_cohorts(kw["user_data_path"], kw["user_data_history"], 99)
    assert l1 == l2, "the LABELS must be stable"
    # and the labels are the only thing returned -- no key material at all
    assert set(l1.values()) <= {E.COHORT_RETURNING, E.COHORT_FIRST}
    assert all(k.startswith("SYNTH-") for k in l1), (
        "labels must be keyed by the CURRENT campaign's own account ids")


# =============================================================================
# cohorts across the two modes
# =============================================================================

def test_live_mode_shows_cohort_counts_but_withholds_outcome_rates(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"], as_of="2026-04-06 10:15:00",
                       user_data_history=[world["h97"], world["h98"]])
    assert _cohort(r, E.COHORT_RETURNING) == 1, "cohort labels are knowable live"
    assert _cohort(r, E.COHORT_FIRST) == 1
    sub = r.cohorts[r.cohorts["cohort"].isin([E.COHORT_RETURNING, E.COHORT_FIRST])]
    assert sub["breach_proxy_rate"].isna().all(), "a cohort outcome rate leaked into live mode"
    assert sub["median_trades_of_warning"].isna().all()
    assert (sub["outcome_basis"] == E.NOT_AVAILABLE_LIVE).all()


def test_post_campaign_mode_reports_cohort_counts_and_outcome_metrics(world):
    r = score_campaign(trades_path=world["trades"], market_path=MARKET,
                       user_data_path=world["cur"],
                       user_data_history=[world["h97"], world["h98"]])
    sub = r.cohorts[r.cohorts["cohort"].isin([E.COHORT_RETURNING, E.COHORT_FIRST])]
    assert len(sub) == 2
    assert (sub["accounts"] == 1).all()
    assert sub["breach_proxy_rate"].notna().all(), (
        "a closed campaign has outcomes; the cohort rate must be reported")
    assert (sub["outcome_basis"] == "realised-equity proxy, closed campaign").all()
