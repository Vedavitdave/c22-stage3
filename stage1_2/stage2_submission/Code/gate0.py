"""GATE 0 -- is the loss-response interaction behavioural, or market autocorrelation?"""

import numpy as np, pandas as pd
from scipy.stats import binomtest
from loader import load_panel
from features import build_features
from market_state import add_market_state
import validation as V

panel = load_panel()
f = add_market_state(build_features(panel))
f["pl"] = (f["reverseProfit"] / f["amount"]).replace([np.inf, -np.inf], np.nan)
d = f[
    f.size_ratio.notna() & f.pl.notna() & f.prior_loss.notna() & f.mkt_ret_15m.notna()
].copy()
d["esc"] = (d.size_ratio >= 2.5).astype(int)
d["loss"] = (d.prior_loss == 1).astype(int)
print(f"Gate 0 universe: {len(d):,} trades ({100*len(d)/len(f):.1f}% of panel)\n")

print("=== A. MECHANISM CHECK: does a prior loss predict market positioning? ===")
same_dir = (d.trade_dir == d.groupby(["accountId", "campaign"]).trade_dir.shift()).astype(
    float
)
d["same_dir_as_prior"] = np.where(d.n_prior > 0, same_dir, np.nan)
for nm, sub in [("after LOSS", d[d.loss == 1]), ("after WIN", d[d.loss == 0])]:
    print(
        f"  {nm:11s}  re-enters SAME direction: {100*sub.same_dir_as_prior.mean():5.1f}%"
        f" | positioned AGAINST 15m trend: {100*sub.against_trend.mean():5.1f}%"
    )
print("  -> if these differ sharply, 'prior loss' is partly a market-position variable\n")

print("=== B. STRATIFIED: does the interaction survive INSIDE market-state buckets? ===")
d["vol_q"] = pd.qcut(d.mkt_vol_15m, 3, labels=["lo vol", "mid vol", "hi vol"])
d["trend_q"] = pd.qcut(d.mkt_ret_15m, 3, labels=["down", "flat", "up"])
print(
    f'  {"stratum":<22s}{"esc|LOSS":>11s}{"esc|WIN":>11s}{"gap":>10s}{"n_loss":>8s}{"n_win":>7s}'
)
rows = []
for col in ["vol_q", "trend_q"]:
    for lvl, g in d.groupby(col, observed=True):
        a = g[(g.esc == 1) & (g.loss == 1)].pl
        b = g[(g.esc == 1) & (g.loss == 0)].pl
        if len(a) > 30 and len(b) > 30:
            print(
                f"  {str(lvl):<22s}{a.mean():>11.2f}{b.mean():>11.2f}{a.mean()-b.mean():>10.2f}{len(a):>8d}{len(b):>7d}"
            )
            rows.append(a.mean() - b.mean())
print(f"  -> gap positive in {sum(r>0 for r in rows)}/{len(rows)} strata\n")

print("=== C. ALSO CONTROL FOR TREND ALIGNMENT (the sharpest confound) ===")
print(
    f'  {"alignment":<22s}{"esc|LOSS":>11s}{"esc|WIN":>11s}{"gap":>10s}{"n_loss":>8s}{"n_win":>7s}'
)
for lvl, g in d.groupby("against_trend", observed=True):
    a = g[(g.esc == 1) & (g.loss == 1)].pl
    b = g[(g.esc == 1) & (g.loss == 0)].pl
    nm = "AGAINST trend" if lvl == 1 else "WITH trend"
    if len(a) > 20 and len(b) > 20:
        print(
            f"  {nm:<22s}{a.mean():>11.2f}{b.mean():>11.2f}{a.mean()-b.mean():>10.2f}{len(a):>8d}{len(b):>7d}"
        )

print("\n=== D. REGRESSION: interaction coefficient with vs without market controls ===")
import numpy.linalg as la


def ols(X, y):
    X = np.column_stack([np.ones(len(X)), X])
    b = la.lstsq(X, y, rcond=None)[0]
    r = y - X @ b
    s2 = r @ r / (len(y) - X.shape[1])
    se = np.sqrt(np.diag(s2 * la.pinv(X.T @ X)))
    return b, se


y = d.pl.values
base = np.column_stack([d.esc, d.loss, d.esc * d.loss])
ctrl = np.column_stack(
    [
        base,
        d.mkt_ret_15m,
        d.mkt_vol_15m.fillna(0),
        d.against_trend.fillna(0),
        d.mkt_ret_15m * d.trade_dir,
    ]
)
for nm, X in [("no controls    ", base), ("+ market state ", ctrl)]:
    b, se = ols(X, y)
    print(f"  {nm} esc*loss coef = {b[3]:8.2f}  SE {se[3]:6.2f}  t = {b[3]/se[3]:6.2f}")

print("\n=== E. PER-CAMPAIGN sign test, restricted to trades WITH the trend ===")
w = d[d.against_trend == 0]
ok = []
for c, g in w.groupby("campaign"):
    a = g[(g.esc == 1) & (g.loss == 1)].pl
    b = g[(g.esc == 1) & (g.loss == 0)].pl
    if len(a) >= 5 and len(b) >= 5:
        ok.append(a.mean() > b.mean())
if ok:
    print(
        f"  campaigns with positive gap: {sum(ok)}/{len(ok)}  p={binomtest(sum(ok),len(ok),0.5).pvalue:.4f}"
    )
