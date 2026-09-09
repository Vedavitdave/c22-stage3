"""Temporal holdout: discover on campaigns 33-49, confirm on 50-66.

The primary grid used all 34 campaigns. This is the honest out-of-sample test the
Stage 2 brief demands: the LATE half was never used to identify these cells.
"""

import numpy as np, pandas as pd
from scipy.stats import binomtest

f = pd.read_parquet("output/feature_table.parquet")
f["pl"] = (f.reverseProfit / f.amount).replace([np.inf, -np.inf], np.nan)
d = f[f.pl.notna() & f.prior_loss.notna()].copy()

CELLS = {
    "P1 sizing>=2.5x | prior loss": (
        lambda x: x.size_ratio >= 2.5,
        lambda x: x.prior_loss == 1,
    ),
    "P5 no stop-loss  | prior loss": (lambda x: x.has_sl == 0, lambda x: x.prior_loss == 1),
    "P7 re-entry<60s  | prior loss": (
        lambda x: x.reentry_gap_s < 60,
        lambda x: x.prior_loss == 1,
    ),
}
rng = np.random.default_rng(7)
print(
    f'{"cell":<32s}{"half":<8s}{"in":>9s}{"out":>9s}{"gap":>9s}{"95% CI":>22s}{"campaigns":>11s}'
)
for nm, (bf, sf) in CELLS.items():
    for half, mask in [("EARLY", d.campaign <= 49), ("LATE", d.campaign >= 50)]:
        g = d[mask]
        b, s = bf(g).fillna(False), sf(g).fillna(False)
        A, C = g[b & s].pl.dropna().values, g[b & ~s].pl.dropna().values
        if len(A) < 30 or len(C) < 30:
            continue
        bs = [
            A[rng.integers(0, len(A), len(A))].mean()
            - C[rng.integers(0, len(C), len(C))].mean()
            for _ in range(2000)
        ]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        sg = []
        for c, gg in g.groupby("campaign"):
            gb, gs = bf(gg).fillna(False), sf(gg).fillna(False)
            x, y = gg[gb & gs].pl.dropna(), gg[gb & ~gs].pl.dropna()
            if len(x) >= 5 and len(y) >= 5:
                sg.append(x.mean() > y.mean())
        print(
            f'{nm if half=="EARLY" else "":<32s}{half:<8s}{A.mean():>9.2f}{C.mean():>9.2f}'
            f'{A.mean()-C.mean():>9.2f}{f"[{lo:.1f}, {hi:.1f}]":>22s}{f"{sum(sg)}/{len(sg)}":>11s}'
        )
    print()

print("=== DEPLOYABLE VIEW: fading only P1-selected trades, by half ===")
for half, mask in [("EARLY 33-49", d.campaign <= 49), ("LATE 50-66", d.campaign >= 50)]:
    g = d[mask]
    sel = g[(g.size_ratio >= 2.5) & (g.prior_loss == 1)]
    print(
        f"  {half:<12s} selected {len(sel):5,d} of {len(g):6,d} trades ({100*len(sel)/len(g):4.1f}%)"
        f"  total reverseProfit ${sel.reverseProfit.sum():>9,.0f}   vs fade-all ${g.reverseProfit.sum():>10,.0f}"
    )

# --- persist the out-of-sample evidence ---------------------------------
rows = []
for nm, (bf, sf) in CELLS.items():
    for half, mask in [("EARLY 33-49", d.campaign <= 49), ("LATE 50-66", d.campaign >= 50)]:
        g = d[mask]
        b, s = bf(g).fillna(False), sf(g).fillna(False)
        A, C = g[b & s].pl.dropna().values, g[b & ~s].pl.dropna().values
        if len(A) < 30 or len(C) < 30:
            continue
        bs = [
            A[rng.integers(0, len(A), len(A))].mean()
            - C[rng.integers(0, len(C), len(C))].mean()
            for _ in range(2000)
        ]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        sg = []
        for c, gg in g.groupby("campaign"):
            gb, gs = bf(gg).fillna(False), sf(gg).fillna(False)
            x, y = gg[gb & gs].pl.dropna(), gg[gb & ~gs].pl.dropna()
            if len(x) >= 5 and len(y) >= 5:
                sg.append(x.mean() > y.mean())
        sel = g[b & s]
        rows.append(
            dict(
                cell=nm,
                half=half,
                n_in=len(A),
                n_out=len(C),
                per_lot_in_state=A.mean(),
                per_lot_out_state=C.mean(),
                gap=A.mean() - C.mean(),
                ci_lo=lo,
                ci_hi=hi,
                campaigns_positive=f"{sum(sg)}/{len(sg)}",
                trades_selected=len(sel),
                total_reverseProfit=sel.reverseProfit.sum(),
                fade_all_reverseProfit=g.reverseProfit.sum(),
            )
        )
pd.DataFrame(rows).round(2).to_csv("output/holdout_out_of_sample.csv", index=False)
print("-> output/holdout_out_of_sample.csv written")
