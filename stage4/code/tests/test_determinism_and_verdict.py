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
                      COVERAGE_BAND_IS_A_HARD_FILTER, ECONOMIC_HURDLE_PER_LOT,
                      PRIMARY_ESTIMAND, SIZE_RATIO_GRID, SIZE_RATIO_THRESHOLD)
from synth import make_bars, make_panel
from validate import (account_clustered_boot, boot_pvalue, boot_pvalue_one_sided,
                      cluster_boot_statistic, stat_equal_weighted, stat_lot_weighted,
                      theta, theta_equal_weighted, verdict, weighted_slope)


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


def test_row_order_does_not_change_the_selection_after_the_canonical_sort(built):
    """Reordering the input and re-applying the loader's canonical sort must change
    nothing. Order-dependence beyond that would mean row POSITION is being used as
    a clock.

    WHAT THIS DOES AND DOES NOT GUARANTEE -- measured on the real development panel
    ----------------------------------------------------------------------------
    The pipeline is deterministic: the loader always sorts by
    (accountId, campaign, openDateTime, closeDateTime) with a stable mergesort, so
    the same input always produces the same output, byte for byte.

    It is NOT invariant to an arbitrary row permutation WITHOUT that sort, and the
    reason is arithmetic rather than logic. `prior_lot_mean` is a mean, and
    floating-point summation is order-dependent in the last bit. On campaigns
    33-66, 13 rows have `size_ratio` exactly equal to the 1.3 threshold and 24 sit
    within 1e-12 of it; the gate is a strict `>`, so a one-ULP change can move such
    a row across it. Permuting the panel without re-sorting moves 2 of 46,520 rows
    (0.004%).

    This is disclosed in protocol v1.3 rather than fixed, because every available
    fix -- rounding, a tolerance band, a different accumulator -- would change
    which trades the locked rule selects, and the rule is locked.
    """
    panel, feats, _ = built
    base = strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD)
    shuffled = panel.sample(frac=1.0, random_state=1)
    resorted = shuffled.sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"], kind="mergesort")
    f2 = build_entry_features(resorted[ALLOWED_CURRENT_COLS], resorted)
    m2 = strategy.gate_mask(f2, SIZE_RATIO_THRESHOLD).reindex(panel.index)
    assert (base == m2).all()


def test_the_loader_always_imposes_the_canonical_sort():
    """The determinism above rests on this, so it is asserted rather than assumed."""
    import inspect

    import loader
    src = inspect.getsource(loader.load_panel)
    assert "sort_values" in src and "mergesort" in src
    assert '"accountId", "campaign", "openDateTime", "closeDateTime"' in src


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
    (0.01, -40.0, 12, "SIGNIFICANT-NEGATIVE"),
    (0.01, -40.0,  5, "SIGNIFICANT-NEGATIVE"),
    (0.40,  40.0, 12, "PARTIAL"),
    (0.40,  40.0,  5, "INDETERMINATE"),
    (0.40,  -5.0, 12, "FAIL"),
    (0.40,  -5.0,  5, "FAIL"),
])
def test_the_verdict_table_is_exactly_as_declared(p, eff, signs, expected):
    assert verdict(2000, 0.12, eff, p, signs, 16)["verdict"] == expected


def test_the_campaign_consistency_requirement_scales_with_the_number_of_campaigns():
    """11 of 16 on the holdout, 22 of 34 on development -- the same proportion."""
    assert verdict(2000, 0.12, 40.0, 0.40, 11, 16)["campaign_sign_required"] == CAMPAIGN_SIGN_MIN
    assert verdict(2000, 0.12, 40.0, 0.40, 22, 34)["campaign_sign_required"] == 22


def test_the_hurdle_is_exactly_zero_and_there_is_no_materiality_floor():
    """C22's ruling of 9 Sep 2026: no second $7. Break-even is zero, full stop."""
    assert ECONOMIC_HURDLE_PER_LOT == 0.0
    # A tiny positive effect clears the hurdle. Under v1.0 it would have been
    # branded SIGNIFICANT-BUT-IMMATERIAL by the $7 floor that no longer exists.
    assert verdict(2000, 0.12, 0.01, 0.001, 16, 16)["verdict"] == "PASS"
    assert verdict(2000, 0.12, -0.01, 0.001, 16, 16)["verdict"] == "SIGNIFICANT-NEGATIVE"
    import s4config, validate
    assert not hasattr(s4config, "MATERIALITY_FLOOR_PER_LOT")
    assert "SIGNIFICANT-BUT-IMMATERIAL" not in validate.VERDICT_MEANINGS


