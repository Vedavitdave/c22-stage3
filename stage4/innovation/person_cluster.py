#!/usr/bin/env python3
"""Person-clustered resampling. The identity-corrected replacement for account clustering.

WHY THIS MODULE EXISTS INSTEAD OF AN EDIT TO validate.py
--------------------------------------------------------
`stage4/code/validate.py::cluster_boot_statistic` resamples whole `accountId` values pooled
across campaigns. Under C22's confirmed ground truth that is wrong: an accountId is a seat,
so the resample treats several different people as one cluster and one person's several seats
as unrelated clusters. But validate.py is a LOCKED v1.3 artefact and must stay byte-identical,
so the correction lives here and the locked file is untouched.

WHICH DIRECTION THE OLD ERROR RAN
---------------------------------
Both ways at once, which is why it has to be measured rather than argued about:
  * a person who held 4 seats in one campaign was counted as 4 independent clusters, which
    UNDERSTATES uncertainty;
  * a seat reused by 18 different people across 18 campaigns was resampled as one cluster,
    which OVERSTATES it.
Every result therefore carries both numbers: person-clustered as primary, account-clustered
as a declared sensitivity, and the gap between them is reported rather than explained away.

UNMATCHED ROWS
--------------
A row with no confirmed person carries a campaign-scoped singleton id, so it forms its own
cluster. That is the conservative choice for identity and the anti-conservative one for
uncertainty; the share of such rows is reported alongside every interval that uses them.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

N_BOOT = 2000
SEED = 42
Z_ALPHA = 1.959963984540054      # two-sided 5%
Z_POWER = 0.8416212335729143     # 80% power


def stat_lot_weighted(rp: np.ndarray, am: np.ndarray) -> float:
    tot = am.sum()
    return float(rp.sum() / tot) if tot > 0 else float("nan")


def stat_equal_weighted(rp: np.ndarray, am: np.ndarray) -> float:
    ok = am > 0
    return float(np.mean(rp[ok] / am[ok])) if ok.any() else float("nan")


def cluster_boot(df: pd.DataFrame, fn, cluster_col: str, n_boot: int = N_BOOT,
                 seed: int = SEED, value_cols=("reverseProfit", "amount")):
    """Resample whole clusters with replacement. Returns (point, lo, hi, draws)."""
    d = df.dropna(subset=[c for c in value_cols if c in df.columns])
    if d[cluster_col].nunique() < 2:
        return float("nan"), float("nan"), float("nan"), np.array([])
    rp = d[value_cols[0]].to_numpy(float)
    am = d[value_cols[1]].to_numpy(float)
    codes, uniq = pd.factorize(d[cluster_col].to_numpy())
    groups = [np.where(codes == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    point = fn(rp, am)
    draws = np.empty(n_boot)
    draws[:] = np.nan
    for b in range(n_boot):
        pick = rng.integers(0, len(groups), size=len(groups))
        ix = np.concatenate([groups[j] for j in pick])
        draws[b] = fn(rp[ix], am[ix])
    good = draws[np.isfinite(draws)]
    if len(good) < 2:
        return point, float("nan"), float("nan"), good
    return point, float(np.percentile(good, 2.5)), float(np.percentile(good, 97.5)), good


def paired_diff_boot(df: pd.DataFrame, mask_a: np.ndarray, mask_b: np.ndarray,
                     cluster_col: str, n_boot: int = N_BOOT, seed: int = SEED):
    """Difference of two selection rules' lot-weighted results, resampling clusters WHOLE
    across both arms together so the two arms are never resampled independently."""
    rp = df["reverseProfit"].to_numpy(float)
    am = df["amount"].to_numpy(float)
    codes, uniq = pd.factorize(df[cluster_col].to_numpy())
    groups = [np.where(codes == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)

    def theta(m):
        a = am[m]
        return float(rp[m].sum() / a.sum()) if a.sum() > 0 else float("nan")

    point = theta(mask_a) - theta(mask_b)
    draws = np.empty(n_boot); draws[:] = np.nan
    for b in range(n_boot):
        pick = rng.integers(0, len(groups), size=len(groups))
        ix = np.concatenate([groups[j] for j in pick])
        a, bm = mask_a[ix], mask_b[ix]
        if am[ix][a].sum() > 0 and am[ix][bm].sum() > 0:
            draws[b] = (rp[ix][a].sum() / am[ix][a].sum()
                        - rp[ix][bm].sum() / am[ix][bm].sum())
    good = draws[np.isfinite(draws)]
    return point, float(np.percentile(good, 2.5)), float(np.percentile(good, 97.5)), good


def per_campaign(sel: pd.DataFrame, campaigns) -> pd.DataFrame:
    """One row per campaign in `campaigns`, INCLUDING campaigns the rule selected nothing in.

    The same discipline the locked v1.3 verdict enforces: a campaign with zero selection stays
    in the denominator with a NaN effect and counts as non-positive.
    """
    tot = sel["amount"].sum()
    rows = []
    for c in campaigns:
        g = sel[sel["campaign"] == c]
        lots = float(g["amount"].sum())
        rows.append(dict(
            campaign=int(c), n=int(len(g)),
            persons=int(g["person_id"].nunique()) if "person_id" in g else np.nan,
            accounts=int(g["account_key"].nunique()) if "account_key" in g else np.nan,
            lots=lots,
            effect_per_lot=float(g["reverseProfit"].sum() / lots) if lots > 0 else np.nan,
            contribution_per_lot=float(g["reverseProfit"].sum() / tot) if tot > 0 else np.nan))
    return pd.DataFrame(rows)


def sign_test(effects: pd.Series):
    from scipy.stats import binomtest
    e = effects.dropna()
    if len(e) == 0:
        return 0, 0, float("nan")
    k = int((e > 0).sum())
    return k, len(e), float(binomtest(k, len(e), 0.5, alternative="greater").pvalue)


def summarise(sel: pd.DataFrame, campaigns, n_all: int, cluster_col: str,
              n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    if len(sel) == 0 or sel[cluster_col].nunique() < 2:
        return dict(verdict="NON-ESTIMABLE", n=int(len(sel)), coverage=0.0,
                    note="zero or single-cluster selection: effect, CI and p are UNDEFINED, "
                         "not zero and not null")
    th, lo, hi, draws = cluster_boot(sel, stat_lot_weighted, cluster_col, n_boot, seed)
    eq, _, _, _ = cluster_boot(sel, stat_equal_weighted, cluster_col, n_boot, seed)
    se = float(np.std(draws, ddof=1))
    pc = per_campaign(sel, campaigns)
    k, n_est, p = sign_test(pc["effect_per_lot"])
    ranked = pc.dropna(subset=["contribution_per_lot"]).sort_values(
        "contribution_per_lot", ascending=False)
    top3 = [int(c) for c in ranked["campaign"].head(3)]
    kept = sel[~sel["campaign"].isin(top3)]
    d3 = (cluster_boot(kept, stat_lot_weighted, cluster_col, n_boot, seed)[0]
          if len(kept) and kept[cluster_col].nunique() >= 2 else float("nan"))
    top2 = float(ranked["contribution_per_lot"].head(2).sum())
    return dict(
        cluster=cluster_col, n=int(len(sel)),
        persons=int(sel["person_id"].nunique()) if "person_id" in sel else None,
        accounts=int(sel["account_key"].nunique()) if "account_key" in sel else None,
        clusters=int(sel[cluster_col].nunique()),
        lots=float(sel["amount"].sum()), coverage=float(len(sel) / n_all),
        lot_weighted_per_lot=th, ci=[lo, hi], se=se,
        mde_80pct=float((Z_ALPHA + Z_POWER) * se),
        equal_weighted_per_lot=eq,
        campaigns_positive=int(k), campaigns_estimable=int(n_est),
        campaigns_required=int(np.ceil(9 / 14 * len(campaigns))),
        sign_test_p=float(p), drop3_per_lot=float(d3), top3_campaigns=top3,
        share_top2=float(top2 / th) if np.isfinite(th) and th > 0 else None,
        unmatched_row_share=float((~sel["person_matched"]).mean())
        if "person_matched" in sel else None)
