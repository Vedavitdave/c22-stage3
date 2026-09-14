"""Safeguards for the innovation sprint. Campaigns 33-66 only.

Every test here exists because the corresponding mistake is one a plausible refactor
could make, and because a leakage claim that is not executed is not a leakage claim.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "stage4" / "innovation"))
sys.path.insert(0, str(REPO / "stage4" / "code"))
sys.path.insert(0, str(REPO / "stage4" / "prototype"))
sys.path.insert(0, str(REPO / "code"))

import seal                              # noqa: E402
import sprint_features as sf             # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
TRADES = os.environ.get("C22_TRADES_DIR", str(Path.home() / "c22_devdata" / "trades"))


@pytest.fixture(scope="module")
def base():
    p = CACHE / "sprint_base.pkl"
    if not p.exists():
        pytest.skip("sprint base cache not built")
    return pd.read_pickle(p)


@pytest.fixture(scope="module")
def panel():
    return sf.load_dev_panel(TRADES)


# --- 1. campaigns above 66 cannot be loaded ---------------------------------------

def test_the_sprint_loader_refuses_campaigns_above_66():
    assert sf.DEV_MAX_CAMPAIGN == 66
    with pytest.raises(Exception):
        sf.s4loader.load_upto(TRADES, max_campaign=67, allow_holdout=False)


def test_the_seal_is_closed_throughout_the_sprint():
    assert seal.STAGE4_HOLDOUT_AUTHORIZED is False
    assert seal.holdout_authorized() is False


def test_the_loaded_panel_stops_at_66(panel):
    assert int(panel["campaign"].max()) == 66
    assert int(panel["campaign"].min()) == 33


def test_every_cached_matrix_stops_at_66(base):
    assert int(base["campaign"].max()) == 66
    for f in ("model_a_wf_keyed.pkl", "model_b_wf_keyed.pkl", "model_c_wf_keyed.pkl"):
        p = CACHE / f
        if p.exists():
            assert int(pd.read_pickle(p)["campaign"].max()) <= 66, f


# --- 2. banned current-trade fields cannot reach prediction -----------------------

@pytest.mark.parametrize("col", sf.BANNED_AS_PREDICTOR)
def test_a_banned_column_is_refused_by_presence(col):
    X = pd.DataFrame({"log_size_ratio": [0.1, 0.2], col: [1.0, 2.0]})
    with pytest.raises(AssertionError):
        sf.assert_no_banned_column(X)


def test_the_label_prefix_is_refused_as_a_predictor():
    with pytest.raises(AssertionError):
        sf.assert_no_banned_column(pd.DataFrame({"lbl_has_sl": [1.0], "p_sl": [0.5]}))


def test_the_sprint_design_matrices_contain_no_banned_column(base):
    import run_model_a as MA
    cohort = sf.fit_cohort_habits_from_base(base)
    X = MA.design(base, sf.apply_cohort_habits(base, cohort), use_spline=True)
    assert not [c for c in X.columns if c in sf.BANNED_AS_PREDICTOR]
    assert not [c for c in X.columns if c.startswith("lbl_")]


# --- 3. a trade's own outcome cannot change its own prediction --------------------

def test_mutating_the_current_trades_outcome_cannot_change_its_features(panel):
    """Corrupt every outcome field that is an input to nothing; features must not move."""
    rng = np.random.default_rng(7)
    inert = ["reverseProfit", "profit", "commission", "swap", "closePrice", "durationSec"]
    a = sf.build_state(panel)
    p2 = panel.copy()
    for c in inert:
        p2[c] = rng.permutation(p2[c].to_numpy())
    b = sf.build_state(p2)
    pd.testing.assert_frame_equal(a, b)


def test_scrambling_reverse_profit_cannot_change_the_habit_statistics(panel):
    rng = np.random.default_rng(11)
    a = sf.within_campaign_habit_stats(panel)
    p2 = panel.copy()
    p2["reverseProfit"] = rng.permutation(p2["reverseProfit"].to_numpy())
    pd.testing.assert_frame_equal(a, sf.within_campaign_habit_stats(p2))


# --- 4. deleting future campaigns changes nothing in earlier ones -----------------

def test_deleting_later_campaigns_changes_no_earlier_feature(panel):
    cut = 50
    early = panel[panel["campaign"] <= cut]
    full = sf.build_state(panel).loc[early.index]
    trunc = sf.build_state(early)
    pd.testing.assert_frame_equal(full, trunc)
    h_full = sf.within_campaign_habit_stats(panel).loc[early.index]
    pd.testing.assert_frame_equal(h_full, sf.within_campaign_habit_stats(early))


def test_changing_a_later_campaigns_outcomes_cannot_change_an_earlier_score(panel):
    rng = np.random.default_rng(13)
    p2 = panel.copy()
    late = p2["campaign"] > 55
    for c in ("netProfit", "reverseProfit", "slPrice", "tpPrice"):
        v = p2.loc[late, c].to_numpy()
        p2.loc[late, c] = rng.permutation(v)
    early = p2["campaign"] <= 55
    pd.testing.assert_frame_equal(sf.build_state(panel).loc[panel["campaign"] <= 55],
                                  sf.build_state(p2).loc[early])
    pd.testing.assert_frame_equal(sf.within_campaign_habit_stats(panel).loc[panel["campaign"] <= 55],
                                  sf.within_campaign_habit_stats(p2).loc[early])


# --- 5. canonical row order, deterministic ----------------------------------------

def test_the_habit_statistics_are_invariant_to_row_order_after_the_canonical_sort(panel):
    CANON = ["accountId", "campaign", "openDateTime", "closeDateTime"]
    a = sf.within_campaign_habit_stats(panel)
    shuffled = panel.sample(frac=1.0, random_state=3).sort_values(CANON, kind="mergesort")
    b = sf.within_campaign_habit_stats(shuffled).reindex(panel.index)
    pd.testing.assert_frame_equal(a, b)


def test_repeat_runs_are_identical(panel):
    pd.testing.assert_frame_equal(sf.build_state(panel), sf.build_state(panel))


# --- 6. preprocessing uses training campaigns only --------------------------------

def test_cohort_habit_constants_depend_only_on_the_rows_they_are_given(base):
    tr = base[base["campaign"] < 50]
    a = sf.fit_cohort_habits_from_base(tr)
    b = sf.fit_cohort_habits_from_base(base[base["campaign"] < 50])
    assert a == b
    c = sf.fit_cohort_habits_from_base(base)
    assert a != c, "a wider window must produce different constants, or nothing is being fitted"


def test_the_habit_statistics_are_fold_independent_and_the_cohort_is_not(base):
    """The split that makes a fast walk-forward safe: statistics are fold-free, the
    cohort constant is not, and only the second is refitted per fold."""
    stats = base[["s_p_sl", "s_p_tp", "s_ell_sl", "s_ell_tp", "n_closed", "n_st", "n_tp"]]
    early = sf.apply_cohort_habits(stats, sf.fit_cohort_habits_from_base(base[base.campaign < 45]))
    late = sf.apply_cohort_habits(stats, sf.fit_cohort_habits_from_base(base[base.campaign < 60]))
    assert not np.allclose(early["p_sl"], late["p_sl"])


def test_model_a_scaling_and_imputation_come_from_the_training_fold_only():
    import inspect
    import run_model_a as MA
    src = inspect.getsource(MA.fit_predict_fold)
    for want in ("Xtr.median(", "Xtr.mean(", "Xtr.std("):
        assert want in src, f"the training fold must supply {want}"
    for forbidden in ("Xte.median(", "Xte.mean(", "Xte.std(", "Xte.quantile("):
        assert forbidden not in src, (
            f"{forbidden} would fit a preprocessing constant on the scored campaign")


# --- 7. archetypes are fitted on prior campaigns only -----------------------------

def test_archetype_centres_are_fitted_on_the_training_frame_only():
    import inspect
    import run_model_b as MB
    src = inspect.getsource(MB.fit_assign)
    assert "km.predict" in src, "the test fold must be PREDICTED, never fitted"
    assert ".fit((Xte" not in src and "fit(Xte" not in src


def test_archetype_ids_are_ordered_by_an_input_not_by_an_outcome():
    import inspect
    import run_model_b as MB
    src = inspect.getsource(MB.fit_assign)
    assert "b_lot_mean" in src
    for bad in ("reverse", "profit", "breach"):
        assert bad not in src.lower(), f"cluster ordering must not mention {bad}"


def test_reverse_profit_is_never_an_archetype_input():
    import run_model_b as MB
    assert not [c for c in MB.ARCH_FEATURES if "reverse" in c or "profit" in c]


# --- 8. the Model A prediction used by Model C is out-of-sample --------------------

def test_model_c_takes_its_risk_input_from_the_walk_forward_file_not_a_fresh_fit():
    import inspect
    import run_model_c as MC
    src = inspect.getsource(MC.main)
    assert "model_a_wf_keyed.pkl" in src
    assert "MA.fit_predict_fold" not in src, (
        "Model C must not fit Model A itself -- it must consume the walk-forward output, "
        "which is by construction out-of-sample for the campaign being scored")


def test_the_risk_input_for_a_campaign_was_produced_without_that_campaign():
    """Structural: the cached walk-forward starts after the minimum training window, so
    no row's risk value can have been produced by a model that saw that row."""
    p = CACHE / "model_a_wf_keyed.pkl"
    if not p.exists():
        pytest.skip("model A walk-forward not built")
    wf = pd.read_pickle(p)
    import run_model_a as MA
    assert int(wf["campaign"].min()) == 33 + MA.MIN_TRAIN_CAMPAIGNS
    assert int(wf["campaign"].max()) == 66


