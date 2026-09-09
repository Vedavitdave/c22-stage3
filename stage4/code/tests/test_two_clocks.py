"""The two history clocks, tested with hand-built cases (Stage 3 spec v1.9 section 2c).

  prior_lot_mean : same campaign, prior.openDateTime  < t.openDateTime   OPEN clock
  prior_loss     : same campaign, prior.closeDateTime < t.openDateTime   CLOSE clock

Getting these backwards is the single most likely way to reintroduce leakage,
because both look like "earlier trades" until you ask what has actually
RESOLVED. Equal timestamps are not earlier. Trade ids are never a tie-break.
"""
import numpy as np
import pandas as pd
import pytest

from features import build_entry_features
from s4config import ALLOWED_CURRENT_COLS

T = pd.Timestamp("2026-03-01T00:00:00Z")


def _row(camp, open_min, close_min, amount, net, acct="D#1500001"):
    op = 4500.0
    return dict(accountId=acct, campaign=camp,
                openDateTime=T + pd.Timedelta(minutes=open_min),
                closeDateTime=T + pd.Timedelta(minutes=close_min),
                openPrice=op, closePrice=op + 1, slPrice=op - 10, tpPrice=op + 12,
                amount=amount, side="BUY", profit=net, netProfit=net,
                commission=0.0, swap=0.0, reverseProfit=-net)


def _last(rows):
    df = pd.DataFrame(rows).sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"],
        kind="mergesort").reset_index(drop=True)
    tgt = df.index[-1]
    return build_entry_features(df.loc[[tgt], ALLOWED_CURRENT_COLS], df).iloc[0]


def test_open_clock_counts_a_prior_ticket_that_has_not_closed_yet():
    """`amount` is fixed at submission, so an unresolved earlier ticket's SIZE
    is legitimately known."""
    out = _last([_row(1, 0, 120, 2.0, -50),      # opened first, still open at t
                 _row(1, 60, 90, 4.0, +10)])     # target
    assert out["prior_lot_mean"] == 2.0
    assert np.isclose(out["size_ratio"], 2.0)


def test_close_clock_excludes_that_same_unresolved_ticket_from_prior_loss():
    """A loss is an OUTCOME. It does not exist until the trade closes."""
    out = _last([_row(1, 0, 120, 2.0, -50),
                 _row(1, 60, 90, 4.0, +10)])
    assert pd.isna(out["prior_loss"])
    assert out["n_prior_closed_campaign"] == 0


def test_equal_timestamps_are_excluded_from_the_close_clock():
    """prior.close == t.open is NOT earlier. No trade-id tie-break rescues it."""
    out = _last([_row(1, 0, 60, 2.0, -50),       # closes exactly when the target opens
                 _row(1, 60, 90, 4.0, +10)])
    assert pd.isna(out["prior_loss"])
    assert out["prior_lot_mean"] == 2.0          # but the open clock still counts it


def test_equal_open_timestamps_are_excluded_from_the_open_clock():
    """Two tickets opening at the same instant: neither is prior to the other."""
    out = _last([_row(1, 60, 80, 2.0, -50),
                 _row(1, 60, 90, 4.0, +10)])
    assert pd.isna(out["prior_lot_mean"])
    assert pd.isna(out["size_ratio"])


def test_a_resolved_prior_loss_is_used():
    out = _last([_row(1, 0, 30, 2.0, -50),
                 _row(1, 60, 90, 4.0, +10)])
    assert out["prior_loss"] == 1.0
    assert out["prior_lot_mean"] == 2.0
    assert np.isclose(out["size_ratio"], 2.0)


def test_a_resolved_prior_win_sets_prior_loss_to_zero_not_nan():
    out = _last([_row(1, 0, 30, 2.0, +50),
                 _row(1, 60, 90, 4.0, +10)])
    assert out["prior_loss"] == 0.0


def test_prior_loss_uses_the_most_recent_close_not_the_most_recent_open():
    """Two resolved priors: the one that closed LAST decides the state."""
    out = _last([_row(1, 0, 55, 3.0, +99),       # opened first, closed LAST -> a win
                 _row(1, 10, 20, 1.0, -99),      # opened later, closed FIRST -> a loss
                 _row(1, 60, 90, 4.0, +10)])
    assert out["prior_loss"] == 0.0


def test_loss_streak_counts_consecutive_resolved_losses_by_close_time():
    out = _last([_row(1, 0, 10, 1.0, +5),
                 _row(1, 11, 20, 1.0, -5),
                 _row(1, 21, 30, 1.0, -5),
                 _row(1, 60, 90, 4.0, +10)])
    assert out["prior_loss"] == 1.0
    assert out["prior_loss_streak"] == 2


def test_other_campaigns_never_enter_the_same_campaign_history():
    out = _last([_row(2, 0, 30, 9.0, -99),       # a different campaign entirely
                 _row(1, 60, 90, 4.0, +10)])
    assert pd.isna(out["prior_lot_mean"])
    assert pd.isna(out["size_ratio"])
    assert pd.isna(out["prior_loss"])


def test_other_accounts_never_enter_this_accounts_history():
    out = _last([_row(1, 0, 30, 9.0, -99, acct="D#1500002"),
                 _row(1, 60, 90, 4.0, +10, acct="D#1500001")])
    assert pd.isna(out["prior_lot_mean"])
    assert pd.isna(out["prior_loss"])


def test_open_clock_truncation_leaves_the_prediction_identical():
    """Deleting rows that OPENED at or after t must not move prior_lot_mean.

    Stage 3 disclosed that its truncation guard cut by the close clock only and
    therefore never validly exercised the open clock. This is that missing test.
    """
    rows = [_row(1, 0, 200, 2.0, -50), _row(1, 10, 15, 3.0, +5),
            _row(1, 70, 80, 8.0, -1), _row(1, 60, 90, 4.0, +10)]
    df = pd.DataFrame(rows).sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"],
        kind="mergesort").reset_index(drop=True)
    tgt = df.index[(df.openDateTime == T + pd.Timedelta(minutes=60))][0]
    full = build_entry_features(df.loc[[tgt], ALLOWED_CURRENT_COLS], df).iloc[0]
    trunc = df[(df.openDateTime < df.at[tgt, "openDateTime"]) | (df.index == tgt)]
    cut = build_entry_features(df.loc[[tgt], ALLOWED_CURRENT_COLS], trunc).iloc[0]
    assert np.isclose(full["prior_lot_mean"], cut["prior_lot_mean"])
    assert np.isclose(full["size_ratio"], cut["size_ratio"])
    assert full["trade_number"] == cut["trade_number"]


def test_no_eligible_history_yields_nan_not_zero():
    """Cold start is 'we do not know', never 'no'. NaN never selects."""
    out = _last([_row(1, 60, 90, 4.0, +10)])
    assert pd.isna(out["prior_lot_mean"])
    assert pd.isna(out["size_ratio"])
    assert pd.isna(out["prior_loss"])
    assert out["history_eligible"] is False or out["history_eligible"] == False  # noqa: E712
