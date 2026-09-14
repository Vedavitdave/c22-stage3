"""Identity, leakage and Sentinel safety. Campaigns 33-66 only.

Every test exists because the corresponding mistake is one a plausible refactor could make,
and because a claim that is not executed is not a claim.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
for p in ("stage4/innovation", "stage4/innovation/sentinel", "stage4/code",
          "stage4/prototype", "code"):
    sys.path.insert(0, str(REPO / p))

import identity as I                      # noqa: E402
import person_cluster as pc               # noqa: E402
import person_history as PH               # noqa: E402
import sentinel as S                      # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
ART = REPO / "stage4/innovation/sentinel/sentinel_model_v1.json"


@pytest.fixture(scope="module")
def base():
    p = CACHE / "sprint_base.pkl"
    if not p.exists():
        pytest.skip("sprint base cache not built")
    b = pd.read_pickle(p)
    if "person_id" not in b.columns:
        pytest.skip("base built without --user-data-dir")
    return b


@pytest.fixture(scope="module")
def art():
    return S.load_artifact(ART)


# --- 1. identity semantics --------------------------------------------------------

def test_the_same_account_id_in_different_campaigns_is_not_the_same_person(base):
    real = base[base["person_matched"]]
    pairs = real.groupby("accountId")["person_id"].nunique()
    reused = int((pairs > 1).sum())
    assert reused > 0, (
        "C22 confirmed account ids are reassigned each campaign. If no accountId maps to more "
        "than one person the identity join is not doing anything and the test is vacuous.")
    # and the converse, stated as a number rather than a vibe
    multi = real.groupby("person_id").agg(c=("campaign", "nunique"), a=("accountId", "nunique"))
    m = multi[multi.c > 1]
    assert (m.a > 1).all(), (
        "every person appearing in more than one campaign must have used more than one "
        "account id; a counter-example would contradict the confirmed ground truth")


def test_the_same_normalized_email_across_campaigns_is_the_same_person():
    salt = I.get_salt()
    for raw in ("  Alice.Smith@Example.com ", "alice.smith@example.com",
                "ALICE.SMITH@EXAMPLE.COM"):
        assert I.person_id_of(I.normalize_email(raw), salt) == \
               I.person_id_of(I.normalize_email("alice.smith@example.com"), salt)


def test_normalization_does_exactly_two_things_and_invents_no_match():
    assert I.normalize_email(" A@Example.com ") == "a@example.com"
    # a dot-variant and a plus-tag are DIFFERENT people to us: we do not fold them
    assert I.normalize_email("a.b@example.com") != I.normalize_email("ab@example.com")
    assert I.normalize_email("a+tag@example.com") != I.normalize_email("a@example.com")
    for bad in (None, "", "   ", "not-an-email", "a@b", "@b.com", float("nan")):
        assert I.normalize_email(bad) is None


def test_an_unmatched_account_is_never_given_a_persistent_identity(base):
    un = base[~base["person_matched"]]
    if not len(un):
        pytest.skip("no unmatched rows")
    assert un["person_id"].str.startswith("ACCT:").all()
    # the campaign is inside the key, so it cannot join across campaigns
    assert (un.groupby("person_id")["campaign"].nunique() == 1).all()


def test_a_many_to_many_identity_join_hard_fails():
    panel = pd.DataFrame({"campaign": [33, 33], "accountId": ["D#1", "D#2"]})
    bad = pd.DataFrame({"campaign": [33, 33], "accountId": ["D#1", "D#1"],
                        "person_id": ["Pa", "Pb"], "email_ok": [True, True]})
    with pytest.raises(I.IdentityError, match="more than one person"):
        I.attach_person_id(panel, bad)


def test_an_exact_duplicate_identity_row_is_collapsed_not_refused():
    panel = pd.DataFrame({"campaign": [33], "accountId": ["D#1"]})
    dup = pd.DataFrame({"campaign": [33, 33], "accountId": ["D#1", "D#1"],
                        "person_id": ["Pa", "Pa"], "email_ok": [True, True]})
    out = I.attach_person_id(panel, dup)
    assert len(out) == 1 and out["person_id"].iloc[0] == "Pa"


def test_the_person_salt_lives_outside_the_repository_and_is_not_committed():
    assert REPO not in I.SALT_FILE.parents
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                             text=True).stdout
    assert "person_salt" not in tracked


# --- 2. no email anywhere, and never a feature ------------------------------------

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ACCOUNT_RE = re.compile(r"D#\d{5,}")
# RFC 2606 reserves these for documentation. A test fixture may use them; an ARTEFACT may
# not use anything. Attribution addresses appear in commit trailers and are permitted
# wherever they occur.
DOC_DOMAINS = ("example.com", "example.org", "example.net", "example.edu")
ATTRIBUTION = ("noreply@anthropic.com", "vedavitdave@gmail.com", "you@example.com")


def _tracked(sub="stage4/innovation"):
    return [f for f in subprocess.run(["git", "ls-files", sub], cwd=REPO,
                                      capture_output=True, text=True).stdout.split()
            if (REPO / f).suffix not in (".png", ".pkl")]


def test_no_email_shaped_string_appears_in_any_committed_artefact():
    """Artefacts: zero tolerance. Test files are covered by the two tests below."""
    files = [f for f in _tracked() if "/tests/" not in f]
    assert files
    hits = [(f, m) for f in files
            for m in EMAIL_RE.findall((REPO / f).read_text(encoding="utf-8", errors="ignore"))
            if m.lower() not in ATTRIBUTION]
    assert not hits, f"email-shaped strings in committed artefacts: {hits[:5]}"


def test_test_fixtures_use_only_reserved_documentation_domains():
    """A real-looking address in a test is one copy-paste away from being a real one."""
    files = [f for f in _tracked() if "/tests/" in f]
    assert files
    bad = [(f, m) for f in files
           for m in EMAIL_RE.findall((REPO / f).read_text(encoding="utf-8", errors="ignore"))
           if m.lower() not in ATTRIBUTION
           and not m.lower().split("@")[-1].endswith(DOC_DOMAINS)]
    assert not bad, (
        f"test fixtures must use RFC 2606 documentation domains (example.com and friends): "
        f"{bad[:5]}")


def test_test_fixtures_use_only_reserved_ip_ranges():
    """RFC 5737 reserves 192.0.2.0/24 for documentation. A plausible-looking IP in a test is
    one copy-paste away from being somebody's."""
    files = [f for f in _tracked() if "/tests/" in f]
    assert files
    bad = [(f, m) for f in files
           for m in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
                               (REPO / f).read_text(encoding="utf-8", errors="ignore"))
           if not m.startswith(("192.0.2.", "198.51.100.", "203.0.113."))]
    assert not bad, f"test fixtures must use RFC 5737 documentation IPs: {bad[:5]}"


