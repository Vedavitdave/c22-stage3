"""WAVE 3 -- independent pre-registration. UNCONDITIONAL selectors (main effects),
because the class under test is hypothesised not to require conditioning.
Metric, CI method and sign test identical to Waves 1-2; comparator is the panel baseline.
"""

import numpy as np, pandas as pd
from scipy.stats import binomtest
import validation as V
from features_wave3 import add_wave3

f = add_wave3(pd.read_parquet("output/feature_table_w2.parquet"))
f["pl"] = (f.reverseProfit / f.amount).replace([np.inf, -np.inf], np.nan)
d = f[f.pl.notna()].copy()
base = d.pl.mean()
f.to_parquet("output/feature_table_w3.parquet", index=False)

CELLS = [
    ("X1", "adverse R:R (reward < risk)", lambda x: x.rr_adverse == 1),
    ("X2", "extreme R:R (reward < half risk)", lambda x: x.rr_extreme == 1),
    ("X3", "no plan (no SL, no TP)", lambda x: x.no_plan == 1),
    ("X4", "target but no protection", lambda x: x.tp_only == 1),
    ("X5", "protection but no target", lambda x: x.sl_only == 1),
    ("X6", "risk >= 1% of equity", lambda x: x.risk_gt_1pct == 1),
    ("X7", "stop widened >=1.5x own norm", lambda x: x.sl_widened == 1),
    ("X8", "round-number target", lambda x: x.tp_round == 1),
]

rng = np.random.default_rng(23)
rows = []
for code, nm, sel in CELLS:
    m = sel(d).fillna(False)
    s = d[m]
    pl = s.pl.dropna()
    if len(pl) < 50:
        rows.append(dict(cell=code, selector=nm, n=len(pl), note="insufficient"))
        continue
    rest = d[~m].pl.dropna().values
    A = pl.values
    bs = np.array(
        [
            A[rng.integers(0, len(A), len(A))].mean()
            - rest[rng.integers(0, len(rest), len(rest))].mean()
            for _ in range(2000)
        ]
    )
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p = 2 * min((bs <= 0).mean(), (bs >= 0).mean())
    sg = []
    for c, g in d.groupby("campaign"):
        gm = sel(g).fillna(False)
        x = g[gm].pl.dropna()
        y = g[~gm].pl.dropna()
        if len(x) >= 5 and len(y) >= 5:
            sg.append(x.mean() > y.mean())
    rows.append(
        dict(
            cell=code,
            selector=nm,
            n=len(pl),
            pct=100 * len(pl) / len(d),
            per_lot=A.mean(),
            vs_baseline=A.mean() - rest.mean(),
            ci_lo=lo,
            ci_hi=hi,
            p_boot=p,
            total_rp=s.reverseProfit.sum(),
            sign=f"{sum(sg)}/{len(sg)}",
            p_sign=binomtest(sum(sg), len(sg), 0.5).pvalue if len(sg) >= 10 else np.nan,
        )
    )

r = pd.DataFrame(rows)
v = r.dropna(subset=["p_boot"]).sort_values("p_boot").reset_index(drop=True)
m = len(v)
v["holm_crit"] = [0.05 / (m - i) for i in range(m)]
ok = True
ps = []
for i in range(m):
    ok = ok and (v.p_boot[i] <= v.holm_crit[i])
    ps.append(ok)
v["holm_pass"] = ps
r = r.merge(v[["cell", "holm_pass"]], on="cell", how="left")
pd.set_option("display.width", 250)
print(f"panel baseline per-lot: ${base:.2f}\n")
print("=== WAVE 3 GRID -- M5 PLAN QUALITY (unconditional) ===\n")
print(
    r[
        [
            "cell",
            "selector",
            "n",
            "pct",
            "per_lot",
            "vs_baseline",
            "ci_lo",
            "ci_hi",
            "p_boot",
            "total_rp",
            "sign",
            "p_sign",
            "holm_pass",
        ]
    ]
    .round(2)
    .to_string(index=False)
)
r.to_csv("output/wave3_grid.csv", index=False)
print(
    "\nsurviving Holm within Wave 3:",
    int(r.holm_pass.fillna(False).sum()),
    "of",
    r.p_boot.notna().sum(),
)
