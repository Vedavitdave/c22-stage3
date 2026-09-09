"""Reconstruct a market price path per campaign, from the traders themselves.

WHY THIS EXISTS
Per-lot fade value is algebraically -(price move in the trader's favour)*100 - 7.
So it is *entirely* a function of how the market moved against the trader's
direction. That makes market state a live confound for every behavioural claim:
a trader who loses has, by definition, just seen the market move against them.
If the market trends, their next same-direction trade loses again -- producing our
observed "escalation after loss is fadeable" pattern with no psychology involved.

WHY WE CAN BUILD THIS
All 502 accounts trade the same instrument in the same 24h window. Pooling every
open and close event across all traders gives a dense price path: median 28
seconds between consecutive trade opens. No external price feed required.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_price_path(panel: pd.DataFrame) -> pd.DataFrame:
    """One (campaign, time, price) series built from all traders' fills."""
    opens = panel[["campaign", "openDateTime", "openPrice"]].rename(
        columns={"openDateTime": "t", "openPrice": "px"}
    )
    closes = panel[["campaign", "closeDateTime", "closePrice"]].rename(
        columns={"closeDateTime": "t", "closePrice": "px"}
    )
    path = pd.concat([opens, closes], ignore_index=True).dropna()
    path = path.sort_values(["campaign", "t"]).reset_index(drop=True)
    # Collapse simultaneous fills to a single mid quote.
    return path.groupby(["campaign", "t"], as_index=False)["px"].mean()


def _price_at(path: pd.DataFrame, keys: pd.DataFrame, offset: pd.Timedelta) -> np.ndarray:
    """Last observed price at (t - offset), per campaign. Backward as-of join."""
    q = keys.copy()
    q["t"] = q["t"] - offset
    q = q.sort_values("t")
    merged = pd.merge_asof(
        q, path.sort_values("t"), on="t", by="campaign", direction="backward"
    )
    return merged.sort_index()["px"].to_numpy()


def add_market_state(panel: pd.DataFrame, windows=(5, 15, 30)) -> pd.DataFrame:
    """Market context as of each trade's OPEN time. Strictly pre-trade."""
    df = panel.copy()
    path = build_price_path(df)

    keys = df[["campaign", "openDateTime"]].rename(columns={"openDateTime": "t"})
    keys = keys.sort_values("t")
    now = (
        pd.merge_asof(keys, path.sort_values("t"), on="t", by="campaign", direction="backward")
        .sort_index()["px"]
        .to_numpy()
    )
    df["mkt_px"] = now

    for w in windows:
        past = _price_at(
            path,
            df[["campaign", "openDateTime"]].rename(columns={"openDateTime": "t"}),
            pd.Timedelta(minutes=w),
        )
        df[f"mkt_ret_{w}m"] = (df["mkt_px"] - past) / past

    # Realised volatility of the pooled path over the prior 15 minutes.
    vol = []
    for campaign, g in df.groupby("campaign", sort=False):
        p = path[path.campaign == campaign].set_index("t")["px"]
        r = p.pct_change()
        rv = r.rolling("15min").std()
        vol.append(
            pd.Series(rv.reindex(g["openDateTime"], method="ffill").to_numpy(), index=g.index)
        )
    df["mkt_vol_15m"] = pd.concat(vol).sort_index()

    # Direction of the trader relative to the prevailing 15-minute drift.
    d = np.where(df["side"].eq("BUY"), 1.0, -1.0)
    df["trade_dir"] = d
    df["with_trend"] = np.sign(df["mkt_ret_15m"]).fillna(0) * d  # +1 aligned, -1 against
    df["against_trend"] = (df["with_trend"] < 0).astype(float)
    df.loc[df["mkt_ret_15m"].isna(), "against_trend"] = np.nan
    return df