def test_no_ip_address_appears_in_any_committed_artefact():
    files = [f for f in _tracked() if "/tests/" not in f]
    hits = [(f, m) for f in files
            for m in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
                                (REPO / f).read_text(encoding="utf-8", errors="ignore"))]
    assert not hits, f"IP-shaped strings in committed artefacts: {hits[:5]}"


def test_no_account_id_in_a_committed_artefact_and_no_real_one_in_a_test():
    """Artefacts carry no account id at all. A test may carry a synthetic one, but it must
    not collide with an id that actually exists in C22's data."""
    arte = [f for f in _tracked() if "/tests/" not in f]
    hits = [f for f in arte
            if ACCOUNT_RE.search((REPO / f).read_text(encoding="utf-8", errors="ignore"))]
    assert not hits, f"account ids in committed artefacts: {hits}"

    cache = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
    if not (cache / "sprint_base.pkl").exists():
        pytest.skip("base cache not built; cannot check fixtures against the real id set")
    real = set(pd.read_pickle(cache / "sprint_base.pkl")["accountId"].unique())
    collisions = [(f, m) for f in _tracked() if "/tests/" in f
                  for m in ACCOUNT_RE.findall(
                      (REPO / f).read_text(encoding="utf-8", errors="ignore"))
                  if m in real]
    assert not collisions, (
        f"a test fixture uses an account id that exists in C22's data: {collisions[:5]}")


@pytest.mark.parametrize("col", ["email", "EMAIL", "email_ok", "person_id", "accountId",
                                 "account_key", "email_domain", "normalized_email",
                                 "IP ADDRESS", "person_matched"])
def test_an_identity_column_is_refused_by_presence_in_a_model_frame(col):
    with pytest.raises(I.IdentityError):
        I.assert_no_email_derived_column(pd.DataFrame({"size_ratio": [1.0], col: [1]}))


def test_no_email_derived_value_is_among_the_frozen_model_features(art):
    for c in art["features"]["order"]:
        assert "email" not in c.lower()
        assert c not in ("person_id", "accountId", "account_key", "person_matched")
    I.assert_no_email_derived_column(pd.DataFrame(columns=art["features"]["order"]))


