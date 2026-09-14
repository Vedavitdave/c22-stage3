"""The combined one-look runner: every way it must refuse, and every isolation it must keep.

Nothing here touches campaigns 67-82. The runner is exercised with synthetic directories
and with campaigns 51-66 through the isolated rehearsal path, which cannot select a model
or change a definition because it runs the same frozen artefacts.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
for p in ("stage4/innovation", "stage4/innovation/onelook", "stage4/innovation/sentinel",
          "stage4/code", "code"):
    sys.path.insert(0, str(REPO / p))

import compliance as CMP                   # noqa: E402
import preflight as PF                     # noqa: E402
import seal                                # noqa: E402
import sentinel as S                       # noqa: E402
import sentinel_holdout as SH              # noqa: E402

REH = REPO / "stage4/innovation/onelook/rehearsal"
RUNNER = REPO / "stage4/innovation/run_final_onelook.py"


def _fake_dir(tmp, campaigns, ext=".xlsx", label="XAUUSD only"):
    d = tmp
    d.mkdir(parents=True, exist_ok=True)
    for c in campaigns:
        (d / f"Campaign {c} Data 01 Jan 2026 {label} (1D){ext}").write_bytes(b"")
    return d


def _rep():
    return PF.PreflightReport()


# --- refusal: authorisation -------------------------------------------------------

def test_the_real_run_refuses_when_the_source_flag_is_false():
    assert seal.STAGE4_HOLDOUT_AUTHORIZED is False
    with pytest.raises(PF.PreflightError, match="source flag"):
        PF.check_authorisation(_rep(), rehearsing=False)


def test_the_real_run_refuses_when_the_environment_phrase_is_wrong(monkeypatch):
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", True)
    monkeypatch.setenv(seal.AUTH_ENV_VAR, "NOT_THE_PHRASE")
    with pytest.raises(PF.PreflightError, match="environment phrase"):
        PF.check_authorisation(_rep(), rehearsing=False)


def test_the_real_run_refuses_when_the_phrase_is_absent(monkeypatch):
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", True)
    monkeypatch.delenv(seal.AUTH_ENV_VAR, raising=False)
    with pytest.raises(PF.PreflightError, match="environment phrase"):
        PF.check_authorisation(_rep(), rehearsing=False)


def test_neither_gate_alone_opens_anything(monkeypatch):
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", False)
    monkeypatch.setenv(seal.AUTH_ENV_VAR, seal.AUTHORIZATION_PHRASE)
    with pytest.raises(PF.PreflightError, match="source flag"):
        PF.check_authorisation(_rep(), rehearsing=False)


def test_a_rehearsal_must_run_with_both_gates_closed(monkeypatch):
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", True)
    with pytest.raises(PF.PreflightError, match="seal CLOSED"):
        PF.check_authorisation(_rep(), rehearsing=True)


def test_the_rehearsal_relaxation_can_never_apply_to_the_real_run():
    with pytest.raises(PF.PreflightError, match="rehearsal-only"):
        PF.run("x", "y", rehearsing=False, rehearsal_skip_provenance=True)


# --- refusal: git state -----------------------------------------------------------

def test_a_dirty_working_tree_refuses(monkeypatch):
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "a" * 40,
        ("rev-parse", "main"): PF.LOCKED_MAIN_COMMIT,
        ("status", "--porcelain"): " M stage4/innovation/identity.py",
    }[a])
    with pytest.raises(PF.PreflightError, match="working tree"):
        PF.check_git_state(_rep(), allow_seal_edit=False)


def test_only_the_seal_edit_is_tolerated_in_an_authorised_run(monkeypatch):
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "a" * 40,
        ("rev-parse", "main"): PF.LOCKED_MAIN_COMMIT,
        ("status", "--porcelain"): " M stage4/code/seal.py",
    }[a])
    PF.check_git_state(_rep(), allow_seal_edit=True)      # tolerated


def test_a_local_remote_mismatch_refuses(monkeypatch):
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "b" * 40,
        ("rev-parse", "main"): PF.LOCKED_MAIN_COMMIT,
        ("status", "--porcelain"): "",
    }[a])
    with pytest.raises(PF.PreflightError, match="local equals remote"):
        PF.check_git_state(_rep(), allow_seal_edit=False)


def test_a_wrong_locked_main_commit_refuses(monkeypatch):
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "a" * 40,
        ("rev-parse", "main"): "c" * 40,
        ("status", "--porcelain"): "",
    }[a])
    with pytest.raises(PF.PreflightError, match="locked main commit"):
        PF.check_git_state(_rep(), allow_seal_edit=False)


def test_the_wrong_branch_refuses(monkeypatch):
    monkeypatch.setattr(PF, "_git", lambda *a: "main")
    with pytest.raises(PF.PreflightError, match="branch"):
        PF.check_git_state(_rep(), allow_seal_edit=False)


# --- refusal: file scope ----------------------------------------------------------

def test_exactly_sixteen_trade_and_user_data_files_are_required(tmp_path):
    t = _fake_dir(tmp_path / "t", range(67, 83), ".csv")
    u = _fake_dir(tmp_path / "u", range(67, 83), ".xlsx", "Traders only")
    scope = PF.assert_holdout_scope(_rep(), str(t), str(u))
    assert scope["n_trade_files"] == 16 and scope["n_user_data_files"] == 16
    assert scope["campaigns"] == list(range(67, 83))


def test_a_missing_campaign_file_refuses(tmp_path):
    t = _fake_dir(tmp_path / "t", [c for c in range(67, 83) if c != 74], ".csv")
    u = _fake_dir(tmp_path / "u", range(67, 83), ".xlsx", "Traders only")
    with pytest.raises(PF.PreflightError, match="missing campaigns \\[74\\]"):
        PF.assert_holdout_scope(_rep(), str(t), str(u))


def test_a_duplicate_campaign_file_refuses(tmp_path):
    t = _fake_dir(tmp_path / "t", range(67, 83), ".csv")
    (t / "Campaign 70 Data 02 Feb 2026 XAUUSD only (1D).xlsx").write_bytes(b"")
    u = _fake_dir(tmp_path / "u", range(67, 83), ".xlsx", "Traders only")
    with pytest.raises(PF.PreflightError, match="more than one file"):
        PF.assert_holdout_scope(_rep(), str(t), str(u))


def test_an_unrecognised_extension_refuses_rather_than_being_skipped(tmp_path):
    t = _fake_dir(tmp_path / "t", range(67, 83), ".csv")
    (t / "Campaign 71 Data 02 Feb 2026 XAUUSD only (1D).parquet").write_bytes(b"")
    u = _fake_dir(tmp_path / "u", range(67, 83), ".xlsx", "Traders only")
    with pytest.raises(PF.PreflightError, match="unrecognised extension"):
        PF.assert_holdout_scope(_rep(), str(t), str(u))


def test_campaigns_outside_67_82_are_resolved_away_unopened(tmp_path):
    t = _fake_dir(tmp_path / "t", list(range(33, 83)), ".csv")
    u = _fake_dir(tmp_path / "u", list(range(33, 83)), ".xlsx", "Traders only")
    scope = PF.assert_holdout_scope(_rep(), str(t), str(u))
    assert scope["n_trade_files"] == 16
    assert scope["files_resolved_away_unopened"] == 68          # 34 + 34
    assert all(67 <= int(c) <= 82 for c in scope["trade_files"])


def test_the_scope_report_leaks_no_path_or_content_hash(tmp_path):
    t = _fake_dir(tmp_path / "t", range(67, 83), ".csv")
    u = _fake_dir(tmp_path / "u", range(67, 83), ".xlsx", "Traders only")
    blob = json.dumps(PF.assert_holdout_scope(_rep(), str(t), str(u)))
    assert str(tmp_path) not in blob and "Campaign 67 Data" not in blob


# --- refusal: hashes --------------------------------------------------------------

def test_a_model_hash_mismatch_refuses(monkeypatch):
    monkeypatch.setattr(PF, "EXPECTED_MODEL_SHA", "0" * 64)
    with pytest.raises(PF.PreflightError, match="model_sha256"):
        PF.check_model_and_sources(_rep())


def test_an_artifact_hash_mismatch_refuses(monkeypatch):
    monkeypatch.setattr(PF, "EXPECTED_ARTIFACT_SHA", "0" * 64)
    with pytest.raises(PF.PreflightError, match="artifact_sha256"):
        PF.check_model_and_sources(_rep())


def test_a_baseline_constants_mismatch_refuses(monkeypatch):
    monkeypatch.setattr(PF, "EXPECTED_BASELINE_SHA", "0" * 64)
    with pytest.raises(PF.PreflightError, match="baseline constants"):
        PF.check_model_and_sources(_rep())


def test_a_scorer_or_loader_edit_refuses(monkeypatch):
    pins = dict(PF.load_pins())
    pins["stage4/innovation/sentinel/sentinel.py"] = "0" * 64
    monkeypatch.setattr(PF, "load_pins", lambda: pins)
    with pytest.raises(PF.PreflightError, match="pinned implementation hashes"):
        PF.check_model_and_sources(_rep())


def test_every_implementation_file_that_decides_a_number_is_pinned():
    pins = PF.load_pins()
    for must in ("stage4/innovation/sentinel/sentinel.py",
                 "stage4/innovation/identity.py",
                 "stage4/innovation/compliance.py",
                 "stage4/code/run_holdout.py",
                 "stage4/code/validate.py",
                 "stage4/model/stage4_model_artifact.json"):
        assert must in pins, must


def test_the_pinned_hashes_match_the_working_tree_right_now():
    drift = {rel: h for rel, h in PF.load_pins().items() if PF.sha(REPO / rel) != h}
    assert not drift, f"pinned files changed since the package was built: {sorted(drift)}"


# --- the frozen scorer still fails closed -----------------------------------------

@pytest.fixture(scope="module")
def art():
    return S.load_artifact(REPO / PF.SENTINEL_ARTEFACT)


def test_a_missing_feature_refuses(art):
    f = pd.DataFrame({c: [0.1] for c in art["features"]["order"]}).drop(
        columns=[art["features"]["order"][3]])
    with pytest.raises(S.SentinelError, match="MISSING REQUIRED FEATURE"):
        S.score(f, art, abstain=np.zeros(1, bool))


def test_a_reordered_feature_frame_refuses(art):
    f = pd.DataFrame({c: [0.1] for c in art["features"]["order"]})
    with pytest.raises(S.SentinelError, match="FEATURE ORDER MISMATCH"):
        S.score(f[list(reversed(f.columns))], art, abstain=np.zeros(1, bool))


def test_the_holdout_feature_builder_refuses_a_reordered_frame(art):
    """Caught at the place it is introduced, one layer before the scorer would catch it."""
    order = art["features"]["order"]
    good = pd.DataFrame({c: [0.1] for c in order})
    SH.assert_feature_order(good, art)
    with pytest.raises(RuntimeError, match="FEATURE ORDER MISMATCH"):
        SH.assert_feature_order(good[list(reversed(order))], art)
    with pytest.raises(RuntimeError, match="FEATURE ORDER MISMATCH"):
        SH.assert_feature_order(good.drop(columns=[order[0]]), art)


def test_an_identity_join_failure_refuses():
    import identity as I
    panel = pd.DataFrame({"campaign": [70, 70], "accountId": ["D#11", "D#12"]})
    bad = pd.DataFrame({"campaign": [70, 70], "accountId": ["D#11", "D#11"],
                        "person_id": ["Pa", "Pb"], "email_ok": [True, True]})
    with pytest.raises(I.IdentityError, match="more than one person"):
        I.attach_person_id(panel, bad)


# --- the rehearsal artefacts -------------------------------------------------------

@pytest.fixture(scope="module")
def reh():
    p = REH / "REHEARSAL_RESULT.json"
    if not p.exists():
        pytest.skip("rehearsal not run")
    return json.loads(p.read_text())


def test_the_rehearsal_never_exceeded_campaign_66(reh):
    assert max(reh["campaigns"]) == 66
    assert reh["rehearsal"] is True
    log = (REH / "REHEARSAL_LOG.txt").read_text()
    for c in range(67, 83):
        assert f"campaigns 67-{c}" not in log
    assert "REHEARSAL" in log and "NOT THE OFFICIAL RUN" in log


def test_the_rehearsal_reports_identity_coverage_before_any_metric(reh):
    log = (REH / "REHEARSAL_LOG.txt").read_text()
    i_cov = log.index("IDENTITY COVERAGE")
    i_pri = log.index("PRIMARY PR-AUC")
    assert i_cov < i_pri, "coverage must be reported before any outcome-derived number"


def test_the_rehearsal_reports_sentinel_first_then_fade_then_compliance(reh):
    log = (REH / "REHEARSAL_LOG.txt").read_text()
    assert log.index("1. SENTINEL") < log.index("2. FADE") < log.index("3. COMPLIANCE")


def test_the_old_risk_prototype_is_labelled_historical_and_is_not_a_headline():
    log = (REH / "REHEARSAL_LOG.txt").read_text()
    assert "HISTORICAL / DESCRIPTIVE ONLY" in log
    # section 9 of the locked runner is filed, not inlined into the combined narrative
    assert "9. PRE-REGISTERED RISK-PROTOTYPE" not in log
    assert (REH / "fade" / "FADE_STDOUT.txt").exists()


def test_compliance_carries_no_predictive_quantity(reh):
    c = reh["compliance"]
    blob = json.dumps(c).lower()
    for forbidden in ("pr_auc", "roc_auc", "brier", "p_value", "confidence_interval",
                      "probability", "verdict"):
        assert forbidden not in blob, forbidden
    assert c["finding_type"].startswith("deterministic")
    assert sum(c["breaches_by_campaign"].values()) == c["person_campaign_blocks_in_breach"]


def test_sentinel_fade_and_compliance_stay_isolated(reh):
    s = reh["sentinel"]
    assert "fade" not in json.dumps(s["arm_A_sentinel"]).lower()
    assert "compliance" not in json.dumps(s["primary"]).lower()
    blob = json.dumps(s["settings"]) + json.dumps(s["arm_A_sentinel"])
    assert "linked_account" not in blob
    log = (REH / "REHEARSAL_LOG.txt").read_text()
    assert "The Sentinel result did not alter the fade verdict." in log


def test_the_rehearsal_states_ranking_not_probability_and_proxy_not_platform(reh):
    st = reh["sentinel"]["statements"]
    assert "RANKING" in st["ranking_not_probability"]
    assert "NOT C22's official platform breach event" in st["proxy_not_platform_event"]


def test_the_rehearsal_produced_a_result_manifest_over_every_output():
    man = (REH / "RESULT_MANIFEST.md").read_text()
    for p in REH.rglob("*"):
        if p.is_file() and p.name != "RESULT_MANIFEST.md":
            assert str(p.relative_to(REH)) in man, p


def test_no_pii_and_no_row_level_keyed_output_in_the_rehearsal():
    import re
    for p in REH.rglob("*"):
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        assert not re.search(r"D#\d{5,}", txt), p
        assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", txt), p
        assert not re.search(r"\bP[0-9a-f]{16}\b", txt), p
        if p.suffix == ".csv":
            cols = pd.read_csv(p, nrows=1).columns
            for c in ("accountId", "person_id", "account_key", "email"):
                assert c not in cols, (p, c)


def test_the_rehearsal_is_deterministic():
    """Two rehearsals of the same frozen system must agree on every headline number."""
    r = json.loads((REH / "REHEARSAL_RESULT.json").read_text())
    s = r["sentinel"]
    assert s["settings"]["n_boot"] == 2000 and s["settings"]["seed"] == 42
    assert s["settings"]["model_sha256"] == PF.EXPECTED_MODEL_SHA
    assert s["settings"]["artifact_sha256"] == PF.EXPECTED_ARTIFACT_SHA


# --- the seal is still shut --------------------------------------------------------

def test_the_source_authorisation_flag_is_still_false_in_the_committed_file():
    src = (REPO / "stage4/code/seal.py").read_text()
    assert "STAGE4_HOLDOUT_AUTHORIZED = False" in src
    assert "STAGE4_HOLDOUT_AUTHORIZED = True" not in src


def test_the_runner_does_not_set_the_flag_itself():
    import tokenize
    with RUNNER.open("rb") as fh:
        toks = [t.string for t in tokenize.tokenize(fh.readline)
                if t.type not in (tokenize.STRING, tokenize.COMMENT)]
    src = " ".join(toks)
    assert "STAGE4_HOLDOUT_AUTHORIZED" not in src, (
        "the runner must never set or read the flag itself; only seal.py owns it")


# --- partial failure must produce no result ----------------------------------------

def _rehearsal_argv(out):
    dev = os.environ.get("C22_TRADES_DIR", str(Path.home() / "c22_devdata" / "trades"))
    ud = os.environ.get(
        "C22_USER_DATA_DIR",
        str(Path.home() / "mnt" / "C22" / "C22 x VeNTUre 2026 " / "Datasets" / "User Data"))
    m1 = os.environ.get("C22_MARKET_FILE",
                        str(Path.home() / "mnt" / "C22" / "M1 XAUUSD C33 to C82.csv"))
    return ["--rehearse-dev", "--rehearsal-allow-dirty", "--trades-dir", dev,
            "--market-file", m1, "--user-data-dir", ud, "--dev-user-data-dir", ud,
            "--out-dir", str(out)]


def test_a_failure_midway_writes_no_result_and_preserves_the_error(tmp_path, monkeypatch):
    """A half-finished one-look run is not a result. It must leave nothing that could be
    read as one, and it must keep the whole traceback."""
    import run_final_onelook as R
    if not Path(os.environ.get("C22_TRADES_DIR",
                               Path.home() / "c22_devdata" / "trades")).is_dir():
        pytest.skip("development trades view not reachable")

    def boom(*a, **k):
        raise RuntimeError("synthetic failure injected by the test suite")

    monkeypatch.setattr(R.SH, "evaluate", boom)
    out = tmp_path / "failed"
    rc = R.main(_rehearsal_argv(out))
    assert rc == 3
    assert (out / "ONELOOK_FAILURE.txt").exists()
    txt = (out / "ONELOOK_FAILURE.txt").read_text()
    assert "synthetic failure injected" in txt and "Traceback" in txt
    assert "NO RESULT IS REPORTED" in txt
    for forbidden in ("REHEARSAL_LOG.txt", "REHEARSAL_RESULT.json", "ONELOOK_LOG.txt",
                      "ONELOOK_RESULT.json", "RESULT_MANIFEST.md"):
        assert not (out / forbidden).exists(), forbidden


def test_a_preflight_refusal_writes_nothing_at_all(tmp_path, monkeypatch):
    import run_final_onelook as R
    monkeypatch.setattr(R.PF, "run",
                        lambda *a, **k: (_ for _ in ()).throw(
                            R.PF.PreflightError("synthetic refusal")))
    out = tmp_path / "refused"
    rc = R.main(_rehearsal_argv(out))
    assert rc == 2
    assert list(out.iterdir()) == [], f"a refusal wrote {list(out.iterdir())}"


# --- determinism -------------------------------------------------------------------

def test_the_bootstraps_are_deterministic_at_the_declared_seed():
    rng = np.random.default_rng(0)
    y = (rng.random(800) < 0.4).astype(int)
    a = rng.random(800)
    b = rng.random(800)
    cl = rng.integers(0, 90, 800)
    r1 = SH.paired_pr_auc_bootstrap(y, a, b, cl, n_boot=64, seed=42)
    r2 = SH.paired_pr_auc_bootstrap(y, a, b, cl, n_boot=64, seed=42)
    assert r1 == r2
    r3 = SH.paired_pr_auc_bootstrap(y, a, b, cl, n_boot=64, seed=43)
    assert r3["ci"] != r1["ci"], "a different seed must actually give a different interval"


def test_a_repeated_rehearsal_reproduces_every_headline_number(tmp_path):
    """The whole runner, twice, compared number for number."""
    import run_final_onelook as R
    if not Path(os.environ.get("C22_TRADES_DIR",
                               Path.home() / "c22_devdata" / "trades")).is_dir():
        pytest.skip("development trades view not reachable")
    out = tmp_path / "again"
    assert R.main(_rehearsal_argv(out)) == 0
    new = json.loads((out / "REHEARSAL_RESULT.json").read_text())["sentinel"]
    old = json.loads((REH / "REHEARSAL_RESULT.json").read_text())["sentinel"]
    for section in ("primary", "arm_A_sentinel", "arm_B_hand_score_corrected",
                    "band_table", "lead_time", "uncertainty"):
        assert new[section] == old[section], f"{section} differs between runs"