def test_model_c_trains_only_on_rows_that_have_an_out_of_sample_risk_value():
    import inspect
    import run_model_c as MC
    src = inspect.getsource(MC.main)
    assert "has_oos" in src and 'base["campaign"] < c) & has_oos' in src


# --- 9. no raw account identifier is committed ------------------------------------

def test_no_committed_sprint_artefact_contains_an_account_id():
    """Artefacts carry no account id at all.

    Test files are held to a different and equally strict rule in
    `test_identity_and_sentinel.py`: a synthetic id is allowed, but it must not collide with
    an id that exists in C22's data. That rule caught `D#0000001` -- the example from C22's
    own glossary -- sitting in prose, which turned out to be a real account.
    """
    import re
    out = [f for f in subprocess.run(["git", "ls-files", "stage4/innovation"], cwd=REPO,
                                     capture_output=True, text=True).stdout.split()
           if "/tests/" not in f]
    assert out, "expected tracked files under stage4/innovation"
    bad = []
    for rel in out:
        p = REPO / rel
        if p.suffix in (".pkl", ".png"):
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if re.search(r"D#\d{5,}", txt):
            bad.append(rel)
    assert not bad, f"raw account ids found in committed artefacts: {bad}"


def test_the_account_keyed_caches_live_outside_the_repository():
    assert REPO not in CACHE.parents and CACHE != REPO


