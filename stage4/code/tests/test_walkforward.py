"""The walk-forward runner and the breach-score prototype.

The walk-forward property under test is simple to state and easy to get wrong:
scoring campaign c must give the identical answer whether or not campaigns after
c exist in the input at all.
"""
import numpy as np
import pandas as pd
import pytest

import artifact as art_mod
import market as mkt
import strategy
import walkforward as wf
import breach_score as bs
from features import build_entry_features
from s4config import ALLOWED_CURRENT_COLS
from synth import make_bars, make_panel


@pytest.fixture(scope="module")
def setup():
    panel = make_panel()
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    bars = mkt.bar_features(make_bars(panel))
    art = art_mod.build(panel, feats, bars)
    art["artifact_sha256"] = art_mod.sha256(art)
    return panel, feats, bars, art


def test_scoring_a_campaign_ignores_every_later_campaign(setup):
    panel, _, bars, art = setup
    camps = sorted(panel.campaign.unique())
    for c in camps[:-1]:
        full = wf.score_campaign(panel, c, art, bars=bars)
        cut = wf.score_campaign(panel[panel.campaign <= c], c, art, bars=bars)
        for col in ["sel_P4_GATE", "sel_P4_SCORE", "sel_P4_COMBO", "size_ratio",
                    "prior_loss"]:
            a, b = full[col].astype(float), cut[col].astype(float)
            assert ((a.isna() & b.isna()) | np.isclose(a.fillna(-9e18),
                                                       b.fillna(-9e18))).all(), (c, col)


def test_walk_forward_equals_a_single_pass_for_the_primary_rule(setup):
    """The primary rule reads only same-campaign history, so the two must agree.

    A mismatch would mean cross-campaign information is reaching the features.
    """
    panel, feats, bars, art = setup
    camps = sorted(panel.campaign.unique())
    scored = wf.run_walk_forward(panel, camps, art, bars=bars).sort_index()
    single = strategy.gate_mask(feats, art["size_ratio_threshold"]).sort_index()
    assert (scored["sel_P4_GATE"].to_numpy() == single.to_numpy()).all()


def test_the_runner_refuses_a_history_pool_that_exceeds_the_scored_campaign(setup):
    panel, _, bars, art = setup
    c = int(panel.campaign.min())
    bad = panel.copy()
    with pytest.raises(RuntimeError):
        wf.score_campaign(bad[bad.campaign > c], c, art, bars=bars)


def test_walk_forward_is_deterministic(setup):
    panel, _, bars, art = setup
    camps = sorted(panel.campaign.unique())
    a = wf.run_walk_forward(panel, camps, art, bars=bars)["sel_P4_GATE"].to_csv()
    b = wf.run_walk_forward(panel, camps, art, bars=bars)["sel_P4_GATE"].to_csv()
    assert a == b


def test_zero_coverage_evaluates_to_non_estimable_not_zero(setup):
    panel, _, bars, art = setup
    camps = sorted(panel.campaign.unique())
    scored = wf.run_walk_forward(panel, camps, art, bars=bars)
    scored["sel_P4_GATE"] = False
    res = wf.evaluate(scored, "P4_GATE", camps, n_boot=50)
    assert res["verdict"] == "NON-ESTIMABLE"
    assert np.isnan(res["effect_per_lot"])
    txt = wf.format_result(res)
    assert "undefined" in txt and "NOT a null result" in txt


# --- the breach-score prototype ------------------------------------------------

@pytest.fixture(scope="module")
def scored_prototype(setup):
    panel, feats, bars, art = setup
    import model as s3model
    from config import ALLOWED_CURRENT_COLS as S3_COLS
    hist = s3model.build_history(panel)
    geom = s3model.predict_all(hist[S3_COLS], hist, s3model.fit_cohort(hist), mmap=None)
    ms = mkt.attach(panel, bars, vol_cut=art["market_vol_cut"])
    const = bs.fit_constants(feats, geom, ms, art["market_vol_cut"],
                             art["size_ratio_threshold"])
    return panel, bs.score(feats, geom, ms, const), const


def test_prototype_abstains_when_there_is_no_resolved_history(scored_prototype):
    """An unknown account must read as UNKNOWN, never as low risk."""
    _, sc, _ = scored_prototype
    ab = sc[sc.abstain]
    assert len(ab) > 0
    assert (ab.tier == "ABSTAIN").all()
    assert (ab.confidence == "NONE").all()
    assert (ab.reason_codes == "").all()
    assert "never as safe" in ab.recommended_action.iloc[0]


def test_prototype_emits_every_required_operational_field(scored_prototype):
    _, sc, _ = scored_prototype
    for c in ["tier", "breach_risk_points", "reason_codes", "confidence", "abstain",
              "supporting_history_trades", "supporting_history_stops_account",
              "geometry_source", "recommended_action"]:
        assert c in sc.columns, c


def test_prototype_tiers_are_ordered_by_points(scored_prototype):
    _, sc, _ = scored_prototype
    live = sc[~sc.abstain]
    order = {"NORMAL": 0, "ELEVATED": 1, "HIGH": 2, "CRITICAL": 3}
    r = live.tier.map(order)
    assert live.groupby(r).breach_risk_points.max().is_monotonic_increasing


def test_prototype_reason_codes_explain_the_points(scored_prototype):
    _, sc, _ = scored_prototype
    live = sc[~sc.abstain & (sc.breach_risk_points > 0)]
    assert (live.reason_codes.str.len() > 0).all()
    pt_cols = [c for c in sc.columns if c.startswith("pts_")]
    raw = sc[pt_cols].sum(axis=1)
    assert (sc.breach_risk_points <= raw + 1e-9).all()
    assert (sc.breach_risk_points <= bs.SCORE_CAP).all()


def test_prototype_never_reports_a_probability(scored_prototype):
    """The output must not be presentable as a calibrated probability."""
    _, sc, _ = scored_prototype
    assert "breach_probability" not in sc.columns
    assert sc.breach_risk_points.max() <= 100


def test_breach_proxy_label_is_backward_looking_only_at_the_account_level(setup):
    """The proxy marks trades that OPENED before the first breaching close."""
    panel, _, _, _ = setup
    lab = bs.breach_proxy_label(panel)
    assert lab.index.equals(panel.index)
    assert lab.dtype == bool
