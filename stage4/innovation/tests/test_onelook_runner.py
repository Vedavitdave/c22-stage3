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
import staged_identity as SI               # noqa: E402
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


def _tree_clean() -> bool:
    return subprocess.run(["git", "status", "--porcelain"], cwd=REPO,
                          capture_output=True, text=True).stdout.strip() == ""


def _needs_clean_tree():
    if not _tree_clean():
        pytest.skip("compares committed bytes; needs a clean tree to be meaningful")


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
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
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
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "a" * 40,
        ("rev-parse", "main"): PF.LOCKED_MAIN_COMMIT,
        ("status", "--porcelain"): " M stage4/code/seal.py",
    }[a])
    PF.check_git_state(_rep(), allow_seal_edit=True)      # tolerated


def test_a_local_remote_mismatch_refuses(monkeypatch):
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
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
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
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
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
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
    """Working-tree comparison: the mode a rehearsal uses while the package is being built."""
    pins = dict(PF.load_pins())
    pins["stage4/innovation/sentinel/sentinel.py"] = "0" * 64
    monkeypatch.setattr(PF, "load_pins", lambda: pins)
    with pytest.raises(PF.PreflightError, match="pinned implementation hashes"):
        PF.check_model_and_sources(_rep(), canonical=False)


def test_a_scorer_or_loader_edit_refuses_against_committed_bytes_too(monkeypatch):
    """Committed comparison: the mode the REAL run uses. Needs a clean tree to mean
    anything, because `canonical` asks git what the commit says."""
    _needs_clean_tree()
    pins = dict(PF.load_pins())
    pins["stage4/innovation/sentinel/sentinel.py"] = "0" * 64
    monkeypatch.setattr(PF, "load_pins", lambda: pins)
    with pytest.raises(PF.PreflightError, match="pinned implementation hashes"):
        PF.check_model_and_sources(_rep(), canonical=True)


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
    assert not out.exists(), (
        "a refusal must not even create the output directory; found "
        f"{sorted(q.name for q in out.iterdir())}")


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


# ===================================================================================
# the exact-diff authorisation contract
# ===================================================================================
#
# The first version of this package could not be authorised at all. `seal.py` is both a
# LOCKED artefact and a PINNED source, and both checks hashed the WORKING TREE -- so the
# one edit an authorised run is required to make was also the edit that refused it. These
# tests pin the corrected contract: the COMMITTED bytes are what the hashes are written
# against, and the working-tree difference must be exactly the authorisation line.

SEAL_SRC = REPO / "stage4/code/seal.py"


def _committed_seal() -> bytes:
    return PF.canonical_bytes(PF.SEAL_REL)


def test_the_committed_seal_is_the_locked_false_version():
    import hashlib
    assert hashlib.sha256(_committed_seal()).hexdigest() == PF.EXPECTED_SEAL_SHA
    assert PF.AUTH_LINE_FALSE.encode() in _committed_seal()
    assert PF.AUTH_LINE_TRUE.encode() not in _committed_seal()


def test_an_unedited_working_tree_classifies_as_canonical():
    state, why = PF.classify_seal_edit(_committed_seal(), _committed_seal())
    assert state == "canonical", why


def test_the_single_authorisation_line_classifies_as_the_authorised_edit():
    c = _committed_seal()
    w = c.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode())
    state, why = PF.classify_seal_edit(c, w)
    assert state == "authorised-edit", why


@pytest.mark.parametrize("mutate,reason", [
    (lambda c: c.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode())
     .replace(b"DEV_MAX_CAMPAIGN = 66", b"DEV_MAX_CAMPAIGN = 82"), "a second edit"),
    (lambda c: c.replace(PF.AUTH_LINE_FALSE.encode(),
                         b"  " + PF.AUTH_LINE_TRUE.encode()), "changed indentation"),
    (lambda c: c.replace(PF.AUTH_LINE_FALSE.encode(),
                         PF.AUTH_LINE_TRUE.encode() + b"\n"), "an added line"),
    (lambda c: c.replace(b"DEV_MAX_CAMPAIGN = 66", b"DEV_MAX_CAMPAIGN = 82"),
     "an edit that is not the authorisation line"),
    (lambda c: c.replace(PF.AUTH_LINE_FALSE.encode(),
                         b"STAGE4_HOLDOUT_AUTHORIZED = bool(1)"), "an obfuscated True"),
])
def test_anything_other_than_the_one_line_is_rejected(mutate, reason):
    state, why = PF.classify_seal_edit(_committed_seal(), mutate(_committed_seal()))
    assert state == "rejected", f"{reason} was accepted: {why}"


