"""WAVE 2 -- independently pre-registered. Own Holm correction, not pooled with Wave 1.
Identical pipeline to run_grid.py: per-lot metric, bootstrap CI on the INTERACTION,
per-campaign sign test.
"""

import numpy as np, pandas as pd
from scipy.stats import binomtest

f = pd.read_parquet("output/feature_table_w2.parquet")
f["pl"] = (f.reverseProfit / f.amount).replace([np.inf, -np.inf], np.nan)
d = f[f.pl.notna()].copy()

CELLS = [
    (
        "W1",
        "sizing >=2.5x",
        lambda x: x.size_ratio >= 2.5,
        "LARGE prior loss (>=2x own norm)",
        lambda x: x.prior_loss_large == 1,
        lambda x: x.prior_loss_large == 0,
    ),
    (
        "W2",
        "sizing >=2.5x",
        lambda x: x.size_ratio >= 2.5,
        "prior loss was a STOP-OUT",
        lambda x: x.prior_stopout == 1,
        lambda x: x.prior_manual_loss == 1,
    ),
    (
        "W3",
        "direction reversal",
        lambda x: x.dir_flip == 1,
        "prior loss",
        lambda x: x.prior_loss == 1,
        lambda x: x.prior_loss == 0,
    ),
    (
        "W4",
        "no take-profit",
        lambda x: x.has_tp == 0,
        "prior loss",
        lambda x: x.prior_loss == 1,
        lambda x: x.prior_loss == 0,
    ),
    (
        "W5",
        "adverse risk:reward",
        lambda x: x.rr_adverse == 1,
        "prior loss",
        lambda x: x.prior_loss == 1,
        lambda x: x.prior_loss == 0,
    ),
    (
        "W6",
        "risk-of-ruin sizing",
        lambda x: x.risk_of_ruin == 1,
        "prior loss",
        lambda x: x.prior_loss == 1,
        lambda x: x.prior_loss == 0,
    ),
    (
        "W7",
        "no stop-loss",
        lambda x: x.has_sl == 0,
        "near +8% target (<2%)",
        lambda x: x.near_target == 1,
        lambda x: x.near_target == 0,
    ),
    (
        "W8",
        "sizing >=2.5x",
        lambda x: x.size_ratio >= 2.5,
        "late in challenge (>77min)",
        lambda x: x.late_in_challenge == 1,
        lambda x: x.late_in_challenge == 0,
    ),
]

rng = np.random.default_rng(11)
rows = []
for code, bn, bf, sn, sf_in, sf_out in CELLS:
    b = bf(d).fillna(False)
    si = sf_in(d).fillna(False)
    so = sf_out(d).fillna(False)
    A = d[b & si].pl.dropna().values
    C = d[b & so].pl.dropna().values
    if len(A) < 30 or len(C) < 30:
        rows.append(
            dict(
                cell=code,
                behaviour=bn,
                state=sn,
                n_in=len(A),
                n_out=len(C),
                note="insufficient",
            )
        )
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
        gi = sf_in(g).fillna(False)
        go = sf_out(g).fillna(False)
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
            sign=f"{sum(sg)}/{len(sg)}" if sg else "-",
            p_sign=binomtest(sum(sg), len(sg), 0.5).pvalue if len(sg) >= 10 else np.nan,
        )
    )

r = pd.DataFrame(rows)
v = r.dropna(subset=["p_boot"]).sort_values("p_boot").reset_index(drop=True)
m = len(v)
v["holm_crit"] = [0.05 / (m - i) for i in range(m)]
ok = True
passes = []
for i in range(m):
    ok = ok and (v.p_boot[i] <= v.holm_crit[i])
    passes.append(ok)
v["holm_pass"] = passes
r = r.merge(v[["cell", "holm_crit", "holm_pass"]], on="cell", how="left")
pd.set_option("display.width", 260)
print("=== WAVE 2 GRID (independent pre-registration; interaction in $/lot) ===\n")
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
            "holm_pass",
        ]
    ]
    .round(2)
    .to_string(index=False)
)
r.to_csv("output/wave2_grid.csv", index=False)
print(
    "\nsurviving Holm within Wave 2:",
    int(r.holm_pass.fillna(False).sum()),
    "of",
    r.p_boot.notna().sum(),
)
