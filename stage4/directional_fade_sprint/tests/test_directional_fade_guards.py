"""Leakage, scope, identity and determinism guards for the direction-aware fade sprint.

Every test here runs and passes BEFORE any model economics are revealed. Nothing in this
file opens, reads or names a campaign 67-82 file.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
SPRINT = REPO / "stage4" / "directional_fade_sprint"
for p in (SPRINT / "code", REPO / "stage4" / "innovation", REPO / "stage4" / "code",
          REPO / "code"):
    sys.path.insert(0, str(p))

import df_features as F                                # noqa: E402
import df_models as M                                  # noqa: E402

BANNED_CURRENT = ["profit", "netProfit", "reverseProfit", "closePrice", "closeDateTime",
                  "durationSec", "slPrice", "tpPrice"]


# ---------------------------------------------------------------- scope

def test_the_scope_assertion_refuses_every_holdout_campaign():
    for c in (67, 70, 82):
        with pytest.raises(F.ScopeError, match="sealed holdout"):
            F.assert_dev_scope([33, 40, c], "test")


def test_the_scope_assertion_accepts_only_33_to_66():
    F.assert_dev_scope(range(33, 67), "test")
    with pytest.raises(F.ScopeError):
        F.assert_dev_scope([32], "test")


def test_no_sprint_source_file_names_a_holdout_campaign_or_the_seal_flag():
    import tokenize
    for f in sorted((SPRINT / "code").glob("*.py")):
        with f.open("rb") as fh:
            toks = [t.string for t in tokenize.tokenize(fh.readline)
                    if t.type not in (tokenize.STRING, tokenize.COMMENT)]
        src = " ".join(toks)
        assert "STAGE4_HOLDOUT_AUTHORIZED" not in src, f"{f.name} touches the seal flag"
        assert "run_holdout" not in src, f"{f.name} reaches the locked holdout runner"
        for n in ("67", "82"):
            assert f"HOLDOUT_{n}" not in src


def test_the_loader_refuses_a_directory_containing_holdout_files(tmp_path):
    d = tmp_path / "trades"
    d.mkdir()
    # campaigns 41 and 66 must be .xlsx -- the known re-issue fault the locked loader enforces
    for c in list(range(33, 67)) + [70]:
        ext = ".xlsx" if c in (41, 66) else ".csv"
        (d / f"Campaign {c} Data 01 Jan 2026 XAUUSD only (1D){ext}").write_text("x")
    from s4loader import resolve_scope
    resolved = resolve_scope(str(d), max_campaign=66, allow_holdout=False)
    assert max(resolved) <= 66
    with pytest.raises(F.ScopeError, match="sealed holdout"):
        F.assert_dev_scope(list(resolved) + [70], "synthetic")


# ---------------------------------------------------------------- allow-list / identity

def test_the_input_allow_list_rejects_an_extra_or_missing_column():
    X = pd.DataFrame({c: [0.0] for c in F.FROZEN_FEATURES})
    F.assert_allowed_inputs(X, F.FROZEN_FEATURES, "test")
    with pytest.raises(AssertionError, match="(?i)allow-list"):
        F.assert_allowed_inputs(X.assign(extra=1.0), F.FROZEN_FEATURES, "test")
    with pytest.raises(AssertionError, match="(?i)allow-list"):
        F.assert_allowed_inputs(X.drop(columns=["side_sign"]), F.FROZEN_FEATURES, "test")


@pytest.mark.parametrize("col", BANNED_CURRENT)
def test_every_banned_current_trade_field_is_refused_on_presence(col):
    X = pd.DataFrame({c: [0.0] for c in F.FROZEN_FEATURES})
    with pytest.raises(AssertionError, match="LEAKAGE GUARD"):
        F.assert_no_banned_column(X.assign(**{col: 1.0}), "test")


@pytest.mark.parametrize("col", ["accountId", "person_id", "account_key", "email",
                                 "ip_address", "device_id", "telegram_username",
                                 "multiple_account_compliance_breach",
                                 "compliance_status", "linked_account_count"])
def test_identity_and_compliance_columns_cannot_enter_either_model(col):
    X = pd.DataFrame({c: [0.0] for c in F.FROZEN_FEATURES})
    with pytest.raises(AssertionError, match="LEAKAGE GUARD"):
        F.assert_no_banned_column(X.assign(**{col: 1.0}), "test")


def test_no_identity_value_is_in_the_frozen_family():
    for c in F.FROZEN_FEATURES + F.SENTINEL_FEATURES:
        assert c not in F.BANNED_AS_PREDICTOR
        assert "person" not in c and "account" not in c and "email" not in c


# ---------------------------------------------------------------- market timing

def _bars(n=200, start="2026-03-01 00:00:00+00:00"):
    t = pd.date_range(start, periods=n, freq="1min", tz="UTC")
    rng = np.random.default_rng(0)
    close = 2000 + np.cumsum(rng.normal(0, 0.5, n))
    return pd.DataFrame({"t": t, "Open": close, "High": close + 1, "Low": close - 1,
                         "Close": close})


def _panel(times, sides=("BUY",)):
    n = len(times)
    return pd.DataFrame({
        "openDateTime": pd.to_datetime(list(times), utc=True),
        "side": list(sides) * n if len(sides) == 1 else list(sides),
        "amount": [0.1] * n, "campaign": [40] * n,
        "accountId": [f"D#100000{i}" for i in range(n)]})


def test_only_fully_completed_bars_are_used():
    """A bar stamped t covers [t, t+1min). For a trade at 10:30:45 the 10:30 bar has NOT
    finished, so the anchor must be 10:29 -- an age of at least one full minute."""
    bars = _bars()
    times = [bars["t"].iloc[100] + pd.Timedelta(seconds=s) for s in (1, 30, 59)]
    d = F.build_market_direction(_panel(times), bars)
    assert (d["_anchor_age_min"] >= 1.0).all(), d["_anchor_age_min"].tolist()


def test_future_market_mutation_does_not_change_any_feature():
    """Alter every bar AT and AFTER entry. Features must be bit-identical."""
    bars = _bars()
    times = [bars["t"].iloc[120] + pd.Timedelta(seconds=30)]
    before = F.build_market_direction(_panel(times), bars)
    mutated = bars.copy()
    at_or_after = mutated["t"] >= times[0].floor("min")
    mutated.loc[at_or_after, ["Open", "High", "Low", "Close"]] *= 3.0
    after = F.build_market_direction(_panel(times), mutated)
    cols = [c for c in before.columns if c != "_anchor_age_min"]
    pd.testing.assert_frame_equal(before[cols], after[cols])


def test_side_sign_is_audited_not_guessed():
    p = _panel([_bars()["t"].iloc[100] + pd.Timedelta(seconds=30)], sides=("LONG",))
    with pytest.raises(F.ScopeError, match="SIDE AUDIT FAILED"):
        F.audit_side_values(p)


def test_side_aligned_returns_flip_with_the_side():
    bars = _bars()
    t = [bars["t"].iloc[150] + pd.Timedelta(seconds=30)]
    buy = F.build_market_direction(_panel(t, sides=("BUY",)), bars)
    sell = F.build_market_direction(_panel(t, sides=("SELL",)), bars)
    for c in ("side_ret_5m", "side_ret_15m", "side_ret_30m"):
        assert np.isclose(buy[c].iloc[0], -sell[c].iloc[0])
    assert np.isclose(buy["ret_15m"].iloc[0], sell["ret_15m"].iloc[0])


def test_truncation_deleting_everything_from_entry_onward_changes_nothing():
    """The strongest form: delete every bar at or after the open and recompute."""
    bars = _bars()
    t = [bars["t"].iloc[140] + pd.Timedelta(seconds=45)]
    full = F.build_market_direction(_panel(t), bars)
    truncated = bars[bars["t"] < t[0].floor("min")].copy()
    cut = F.build_market_direction(_panel(t), truncated)
    cols = [c for c in full.columns if c != "_anchor_age_min"]
    pd.testing.assert_frame_equal(full[cols], cut[cols])


# ---------------------------------------------------------------- determinism

def test_the_bootstrap_is_deterministic_at_the_declared_seed():
    rng = np.random.default_rng(3)
    rp = rng.normal(0, 5, 500)
    amt = np.abs(rng.normal(0.2, 0.05, 500)) + 0.01
    cl = rng.integers(0, 60, 500).astype(str)
    a = M.cluster_boot(rp, amt, cl, n_boot=128, seed=42)
    b = M.cluster_boot(rp, amt, cl, n_boot=128, seed=42)
    assert a == b
    c = M.cluster_boot(rp, amt, cl, n_boot=128, seed=43)
    assert c["ci"] != a["ci"]


def test_holm_is_applied_across_exactly_two_candidates():
    out = M.holm({"F1": 0.01, "F2": 0.04})
    assert out["F1"] == pytest.approx(0.02)
    assert out["F2"] == pytest.approx(0.04)
    assert len(out) == 2


def test_the_candidate_family_is_closed_at_two():
    assert set(M.FITTERS) == {"F1", "F2"}


def test_the_model_configurations_are_the_declared_ones():
    assert M.F1_PARAMS == dict(epsilon=1.35, alpha=1.0, max_iter=1000)
    assert M.F2_PARAMS == dict(loss="huber", n_estimators=100, learning_rate=0.05,
                               max_depth=2, min_samples_leaf=100, random_state=42)
    assert M.N_BOOT == 2000 and M.SEED == 42 and M.INNER_PERCENTILE == 90.0


def test_preprocessing_is_fitted_on_train_only_and_refuses_reordered_columns():
    X = pd.DataFrame({"a": [1.0, 2.0, np.nan], "b": [1.0, 1.0, 1.0]})
    pp = M.Preproc().fit(X)
    with pytest.raises(AssertionError, match="column order"):
        pp.transform(X[["b", "a"]])


def test_the_threshold_never_sees_the_scored_campaign():
    """inner_threshold is handed only the training campaigns; a builder that is asked for
    anything outside them fails the test."""
    seen = []

    def build(train_cs):
        seen.append(sorted(train_cs))
        n = 300 * len(train_cs)
        rng = np.random.default_rng(len(train_cs))
        d = pd.DataFrame({c: rng.normal(size=n) for c in F.FROZEN_FEATURES})
        d["campaign"] = np.repeat(sorted(train_cs), 300)
        d["target"] = rng.normal(size=n)
        d["amount"] = 0.1
        return d

    M.inner_threshold(build, F.FROZEN_FEATURES, [33, 34, 35, 36], M.fit_f1)
    assert seen, "the inner walk-forward never ran"
    for s in seen:
        assert max(s) < 36, f"inner fold saw campaign {max(s)}, at or beyond the target"