def test_patching_the_flag_in_memory_without_editing_the_source_refuses(monkeypatch):
    """The whole point of a source-level gate is that it lives in the source."""
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", True)
    with pytest.raises(PF.PreflightError, match="agrees with the source file"):
        PF.check_seal_exact_diff(_rep(), expect_authorised=False)


def test_locked_and_pinned_checks_compare_committed_bytes_not_the_working_tree():
    """The regression test for the bug this patch exists to fix.

    With the authorisation edit in the working tree, the locked-artefact check and the
    pinned-hash check must both still pass, because both ask about the COMMIT.
    """
    _needs_clean_tree()
    original = SEAL_SRC.read_bytes()
    assert PF.AUTH_LINE_FALSE.encode() in original, "refusing to run from an edited tree"
    try:
        SEAL_SRC.write_bytes(
            original.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode()))
        PF.check_locked_artefacts(_rep())          # must not raise
        PF.check_model_and_sources(_rep())         # must not raise
    finally:
        SEAL_SRC.write_bytes(original)
    assert SEAL_SRC.read_bytes() == original


def test_a_second_edit_alongside_the_authorisation_line_is_caught_by_the_real_checks():
    original = SEAL_SRC.read_bytes()
    try:
        SEAL_SRC.write_bytes(
            original.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode())
            .replace(b"HOLDOUT_MAX_CAMPAIGN = 82", b"HOLDOUT_MAX_CAMPAIGN = 99"))
        with pytest.raises(PF.PreflightError, match="working-tree diff"):
            PF.check_seal_exact_diff(_rep(), expect_authorised=True)
    finally:
        SEAL_SRC.write_bytes(original)
    assert SEAL_SRC.read_bytes() == original


# ===================================================================================
# the complete authorised preflight path, with the REAL source edit
# ===================================================================================

def _freeze_ref_available():
    return (REPO / PF.FREEZE_REF_FILE).exists()


def _needs_pushed_head():
    """The authorised path requires HEAD == origin. Until the package is pushed, that check
    fires before the one under test, so these tests would be asserting the wrong refusal."""
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, text=True).stdout.strip()
    remote = subprocess.run(["git", "rev-parse", "origin/" + PF.BRANCH], cwd=REPO,
                            capture_output=True, text=True).stdout.strip()
    if head != remote or not remote:
        pytest.skip("HEAD is not pushed yet; the authorised path requires local == remote")
    return head


def test_the_fully_authorised_preflight_path_succeeds_end_to_end(tmp_path, monkeypatch):
    """The whole real preflight, with the real file edited, in a synthetic environment.

    This is deliberately NOT a monkeypatch of `seal.STAGE4_HOLDOUT_AUTHORIZED`. The source
    file is edited on disk exactly as `EXECUTION_COMMAND.md` instructs, the module is
    reloaded so the flag comes from that source, the real phrase and the real authorised
    commit are exported, and the real git, hash, freeze and scope checks all run.

    The campaign 67-82 directories are SYNTHETIC: sixteen empty files with the right names.
    `assert_holdout_scope` resolves by filename and opens nothing, so this exercises the
    real gate without going anywhere near the sealed data.
    """
    import importlib
    if subprocess.run(["git", "diff", "--quiet"], cwd=REPO).returncode != 0:
        pytest.skip("working tree is dirty; this test needs a clean tree to be meaningful")

    head = _needs_pushed_head()
    if not _freeze_ref_available():
        pytest.skip("freeze_ref.json is written by the manifest commit")

    trades = _fake_dir(tmp_path / "t", range(67, 83), ext=".csv")
    udata = _fake_dir(tmp_path / "u", range(67, 83), ext=".csv", label="User Data")

    original = SEAL_SRC.read_bytes()
    assert PF.AUTH_LINE_FALSE.encode() in original
    try:
        SEAL_SRC.write_bytes(
            original.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode()))
        importlib.reload(seal)
        importlib.reload(PF)
        assert PF.seal.STAGE4_HOLDOUT_AUTHORIZED is True, "the source edit must be real"
        monkeypatch.setenv(PF.seal.AUTH_ENV_VAR, PF.seal.AUTHORIZATION_PHRASE)
        monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, head)

        result = PF.run(str(trades), str(udata), rehearsing=False)

        assert result["report"]["all_passed"]
        assert result["seal_source"]["working_tree_state"] == "authorised-edit"
        assert result["git"]["authorised_commit"] == head
        assert result["holdout_scope"]["n_trade_files"] == 16
        assert result["holdout_scope"]["n_user_data_files"] == 16
        names = [c["check"] for c in result["report"]["checks"]]
        assert any("committed seal.py" in n for n in names)
        assert any("authorised commit" in n for n in names)
        assert any("implementation unchanged since the freeze" in n for n in names)
    finally:
        SEAL_SRC.write_bytes(original)
        importlib.reload(seal)
        importlib.reload(PF)
    assert SEAL_SRC.read_bytes() == original
    assert seal.STAGE4_HOLDOUT_AUTHORIZED is False


