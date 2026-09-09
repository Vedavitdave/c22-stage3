"""Causal pre-entry market state from the one-minute XAUUSD file.

THE ONLY RULE
-------------
A market feature attached to a trade must be computed from bars that had already
CLOSED before that trade opened. A one-minute bar stamped 10:31 covers 10:31:00
to 10:31:59, so for a trade opening at 10:31:20 the last usable bar is 10:30.
`merge_asof(..., allow_exact_matches=False)` on the bar timestamp gives exactly
that: the newest bar strictly earlier than the trade's open time.

This file contains prices only -- no account, size, outcome, SL/TP or campaign
information -- so inspecting it does not touch the Campaign 67-82 seal. It also
cannot validate the strategy on its own.

DATA QUALITY (measured, see stage4/evidence)
--------------------------------------------
202,145 bars, 2026-02-09 16:28 to 2026-09-03 16:59 UTC, no nulls, no duplicate
timestamps, chronological. 156 gaps longer than a minute -- weekend and session
closures. Gaps matter: a rolling window defined in ROWS would silently span a
weekend. All windows here are defined in TIME and computed on a time index, so a
gap shortens the window rather than reaching across it.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from s4config import MKT_RET_WINDOW_MIN, MKT_VOL_WINDOW_MIN

MARKET_FEATURES = ["mkt_ret_15m", "mkt_vol_30m", "mkt_vol_30m_pctile", "mkt_bar_age_min"]


def load_m1(path: str | Path) -> pd.DataFrame:
    """Load and validate the one-minute OHLC file."""
    df = pd.read_csv(path)
    expected = ["t", "Open", "High", "Low", "Close"]
    if list(df.columns) != expected:
        raise RuntimeError(f"MARKET DATA ERROR: expected columns {expected}, got {list(df.columns)}")
    df["t"] = pd.to_datetime(df["t"], utc=True)
    if df["t"].duplicated().any():
        raise RuntimeError("MARKET DATA ERROR: duplicate bar timestamps")
    if not df["t"].is_monotonic_increasing:
        df = df.sort_values("t").reset_index(drop=True)
    if df[["Open", "High", "Low", "Close"]].isna().any().any():
        raise RuntimeError("MARKET DATA ERROR: null OHLC values")
    bad = (df["High"] < df["Low"]) | (df["Close"] > df["High"]) | (df["Close"] < df["Low"])
    if bad.any():
        raise RuntimeError(f"MARKET DATA ERROR: {int(bad.sum())} bars violate OHLC bounds")
    return df


def bar_features(m1: pd.DataFrame) -> pd.DataFrame:
    """Per-bar rolling state, computed on a TIME index so gaps are not spanned.

    mkt_ret_15m : log return of Close over the trailing 15 minutes.
    mkt_vol_30m : standard deviation of one-minute log returns over the trailing
                  30 minutes, i.e. how violently gold has been moving just
                  before the trader clicked.
    Both are attached to the bar and are therefore known once that bar closes.
    """
    d = m1.set_index("t").copy()
    logc = np.log(d["Close"])
    r1 = logc.diff()
    d["mkt_ret_15m"] = logc - logc.shift(freq=pd.Timedelta(minutes=MKT_RET_WINDOW_MIN)).reindex(
        d.index, method="ffill", tolerance=pd.Timedelta(minutes=2))
    d["mkt_vol_30m"] = r1.rolling(f"{MKT_VOL_WINDOW_MIN}min", min_periods=10).std()
    return d.reset_index()[["t", "Close", "mkt_ret_15m", "mkt_vol_30m"]]


def attach(trades: pd.DataFrame, bars: pd.DataFrame,
           vol_cut: float | None = None) -> pd.DataFrame:
    """Attach the newest STRICTLY EARLIER bar's state to each trade.

    `vol_cut` is a frozen volatility percentile cut from the development era; it
    must be supplied when scoring the holdout so that "high volatility" means the
    same thing there as it did in development.
    """
    left = trades[["openDateTime"]].copy()
    left["_ix"] = np.arange(len(left))
    left = left.sort_values("openDateTime")
    right = bars.sort_values("t")
    merged = pd.merge_asof(left, right, left_on="openDateTime", right_on="t",
                           direction="backward", allow_exact_matches=False)
    merged["mkt_bar_age_min"] = (
        merged["openDateTime"] - merged["t"]).dt.total_seconds() / 60.0
    merged = merged.sort_values("_ix")
    out = pd.DataFrame(index=trades.index)
    for c in ["mkt_ret_15m", "mkt_vol_30m", "mkt_bar_age_min"]:
        out[c] = merged[c].to_numpy()
    if vol_cut is not None:
        out["mkt_vol_30m_pctile"] = (out["mkt_vol_30m"] >= vol_cut).astype(float)
        out.loc[out["mkt_vol_30m"].isna(), "mkt_vol_30m_pctile"] = np.nan
    else:
        out["mkt_vol_30m_pctile"] = np.nan
    return out[MARKET_FEATURES]


def fit_vol_cut(dev_market: pd.DataFrame, q: float = 0.80) -> float:
    """Freeze the 'high volatility' cut on development data only."""
    v = dev_market["mkt_vol_30m"].dropna()
    if not len(v):
        raise RuntimeError("MARKET DATA ERROR: no volatility observations to fit the cut")
    return float(np.quantile(v, q))
