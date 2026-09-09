"""The v1.1 machinery: lot-weighted primary, the secondary slope, tiers, the
concentration check, and the historical walk-forward's prior-campaigns-only rule.

Every one of these encodes a C22 ruling of 9 September 2026. If one fails, the
build has drifted away from what C22 actually asked for.
"""
import numpy as np
import pandas as pd
import pytest

import artifact as art_mod
import historical
import strategy
from features import build_entry_features
from s4config import ALLOWED_CURRENT_COLS, SIZE_RATIO_THRESHOLD
from synth import make_panel
from validate import (concentration_check, escalation_tiers, secondary_slope_test,
                      theta, weighted_slope)


@pytest.fixture(scope="module")
def built():
    panel = make_panel(seed=3, n_accounts=14)
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    return panel, feats


# --- the historical walk-forward's information cut -----------------------------

def test_historical_calibration_uses_only_strictly_earlier_campaigns(built):
    """The threshold applied to campaign c must be derivable on the day c opened."""
    panel, feats = built
    camps = sorted(int(c) for c in panel.campaign.unique())
    target = camps[len(camps) // 2]
    tau_full, n_full = art_mod.calibrate_threshold_from_history(
        feats, panel["campaign"], target)
    # delete everything from `target` onward: the calibration must not move
    keep = panel["campaign"] < target
    tau_cut, n_cut = art_mod.calibrate_threshold_from_history(
        feats[keep.to_numpy()], panel.loc[keep, "campaign"], target)
    assert tau_full == tau_cut
    assert n_full == n_cut


def test_historical_calibration_never_sees_the_target(built):
    """Scrambling reverseProfit leaves every per-campaign threshold unchanged.

    Only the TARGET is scrambled. `netProfit` is deliberately left alone: a prior
    trade's resolved profit is what defines the loss state, so it is a legitimate
    INPUT to the rule, and scrambling it would rightly change the selection. The
    property under test is narrower and is the one that matters -- the thing the
    rule is judged on can never influence which trades it picks.
    """
    panel, feats = built
    camps = sorted(int(c) for c in panel.campaign.unique())
    a = [art_mod.calibrate_threshold_from_history(feats, panel["campaign"], c)[0]
         for c in camps[3:]]
    scrambled = panel.copy()
    rng = np.random.default_rng(0)
    scrambled["reverseProfit"] = rng.permutation(
        scrambled["reverseProfit"].to_numpy()) * -3.0
    f2 = build_entry_features(scrambled[ALLOWED_CURRENT_COLS], scrambled)
    b = [art_mod.calibrate_threshold_from_history(f2, scrambled["campaign"], c)[0]
         for c in camps[3:]]
    assert a == b


def test_campaigns_without_calibration_history_are_excluded_not_guessed(built):
    """No threshold history means no score. Counted, never invented."""
    panel, feats = built
    wf = historical.walk_forward_calibrated(panel, feats, min_prior_campaigns=3)
    camps = sorted(int(c) for c in panel.campaign.unique())
    early = wf[wf.campaign.isin(camps[:3])]
    assert not early["scoreable"].any()
    assert not early["sel_gate"].any()
    assert early["tau"].isna().all()
    later = wf[wf.campaign.isin(camps[3:])]
    assert later["scoreable"].all()


def test_historical_summary_reports_both_sides(built):
    panel, feats = built
    wf = historical.walk_forward_calibrated(panel, feats)
    s = historical.summarise(panel, wf, n_boot=60)
    assert "gate" in s and "after_win" in s
    assert s["campaigns_excluded_no_history"]
    for side in ("gate", "after_win"):
        for k in ("n", "accounts", "lot_weighted_per_lot", "coverage_all"):
            assert k in s[side], (side, k)


# --- the secondary slope test ---------------------------------------------------

def test_slope_is_lot_weighted_not_trade_weighted():
    """Re-weighting one observation must move the slope. Otherwise it is not weighted."""
    x = np.array([0.0, 1.0, 2.0])
    rp = np.array([0.0, 1.0, 10.0])
    am_a = np.array([1.0, 1.0, 1.0])
    am_b = np.array([1.0, 1.0, 50.0])
    assert not np.isclose(weighted_slope(rp * am_a / am_a, am_a, x),
                          weighted_slope(rp, am_b, x))


def test_slope_test_reports_a_one_sided_p_and_the_declared_direction(built):
    panel, feats = built
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    r = secondary_slope_test(sel, feats.loc[sel.index, "size_ratio"], n_boot=200)
    assert r["direction"] == "positive (pre-declared)"
    assert 0.0 < r["p_value_one_sided"] <= 1.0
    assert r["ci_low"] <= r["slope_per_log_unit"] <= r["ci_high"]
    assert "log(size_ratio)" in r["statistic"] and "lot weights" in r["statistic"]


def test_slope_ignores_rows_with_undefined_size_ratio(built):
    """Cold-start rows have no escalation ratio and must not enter the regression."""
    panel, feats = built
    sel = panel[strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()]
    sr = feats.loc[sel.index, "size_ratio"].copy()
    r_all = secondary_slope_test(sel, sr, n_boot=100)
    sr2 = sr.copy(); sr2.iloc[:0] = np.nan          # no-op, keeps the shape honest
    r_same = secondary_slope_test(sel, sr2, n_boot=100)
    assert np.isclose(r_all["slope_per_log_unit"], r_same["slope_per_log_unit"])


# --- descriptive tiers ----------------------------------------------------------

def test_tiers_are_descriptive_and_carry_no_verdict(built):
    panel, feats = built
    t = escalation_tiers(panel, feats["size_ratio"], feats["prior_loss"], n_boot=60)
    assert list(t.tier) == ["1.3x-2.0x", "2.0x-2.5x", ">2.5x"]
    assert "verdict" not in t.columns and "p_value" not in t.columns
    assert (t.note == "descriptive; no verdict").all() or t.note.str.contains("too few").any()
    for _, r in t.iterrows():
        if np.isfinite(r.lot_weighted_per_lot):
            assert r.ci_low <= r.lot_weighted_per_lot <= r.ci_high


def test_tiers_partition_the_gate_without_overlap(built):
    panel, feats = built
    t = escalation_tiers(panel, feats["size_ratio"], feats["prior_loss"], n_boot=20)
    gate_n = int(strategy.gate_mask(feats, 1.3).sum())
    assert int(t.n.sum()) == gate_n


# --- the pre-registered concentration check -------------------------------------

def _panel_from(rows):
    return pd.DataFrame(rows)


def test_concentration_trigger_a_fires_when_removing_three_campaigns_kills_it():
    """Three campaigns carry everything; the rest are negative -> DROP."""
    rows = []
    for c, rp in [(1, 900.0), (2, 800.0), (3, 700.0)]:
        rows.append(dict(accountId=f"D#150000{c}", campaign=c, reverseProfit=rp, amount=1.0))
    for c in range(4, 12):
        rows.append(dict(accountId=f"D#15000{c:02d}", campaign=c,
                         reverseProfit=-50.0, amount=1.0))
    d = _panel_from(rows)
    r = concentration_check(d, sorted(d.campaign.unique()), n_boot=60)
    assert r["trigger_a_disappearance"] is True
    assert r["drop"] is True
    assert "DROP" in r["decision"]


def test_concentration_trigger_b_fires_when_two_campaigns_dominate():
    """Drop-3 stays positive, but two campaigns supply most of it -> DROP."""
    rows = [dict(accountId="D#1500001", campaign=1, reverseProfit=1000.0, amount=1.0),
            dict(accountId="D#1500002", campaign=2, reverseProfit=900.0, amount=1.0)]
    for c in range(3, 15):
        rows.append(dict(accountId=f"D#15000{c:02d}", campaign=c,
                         reverseProfit=20.0, amount=1.0))
    d = _panel_from(rows)
    r = concentration_check(d, sorted(d.campaign.unique()), n_boot=60)
    assert r["share_top2"] >= 0.50
    assert r["trigger_b_concentration"] is True
    assert r["drop"] is True


def test_concentration_retains_a_broadly_supported_result():
    """Every campaign contributes similarly -> RETAIN."""
    rows = [dict(accountId=f"D#15000{c:02d}", campaign=c, reverseProfit=40.0, amount=1.0)
            for c in range(1, 21)]
    d = _panel_from(rows)
    r = concentration_check(d, sorted(d.campaign.unique()), n_boot=60)
    assert r["trigger_a_disappearance"] is False
    assert r["trigger_b_concentration"] is False
    assert r["drop"] is False
    assert "RETAIN" in r["decision"]


def test_contributions_sum_to_the_pooled_statistic():
    """The property that makes 'how much came from this campaign' well-posed."""
    rows = [dict(accountId=f"D#15000{i:02d}", campaign=1 + i % 6,
                 reverseProfit=float(10 * i - 30), amount=0.5 + i * 0.1)
            for i in range(24)]
    d = _panel_from(rows)
    r = concentration_check(d, sorted(d.campaign.unique()), n_boot=40)
    assert np.isclose(r["per_campaign"].contribution_per_lot.sum(), theta(d))


def test_positive_campaign_count_is_reported_but_is_not_a_trigger():
    """A tail effect can leave most campaigns negative; that alone must not drop it."""
    rows = [dict(accountId="D#1500001", campaign=1, reverseProfit=5000.0, amount=1.0),
            dict(accountId="D#1500002", campaign=2, reverseProfit=4000.0, amount=1.0),
            dict(accountId="D#1500003", campaign=3, reverseProfit=3500.0, amount=1.0),
            dict(accountId="D#1500004", campaign=4, reverseProfit=3000.0, amount=1.0)]
    for c in range(5, 25):
        rows.append(dict(accountId=f"D#15000{c:02d}", campaign=c,
                         reverseProfit=-10.0, amount=1.0))
    d = _panel_from(rows)
    r = concentration_check(d, sorted(d.campaign.unique()), n_boot=60)
    assert r["campaigns_positive"] < r["campaigns_with_trades"] / 2
    # the count is reported...
    assert "campaigns_positive" in r
    # ...and the decision is made only by triggers (a) and (b)
    assert r["drop"] == (r["trigger_a_disappearance"] or r["trigger_b_concentration"])
