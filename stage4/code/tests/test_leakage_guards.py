"""Leakage guards. Each one must FAIL CLOSED, and each one is actually executed.

C22's Stage 3 feedback: the confirmatory notebook DECLARED the current-field
allowlist assertion and never ran it. These tests are the answer -- they prove
the assertion fires, that every banned field trips it, and that a prediction
cannot move when banned information is corrupted, deleted or invented.
"""
import numpy as np
import pandas as pd
import pytest

import strategy
from features import (LeakageError, assert_current_allowlist, build_entry_features,
                      build_history)
from s4config import ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS, SIZE_RATIO_THRESHOLD
from synth import make_panel

KEYS = ["prior_lot_mean", "size_ratio", "prior_loss", "prior_loss_streak",
        "trade_number", "equity_at_open", "in_drawdown"]


def _feats(panel, subset=None):
    cur = panel if subset is None else panel.loc[subset]
    return build_entry_features(cur[ALLOWED_CURRENT_COLS], panel)


def test_allowlist_accepts_exactly_the_permitted_columns():
    p = make_panel()
    assert_current_allowlist(p[ALLOWED_CURRENT_COLS])          # must not raise


@pytest.mark.parametrize("banned", BANNED_CURRENT_COLS)
def test_allowlist_rejects_every_banned_current_field(banned):
    """One parametrised case per banned field: none may reach the feature builder."""
    p = make_panel()
    df = p[ALLOWED_CURRENT_COLS].copy()
    df[banned] = 1.0
    with pytest.raises(LeakageError) as e:
        assert_current_allowlist(df)
    assert banned in str(e.value)


def test_allowlist_rejects_an_unexpected_new_column():
    p = make_panel()
    df = p[ALLOWED_CURRENT_COLS].copy()
    df["some_clever_new_feature"] = 0.0
    with pytest.raises(LeakageError):
        assert_current_allowlist(df)


def test_allowlist_rejects_a_missing_required_column():
    p = make_panel()
    df = p[ALLOWED_CURRENT_COLS].drop(columns=["amount"])
    with pytest.raises(LeakageError, match="missing required"):
        assert_current_allowlist(df)


def test_the_feature_builder_actually_runs_the_assertion():
    """The guard must be wired into the scoring path, not merely defined."""
    p = make_panel()
    bad = p[ALLOWED_CURRENT_COLS + ["slPrice"]]
    with pytest.raises(LeakageError):
        build_entry_features(bad, p)


@pytest.mark.parametrize("col,value", [
    ("slPrice", 1.0), ("tpPrice", 9e6), ("closePrice", 1.0),
    ("netProfit", -9e6), ("profit", -9e6), ("reverseProfit", 9e6),
    ("commission", -9e6), ("swap", 9e6), ("durationSec", 9e9),
])
def test_mutating_a_banned_field_on_the_TARGET_row_cannot_change_its_prediction(col, value):
    """Corrupt ONE scored trade's own outcome fields; its own features must not move.

    Exactly one row is corrupted per check. Corrupting several at once would be a
    different and wrong test: an earlier trade's netProfit is legitimate HISTORY
    for a later trade in the same campaign, so a later row's features SHOULD move
    when an earlier row is altered. The property under test is narrower and is the
    one that matters -- a trade's own outcome cannot reach its own prediction.
    """
    p = make_panel()
    base = _feats(p)
    for ix in p.index[5:60:11]:
        mut = p.copy()
        mut.at[ix, col] = value
        after = build_entry_features(mut.loc[[ix], ALLOWED_CURRENT_COLS], mut)
        for k in KEYS:
            a, b = base.at[ix, k], after.at[ix, k]
            assert (pd.isna(a) and pd.isna(b)) or np.isclose(float(a), float(b)), (ix, k)


def test_mutating_a_banned_field_on_the_target_cannot_change_its_SELECTION():
    """The end-to-end property: the fade decision itself must be unmoved."""
    p = make_panel()
    before = strategy.gate_mask(_feats(p), SIZE_RATIO_THRESHOLD)
    mut = p.copy()
    for col, val in [("slPrice", 1.0), ("tpPrice", 9e6), ("closePrice", 1.0),
                     ("reverseProfit", 9e6), ("profit", -9e6)]:
        mut[col] = val
    after = strategy.gate_mask(_feats(mut), SIZE_RATIO_THRESHOLD)
    assert (before == after).all()


def test_adding_a_brand_new_outcome_derived_column_cannot_change_anything():
    """An invented derived-outcome column must be inert, not merely unused."""
    p = make_panel()
    before = _feats(p)
    mut = p.copy()
    mut["hit_stop_flag"] = (mut["closePrice"] <= mut["slPrice"]).astype(int)
    mut["pl_per_lot"] = mut["reverseProfit"] / mut["amount"]
    after = _feats(mut)
    pd.testing.assert_frame_equal(before, after)


def test_truncating_all_future_rows_cannot_change_an_earlier_prediction():
    """Delete every trade that had not closed when the target opened; nothing moves.

    Truncation by the CLOSE clock alone would not exercise the OPEN clock, so the
    open-clock case is tested separately in test_two_clocks.py.
    """
    p = make_panel()
    for ix in p.index[20:120:11]:
        t = p.at[ix, "openDateTime"]
        acct = p[(p.accountId == p.at[ix, "accountId"])
                 & (p.campaign == p.at[ix, "campaign"])]
        full = build_entry_features(p.loc[[ix], ALLOWED_CURRENT_COLS], acct).iloc[0]
        trunc = acct[(acct["closeDateTime"] < t) | (acct.index == ix)]
        cut = build_entry_features(p.loc[[ix], ALLOWED_CURRENT_COLS], trunc).iloc[0]
        for k in ["prior_loss", "prior_loss_streak", "equity_at_open", "in_drawdown"]:
            a, b = full[k], cut[k]
            assert (pd.isna(a) and pd.isna(b)) or np.isclose(float(a), float(b)), (ix, k)


def test_a_later_campaign_cannot_influence_an_earlier_one():
    """Deleting every campaign above c must not change any campaign-c prediction."""
    p = make_panel()
    for c in sorted(p.campaign.unique())[:-1]:
        cur = p[p.campaign == c]
        full = build_entry_features(cur[ALLOWED_CURRENT_COLS], p)
        upto = build_entry_features(cur[ALLOWED_CURRENT_COLS], p[p.campaign <= c])
        pd.testing.assert_frame_equal(full, upto)


def test_history_layer_keeps_outcome_columns_out_of_the_current_path():
    """build_history derives SL/TP habit labels; none may sit in the allowlist."""
    h = build_history(make_panel())
    for c in ["has_sl", "has_tp", "d_sl", "d_tp", "ell_sl", "ell_tp"]:
        assert c in h.columns
        assert c not in ALLOWED_CURRENT_COLS
    with pytest.raises(LeakageError):
        assert_current_allowlist(h[ALLOWED_CURRENT_COLS + ["ell_sl"]])