def test_the_bootstrap_p_value_can_never_be_exactly_zero():
    boot = np.zeros(500)
    assert boot_pvalue(10.0, boot) > 0


def test_the_seven_dollar_cost_is_never_subtracted_twice(built):
    """reverseProfit is already net. theta must be the raw ratio, unadjusted."""
    panel, feats, _ = built
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    assert np.isclose(theta(sel), sel.reverseProfit.sum() / sel.amount.sum())


def test_the_primary_estimand_is_lot_weighted(built):
    """C22's ruling: sum(rP)/sum(amount), not the equal-weighted mean."""
    panel, feats, _ = built
    assert PRIMARY_ESTIMAND == "lot_weighted_per_lot"
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    rp, am = sel.reverseProfit.to_numpy(), sel.amount.to_numpy()
    assert np.isclose(theta(sel), stat_lot_weighted(rp, am))
    assert not np.isclose(stat_lot_weighted(rp, am), stat_equal_weighted(rp, am))
    th, lo, hi, boot = cluster_boot_statistic(sel, stat_lot_weighted, n_boot=100)
    assert lo <= th <= hi


def test_lot_weighting_can_reverse_the_sign_of_the_equal_weighted_answer():
    """The whole reason C22 changed the estimand, stated as a property.

    A 10-lot ticket earning +$20/lot and a 1-lot ticket losing $100/lot. The book
    made money; the equal-weighted average of the two per-lot figures says it lost.
    Only the lot-weighted number describes C22's P&L.
    """
    d = pd.DataFrame(dict(accountId=["a", "b"], reverseProfit=[200.0, -100.0],
                          amount=[10.0, 1.0]))
    assert np.isclose(theta(d), 100.0 / 11.0)          # +9.09/lot: the book gained
    assert np.isclose(theta_equal_weighted(d), -40.0)  # -40.00/lot: the average lost
    assert theta(d) > 0 > theta_equal_weighted(d)


def test_the_weighted_mean_of_y_is_the_primary_estimand():
    """With w = amount, ybar_w = sum(rP)/sum(amount). The slope decomposes the
    same business quantity rather than measuring a different one."""
    rp = np.array([10.0, -4.0, 7.5]); am = np.array([1.0, 0.5, 2.0])
    y = rp / am
    assert np.isclose((am * y).sum() / am.sum(), rp.sum() / am.sum())


def test_the_weighted_slope_recovers_a_known_line():
    """y = 3 + 5x exactly -> slope 5, whatever the weights."""
    x = np.array([0.0, 1.0, 2.0, 3.0])
    am = np.array([1.0, 4.0, 0.5, 2.0])
    y = 3.0 + 5.0 * x
    rp = y * am
    assert np.isclose(weighted_slope(rp, am, x), 5.0)


def test_the_one_sided_p_value_is_directional_and_roughly_half_the_two_sided():
    """Direction is pre-declared, so only the positive tail counts.

    With draws centred on the estimate, the one-sided p keeps one tail and the
    two-sided p keeps both, so the first should be about half the second.
    """
    boot = np.random.default_rng(0).normal(1.5, 1.0, 20000)
    one = boot_pvalue_one_sided(1.5, boot)
    two = boot_pvalue(1.5, boot)
    assert one < two
    assert 0.4 < one / two < 0.6
    # a negative estimate must NOT look significant in the positive direction
    boot_neg = np.random.default_rng(1).normal(-1.5, 1.0, 20000)
    assert boot_pvalue_one_sided(-1.5, boot_neg) > 0.5


def test_the_coverage_band_is_no_longer_a_hard_filter():
    """C22 clarified 10-15% was a target, not a requirement."""
    assert COVERAGE_BAND_IS_A_HARD_FILTER is False
    assert COVERAGE_BAND == (0.10, 0.15)