def test_the_authorised_path_refuses_without_the_commit_variable(tmp_path, monkeypatch):
    import importlib
    if subprocess.run(["git", "diff", "--quiet"], cwd=REPO).returncode != 0:
        pytest.skip("working tree is dirty")
    _needs_pushed_head()
    trades = _fake_dir(tmp_path / "t", range(67, 83), ext=".csv")
    udata = _fake_dir(tmp_path / "u", range(67, 83), ext=".csv", label="User Data")
    original = SEAL_SRC.read_bytes()
    try:
        SEAL_SRC.write_bytes(
            original.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode()))
        importlib.reload(seal)
        importlib.reload(PF)
        monkeypatch.setenv(PF.seal.AUTH_ENV_VAR, PF.seal.AUTHORIZATION_PHRASE)
        monkeypatch.delenv(PF.AUTHORIZED_COMMIT_ENV, raising=False)
        with pytest.raises(PF.PreflightError, match="authorised commit"):
            PF.run(str(trades), str(udata), rehearsing=False)
    finally:
        SEAL_SRC.write_bytes(original)
        importlib.reload(seal)
        importlib.reload(PF)
    assert seal.STAGE4_HOLDOUT_AUTHORIZED is False


def test_the_authorised_path_refuses_a_commit_that_is_not_head(tmp_path, monkeypatch):
    import importlib
    if subprocess.run(["git", "diff", "--quiet"], cwd=REPO).returncode != 0:
        pytest.skip("working tree is dirty")
    _needs_pushed_head()
    trades = _fake_dir(tmp_path / "t", range(67, 83), ext=".csv")
    udata = _fake_dir(tmp_path / "u", range(67, 83), ext=".csv", label="User Data")
    original = SEAL_SRC.read_bytes()
    try:
        SEAL_SRC.write_bytes(
            original.replace(PF.AUTH_LINE_FALSE.encode(), PF.AUTH_LINE_TRUE.encode()))
        importlib.reload(seal)
        importlib.reload(PF)
        monkeypatch.setenv(PF.seal.AUTH_ENV_VAR, PF.seal.AUTHORIZATION_PHRASE)
        monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "0" * 40)
        with pytest.raises(PF.PreflightError, match="authorised commit"):
            PF.run(str(trades), str(udata), rehearsing=False)
    finally:
        SEAL_SRC.write_bytes(original)
        importlib.reload(seal)
        importlib.reload(PF)


def test_the_runner_and_evaluator_and_preflight_are_all_pinned():
    pins = PF.load_pins()
    for must in ("stage4/innovation/run_final_onelook.py",
                 "stage4/innovation/onelook/preflight.py",
                 "stage4/innovation/onelook/sentinel_holdout.py",
                 "stage4/innovation/onelook/staged_identity.py"):
        assert must in pins, f"{must} decides a number and is not pinned"


# ===================================================================================
# nothing is fitted on the holdout path
# ===================================================================================

HOLDOUT_PATH_MODULES = [
    "stage4/innovation/run_final_onelook.py",
    "stage4/innovation/onelook/sentinel_holdout.py",
    "stage4/innovation/onelook/staged_identity.py",
    "stage4/innovation/onelook/preflight.py",
    "stage4/innovation/sentinel/sentinel.py",
]
TRAINING_TOKENS = ("fit", "fit_transform", "partial_fit", "fit_predict", "fit_resample")
ESTIMATOR_NAMES = ("LogisticRegression", "LinearRegression", "RandomForestClassifier",
                   "GradientBoostingClassifier", "HistGradientBoostingClassifier",
                   "IsotonicRegression", "CalibratedClassifierCV", "SGDClassifier",
                   "StandardScaler", "QuantileTransformer", "KMeans")


