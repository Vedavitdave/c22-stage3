"""Deterministic synthetic panel for the Stage 4 tests. Never touches real C22 data.

Synthetic data is used for every guard that does not need real values, so the
suite runs anywhere -- including on a machine that has no C22 data at all --
and so a failing guard points at the code rather than at a data quirk.
"""
import numpy as np
import pandas as pd


def make_panel(seed: int = 0, n_accounts: int = 10, max_campaign: int = 66) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = np.datetime64("2026-01-01T00:00:00")
    rows = []
    for a in range(n_accounts):
        camps = sorted(rng.choice(range(33, max_campaign + 1), size=5, replace=False))
        for c in camps:
            for j in range(int(rng.integers(5, 14))):
                o = base + np.timedelta64(int((c - 33) * 1440 + j * 37), "m")
                cl = o + np.timedelta64(int(rng.integers(1, 25)), "m")
                op = 4500 + float(rng.normal(0, 40))
                hs, ht = rng.random() < 0.6, rng.random() < 0.55
                rows.append(dict(
                    accountId=f"D#{1500000 + a}", instrument="XAUUSD", lotSize=100,
                    closeTradeId=f"c{a}{c}{j}", positionId=f"p{a}{c}{j}",
                    closeOrderId=f"co{a}{c}{j}", openOrderId=f"oo{a}{c}{j}",
                    durationSec=int((cl - o) / np.timedelta64(1, "s")),
                    openDateTime=o, closeDateTime=cl,
                    profit=float(rng.normal(0, 40)), reverseProfit=float(rng.normal(0, 50)),
                    netProfit=float(rng.normal(0, 40)), commission=0.0, swap=0.0,
                    amount=float(np.round(rng.uniform(0.05, 3.0), 2)),
                    openPrice=op, closePrice=op + float(rng.normal(0, 4)),
                    slPrice=op - float(rng.uniform(2, 18)) if hs else np.nan,
                    tpPrice=op + float(rng.uniform(2, 22)) if ht else np.nan,
                    side="BUY" if rng.random() < 0.5 else "SELL", currency="USD",
                    openTradeCrossPrice=1.0, closeTradeCrossPrice=1.0,
                    userGroupId=1, campaign=int(c), source_file=f"Campaign {c}.csv"))
    df = pd.DataFrame(rows).sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"],
        kind="mergesort").reset_index(drop=True)
    for col in ("openDateTime", "closeDateTime"):
        df[col] = pd.to_datetime(df[col], utc=True)
    df["trade_seq"] = df.groupby(["accountId", "campaign"]).cumcount()
    df["row_id"] = (df.accountId + "|" + df.campaign.astype(str) + "|"
                    + df.trade_seq.astype(str))
    return df


def make_bars(panel: pd.DataFrame) -> pd.DataFrame:
    """One-minute bars spanning the panel, with deterministic prices."""
    t0 = panel.openDateTime.min().floor("min") - pd.Timedelta(minutes=120)
    t1 = panel.closeDateTime.max().ceil("min") + pd.Timedelta(minutes=5)
    idx = pd.date_range(t0, t1, freq="1min", tz="UTC")
    rng = np.random.default_rng(7)
    close = 4500 + np.cumsum(rng.normal(0, 0.4, len(idx)))
    return pd.DataFrame({"t": idx, "Open": close, "High": close + 1.0,
                         "Low": close - 1.0, "Close": close})
