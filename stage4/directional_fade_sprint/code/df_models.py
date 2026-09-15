#!/usr/bin/env python3
"""The two models, the walk-forward, and the person-clustered statistics.

THE CANDIDATE FAMILY IS CLOSED AT EXACTLY TWO: F1 and F2. No contingency model, no
alternative threshold, no extra configuration. Every constant below was written before any
result existed and is not tuned.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import HuberRegressor

N_BOOT, SEED = 2000, 42
INNER_PERCENTILE = 90.0
OUTER_MIN_CAMPAIGN = 43

F1_PARAMS = dict(epsilon=1.35, alpha=1.0, max_iter=1000)
F2_PARAMS = dict(loss="huber", n_estimators=100, learning_rate=0.05, max_depth=2,
                 min_samples_leaf=100, random_state=42)


# ---------------------------------------------------------------------------
# preprocessing, fitted on training campaigns ONLY
# ---------------------------------------------------------------------------

class Preproc:
    """Median imputation then standardisation. Fitted on train, applied unchanged."""

    def fit(self, X: pd.DataFrame):
        self.cols_ = list(X.columns)
        self.median_ = X.median(numeric_only=False)
        Z = X.fillna(self.median_)
        self.mean_ = Z.mean()
        self.scale_ = Z.std(ddof=0).replace(0, 1.0).fillna(1.0)
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        if list(X.columns) != self.cols_:
            raise AssertionError("PREPROC: column order changed between fit and transform")
        Z = X.fillna(self.median_)
        Z = (Z - self.mean_) / self.scale_
        return Z.to_numpy(float)


def fit_f1(X: pd.DataFrame, y: np.ndarray, w: np.ndarray):
    pp = Preproc().fit(X)
    m = HuberRegressor(**F1_PARAMS)
    m.fit(pp.transform(X), y, sample_weight=w)
    return pp, m


def fit_f2(X: pd.DataFrame, y: np.ndarray, w: np.ndarray):
    pp = Preproc().fit(X)
    m = GradientBoostingRegressor(**F2_PARAMS)
    m.fit(pp.transform(X), y, sample_weight=w)
    return pp, m


FITTERS = {"F1": fit_f1, "F2": fit_f2}


# ---------------------------------------------------------------------------
# walk-forward
# ---------------------------------------------------------------------------

def inner_pass(build, campaigns, features: list, fitter, cache_dir=None, tag="",
               progress=None) -> pd.DataFrame:
    """ONE expanding inner pass: for each campaign k, predict k from campaigns < k.

    PERFORMANCE REPAIR, mathematically identical to the per-outer-fold nested loop the
    protocol describes. For outer campaign c, "inner walk-forward predictions within the
    outer training campaigns" are exactly the rows of this pass with campaign < c, because
    each row's prediction was already fitted on campaigns strictly earlier than its own.
    Recomputing that pass inside every outer fold reproduces identical numbers at O(n^2)
    fits instead of O(n); the nested version did not finish. No definition changes, and no
    result existed when this was written.
    """
    import pathlib as _pl
    cs = sorted(campaigns)
    out = []
    for i in range(2, len(cs)):
        c = cs[i]
        ck = (_pl.Path(cache_dir) / f"inner_{tag}_{c}.pkl") if cache_dir else None
        if ck is not None and ck.exists():
            out.append(pd.read_pickle(ck))
            continue
        inner = build(cs[:i])
        tr = inner[inner["campaign"].isin(cs[:i])]
        te = inner[inner["campaign"] == c]
        if len(tr) < 200 or len(te) == 0:
            continue
        pp, m = fitter(tr[features], tr["target"].to_numpy(float),
                       tr["amount"].to_numpy(float))
        block = pd.DataFrame({"campaign": c,
                              "pred": m.predict(pp.transform(te[features]))},
                             index=te.index)
        if ck is not None:
            pd.to_pickle(block, ck)
        if progress:
            progress(f"    inner fold {c}: {len(block):,} rows")
        out.append(block)
    return pd.concat(out) if out else pd.DataFrame(columns=["campaign", "pred"])


def threshold_from_inner(inner_preds: pd.DataFrame, train_campaigns) -> float | None:
    """90th percentile of the inner out-of-sample predictions belonging to the training era."""
    sub = inner_preds[inner_preds["campaign"].isin(list(train_campaigns))]
    if len(sub) < 100:
        return None
    return float(np.percentile(sub["pred"].to_numpy(float), INNER_PERCENTILE))


def _legacy_inner_threshold(build, features: list, train_campaigns: list,
                            fitter) -> float | None:
    """90th percentile of INNER walk-forward out-of-sample predictions.

    The threshold is a property of the training era alone. The scored campaign's outcomes
    and its score distribution never touch its own cutoff.
    """
    cs = sorted(train_campaigns)
    if len(cs) < 3:
        return None
    preds = []
    for i in range(2, len(cs)):
        c = cs[i]
        inner = build(cs[:i])                 # habits fitted on the inner window only
        tr = inner[inner["campaign"].isin(cs[:i])]
        te = inner[inner["campaign"] == c]
        if len(tr) < 200 or len(te) == 0:
            continue
        pp, m = fitter(tr[features], tr["target"].to_numpy(float),
                       tr["amount"].to_numpy(float))
        preds.append(m.predict(pp.transform(te[features])))
    if not preds:
        return None
    allp = np.concatenate(preds)
    return float(np.percentile(allp, INNER_PERCENTILE)) if len(allp) >= 100 else None


def walk_forward(build, campaigns, features: list, name: str,
                 progress=None, cache_dir=None) -> pd.DataFrame:
    """Expanding walk-forward. `build(train_campaigns)` returns the matrix with the four
    habit columns fitted on exactly those campaigns, so nothing later ever informs a fold."""
    fitter = FITTERS[name]
    campaigns = sorted(campaigns)
    outer = [c for c in campaigns if c >= OUTER_MIN_CAMPAIGN]
    if progress:
        progress(f"  {name}: one expanding inner pass over {len(campaigns)} campaigns")
    inner_preds = inner_pass(build, campaigns, features, fitter,
                             cache_dir=cache_dir, tag=name, progress=progress)
    if progress:
        progress(f"  {name}: inner pass done, {len(inner_preds):,} out-of-sample rows")
    rows = []
    for c in outer:
        train_cs = [x for x in campaigns if x < c]
        frame = build(train_cs)
        tr = frame[frame["campaign"].isin(train_cs)]
        te = frame[frame["campaign"] == c]
        if len(tr) < 500 or len(te) == 0:
            rows.append(pd.DataFrame({"campaign": c, "available": False}, index=te.index))
            continue
        thr = threshold_from_inner(inner_preds, train_cs)
        if thr is None:
            rows.append(pd.DataFrame({"campaign": c, "available": False}, index=te.index))
            continue
        pp, m = fitter(tr[features], tr["target"].to_numpy(float),
                       tr["amount"].to_numpy(float))
        pred = m.predict(pp.transform(te[features]))
        sel = (pred > thr) & (pred > 0.0)
        if progress:
            progress(f"    campaign {c}: threshold {thr:+.4f}, selected {int(sel.sum())}")
        rows.append(pd.DataFrame({"campaign": c, "available": True, "pred": pred,
                                  "threshold": thr, "selected": sel}, index=te.index))
    out = pd.concat(rows) if rows else pd.DataFrame()
    for c in ("pred", "threshold"):
        if c not in out:
            out[c] = np.nan
    if "selected" not in out:
        out["selected"] = False
    out["selected"] = out["selected"].fillna(False).astype(bool)
    return out


# ---------------------------------------------------------------------------
# person-clustered statistics
# ---------------------------------------------------------------------------

def _lot_weighted(rp: np.ndarray, amt: np.ndarray) -> float:
    s = amt.sum()
    return float(rp.sum() / s) if s > 0 else np.nan


def cluster_boot(rp: np.ndarray, amt: np.ndarray, clusters: np.ndarray,
                 n_boot=N_BOOT, seed=SEED, equal_weight=False) -> dict:
    """Percentile bootstrap resampling WHOLE clusters. Null-centred two-sided p."""
    point = float(np.mean(rp / amt)) if equal_weight else _lot_weighted(rp, amt)
    uniq, inv = np.unique(clusters, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    sorted_inv = inv[order]
    starts = np.searchsorted(sorted_inv, np.arange(len(uniq)))
    ends = np.searchsorted(sorted_inv, np.arange(len(uniq)), side="right")
    idx_by_cluster = [order[s:e] for s, e in zip(starts, ends)]
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(uniq), len(uniq))
        ix = np.concatenate([idx_by_cluster[p] for p in pick])
        stats[b] = (float(np.mean(rp[ix] / amt[ix])) if equal_weight
                    else _lot_weighted(rp[ix], amt[ix]))
    lo, hi = np.percentile(stats, [2.5, 97.5])
    centred = stats - np.mean(stats)
    p = float((np.abs(centred) >= abs(point)).mean())
    se = float(np.std(stats, ddof=1))
    return {"point": point, "ci": [float(lo), float(hi)], "p_value": p,
            "se": se, "n_clusters": int(len(uniq)),
            "mde_80": float((1.959963985 + 0.8416212336) * se)}


def paired_diff_boot(rp_a, amt_a, cl_a, rp_b, amt_b, cl_b, n_boot=N_BOOT, seed=SEED) -> dict:
    """Difference of two lot-weighted estimands, resampling the SAME clusters for both."""
    uniq = np.unique(np.concatenate([cl_a, cl_b]))
    pos = {c: i for i, c in enumerate(uniq)}
    ia = [[] for _ in uniq]
    ib = [[] for _ in uniq]
    for i, c in enumerate(cl_a):
        ia[pos[c]].append(i)
    for i, c in enumerate(cl_b):
        ib[pos[c]].append(i)
    ia = [np.array(x, dtype=int) for x in ia]
    ib = [np.array(x, dtype=int) for x in ib]
    point = _lot_weighted(rp_a, amt_a) - _lot_weighted(rp_b, amt_b)
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(uniq), len(uniq))
        xa = np.concatenate([ia[p] for p in pick]) if len(uniq) else np.array([], int)
        xb = np.concatenate([ib[p] for p in pick]) if len(uniq) else np.array([], int)
        a = _lot_weighted(rp_a[xa], amt_a[xa]) if len(xa) else np.nan
        bb = _lot_weighted(rp_b[xb], amt_b[xb]) if len(xb) else np.nan
        stats[b] = a - bb
    stats = stats[np.isfinite(stats)]
    lo, hi = np.percentile(stats, [2.5, 97.5])
    centred = stats - np.mean(stats)
    return {"difference": float(point), "ci": [float(lo), float(hi)],
            "p_value": float((np.abs(centred) >= abs(point)).mean())}


def holm(pvals: dict) -> dict:
    """Holm-Bonferroni across exactly the two candidates."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    n, out, running = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        adj = min(1.0, (n - i) * p)
        running = max(running, adj)
        out[k] = running
    return out
