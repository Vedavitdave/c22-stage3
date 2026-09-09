"""WAVE 4 -- final, independently pre-registered. ONE question:

    Are the two classes orthogonal?

If plan-quality markers are structural (a bad plan is bad in every circumstance),
their fade-value should NOT vary with the trader's state. A null here is the
CONFIRMING result -- it establishes the two classes are independent and can be
combined additively. A significant interaction would mean the classes are entangled
and the two-class framework needs revision.
"""

import numpy as np, pandas as pd, numpy.linalg as la
from scipy.stats import binomtest

f = pd.read_parquet("output/feature_table_w3.parquet")
f["pl"] = (f.reverseProfit / f.amount).replace([np.inf, -np.inf], np.nan)
d = f[f.pl.notna()].copy()

CELLS = [
    (
        "Y1",
        "risk >= 1% of equity",
        lambda x: x.risk_gt_1pct == 1,
        "prior loss",
        lambda x: x.prior_loss == 1,
        lambda x: x.prior_loss == 0,
    ),
    (
        "Y2",
        "risk >= 1% of equity",
        lambda x: x.risk_gt_1pct == 1,
        "in drawdown",
        lambda x: x.in_drawdown == 1,
        lambda x: x.in_drawdown == 0,
    ),
    (
        "Y3",
        "adverse R:R",
        lambda x: x.rr_adverse == 1,
        "in drawdown",
        lambda x: x.in_drawdown == 1,
        lambda x: x.in_drawdown == 0,
    ),
    (
        "Y4",
        "stop widened >=1.5x",
        lambda x: x.sl_widened == 1,
        "prior loss",
        lambda x: x.prior_loss == 1,
        lambda x: x.prior_loss == 0,
    ),
]

rng = np.random.default_rng(31)
rows = []
for code, bn, bf, sn, si, so in CELLS:
    b = bf(d).fillna(False)
    i = si(d).fillna(False)
    o = so(d).fillna(False)
    A = d[b & i].pl.dropna().values
    C = d[b & o].pl.dropna().values
    if len(A) < 30 or len(C) < 30:
        continue
    bs = np.array(
        [
            A[rng.integers(0, len(A), len(A))].mean()
            - C[rng.integers(0, len(C), len(C))].mean()
            for _ in range(2000)
        ]
    )
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p = 2 * min((bs <= 0).mean(), (bs >= 0).mean())
    sg = []
    for c, g in d.groupby("campaign"):
        gb = bf(g).fillna(False)
        gi = si(g).fillna(False)
        go = so(g).fillna(False)
        x, y = g[gb & gi].pl.dropna(), g[gb & go].pl.dropna()
        if len(x) >= 5 and len(y) >= 5:
            sg.append(x.mean() > y.mean())
    rows.append(
        dict(
            cell=code,
            behaviour=bn,
            state=sn,
            n_in=len(A),
            n_out=len(C),
            in_state=A.mean(),
            out_state=C.mean(),
            gap=A.mean() - C.mean(),
            ci_lo=lo,
            ci_hi=hi,
            p_boot=p,
            sign=f"{sum(sg)}/{len(sg)}",
            p_sign=binomtest(sum(sg), len(sg), 0.5).pvalue if len(sg) >= 10 else np.nan,
            orthogonal=bool(lo < 0 < hi),
        )
    )
r = pd.DataFrame(rows)
v = r.sort_values("p_boot").reset_index(drop=True)
m = len(v)
v["holm_crit"] = [0.05 / (m - i) for i in range(m)]
ok = True
ps = []
for i in range(m):
    ok = ok and (v.p_boot[i] <= v.holm_crit[i])
    ps.append(ok)
v["holm_pass"] = ps
r = r.merge(v[["cell", "holm_pass"]], on="cell", how="left")
pd.set_option("display.width", 240)
print("=== WAVE 4 -- ORTHOGONALITY TEST (null = classes are independent) ===\n")
print(
    r[
        [
            "cell",
            "behaviour",
            "state",
            "n_in",
            "n_out",
            "in_state",
            "out_state",
            "gap",
            "ci_lo",
            "ci_hi",
            "p_boot",
            "sign",
            "p_sign",
            "orthogonal",
        ]
    ]
    .round(2)
    .to_string(index=False)
)
r.to_csv("output/wave4_grid.csv", index=False)
print(f"\ncells showing NO state dependence (orthogonal): {int(r.orthogonal.sum())}/{len(r)}")

print("\n=== ADDITIVITY: is combining the classes additive or redundant? ===")
plan = (d.rr_adverse.eq(1) | d.risk_gt_1pct.eq(1) | d.sl_widened.eq(1)).fillna(False)
state = (
    ((d.size_ratio >= 2.5) | (d.has_sl == 0) | (d.has_tp == 0)) & (d.prior_loss == 1)
).fillna(False)
for lbl, m_ in [
    ("plan only     ", plan & ~state),
    ("state only    ", state & ~plan),
    ("BOTH          ", plan & state),
    ("neither       ", ~plan & ~state),
]:
    s = d[m_]
    if len(s) > 50:
        print(
            f"   {lbl} n={len(s):6,d}  per-lot ${s.pl.mean():7.2f}  total ${s.reverseProfit.sum():>9,.0f}"
        )


def ols(X, y):
    X = np.column_stack([np.ones(len(X)), X])
    b = la.lstsq(X, y, rcond=None)[0]
    r_ = y - X @ b
    s2 = r_ @ r_ / (len(y) - X.shape[1])
    return b, np.sqrt(np.diag(s2 * la.pinv(X.T @ X)))


b, se = ols(
    np.column_stack([plan.astype(float), state.astype(float), (plan & state).astype(float)]),
    d.pl.values,
)
for nm, bb, ss in zip(["intercept", "plan", "state", "plan*state"], b, se):
    print(f"   {nm:<12s}{bb:>9.2f}  t {bb/ss:6.2f}{'  ***' if abs(bb/ss)>2 else ''}")