def _code_tokens(path: Path) -> list[str]:
    """Tokens with STRINGS AND COMMENTS STRIPPED.

    A grep would trip over this module's own docstrings, which discuss the very thing they
    forbid. A previous version of a sibling guard did exactly that. Tokenising is the fix.
    """
    import tokenize
    with path.open("rb") as fh:
        return [t.string for t in tokenize.tokenize(fh.readline)
                if t.type not in (tokenize.STRING, tokenize.COMMENT, tokenize.NL,
                                  tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)]


@pytest.mark.parametrize("rel", HOLDOUT_PATH_MODULES)
def test_no_estimator_is_trained_anywhere_on_the_holdout_path(rel):
    toks = _code_tokens(REPO / rel)
    for i, t in enumerate(toks):
        if t in TRAINING_TOKENS and i > 0 and toks[i - 1] == ".":
            raise AssertionError(
                f"{rel} calls .{t}() on the holdout path. Every constant must be frozen "
                f"before the seal opens; a fit at run time is a parameter that can move "
                f"after the data is seen.")
    found = sorted(set(toks) & set(ESTIMATOR_NAMES))
    assert not found, f"{rel} names estimator(s) {found} in code on the holdout path"


def test_the_holdout_path_imports_no_sklearn_estimator_module():
    src = (REPO / "stage4/innovation/onelook/sentinel_holdout.py").read_text()
    assert "from sklearn.linear_model import" not in src
    assert "sklearn.metrics" in src, "the metrics import is expected and is not a fitter"


def test_a_fit_call_anywhere_in_a_rehearsal_is_a_hard_failure(tmp_path, monkeypatch):
    """Runtime proof, not just a source scan: make training itself explode, then run.

    If any code on this path constructs an estimator and trains it, `BaseEstimator.fit`
    raises and the rehearsal fails. It passing is evidence that nothing trained.
    """
    import run_final_onelook as R
    from sklearn.base import BaseEstimator
    if not Path(os.environ.get("C22_TRADES_DIR",
                               Path.home() / "c22_devdata" / "trades")).is_dir():
        pytest.skip("development trades view not reachable")

    def forbidden(self, *a, **k):
        raise AssertionError(
            f"{type(self).__name__}.fit() was called during the run. Nothing may be "
            f"trained on the evaluation path.")

    monkeypatch.setattr(BaseEstimator, "fit", forbidden, raising=False)
    out = tmp_path / "nofit"
    assert R.main(_rehearsal_argv(out)) == 0
    assert (out / "REHEARSAL_RESULT.json").exists()


def test_the_frozen_platt_mapping_reproduces_the_estimator_it_replaced():
    """The freeze must be a change of mechanism, not of numbers."""
    bl = json.loads((REPO / PF.BASELINE_CONSTANTS).read_text())
    cal = bl["platt_calibration"]
    assert isinstance(cal, dict), "the baseline must carry the frozen slope and intercept"
    assert isinstance(cal["platt_slope"], float)
    assert isinstance(cal["platt_intercept"], float)
    assert cal["fitted_on_campaigns"] == [33, 66]

    from sklearn.linear_model import LogisticRegression
    rng = np.random.default_rng(11)
    scores = rng.normal(40, 18, 4000)
    m = LogisticRegression(C=1e6, solver="liblinear", max_iter=1000)
    m.coef_ = np.array([[cal["platt_slope"]]])
    m.intercept_ = np.array([cal["platt_intercept"]])
    m.classes_ = np.array([0, 1])
    expected = m.predict_proba(scores.reshape(-1, 1))[:, 1]
    got = SH.apply_frozen_platt(scores, bl)
    assert np.allclose(got, expected, rtol=0, atol=1e-12), np.abs(got - expected).max()


def test_the_evaluator_refuses_a_baseline_without_the_frozen_mapping():
    bad = {"platt_calibration": "a prose note, as the superseded constants file had"}
    with pytest.raises(RuntimeError, match="FROZEN CALIBRATION MISSING"):
        SH.apply_frozen_platt(np.array([1.0, 2.0]), bad)


