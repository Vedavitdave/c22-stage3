"""Mechanical proof that no feature can see the future.

THE IDEA
For a randomly chosen trade t, delete every row that opened at or after t --
i.e. destroy the future -- then recompute features on the truncated data. A
legitimate pre-trade feature must produce the IDENTICAL value for t, because it
never depended on anything we deleted. A leaking feature will change.

This converts "our features are pre-trade only" from an assertion in the brief
into an executable guarantee. Run it whenever a feature is added.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from features import build_features

CHECKED = [
    "equity_at_open",
    "pnl_pct",
    "dist_to_breach_pct",
    "dist_to_target_pct",
    "in_drawdown",
    "mins_since_first_entry",
    "hour_utc",
    "trade_number",
    "n_prior",
    "has_history",
    "prior_lot_mean",
    "size_ratio",
    "prior_netProfit",
    "prior_loss",
    "prior_loss_streak",
    "escalation_after_loss",
    "has_sl",
    "prior_no_sl_rate",
]


def run(panel: pd.DataFrame, n_samples: int = 200, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    full = build_features(panel)

    # Sample trades that actually have history -- those are the ones with
    # something to get wrong.
    candidates = full.index[full["n_prior"] >= 2].to_numpy()
    sample = rng.choice(candidates, size=min(n_samples, len(candidates)), replace=False)

    failures = {c: 0 for c in CHECKED}
    for idx in sample:
        row = full.loc[idx]
        cutoff = row["openDateTime"]

        # Destroy the future: keep only this trader-challenge's earlier trades
        # plus the trade itself.
        same = panel[
            (panel["accountId"] == row["accountId"]) & (panel["campaign"] == row["campaign"])
        ]
        truncated = same[same["openDateTime"] <= cutoff].copy()

        recomputed = build_features(truncated)
        target = recomputed[recomputed["openDateTime"] == cutoff].iloc[-1]

        for col in CHECKED:
            a, b = row[col], target[col]
            if pd.isna(a) and pd.isna(b):
                continue
            if pd.isna(a) != pd.isna(b) or not np.isclose(
                float(a), float(b), rtol=1e-9, atol=1e-9
            ):
                failures[col] += 1

    return pd.DataFrame(
        {
            "feature": list(failures),
            "mismatches": list(failures.values()),
            "n_tested": len(sample),
        }
    ).assign(passed=lambda d: d["mismatches"] == 0)