def test_person_history_features_carry_no_identity_value():
    for c in PH.PH_FEATURES:
        assert "email" not in c.lower() and "person_id" not in c


# --- 3. temporal safety -----------------------------------------------------------

def test_person_history_refuses_rows_from_the_campaign_it_is_building_for(base):
    with pytest.raises(AssertionError, match="TEMPORAL VIOLATION"):
        PH.person_profiles(base[base["campaign"] <= 50], 50)


def test_person_history_from_strictly_earlier_campaigns_ignores_later_ones(base):
    prof = PH.person_profiles(base[base["campaign"] < 50], 50)
    mutated = base.copy()
    late = mutated["campaign"] >= 50
    rng = np.random.default_rng(3)
    for c in ("breach_proxy", "drawdown_used_frac", "amount"):
        mutated.loc[late, c] = rng.permutation(mutated.loc[late, c].to_numpy())
    prof2 = PH.person_profiles(mutated[mutated["campaign"] < 50], 50)
    pd.testing.assert_frame_equal(prof.sort_index(), prof2.sort_index())


def test_a_future_campaigns_outcomes_cannot_change_an_earlier_feature(base):
    panel_cols = ["size_ratio", "prior_loss", "prior_loss_streak", "equity_at_open"]
    early = base["campaign"] <= 55
    rng = np.random.default_rng(5)
    m = base.copy()
    for c in ("breach_proxy", "reverse_profit"):
        v = m.loc[~early, c].to_numpy()
        m.loc[~early, c] = rng.permutation(v)
    pd.testing.assert_frame_equal(base.loc[early, panel_cols], m.loc[early, panel_cols])


def test_a_still_open_trade_cannot_enter_a_closed_history_feature():
    """A trade that opened earlier but has NOT closed before t must be invisible to a
    feature that requires closed-trade information."""
    t0 = pd.Timestamp("2026-03-01 10:00", tz="UTC")
    panel = pd.DataFrame({
        "accountId": ["D#1"] * 3, "campaign": [40] * 3,
        "openDateTime": [t0, t0 + pd.Timedelta(minutes=1), t0 + pd.Timedelta(minutes=5)],
        "closeDateTime": [t0 + pd.Timedelta(minutes=2), t0 + pd.Timedelta(minutes=30),
                          t0 + pd.Timedelta(minutes=40)],
        "amount": [1.0, 1.0, 1.0], "netProfit": [-10.0, -999.0, 0.0],
        "openPrice": [2000.0] * 3, "slPrice": [1990.0, 1900.0, np.nan],
        "tpPrice": [np.nan] * 3})
    st = sf.within_campaign_habit_stats(panel)
    # row 2 opens at +5min; row 0 closed at +2min (eligible), row 1 closes at +30min (still open)
    assert st["n_closed"].iloc[2] == 1
    assert st["n_st"].iloc[2] == 1


def test_row_order_does_not_change_the_features_after_the_canonical_sort(base):
    CANON = ["accountId", "campaign", "openDateTime", "closeDateTime"]
    if "accountId" not in base.columns:
        pytest.skip("base has no accountId column")
    cols = ["s_p_sl", "n_closed", "n_st"]
    a = base[cols]
    sh = base.sample(frac=1.0, random_state=9).sort_values(
        [c for c in CANON if c in base.columns], kind="mergesort")
    pd.testing.assert_frame_equal(a, sh[cols].reindex(base.index))


def test_repeated_execution_is_deterministic(base):
    tr = base[base["campaign"] < 50]
    assert sf.fit_cohort_habits_from_base(tr) == sf.fit_cohort_habits_from_base(tr)
    a = pc.cluster_boot(base.assign(reverseProfit=base["reverse_profit"]).head(4000),
                        pc.stat_lot_weighted, "person_id", n_boot=64, seed=42)
    b = pc.cluster_boot(base.assign(reverseProfit=base["reverse_profit"]).head(4000),
                        pc.stat_lot_weighted, "person_id", n_boot=64, seed=42)
    assert a[:3] == b[:3]


def test_mutating_a_trades_own_outcome_cannot_change_its_own_features(base):
    rng = np.random.default_rng(17)
    m = base.copy()
    for c in ("reverse_profit", "breach_proxy"):
        m[c] = rng.permutation(m[c].to_numpy())
    cols = ["size_ratio", "prior_loss", "prior_loss_streak", "equity_at_open",
            "s_p_sl", "n_closed"]
    pd.testing.assert_frame_equal(base[cols], m[cols])


# --- 4. Sentinel fails closed ------------------------------------------------------