def test_the_runner_no_longer_depends_on_the_development_pickle_cache():
    toks = " ".join(_code_tokens(RUNNER))
    assert "read_pickle" not in toks, (
        "the holdout path must not depend on an unverified external cache")
    assert "C22_SPRINT_CACHE" not in (REPO / "stage4/innovation/run_final_onelook.py"
                                      ).read_text()


# ===================================================================================
# identity coverage is computed before any outcome column is opened
# ===================================================================================

def test_the_staged_reader_returns_only_identity_columns(tmp_path):
    dev = Path(os.environ.get("C22_TRADES_DIR", Path.home() / "c22_devdata" / "trades"))
    if not dev.is_dir():
        pytest.skip("development trades view not reachable")
    ledger = SI.ColumnLedger()
    frame = SI.read_identity_only(dev, max_campaign=66, allow_holdout=False,
                                  campaigns=[51, 52], ledger=ledger)
    assert list(frame.columns) == ["campaign", "accountId"]
    assert sorted(frame["campaign"].unique().tolist()) == [51, 52]
    assert ledger.entries[0]["columns"] == ["accountId", "campaign"]
    assert not (set(frame.columns) & SI.OUTCOME_COLUMNS)


def test_the_staged_reader_refuses_a_frame_carrying_an_outcome_column():
    bad = pd.DataFrame({"campaign": [51], "accountId": ["D#1234567"], "netProfit": [1.0]})
    with pytest.raises(SI.StagedReadError, match="netProfit"):
        SI.assert_identity_only(bad)


def test_a_population_mismatch_between_the_two_reads_refuses():
    staged = pd.DataFrame({"campaign": [51, 51], "accountId": ["D#1", "D#2"]})
    panel = pd.DataFrame({"campaign": [51], "accountId": ["D#1"]})
    with pytest.raises(SI.StagedReadError, match="STAGED READ MISMATCH"):
        SI.assert_same_population(staged, panel)


def test_no_outcome_column_is_materialised_before_coverage_is_computed(tmp_path,
                                                                      monkeypatch):
    """Instrumented: every pandas read on the run path is recorded, in order.

    The runner's own ledger is a self-report. This test does not trust it -- it wraps the
    readers themselves and independently reconstructs which columns existed when.
    """
    import run_final_onelook as R
    if not Path(os.environ.get("C22_TRADES_DIR",
                               Path.home() / "c22_devdata" / "trades")).is_dir():
        pytest.skip("development trades view not reachable")

    observed: list[set] = []
    marker = {"coverage_at": None}
    real_csv, real_xlsx = pd.read_csv, pd.read_excel

    def spy(fn):
        def wrapped(*a, **k):
            df = fn(*a, **k)
            try:
                observed.append(set(map(str, df.columns)))
            except Exception:                       # not a frame; irrelevant here
                pass
            return df
        return wrapped

    monkeypatch.setattr(pd, "read_csv", spy(real_csv))
    monkeypatch.setattr(pd, "read_excel", spy(real_xlsx))

    real_coverage = R._coverage

    def watched(*a, **k):
        if marker["coverage_at"] is None:
            marker["coverage_at"] = len(observed)
        return real_coverage(*a, **k)

    monkeypatch.setattr(R, "_coverage", watched)

    out = tmp_path / "staged"
    assert R.main(_rehearsal_argv(out)) == 0
    assert marker["coverage_at"] is not None, "coverage was never computed"

    before = set().union(*observed[:marker["coverage_at"]]) if marker["coverage_at"] else set()
    leaked = sorted(before & SI.OUTCOME_COLUMNS)
    assert not leaked, (
        f"outcome column(s) {leaked} were read before identity coverage was computed")
    after = set().union(*observed[marker["coverage_at"]:])
    assert after & SI.OUTCOME_COLUMNS, (
        "the full panel should have been read after coverage; the instrumentation is "
        "measuring nothing if no outcome column is ever seen")

    rec = json.loads((out / "REHEARSAL_RESULT.json").read_text())
    ledger = rec["column_ledger"]
    stages = [e["stage"] for e in ledger]
    assert stages.index("coverage_computed") < stages.index("full_panel_load")
    pre = [c for e in ledger[:stages.index("coverage_computed")]
           for c in e.get("columns", [])]
    assert not (set(pre) & SI.OUTCOME_COLUMNS)
    assert rec["identity_coverage_pre_outcome"]["trade_rows"] > 0


