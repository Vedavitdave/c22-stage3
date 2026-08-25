"""P1's two history clocks, tested with hand-built synthetic cases (spec 2c).

  prior_lot_mean : same-campaign, prior.openDateTime  < current.openDateTime  (OPEN clock)
  prior_loss     : same-campaign, prior.closeDateTime < current.openDateTime  (CLOSE clock)
"""
import numpy as np
import pandas as pd

from config import ALLOWED_CURRENT_COLS
from model import build_history, fit_cohort, predict_all

T = pd.Timestamp("2026-03-01T00:00:00Z")


def _row(acct, camp, open_min, close_min, amount, net, sl=True):
    op = 4500.0
    return dict(accountId=acct, campaign=camp,
                openDateTime=T + pd.Timedelta(minutes=open_min),
                closeDateTime=T + pd.Timedelta(minutes=close_min),
                openPrice=op, closePrice=op + 1,
                slPrice=op - 10 if sl else np.nan, tpPrice=op + 12,
                amount=amount, side="BUY", profit=net, netProfit=net,
                commission=0.0, swap=0.0, reverseProfit=-net)


def _predict(rows):
    df = pd.DataFrame(rows).sort_values(["accountId", "campaign", "openDateTime"],
                                        kind="mergesort").reset_index(drop=True)
    p = build_history(df)
    cohort = fit_cohort(p)
    target = p.index[-1]
    out = predict_all(p.loc[[target], ALLOWED_CURRENT_COLS], p, cohort).iloc[0]
    return out


def test_prior_opened_earlier_but_closing_later_counts_for_prior_lot_mean():
    """OPEN clock: an unresolved prior ticket's entry-time amount IS legitimate history."""
    out = _predict([
        _row("A", 1, open_min=0, close_min=120, amount=2.0, net=-50),   # still open at t
        _row("A", 1, open_min=60, close_min=90, amount=4.0, net=+10),   # target
    ])
    assert out["prior_lot_mean"] == 2.0            # the unresolved prior IS included
    assert np.isclose(out["size_ratio"], 2.0)


def test_prior_opened_earlier_but_closing_later_excluded_from_prior_loss():
    """CLOSE clock: the same unresolved prior must NOT set prior_loss."""
    out = _predict([
        _row("A", 1, open_min=0, close_min=120, amount=2.0, net=-50),   # unresolved at t
        _row("A", 1, open_min=60, close_min=90, amount=4.0, net=+10),   # target
    ])
    assert pd.isna(out["prior_loss"])              # no eligible close-clock prior


def test_equal_close_open_timestamp_excluded_from_close_clock():
    """Equal timestamps are excluded from close-clock history; no trade-ID tie-break."""
    out = _predict([
        _row("A", 1, open_min=0, close_min=60, amount=2.0, net=-50),    # closes exactly at t
        _row("A", 1, open_min=60, close_min=90, amount=4.0, net=+10),   # target
    ])
    assert pd.isna(out["prior_loss"])              # equal close == open -> ineligible
    assert out["prior_lot_mean"] == 2.0            # but open-clock history keeps it


def test_resolved_prior_loss_is_used():
    out = _predict([
        _row("A", 1, open_min=0, close_min=30, amount=2.0, net=-50),    # closed before t
        _row("A", 1, open_min=60, close_min=90, amount=4.0, net=+10),
    ])
    assert out["prior_loss"] == 1.0
    assert out["prior_lot_mean"] == 2.0


def test_different_campaign_rows_do_not_enter_same_campaign_p1_history():
    out = _predict([
        _row("A", 2, open_min=0, close_min=30, amount=9.0, net=-99),    # other campaign
        _row("A", 1, open_min=60, close_min=90, amount=4.0, net=+10),   # target, campaign 1
    ])
    assert pd.isna(out["prior_lot_mean"])          # no same-campaign prior ticket
    assert pd.isna(out["size_ratio"])
    assert pd.isna(out["prior_loss"])              # nor a same-campaign resolved prior