def _good_frame(art, n=3):
    return pd.DataFrame({c: np.linspace(0.1, 1.0, n) for c in art["features"]["order"]})


def test_sentinel_scores_a_well_formed_frame(art):
    f = _good_frame(art)
    out = S.score(f, art, abstain=np.zeros(len(f), bool))
    assert set(out["risk_band"]) <= {"Green", "Amber", "Red", "Critical"}
    assert out["risk_score"].between(0, 1).all()


def test_sentinel_refuses_a_missing_feature(art):
    f = _good_frame(art).drop(columns=[art["features"]["order"][0]])
    with pytest.raises(S.SentinelError, match="MISSING REQUIRED FEATURE"):
        S.score(f, art, abstain=np.zeros(len(f), bool))


def test_sentinel_refuses_a_reordered_frame(art):
    f = _good_frame(art)
    f = f[list(reversed(f.columns))]
    with pytest.raises(S.SentinelError, match="FEATURE ORDER MISMATCH"):
        S.score(f, art, abstain=np.zeros(len(f), bool))


@pytest.mark.parametrize("bad", ["reverseProfit", "netProfit", "closeDateTime", "person_id",
                                 "email", "accountId"])
def test_sentinel_refuses_a_banned_or_identity_column(art, bad):
    f = _good_frame(art)
    f[bad] = 1.0
    with pytest.raises(S.SentinelError, match="BANNED COLUMN PRESENT"):
        S.score(f, art, abstain=np.zeros(len(f), bool))


def test_sentinel_refuses_an_artefact_whose_hash_does_not_match(tmp_path):
    a = json.loads(ART.read_text())
    a["model"]["intercept"] = float(a["model"]["intercept"]) + 1.0
    p = tmp_path / "tampered.json"
    p.write_text(json.dumps(a, indent=2, sort_keys=True))
    with pytest.raises(S.SentinelError, match="ARTEFACT HASH MISMATCH"):
        S.load_artifact(p)


def test_sentinel_abstains_rather_than_scoring_zero(art):
    f = _good_frame(art, 2)
    out = S.score(f, art, abstain=np.array([True, False]))
    assert out["risk_band"].iloc[0] == "ABSTAIN"
    assert np.isnan(out["risk_score"].iloc[0])
    assert "UNKNOWN" in out["recommended_action"].iloc[0]


def test_fade_eligibility_is_carried_separately_and_is_not_a_risk_input(art):
    f = _good_frame(art, 4)
    z = np.zeros(len(f), bool)
    a = S.score(f, art, abstain=z, fade_eligible=np.array([True, False, True, False]))
    b = S.score(f, art, abstain=z, fade_eligible=np.zeros(len(f), bool))
    assert np.allclose(a["risk_score"], b["risk_score"]), (
        "fade eligibility must not move the breach-risk score")


def test_re_freezing_an_identical_model_reproduces_the_same_hash(art, tmp_path):
    """A model hash that changes on every rebuild cannot distinguish tampering from a
    rebuild, which is the only thing it exists to do."""
    import hashlib
    import json as _json
    raw = _json.loads(ART.read_text())
    stated = raw.pop("artifact_sha256")
    raw.pop("provenance", None)
    assert hashlib.sha256(_json.dumps(raw, indent=2,
                                      sort_keys=True).encode()).hexdigest() == stated
    assert "created_utc" not in raw, "a timestamp inside the hashed body breaks reproducibility"


def test_the_frozen_artefact_declares_its_target_is_a_proxy(art):
    assert art["target"]["is_a_proxy"] is True
    assert art["model"]["interpret_as"] == "ranking score"


# --- 5. scope and locked artefacts -------------------------------------------------

def test_campaigns_67_to_82_were_not_loaded(base):
    assert int(base["campaign"].max()) == 66
    for f in CACHE.glob("*.pkl"):
        d = pd.read_pickle(f)
        if isinstance(d, pd.DataFrame) and "campaign" in d.columns:
            assert int(d["campaign"].max()) <= 66, f


def test_the_seal_is_still_closed():
    import seal
    assert seal.STAGE4_HOLDOUT_AUTHORIZED is False
    assert seal.holdout_authorized() is False


ONE_LOOK_PACKAGE = {"run_final_onelook.py", "preflight.py", "sentinel_holdout.py",
                    "make_prerun_manifest.py", "staged_identity.py"}


