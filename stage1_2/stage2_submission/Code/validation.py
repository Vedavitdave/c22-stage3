"""Walk-forward validation in reverseProfit-per-lot, with bootstrap CIs.

WHY PER LOT
Total dollars rewards size, not skill: a weak signal on large positions beats a
strong signal on small ones. Dividing by `amount` makes the metric size-neutral.
Note reverseProfit/amount = -profit/amount - 7, so the per-lot figure is already
net of C22's $7/lot cost, exactly as the Stage 2 brief requires.

WHY WALK-FORWARD, NEVER RANDOM
A random split lets campaign 60 inform a prediction tested on campaign 40 --
training on the future. We only ever fit on campaigns strictly earlier than the
one we test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import COST_PER_LOT, MIN_TRAIN_CAMPAIGNS, N_BOOTSTRAP, RANDOM_SEED


def per_lot(df: pd.DataFrame) -> pd.Series:
    """reverseProfit per lot for each trade (already net of the $7/lot cost)."""
    return df["reverseProfit"] / df["amount"]


def bootstrap_mean_ci(values: np.ndarray, n_boot: int = N_BOOTSTRAP, seed: int = RANDOM_SEED):
    """Percentile bootstrap CI for a mean.

    We bootstrap rather than use a t-interval because per-lot fade value is
    heavy-tailed and we do not want to lean on a normality assumption.
    """
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) < 2:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), (n_boot, len(values)))
    means = values[idx].mean(axis=1)
    return values.mean(), *np.percentile(means, [2.5, 97.5])


def evaluate_selector(df: pd.DataFrame, mask: pd.Series, label: str) -> dict:
    """Score a subset of trades as a fading strategy."""
    sel = df.loc[mask.fillna(False)]
    if len(sel) == 0:
        return {"strategy": label, "n_trades": 0}
    pl = per_lot(sel).replace([np.inf, -np.inf], np.nan).dropna()
    mean, lo, hi = bootstrap_mean_ci(pl.values)
    return {
        "strategy": label,
        "n_trades": len(sel),
        "pct_of_universe": 100 * len(sel) / len(df),
        "total_reverseProfit": sel["reverseProfit"].sum(),
        "per_lot_mean": mean,
        "per_lot_ci_lo": lo,
        "per_lot_ci_hi": hi,
        "beats_zero": bool(lo > 0),
    }


def walk_forward_fixed_rule(df: pd.DataFrame, rule_fn, label: str) -> pd.DataFrame:
    """Apply a ZERO-PARAMETER rule campaign by campaign.

    Nothing is fitted, so every campaign is genuinely out-of-sample. This is the
    strongest evidence available: the rulebook supplied the threshold, not us.
    """
    rows = []
    for campaign in sorted(df["campaign"].unique()):
        test = df[df["campaign"] == campaign]
        mask = rule_fn(test)
        res = evaluate_selector(test, mask, label)
        res["campaign"] = campaign
        base = evaluate_selector(test, pd.Series(True, index=test.index), "fade_all")
        res["baseline_per_lot"] = base["per_lot_mean"]
        res["edge_vs_baseline"] = res.get("per_lot_mean", np.nan) - base["per_lot_mean"]
        rows.append(res)
    return pd.DataFrame(rows)


def walk_forward_fitted_threshold(
    df: pd.DataFrame, feature: str, grid: np.ndarray, condition=None
) -> pd.DataFrame:
    """Fit a threshold on all EARLIER campaigns, test on the next one.

    Expanding window: train on campaigns[:i], test on campaigns[i]. The threshold
    is chosen to maximise mean per-lot fade value on the training campaigns only.
    """
    campaigns = sorted(df["campaign"].unique())
    rows = []
    for i in range(MIN_TRAIN_CAMPAIGNS, len(campaigns)):
        train = df[df["campaign"].isin(campaigns[:i])]
        test = df[df["campaign"] == campaigns[i]]

        best_t, best_score = np.nan, -np.inf
        for t in grid:
            m = train[feature] >= t
            if condition is not None:
                m = m & condition(train)
            sub = train.loc[m.fillna(False)]
            if len(sub) < 30:  # refuse to fit a threshold on a handful of trades
                continue
            score = per_lot(sub).replace([np.inf, -np.inf], np.nan).mean()
            if score > best_score:
                best_t, best_score = t, score

        if not np.isfinite(best_t):
            continue
        m = test[feature] >= best_t
        if condition is not None:
            m = m & condition(test)
        res = evaluate_selector(test, m, f"{feature}>={best_t:.2f}")
        res.update(campaign=campaigns[i], threshold=best_t, train_score=best_score)
        base = evaluate_selector(test, pd.Series(True, index=test.index), "fade_all")
        res["baseline_per_lot"] = base["per_lot_mean"]
        res["edge_vs_baseline"] = res.get("per_lot_mean", np.nan) - base["per_lot_mean"]
        rows.append(res)
    return pd.DataFrame(rows)


def summarise(folds: pd.DataFrame, label: str) -> dict:
    """Pool the out-of-sample folds into one headline result with a CI."""
    folds = folds[folds["n_trades"] > 0]
    edges = folds["edge_vs_baseline"].dropna().values
    mean, lo, hi = bootstrap_mean_ci(edges)
    return {
        "strategy": label,
        "n_folds": len(folds),
        "trades_selected": int(folds["n_trades"].sum()),
        "total_reverseProfit": folds["total_reverseProfit"].sum(),
        "mean_edge_per_lot": mean,
        "edge_ci_lo": lo,
        "edge_ci_hi": hi,
        "significant": bool(lo > 0),
    }