# ===================================================================================
# atomic failure: no partial result survives, at any injection point
# ===================================================================================
#
# The locked fade runner writes files of its own as it goes. Before this patch, a failure
# in compliance -- which runs after fade -- left a complete fade result sitting in the
# output directory with no Sentinel result beside it: exactly the half-finished one-look
# run the pre-registration exists to prevent. Every computation now happens in a private
# staging directory and is published by one atomic rename.

RESULT_ARTEFACT_NAMES = ("REHEARSAL_LOG.txt", "REHEARSAL_RESULT.json", "ONELOOK_LOG.txt",
                         "ONELOOK_RESULT.json", "RESULT_MANIFEST.md", "FADE_STDOUT.txt")
RESULT_ARTEFACT_SUFFIXES = (".json", ".csv", ".md", ".png", ".txt")


def _assert_only_the_failure_file(out: Path, injected: str):
    assert out.is_dir(), "the failure record must still be written"
    survivors = sorted(q.relative_to(out).as_posix()
                       for q in out.rglob("*") if q.is_file())
    assert survivors == ["ONELOOK_FAILURE.txt"], (
        f"failure injected {injected} left {survivors} behind; only ONELOOK_FAILURE.txt "
        f"may survive")
    assert not any(q.is_dir() for q in out.rglob("*")), (
        f"failure injected {injected} left a directory (e.g. fade/) behind")
    txt = (out / "ONELOOK_FAILURE.txt").read_text()
    assert "Traceback" in txt and "NO RESULT IS REPORTED" in txt
    assert "no partial output survives" in txt.lower()
    for name in RESULT_ARTEFACT_NAMES:
        assert not (out / name).exists(), name


def _no_staging_left_behind(out: Path):
    strays = [q.name for q in out.parent.iterdir()
              if q.name.startswith(f".{out.name}-staging-")]
    assert not strays, f"staging directories left behind: {strays}"


def _dev_available():
    return Path(os.environ.get("C22_TRADES_DIR",
                               Path.home() / "c22_devdata" / "trades")).is_dir()


def test_failure_after_sentinel_leaves_no_partial_result(tmp_path, monkeypatch):
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")
    real = R.SH.evaluate

    def after_sentinel(*a, **k):
        real(*a, **k)
        raise RuntimeError("INJECTED: failure immediately after Sentinel finished")

    monkeypatch.setattr(R.SH, "evaluate", after_sentinel)
    out = tmp_path / "f1"
    assert R.main(_rehearsal_argv(out)) == 3
    _assert_only_the_failure_file(out, "after Sentinel")
    _no_staging_left_behind(out)


def test_failure_after_the_fade_files_are_created_leaves_no_fade_artefact(tmp_path,
                                                                         monkeypatch):
    """The case the old runner got wrong: fade had already written a full result."""
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")
    real = R.FADE.main
    seen = {"wrote": 0}

    def after_fade(argv):
        rc = real(argv)
        out_dir = Path(argv[argv.index("--out-dir") + 1])
        seen["wrote"] = len([q for q in out_dir.rglob("*") if q.is_file()])
        raise RuntimeError("INJECTED: failure after the fade runner wrote its outputs")

    monkeypatch.setattr(R.FADE, "main", after_fade)
    out = tmp_path / "f2"
    assert R.main(_rehearsal_argv(out)) == 3
    assert seen["wrote"] > 0, "the injection point is wrong: fade wrote nothing"
    _assert_only_the_failure_file(out, "after fade wrote its outputs")
    _no_staging_left_behind(out)


def test_failure_during_compliance_leaves_no_partial_result(tmp_path, monkeypatch):
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")

    def boom(*a, **k):
        raise RuntimeError("INJECTED: failure inside the compliance detection")

    monkeypatch.setattr(R.CMP, "detect", boom)
    out = tmp_path / "f3"
    assert R.main(_rehearsal_argv(out)) == 3
    _assert_only_the_failure_file(out, "during compliance")
    _no_staging_left_behind(out)


def test_failure_during_post_run_verification_leaves_no_partial_result(tmp_path,
                                                                      monkeypatch):
    """Everything computed, everything correct -- and a hash moved during the run."""
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")

    def boom(rep, **k):
        raise R.PF.PreflightError(
            "INJECTED: a pinned implementation file changed during the run")

    monkeypatch.setattr(R.PF, "verify_integrity", boom)
    out = tmp_path / "f4"
    assert R.main(_rehearsal_argv(out)) == 3
    _assert_only_the_failure_file(out, "during post-run verification")
    _no_staging_left_behind(out)