def test_no_development_script_can_reach_the_holdout_runner_or_the_seal_flag():
    """Development scripts must not be able to touch the sealed path.

    The ONE-LOOK PACKAGE is the declared exception and is listed by name: it exists to
    invoke the locked runner and to read the seal flag, which is the whole point of it.
    Naming the exception is stronger than widening the rule -- the exception is itself
    guarded, by `test_the_one_look_package_reads_the_seal_flag_but_never_sets_it`.
    """
    import tokenize
    files = [f for f in (REPO / "stage4" / "innovation").rglob("*.py")
             if "tests" not in f.parts and f.name not in ONE_LOOK_PACKAGE]
    assert files
    for f in files:
        toks = []
        with f.open("rb") as fh:
            for t in tokenize.tokenize(fh.readline):
                if t.type not in (tokenize.STRING, tokenize.COMMENT):
                    toks.append(t.string)
        src = " ".join(toks)
        assert "STAGE4_HOLDOUT_AUTHORIZED" not in src, f.name
        assert "run_holdout" not in src, f.name


LOCKED = ["stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md", "stage4/code/run_holdout.py",
          "stage4/code/seal.py", "stage4/code/validate.py", "stage4/code/walkforward.py",
          "stage4/code/strategy.py", "stage4/code/features.py", "stage4/code/s4config.py",
          "stage4/code/s4loader.py", "stage4/code/power.py", "stage4/code/historical.py",
          "stage4/model/stage4_model_artifact.json", "stage4/prototype/breach_score.py",
          "stage4/prototype/breach_score_constants.json",
          "stage4/prototype/decision_engine.py",
          "code/model.py", "code/loader.py", "code/config.py",
          "spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md", "model/model_artifact.json"]


@pytest.mark.parametrize("rel", LOCKED)
def test_a_locked_artefact_is_byte_identical_to_the_v13_lock(rel):
    LOCK = "0251f76658c8e8134e37b6e86afb0de63e83b0d6"
    now = subprocess.run(["git", "hash-object", rel], cwd=REPO, capture_output=True, text=True)
    then = subprocess.run(["git", "rev-parse", f"{LOCK}:{rel}"], cwd=REPO,
                          capture_output=True, text=True)
    assert now.returncode == 0 and then.returncode == 0, (rel, now.stderr, then.stderr)
    assert now.stdout.strip() == then.stdout.strip(), f"{rel} changed since the v1.3 lock"


def test_the_historical_v1_evidence_was_not_rewritten():
    """Corrections are versioned, not silently overwritten."""
    LOCK = "125df89e47d6c327ca55e46012e10c9f3a5179e5"     # the sprint v1 commit
    for rel in ("stage4/innovation/evidence/ModelA_Results.json",
                "stage4/innovation/evidence/ModelB_Results.json",
                "stage4/innovation/evidence/ModelC_Results.json"):
        now = subprocess.run(["git", "hash-object", rel], cwd=REPO,
                             capture_output=True, text=True).stdout.strip()
        then = subprocess.run(["git", "rev-parse", f"{LOCK}:{rel}"], cwd=REPO,
                              capture_output=True, text=True).stdout.strip()
        assert now == then, f"{rel} was overwritten; corrections must be a NEW version"


def test_the_one_look_package_reads_the_seal_flag_but_never_sets_it():
    """The declared exception, guarded.

    `preflight.py` must READ the authorisation flag -- that is its job. Neither it nor the
    runner may ever ASSIGN it: only `seal.py` owns that line, and only a human edits it.
    """
    import tokenize
    pkg = [REPO / "stage4/innovation/run_final_onelook.py",
           REPO / "stage4/innovation/onelook/preflight.py",
           REPO / "stage4/innovation/onelook/sentinel_holdout.py",
           REPO / "stage4/innovation/onelook/staged_identity.py"]
    for f in pkg:
        assert f.exists(), f
        with f.open("rb") as fh:
            toks = [t.string for t in tokenize.tokenize(fh.readline)
                    if t.type not in (tokenize.STRING, tokenize.COMMENT)]
        src = " ".join(toks)
        for bad in ("STAGE4_HOLDOUT_AUTHORIZED = True",
                    "STAGE4_HOLDOUT_AUTHORIZED=True",
                    "setattr ( seal , 'STAGE4_HOLDOUT_AUTHORIZED'"):
            assert bad not in src, f"{f.name} assigns the seal flag"
    runner = (REPO / "stage4/innovation/run_final_onelook.py")
    with runner.open("rb") as fh:
        toks = [t.string for t in tokenize.tokenize(fh.readline)
                if t.type not in (tokenize.STRING, tokenize.COMMENT)]
    assert "STAGE4_HOLDOUT_AUTHORIZED" not in " ".join(toks), (
        "the runner must not even name the flag; preflight owns that check")