# --- 10. the locked v1.3 files are byte-identical ---------------------------------

LOCKED = ["stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md",
          "stage4/code/run_holdout.py", "stage4/code/seal.py", "stage4/code/validate.py",
          "stage4/code/walkforward.py", "stage4/code/strategy.py", "stage4/code/features.py",
          "stage4/code/s4config.py", "stage4/code/s4loader.py",
          "stage4/model/stage4_model_artifact.json",
          "stage4/prototype/breach_score.py", "stage4/prototype/breach_score_constants.json",
          "stage4/prototype/decision_engine.py"]


@pytest.mark.parametrize("rel", LOCKED)
def test_a_locked_v13_file_is_unchanged_since_the_lock_commit(rel):
    LOCK = "0251f76658c8e8134e37b6e86afb0de63e83b0d6"
    now = subprocess.run(["git", "hash-object", rel], cwd=REPO,
                         capture_output=True, text=True)
    then = subprocess.run(["git", "rev-parse", f"{LOCK}:{rel}"], cwd=REPO,
                          capture_output=True, text=True)
    assert now.returncode == 0 and then.returncode == 0, (now.stderr, then.stderr)
    assert now.stdout.strip() == then.stdout.strip(), (
        f"{rel} differs from the locked v1.3 commit. The sprint must not touch it.")


def _executable_source(path: Path) -> str:
    """Source with strings, docstrings and comments stripped.

    Without this the check trips on its own test file, which necessarily contains the
    forbidden strings as literals -- the same trap that had to be fixed in v1.2.
    """
    import io
    import tokenize
    out = []
    with path.open("rb") as fh:
        for tok in tokenize.tokenize(fh.readline):
            if tok.type in (tokenize.STRING, tokenize.COMMENT):
                continue
            out.append(tok.string)
    return " ".join(out)


def test_the_sprint_never_opens_the_seal_or_runs_the_locked_runner():
    """Development sprint scripts only. The one-look package is the declared exception and
    is guarded separately in test_identity_and_sentinel.py."""
    ONE_LOOK_PACKAGE = {"run_final_onelook.py", "preflight.py", "sentinel_holdout.py",
                        "make_prerun_manifest.py", "staged_identity.py"}
    files = [f for f in Path(REPO / "stage4" / "innovation").rglob("*.py")
             if "tests" not in f.parts and f.name not in ONE_LOOK_PACKAGE]
    assert files
    for f in files:
        src = _executable_source(f)
        assert "STAGE4_HOLDOUT_AUTHORIZED" not in src, f"{f.name} touches the seal flag"
        assert "run_holdout" not in src, f"{f.name} reaches the locked runner"


# --- 11. the breach proxy is the same target the incumbent is scored against ------

def test_the_sprint_breach_proxy_matches_the_declared_one_row_for_row(panel):
    import breach_score as bs
    a = sf.breach_proxy_label(panel)
    b = bs.breach_proxy_label(panel)
    assert a.equals(b), "the sprint must not quietly score a different target"
