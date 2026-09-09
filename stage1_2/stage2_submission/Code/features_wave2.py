"""Wave 2 features. Extends the SAME framework axes -- no new organising ideas.

State axis  : loss INTENSITY (W1) and loss KIND (W2)
Behaviour   : direction reversal (W3), take-profit omission (W4), adverse R:R (W5)
Bridge      : position risk vs remaining drawdown room (W6)
New states  : proximity to target (W7), time elapsed (W8)

Every feature obeys the pre-trade contract in features.py: order-time fields of the
current row, plus fully resolved outcomes of strictly earlier trades.
"""

from __future__ import annotations
import numpy as np, pandas as pd
from config import START_BALANCE, BREACH_EQUITY, TARGET_EQUITY

GROUP = ["accountId", "campaign"]
CONTRACT = 100.0  # oz per lot for XAUUSD (glossary)


def add_wave2(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    g = d.groupby(GROUP, sort=False)

    # ---- S1c  loss INTENSITY, relative to the trader's own prior scale ----
    abs_pnl = d["netProfit"].abs()
    prior_abs_sum = (
        g[abs_pnl.name].transform(lambda s: s.cumsum().shift(fill_value=0.0))
        if abs_pnl.name in d
        else None
    )
    d["_abs"] = abs_pnl
    prior_abs_mean = d.groupby(GROUP)["_abs"].transform(lambda s: s.shift().expanding().mean())
    d["prior_loss_rel"] = np.where(
        d["prior_loss"] == 1, d["prior_netProfit"].abs() / prior_abs_mean, np.nan
    )
    d["prior_loss_large"] = (d["prior_loss_rel"] >= 2.0).astype(float)
    d.loc[d["prior_loss"] != 1, "prior_loss_large"] = np.nan

    # ---- S1d  loss KIND: was the previous trade stopped out, or closed by hand? ----
    # A stop-out means the exit price sits at the pre-set stop. Tolerance scaled to
    # the instrument's quote precision.
    sl_prev = g["slPrice"].shift()
    cl_prev = g["closePrice"].shift()
    hit = (sl_prev.notna()) & ((cl_prev - sl_prev).abs() <= 0.50)
    d["prior_stopout"] = np.where(d["prior_loss"] == 1, hit.astype(float), np.nan)
    d["prior_manual_loss"] = np.where(d["prior_loss"] == 1, (~hit).astype(float), np.nan)

    # ---- W3  direction reversal vs the previous trade ----
    prev_side = g["side"].shift()
    d["dir_flip"] = np.where(prev_side.notna(), (d["side"] != prev_side).astype(float), np.nan)

    # ---- W4/W5  the other half of risk discipline ----
    d["has_tp"] = d["tpPrice"].notna().astype(int)
    sl_dist = (d["openPrice"] - d["slPrice"]).abs()
    tp_dist = (d["tpPrice"] - d["openPrice"]).abs()
    d["sl_dist"], d["tp_dist"] = sl_dist, tp_dist
    both = d["slPrice"].notna() & d["tpPrice"].notna()
    d["rr_ratio"] = np.where(both, tp_dist / sl_dist, np.nan)
    d["rr_adverse"] = np.where(both, (d["rr_ratio"] < 1.0).astype(float), np.nan)

    # ---- W6  risk of ruin: could ONE stop-out breach the 4% wall? ----
    risk_usd = sl_dist * CONTRACT * d["amount"]
    room = d["equity_at_open"] - BREACH_EQUITY
    d["risk_usd"] = np.where(d["slPrice"].notna(), risk_usd, np.nan)
    d["risk_frac_of_room"] = np.where(
        (room > 0) & d["slPrice"].notna(), risk_usd / room, np.nan
    )
    d["risk_of_ruin"] = (d["risk_frac_of_room"] >= 1.0).astype(float)
    d.loc[d["risk_frac_of_room"].isna(), "risk_of_ruin"] = np.nan

    # ---- W7  proximity to the +8% target (symmetric to distance-to-breach) ----
    d["near_target"] = (d["dist_to_target_pct"] < 0.02).astype(int)

    # ---- W8  late in the challenge (median split, declared in advance) ----
    med = d["mins_since_first_entry"].median()
    d["late_in_challenge"] = (d["mins_since_first_entry"] > med).astype(int)
    d.attrs["late_split_minutes"] = float(med)

    return d.drop(columns=["_abs"])
