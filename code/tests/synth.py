"""Deterministic synthetic panel for the test suite. Never touches real C22 data."""
import numpy as np
import pandas as pd


def make_panel(seed: int = 0, n_accounts: int = 8) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = np.datetime64("2026-01-01T00:00:00")
    rows = []
    for a in range(n_accounts):
        for c in sorted(rng.choice(range(33, 67), size=5, replace=False)):
            for j in range(int(rng.integers(4, 12))):
                o = base + np.timedelta64(int((c - 33) * 1440 + j * 37), "m")
                cl = o + np.timedelta64(int(rng.integers(1, 25)), "m")
                op = 4500 + float(rng.normal(0, 40))
                hs, ht = rng.random() < 0.6, rng.random() < 0.55
                rows.append(dict(
                    accountId=f"ACC{a:03d}", campaign=int(c), openDateTime=o,
                    closeDateTime=cl, openPrice=op, closePrice=op + float(rng.normal(0, 4)),
                    slPrice=op - float(rng.uniform(2, 18)) if hs else np.nan,
                    tpPrice=op + float(rng.uniform(2, 22)) if ht else np.nan,
                    amount=float(np.round(rng.uniform(0.1, 3.0), 2)),
                    side="BUY" if rng.random() < 0.5 else "SELL",
                    profit=float(rng.normal(0, 40)), netProfit=float(rng.normal(0, 40)),
                    commission=0.0, swap=0.0, reverseProfit=float(rng.normal(0, 50))))
    df = pd.DataFrame(rows).sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"],
        kind="mergesort").reset_index(drop=True)
    for col in ("openDateTime", "closeDateTime"):
        df[col] = pd.to_datetime(df[col], utc=True)
    df["trade_seq"] = df.groupby(["accountId", "campaign"]).cumcount()
    df["row_id"] = (df.accountId + "|" + df.campaign.astype(str) + "|"
                    + df.trade_seq.astype(str))
    return df
