"""F5 / P3 -- is the prior-outcome effect distinct from the equity-level effect?

A loss lowers equity, so S1a (prior outcome) and S2a (drawdown depth) are
correlated BY CONSTRUCTION. If the interaction is really about *being down*
rather than *having just lost*, the behavioural story changes substantially.
"""

import numpy as np, pandas as pd, numpy.linalg as la
from loader import load_panel
from features import build_features

f = build_features(load_panel())
f["pl"] = (f.reverseProfit / f.amount).replace([np.inf, -np.inf], np.nan)
d = f[f.size_ratio.notna() & f.pl.notna() & f.prior_loss.notna()].copy()
d["esc"] = (d.size_ratio >= 2.5).astype(int)
d["loss"] = (d.prior_loss == 1).astype(int)

print("=== how correlated are the two states? ===")
print(f"  corr(prior_loss, in_drawdown) = {d.loss.corr(d.in_drawdown):.3f}")
print(
    f"  P(in drawdown | prior loss) = {d[d.loss==1].in_drawdown.mean():.3f}"
    f" | P(in drawdown | prior win) = {d[d.loss==0].in_drawdown.mean():.3f}\n"
)

print("=== stratify by EQUITY, then test prior-outcome inside each stratum ===")
d["eq_q"] = pd.qcut(
    d.equity_at_open, 4, labels=["deep DD", "mild DD", "small gain", "large gain"]
)
print(
    f'  {"equity stratum":<16s}{"esc|LOSS":>11s}{"esc|WIN":>11s}{"gap":>10s}{"n_loss":>8s}{"n_win":>7s}'
)
gaps = []
for lvl, g in d.groupby("eq_q", observed=True):
    a = g[(g.esc == 1) & (g.loss == 1)].pl
    b = g[(g.esc == 1) & (g.loss == 0)].pl
    if len(a) > 25 and len(b) > 25:
        print(
            f"  {str(lvl):<16s}{a.mean():>11.2f}{b.mean():>11.2f}{a.mean()-b.mean():>10.2f}{len(a):>8d}{len(b):>7d}"
        )
        gaps.append(a.mean() - b.mean())
print(f"  -> gap positive in {sum(g>0 for g in gaps)}/{len(gaps)} equity strata\n")

print("=== converse: does EQUITY flip the sign, holding prior outcome fixed? ===")
print(f'  {"prior outcome":<16s}{"esc|inDD":>11s}{"esc|up":>11s}{"gap":>10s}')
for lv, g in d.groupby("loss"):
    a = g[(g.esc == 1) & (g.in_drawdown == 1)].pl
    b = g[(g.esc == 1) & (g.in_drawdown == 0)].pl
    if len(a) > 25 and len(b) > 25:
        print(
            f'  {"after LOSS" if lv==1 else "after WIN":<16s}{a.mean():>11.2f}{b.mean():>11.2f}{a.mean()-b.mean():>10.2f}'
        )

print("\n=== horse race: both states in one regression ===")


def ols(X, y):
    X = np.column_stack([np.ones(len(X)), X])
    b = la.lstsq(X, y, rcond=None)[0]
    r = y - X @ b
    s2 = r @ r / (len(y) - X.shape[1])
    se = np.sqrt(np.diag(s2 * la.pinv(X.T @ X)))
    return b, se


y = d.pl.values
X = np.column_stack([d.esc, d.loss, d.in_drawdown, d.esc * d.loss, d.esc * d.in_drawdown])
b, se = ols(X, y)
for i, nm in enumerate(
    ["intercept", "esc", "loss", "in_drawdown", "esc*loss", "esc*in_drawdown"]
):
    star = " ***" if abs(b[i] / se[i]) > 2 else ""
    print(f"  {nm:<18s}{b[i]:>9.2f}  SE {se[i]:6.2f}  t {b[i]/se[i]:6.2f}{star}")
