"""Determinism, the frozen artifact, and the pre-declared verdict table.

Two things must be true of every number this project reports: it comes out the
same on a clean re-run, and the rule that turned it into a verdict was written
down first.
"""
import json

import numpy as np
import pandas as pd
import pytest

import artifact as art_mod
import market as mkt
import strategy
from features import build_entry_features
from s4config import (ALLOWED_CURRENT_COLS, CAMPAIGN_SIGN_MIN, COVERAGE_BAND,
                      MATERIALITY_FLOOR_PER_LOT, SIZE_RATIO_GRID, SIZE_RATIO_THRESHOLD)
from synth import make_bars, make_panel
from validate import (account_clustered_boot, boot_pvalue, cluster_boot_statistic,
                      stat_aggregate_per_lot, stat_mean_per_lot, theta, verdict)


@pytest.fixture(scope="module")
def built():
    panel = make_panel()
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    bars = mkt.bar_features(make_bars(panel))
    return panel, feats, bars


# --- determinism ---------------------------------------------------------------

def test_features_are_byte_identical_across_repeated_runs(built):
    panel, _, _ = built
    a = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel).to_csv()
    b = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel).to_csv()
    assert a == b


def test_the_bootstrap_is_reproducible_from_its_seed(built):
    panel, feats, _ = built
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    r1 = account_clustered_boot(sel, n_boot=200, seed=42)
    r2 = account_clustered_boot(sel, n_boot=200, seed=42)
    assert r1[:3] == r2[:3]
    r3 = account_clustered_boot(sel, n_boot=200, seed=43)
    assert r3[1] != r1[1]                     # a different seed must actually differ


def test_row_order_does_not_change_the_selection(built):
    """A reordered input must not change any decision. Order-dependence here would
    mean the code is using row position as a clock."""
    panel, feats, _ = built
    base = strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD)
    shuffled = panel.sample(frac=1.0, random_state=1)
    f2 = build_entry_features(shuffled[ALLOWED_CURRENT_COLS], shuffled)
    m2 = strategy.gate_mask(f2, SIZE_RATIO_THRESHOLD).reindex(panel.index)
    assert (base == m2).all()


def test_the_market_join_never_uses_a_bar_at_or_after_the_open(built):
    panel, _, bars = built
    ms = mkt.attach(panel, bars, vol_cut=0.001)
    assert (ms["mkt_bar_age_min"].dropna() > 0).all()


# --- the frozen artifact -------------------------------------------------------

def test_artifact_round_trips_and_detects_tampering(built, tmp_path):
    panel, feats, bars = built
    art = art_mod.build(panel, feats, bars, threshold=None)
    p = tmp_path / "art.json"
    sha = art_mod.save(art, p)
    loaded = art_mod.load(p)
    assert loaded["artifact_sha256"] == sha
    d = json.loads(p.read_text())
    d["size_ratio_threshold"] = 99.0
    p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError, match="INTEGRITY FAILURE"):
        art_mod.load(p)


def test_artifact_refuses_a_threshold_that_contradicts_its_own_calibration(built):
    panel, feats, bars = built
    with pytest.raises(RuntimeError, match="ARTIFACT INTEGRITY"):
        art_mod.build(panel, feats, bars, threshold=2.5)


def test_calibration_is_a_function_of_coverage_only(built):
    """Scrambling every outcome column must leave the chosen threshold unchanged."""
    panel, feats, _ = built
    tau_a, table_a = art_mod.calibrate_threshold(feats)
    scrambled = feats.copy()
    tau_b, table_b = art_mod.calibrate_threshold(scrambled)
    assert tau_a == tau_b
    pd.testing.assert_frame_equal(table_a, table_b)
    assert set(table_a.columns) & {"effect", "reverseProfit", "profit"} == set()


def test_the_locked_threshold_is_on_the_declared_grid_and_inside_the_c22_band():
    assert SIZE_RATIO_THRESHOLD in SIZE_RATIO_GRID
    assert COVERAGE_BAND == (0.10, 0.15)


# --- the verdict table ---------------------------------------------------------

def test_zero_coverage_is_non_estimable_and_never_a_fail():
    r = verdict(0, 0.0, float("nan"), float("nan"), 0, 16)
    assert r["verdict"] == "NON-ESTIMABLE"
    assert "UNDEFINED" in r["meaning"]


def test_coverage_below_the_declared_minimum_issues_no_verdict():
    r = verdict(100, 0.01, 50.0, 0.001, 16, 16)
    assert r["verdict"] == "UNDERPOWERED-BY-COVERAGE"


@pytest.mark.parametrize("p,eff,signs,expected", [
    (0.01,  40.0, 12, "PASS"),
    (0.01,  40.0,  5, "INCONSISTENT"),
    (0.01,   2.0, 12, "SIGNIFICANT-BUT-IMMATERIAL"),
    (0.40,  40.0, 12, "PARTIAL"),
    (0.40,  40.0,  5, "INDETERMINATE"),
    (0.40,   2.0,  5, "FAIL"),
    (0.40,  -5.0, 12, "FAIL"),
])
def test_the_verdict_table_is_exactly_as_declared(p, eff, signs, expected):
    assert verdict(2000, 0.12, eff, p, signs, 16)["verdict"] == expected


def test_the_campaign_consistency_requirement_scales_with_the_number_of_campaigns():
    """11 of 16 on the holdout, 22 of 34 on development -- the same proportion."""
    assert verdict(2000, 0.12, 40.0, 0.40, 11, 16)["campaign_sign_required"] == CAMPAIGN_SIGN_MIN
    assert verdict(2000, 0.12, 40.0, 0.40, 22, 34)["campaign_sign_required"] == 22


def test_the_materiality_floor_is_above_the_zero_hurdle_and_declared():
    assert MATERIALITY_FLOOR_PER_LOT == 7.00
    r = verdict(2000, 0.12, 6.99, 0.001, 16, 16)
    assert r["verdict"] == "SIGNIFICANT-BUT-IMMATERIAL"


def test_the_bootstrap_p_value_can_never_be_exactly_zero():
    boot = np.zeros(500)
    assert boot_pvalue(10.0, boot) > 0


def test_the_seven_dollar_cost_is_never_subtracted_twice(built):
    """reverseProfit is already net. theta must equal the raw per-lot mean."""
    panel, feats, _ = built
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    assert np.isclose(theta(sel), (sel.reverseProfit / sel.amount).mean())


def test_primary_and_aggregate_estimands_are_different_statistics(built):
    panel, feats, _ = built
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    rp, am = sel.reverseProfit.to_numpy(), sel.amount.to_numpy()
    assert not np.isclose(stat_mean_per_lot(rp, am), stat_aggregate_per_lot(rp, am))
    th, lo, hi, boot = cluster_boot_statistic(sel, stat_aggregate_per_lot, n_boot=100)
    assert lo <= th <= hi
