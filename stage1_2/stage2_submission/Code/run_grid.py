"""Pre-registered primary grid (P1-P8) with Holm-Bonferroni control.

Primary statistic is the INTERACTION: per-lot fade value of a behaviour inside a
state minus the same behaviour outside it. Reported with a bootstrap CI and a
per-campaign sign test.
"""

import numpy as np, pandas as pd
from scipy.stats import binomtest
import validation as V

f = pd.read_parquet("output/feature_table.parquet")
f["pl"] = (f.reverseProfit / f.amount).replace([np.inf, -np.inf], np.nan)

# behaviours (current-trade observable where possible)
B = {
    "B1 sizing >=2.5x own mean": lambda d: d.size_ratio >= 2.5,
    "B2 no stop-loss": lambda d: d.has_sl == 0,
    "B3 fast re-entry <60s": lambda d: d.reentry_gap_s < 60,
    "B5 repeat entry in idea": lambda d: d.entries_in_idea >= 1,
}
# states
S = {
    "S1a prior loss": lambda d: d.prior_loss == 1,
    "S1b loss streak >=2": lambda d: d.prior_loss_streak >= 2,
    "S2a in drawdown": lambda d: d.in_drawdown == 1,
    "S2b near breach (<1%)": lambda d: d.dist_to_breach_pct < 0.01,
}
PRIMARY = [
    ("P1", "B1 sizing >=2.5x own mean", "S1a prior loss"),
    ("P2", "B1 sizing >=2.5x own mean", "S1b loss streak >=2"),
    ("P3", "B1 sizing >=2.5x own mean", "S2a in drawdown"),
    ("P4", "B1 sizing >=2.5x own mean", "S2b near breach (<1%)"),
    ("P5", "B2 no stop-loss", "S1a prior loss"),
    ("P6", "B2 no stop-loss", "S2b near breach (<1%)"),
    ("P7", "B3 fast re-entry <60s", "S1a prior loss"),
    ("P8", "B5 repeat entry in idea", "S2b near breach (<1%)"),
]

rows = []
for cell, bn, sn in PRIMARY:
    d = f[f.pl.notna() & f.prior_loss.notna()].copy()
    b, s = B[bn](d).fillna(False), S[sn](d).fillna(False)
    a_, c_ = d[b & s].pl.dropna(), d[b & ~s].pl.dropna()
    if len(a_) < 30 or len(c_) < 30:
        rows.append(
            dict(
                cell=cell,
                behaviour=bn,
                state=sn,
                n_in=len(a_),
                n_out=len(c_),
                note="insufficient",
            )
        )
        continue
    gap = a_.mean() - c_.mean()
    # bootstrap the DIFFERENCE
    rng = np.random.default_rng(42)
    A = a_.values
    C = c_.values
    bs = [
        A[rng.integers(0, len(A), len(A))].mean() - C[rng.integers(0, len(C), len(C))].mean()
        for _ in range(2000)
    ]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p_boot = 2 * min((np.array(bs) <= 0).mean(), (np.array(bs) >= 0).mean())
    # per-campaign sign test
    sg = []
    for camp, g in d.groupby("campaign"):
        gb, gs = B[bn](g).fillna(False), S[sn](g).fillna(False)
        x, y = g[gb & gs].pl.dropna(), g[gb & ~gs].pl.dropna()
        if len(x) >= 5 and len(y) >= 5:
            sg.append(x.mean() > y.mean())
    p_sign = binomtest(sum(sg), len(sg), 0.5).pvalue if len(sg) >= 10 else np.nan
    rows.append(
        dict(
            cell=cell,
            behaviour=bn,
            state=sn,
            n_in=len(a_),
            n_out=len(c_),
            in_state=a_.mean(),
            out_state=c_.mean(),
            gap=gap,
            ci_lo=lo,
            ci_hi=hi,
            p_boot=p_boot,
            sign=f"{sum(sg)}/{len(sg)}" if sg else "-",
            p_sign=p_sign,
        )
    )

r = pd.DataFrame(rows)
# Holm-Bonferroni across primaries
v = r.dropna(subset=["p_boot"]).sort_values("p_boot").reset_index()
m = len(v)
v["holm_crit"] = [0.05 / (m - i) for i in range(m)]
v["holm_pass"] = v.p_boot <= v.holm_crit
v.loc[~v.holm_pass.cummin().astype(bool), "holm_pass"] = False
r = r.merge(v[["cell", "holm_crit", "holm_pass"]], on="cell", how="left")

pd.set_option("display.width", 250)
print(
    "=== PRE-REGISTERED PRIMARY GRID (interaction = in-state minus out-of-state, $/lot) ===\n"
)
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
r.to_csv("output/primary_grid.csv", index=False)
print(
    "\nsurviving Holm-Bonferroni at alpha=0.05:",
    r.holm_pass.sum(),
    "of",
    r.p_boot.notna().sum(),
)