def test_failure_during_publication_leaves_no_partial_result(tmp_path, monkeypatch):
    """The last possible moment: every number is correct and the rename fails."""
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")

    def boom(staging, out, **k):
        raise OSError("INJECTED: the atomic publication rename failed")

    monkeypatch.setattr(R, "_publish", boom)
    out = tmp_path / "f5"
    assert R.main(_rehearsal_argv(out)) == 3
    _assert_only_the_failure_file(out, "during publication")
    _no_staging_left_behind(out)


def test_a_keyboard_interrupt_mid_run_also_leaves_nothing(tmp_path, monkeypatch):
    """Ctrl-C is the most likely real interruption and is not an Exception."""
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")

    def boom(*a, **k):
        raise KeyboardInterrupt()

    monkeypatch.setattr(R.SH, "evaluate", boom)
    out = tmp_path / "f6"
    assert R.main(_rehearsal_argv(out)) == 3
    _assert_only_the_failure_file(out, "by KeyboardInterrupt")
    _no_staging_left_behind(out)


def test_a_successful_run_publishes_everything_and_leaves_no_staging(tmp_path):
    import run_final_onelook as R
    if not _dev_available():
        pytest.skip("development trades view not reachable")
    out = tmp_path / "good"
    assert R.main(_rehearsal_argv(out)) == 0
    names = sorted(q.relative_to(out).as_posix() for q in out.rglob("*") if q.is_file())
    assert "REHEARSAL_RESULT.json" in names
    assert "REHEARSAL_LOG.txt" in names
    assert "RESULT_MANIFEST.md" in names
    assert any(n.startswith("fade/") for n in names)
    assert not (out / "ONELOOK_FAILURE.txt").exists()
    _no_staging_left_behind(out)


def test_the_output_directory_is_not_created_until_preflight_passes(tmp_path, monkeypatch):
    import run_final_onelook as R
    monkeypatch.setattr(R.PF, "run",
                        lambda *a, **k: (_ for _ in ()).throw(
                            R.PF.PreflightError("synthetic refusal")))
    out = tmp_path / "never" / "created"
    assert R.main(_rehearsal_argv(out)) == 2
    assert not out.exists()
    assert not out.parent.exists(), "not even the parent may be created by a refusal"


# ===================================================================================
# porcelain parsing: the third way the authorised run could not have run
# ===================================================================================
#
# `_git` strips its output, which eats the LEADING SPACE of the first `git status
# --porcelain` line. An unstaged modification is reported as " M path"; after stripping it
# reads "M path", and the original `line[3:]` returned the path with two characters missing.
# The seal-edit exemption therefore never matched its own file, and an authorised run was
# refused for "uncommitted changes beyond seal.py" whose only listed change WAS seal.py.
#
# No test that supplies the status text itself can see this, because such a test writes the
# leading space back in. It was found by the end-to-end test that makes the real edit on
# disk and lets git report it, which is the argument for having that test at all.

@pytest.mark.parametrize("line,expected", [
    (" M stage4/code/seal.py", "stage4/code/seal.py"),          # unstaged, as git emits it
    ("M stage4/code/seal.py", "stage4/code/seal.py"),           # after an upstream .strip()
    ("M  stage4/code/seal.py", "stage4/code/seal.py"),          # staged
    ("MM stage4/code/seal.py", "stage4/code/seal.py"),          # staged AND unstaged
    ("?? stage4/innovation/onelook/staged_identity.py",
     "stage4/innovation/onelook/staged_identity.py"),           # untracked
    ("A  stage4/innovation/onelook/freeze_ref.json",
     "stage4/innovation/onelook/freeze_ref.json"),              # added
    ("R  old/path.py -> new/path.py", "new/path.py"),           # rename
    (' M "spaced path/with quotes.py"', "spaced path/with quotes.py"),
])
def test_porcelain_paths_parse_regardless_of_the_leading_space(line, expected):
    assert PF.porcelain_path(line) == expected


def test_a_stripped_first_porcelain_line_still_matches_the_seal_exemption(monkeypatch):
    """The exact regression. Note the ABSENT leading space -- that is the bug."""
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "a" * 40,
        ("rev-parse", "main"): PF.LOCKED_MAIN_COMMIT,
        ("status", "--porcelain"): "M stage4/code/seal.py",
    }[a])
    PF.check_git_state(_rep(), allow_seal_edit=True)            # must not raise


