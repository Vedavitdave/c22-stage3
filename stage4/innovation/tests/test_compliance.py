"""Phase 4 — the deterministic multiple-account compliance layer, and its isolation.

The flag reads C22's own rule (one account and one challenge cycle per trader) directly off
the identity table. That makes it powerful and dangerous in equal measure: it is exactly the
kind of variable that would inflate a predictive metric for free if it ever reached a model.
These tests prove it is accurate, deterministic, and cannot.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
for p in ("stage4/innovation", "stage4/innovation/sentinel"):
    sys.path.insert(0, str(REPO / p))

import compliance as CMP                   # noqa: E402
import identity as I                       # noqa: E402
import sentinel as S                       # noqa: E402

UD = os.environ.get(
    "C22_USER_DATA_DIR",
    str(Path.home() / "mnt" / "C22" / "C22 x VeNTUre 2026 " / "Datasets" / "User Data"))
ART = REPO / "stage4/innovation/sentinel/sentinel_model_v1_1.json"


def _ident(rows):
    return pd.DataFrame(rows, columns=["campaign", "accountId", "person_id"])


# --- accuracy on constructed cases -------------------------------------------------

def test_one_account_per_person_is_not_a_breach():
    pp = CMP.detect(_ident([(40, "D#1", "Pa"), (40, "D#2", "Pb")]))
    assert not pp["multiple_account_compliance_breach"].any()
    assert set(pp["linked_account_count"]) == {1}


def test_two_accounts_one_person_one_campaign_is_a_breach():
    pp = CMP.detect(_ident([(40, "D#1", "Pa"), (40, "D#2", "Pa")]))
    row = pp[pp["person_id"] == "Pa"].iloc[0]
    assert bool(row["multiple_account_compliance_breach"])
    assert int(row["linked_account_count"]) == 2


def test_the_same_person_in_two_campaigns_is_not_a_breach():
    """Different campaigns are different challenge cycles; a person returning is normal."""
    pp = CMP.detect(_ident([(40, "D#1", "Pa"), (41, "D#9", "Pa")]))
    assert not pp["multiple_account_compliance_breach"].any()


def test_exact_duplicate_identity_rows_do_not_manufacture_a_breach():
    """Two byte-identical rows are ONE account. Counting them as two would invent a breach
    out of a spreadsheet artefact."""
    pp = CMP.detect(_ident([(40, "D#1", "Pa"), (40, "D#1", "Pa")]))
    assert not pp["multiple_account_compliance_breach"].any()
    assert int(pp.iloc[0]["linked_account_count"]) == 1


def test_unmatched_accounts_are_excluded_not_accused():
    pp = CMP.detect(_ident([(40, "D#1", None), (40, "D#2", None)]))
    assert len(pp) == 0, (
        "an account with no confirmed person cannot be shown to belong to anyone; "
        "asserting a breach against it would be an accusation built on a gap in the data")


def test_all_of_a_breaching_persons_accounts_are_flagged():
    u = _ident([(40, "D#1", "Pa"), (40, "D#2", "Pa"), (40, "D#3", "Pb")])
    fl = CMP.flag_accounts(u, CMP.detect(u))
    assert set(fl.loc[fl.multiple_account_compliance_breach, "accountId"]) == {"D#1", "D#2"}
    assert not fl.loc[fl.accountId == "D#3", "multiple_account_compliance_breach"].iloc[0]


def test_it_is_deterministic():
    u = _ident([(40, "D#1", "Pa"), (40, "D#2", "Pa"), (41, "D#3", "Pb")])
    pd.testing.assert_frame_equal(CMP.detect(u), CMP.detect(u.sample(frac=1, random_state=3)
                                                            .reset_index(drop=True)))


def test_a_missing_identity_column_hard_fails():
    with pytest.raises(CMP.ComplianceError):
        CMP.detect(pd.DataFrame({"campaign": [40], "accountId": ["D#1"]}))


# --- on the real roster -------------------------------------------------------------

@pytest.fixture(scope="module")
def roster():
    if not Path(UD).is_dir():
        pytest.skip("User Data folder not reachable")
    return I.load_user_data(UD, verbose=False)


def test_the_real_roster_produces_a_stable_breach_count(roster):
    pp = CMP.detect(roster)
    b = pp[pp["multiple_account_compliance_breach"]]
    assert len(b) == 57, f"person-campaign blocks in breach: {len(b)}"
    assert b["person_id"].nunique() == 51
    assert int(pp["linked_account_count"].max()) == 4
    fl = CMP.flag_accounts(roster, pp)
    assert int(fl["multiple_account_compliance_breach"].sum()) == 118


def test_the_breach_count_is_computed_on_the_roster_not_the_trade_panel(roster):
    """A person whose SECOND account never traded still breaches the rule. Deriving the
    flag from the trade panel would miss exactly that case."""
    pp = CMP.detect(roster)
    fl = CMP.flag_accounts(roster, pp)
    flagged = set(zip(fl.loc[fl.multiple_account_compliance_breach, "campaign"],
                      fl.loc[fl.multiple_account_compliance_breach, "accountId"]))
    cache = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
    if not (cache / "sprint_base.pkl").exists():
        pytest.skip("base cache not built")
    base = pd.read_pickle(cache / "sprint_base.pkl")
    traded = set(zip(base["campaign"], base["accountId"]))
    assert len(flagged - traded) > 0, (
        "expected some flagged accounts never to have traded XAUUSD; if none did, this "
        "test is not exercising the case it exists for")


# --- isolation ----------------------------------------------------------------------

@pytest.mark.parametrize("col", ["multiple_account_compliance_breach", "linked_account_count",
                                 "compliance_status", "any_compliance_thing"])
def test_a_compliance_column_is_refused_in_a_model_feature_frame(col):
    with pytest.raises(CMP.ComplianceError, match="COMPLIANCE ISOLATION GUARD"):
        CMP.assert_not_a_feature(pd.DataFrame({"size_ratio": [1.0], col: [1]}))


def test_the_frozen_model_has_no_compliance_feature():
    art = S.load_artifact(ART)
    for c in art["features"]["order"]:
        assert "compliance" not in c.lower() and "linked_account" not in c.lower()
    assert art["compliance_layer"]["is_a_model_feature"] is False
    assert art["compliance_layer"]["affects_risk_band"] is False
    assert art["compliance_layer"]["affects_fade_eligibility"] is False


def test_the_compliance_flag_does_not_move_the_risk_score_or_band():
    art = S.load_artifact(ART)
    f = pd.DataFrame({c: np.linspace(0.1, 1.0, 6) for c in art["features"]["order"]})
    z = np.zeros(len(f), bool)
    on = S.score(f, art, abstain=z, compliance_breach=np.array([True] * 6),
                 linked_account_count=np.array([4] * 6))
    off = S.score(f, art, abstain=z)
    assert np.allclose(on["risk_score"], off["risk_score"])
    assert (on["risk_band"].to_numpy() == off["risk_band"].to_numpy()).all()
    assert (on["compliance_status"] == CMP.ALERT_TEXT).all()
    assert (off["compliance_status"] == "OK").all()


def test_compliance_and_fade_are_independent_of_each_other():
    art = S.load_artifact(ART)
    f = pd.DataFrame({c: np.linspace(0.2, 0.9, 4) for c in art["features"]["order"]})
    z = np.zeros(len(f), bool)
    a = S.score(f, art, abstain=z, fade_eligible=np.array([True, False, True, False]),
                compliance_breach=np.array([True, True, False, False]))
    assert list(a["fade_eligible"]) == [True, False, True, False]
    assert list(a["multiple_account_compliance_breach"]) == [True, True, False, False]
    assert np.allclose(a["risk_score"],
                       S.score(f, art, abstain=z)["risk_score"])


def test_the_alert_text_is_the_declared_one():
    assert CMP.ALERT_TEXT == S.COMPLIANCE_ALERT
    assert "COMPLIANCE ALERT" in CMP.ALERT_TEXT


def test_no_person_id_or_account_id_in_the_committed_compliance_evidence():
    import re
    import subprocess
    files = [f for f in subprocess.run(["git", "ls-files", "stage4/innovation/evidence"],
                                       cwd=REPO, capture_output=True, text=True).stdout.split()
             if "Compliance" in f or "Sentinel" in f]
    for rel in files:
        txt = (REPO / rel).read_text(encoding="utf-8", errors="ignore")
        assert not re.search(r"D#\d{5,}", txt), rel
        assert not re.search(r"\bP[0-9a-f]{16}\b", txt), rel
