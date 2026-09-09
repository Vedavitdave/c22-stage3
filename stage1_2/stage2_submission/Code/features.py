"""Feature engineering, split along the availability axis.

STATE features    -- defined from a challenge's first trade onward. They describe
                     the situation the trader is in (equity, distance to breach,
                     time), not what they have done. No cold-start problem.

BEHAVIOURAL features -- require accumulated history within the challenge. They are
                     NaN until enough prior trades exist. We preserve that
                     missingness honestly and publish `n_prior` alongside so a
                     model can learn when behavioural evidence becomes informative,
                     rather than us imposing an arbitrary minimum.

THE PRE-TRADE CONTRACT
Every feature is computed as of `openDateTime` of its own row. Permitted inputs:
  - this row's order-time fields: amount, side, openPrice, slPrice, tpPrice, time
  - fully resolved outcomes of STRICTLY EARLIER trades in the same challenge
Forbidden: this row's profit / netProfit / reverseProfit / closePrice /
closeDateTime / durationSec, and anything from a later row.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import START_BALANCE, TARGET_EQUITY, BREACH_EQUITY

GROUP = ["accountId", "campaign"]


def _shifted_cumsum(g: pd.Series) -> pd.Series:
    """Cumulative sum EXCLUDING the current row -- the workhorse of pre-trade features.

    `.cumsum().shift()` is the whole trick: shift(1) drops the current row's own
    contribution, so the value at row t reflects only rows 1..t-1.
    """
    return g.cumsum().shift(fill_value=0.0)


def add_state_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Challenge state at the moment this trade opens. Available from trade 1."""
    df = panel.copy()
    g = df.groupby(GROUP, sort=False)

    # Realised P&L banked before this trade opened.
    df["realised_pnl_before"] = g["netProfit"].transform(_shifted_cumsum)

    # Because participants trade sequentially (0.0% concurrency), no position is
    # open at a decision point -- so equity carries no floating component here.
    df["equity_at_open"] = START_BALANCE + df["realised_pnl_before"]

    df["pnl_pct"] = (df["equity_at_open"] - START_BALANCE) / START_BALANCE
    # Room left before the 4% drawdown wall, as a fraction of starting balance.
    df["dist_to_breach_pct"] = (df["equity_at_open"] - BREACH_EQUITY) / START_BALANCE
    # Distance still to climb to the 8% target.
    df["dist_to_target_pct"] = (TARGET_EQUITY - df["equity_at_open"]) / START_BALANCE
    df["in_drawdown"] = (df["equity_at_open"] < START_BALANCE).astype(int)

    # Timing: minutes since this trader's first entry in the challenge.
    first_open = g["openDateTime"].transform("min")
    df["mins_since_first_entry"] = (df["openDateTime"] - first_open).dt.total_seconds() / 60.0
    df["hour_utc"] = df["openDateTime"].dt.hour

    df["trade_number"] = df["trade_seq"] + 1
    return df


def add_behavioural_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Sequential behaviour accumulated within the challenge. NaN before history exists."""
    df = panel.copy()
    g = df.groupby(GROUP, sort=False)

    # --- availability indicator (published, not hidden) -------------------
    df["n_prior"] = df["trade_seq"]
    df["has_history"] = (df["n_prior"] > 0).astype(int)

    # --- position sizing vs own prior behaviour (Rule B territory) --------
    prior_lot_sum = g["amount"].transform(_shifted_cumsum)
    with np.errstate(invalid="ignore", divide="ignore"):
        prior_lot_mean = np.where(df["n_prior"] > 0, prior_lot_sum / df["n_prior"], np.nan)
    df["prior_lot_mean"] = prior_lot_mean
    df["size_ratio"] = df["amount"] / df["prior_lot_mean"]

    # --- loss response ----------------------------------------------------
    # netProfit of the immediately preceding trade. It closed before this one
    # opened (verified: 0.0% concurrency), so it is known at decision time.
    df["prior_netProfit"] = g["netProfit"].shift()
    df["prior_loss"] = (df["prior_netProfit"] < 0).astype("float")
    df.loc[df["n_prior"] == 0, "prior_loss"] = np.nan

    # Consecutive losing trades immediately before this one.
    df["prior_loss_streak"] = _loss_streak(df)

    # --- the headline feature --------------------------------------------
    # Size escalation CONDITIONAL on the previous trade having lost.
    # NaN when there is no history or the previous trade won: those are not
    # "no escalation", they are "question does not apply". Encoding them as 0
    # would invent behaviour that was never observed.
    df["escalation_after_loss"] = np.where(df["prior_loss"] == 1, df["size_ratio"], np.nan)

    # --- stop-loss use (order-time, descriptive) --------------------------
    df["has_sl"] = df["slPrice"].notna().astype(int)
    prior_sl_sum = g["has_sl"].transform(_shifted_cumsum)
    with np.errstate(invalid="ignore", divide="ignore"):
        df["prior_no_sl_rate"] = np.where(
            df["n_prior"] > 0, 1.0 - prior_sl_sum / df["n_prior"], np.nan
        )

    # --- decision tempo (M3) ---------------------------------------------
    # Seconds between the previous trade CLOSING and this one OPENING.
    # Both timestamps are resolved before this trade opens.
    prev_close = g["closeDateTime"].shift()
    df["reentry_gap_s"] = (df["openDateTime"] - prev_close).dt.total_seconds()
    prior_gap = df.groupby(GROUP, sort=False)["reentry_gap_s"]
    df["prior_gap_median"] = prior_gap.transform(lambda s: s.shift().expanding().median())
    df["tempo_ratio"] = df["reentry_gap_s"] / df["prior_gap_median"]

    # --- trade concentration (M4) ----------------------------------------
    # C22 rule: entries within 3 minutes on the same side are ONE trade idea.
    same_side = df["side"].eq(g["side"].shift())
    gap_ok = df["reentry_gap_s"] <= 180
    new_idea = ~(same_side & gap_ok)
    new_idea.iloc[0] = True
    df["idea_id"] = new_idea.groupby([df["accountId"], df["campaign"]]).cumsum()
    df["entries_in_idea"] = df.groupby(GROUP + ["idea_id"], sort=False).cumcount()
    df["idea_number"] = df["idea_id"]

    return df


def _loss_streak(df: pd.DataFrame) -> pd.Series:
    """Number of consecutive losses ending at the previous trade."""
    is_loss = (df["netProfit"] < 0).astype(int)
    out = np.zeros(len(df), dtype=float)
    streak = 0
    prev_key = None
    for i, (key, loss) in enumerate(zip(zip(df["accountId"], df["campaign"]), is_loss)):
        if key != prev_key:
            streak = 0
            prev_key = key
        out[i] = streak
        streak = streak + 1 if loss else 0
    return pd.Series(out, index=df.index)


def build_features(panel: pd.DataFrame) -> pd.DataFrame:
    return add_behavioural_features(add_state_features(panel))