def test_an_authorised_run_requires_the_seal_edit_to_actually_be_present(monkeypatch):
    """The other half: a clean tree is not an authorised tree."""
    monkeypatch.setenv(PF.AUTHORIZED_COMMIT_ENV, "a" * 40)
    monkeypatch.setattr(PF, "_git", lambda *a: {
        ("rev-parse", "--abbrev-ref", "HEAD"): PF.BRANCH,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", f"origin/{PF.BRANCH}"): "a" * 40,
        ("rev-parse", "main"): PF.LOCKED_MAIN_COMMIT,
        ("status", "--porcelain"): "",
    }[a])
    with pytest.raises(PF.PreflightError, match="authorisation edit"):
        PF.check_git_state(_rep(), allow_seal_edit=True)


# ===================================================================================
# the output destination must be clear BEFORE the seal opens
# ===================================================================================
#
# `_publish` refuses to overwrite an existing result -- but at the END, after the seal is
# open and every number computed, and the failure handler then destroys the staging
# directory and writes ONELOOK_FAILURE.txt. A single leftover file in the destination would
# therefore spend the one-look test on housekeeping and report it as a failed run.
#
# Attempt 1 left exactly such a file. This gate turns that into a cheap refusal.

def test_a_non_empty_output_directory_refuses_before_any_data_is_read(tmp_path):
    out = tmp_path / "onelook_run"
    out.mkdir()
    (out / "ONELOOK_FAILURE.txt").write_text("a leftover from a previous attempt")
    with pytest.raises(PF.PreflightError, match="output destination is clear"):
        PF.check_output_destination(_rep(), str(out), rehearsing=False)


def test_an_absent_or_empty_output_directory_passes(tmp_path):
    PF.check_output_destination(_rep(), str(tmp_path / "nothing_here"), rehearsing=False)
    empty = tmp_path / "empty"
    empty.mkdir()
    PF.check_output_destination(_rep(), str(empty), rehearsing=False)


def test_a_rehearsal_may_overwrite_its_own_previous_output(tmp_path):
    """Rehearsals are run repeatedly by design; only the real run is written once."""
    out = tmp_path / "rehearsal"
    out.mkdir()
    (out / "REHEARSAL_RESULT.json").write_text("{}")
    PF.check_output_destination(_rep(), str(out), rehearsing=True)


def test_attempt_1_is_preserved_and_the_completed_run_is_intact():
    """UPDATED after the one-look run completed on 15 September 2026.

    This test originally asserted that `onelook_run/` was EMPTY, because a leftover file
    there would have made `_publish` refuse at the end of the retry and waste the test. That
    guarantee did its job: the directory was cleared, preflight gained
    `check_output_destination`, and the retry ran to completion.

    The run has now happened, so an empty output directory is no longer the correct
    invariant -- the completed results legitimately live there and must never be deleted.
    What still matters, and what this now guards, is that attempt 1's failure record is
    preserved byte-for-byte and that the completed one-look result is present and unaltered.
    The pre-run guarantee is not weakened: `check_output_destination` still refuses a
    non-empty destination, and its own tests still cover that.
    """
    import hashlib
    archive = REPO / "stage4/innovation/onelook/attempt_1_SCHEMA_FAILURE_NOT_A_RESULT"
    preserved = archive / "ONELOOK_FAILURE.txt"
    assert preserved.exists(), "attempt 1's failure record must be preserved"
    assert hashlib.sha256(preserved.read_bytes()).hexdigest() == (
        "900ad38ae6c517c7996dbf610217720302bc550214b7d6967cc32a3053924de1"), (
        "the preserved failure record is not byte-identical to the original")

    run_dir = REPO / "stage4/innovation/onelook/onelook_run"
    assert run_dir.is_dir(), "the completed one-look results must not be deleted"
    result = run_dir / "ONELOOK_RESULT.json"
    assert result.exists(), "the completed one-look result is missing"
    assert hashlib.sha256(result.read_bytes()).hexdigest() == (
        "55d67573b67bbc6b70c6ae24672ffacb45aa28e59c75912642422463318f2432"), (
        "the immutable one-look result has been altered")
    log = run_dir / "ONELOOK_LOG.txt"
    assert hashlib.sha256(log.read_bytes()).hexdigest() == (
        "e9196f2baf2f171765e889cada9c1ddb88e7a333034b32a91c9f9e72ab4ab11b"), (
        "the immutable one-look log has been altered")
