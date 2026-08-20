"""Synthetic smoke test for s3core — NOT the real validation. Fabricated data only."""
import numpy as np, pandas as pd
import s3core as S

rng = np.random.default_rng(0)

def make_panel():
    rows = []
    base = np.datetime64("2026-01-01T00:00:00")
    accounts = [f"A{i:03d}" for i in range(12)]
    campaigns = list(range(33, 67))          # spans train (<=52) and eval (53-66)
    for a in accounts:
        # each account enters a random subset of campaigns
        for c in rng.choice(campaigns, size=rng.integers(4, 12), replace=False):
            n = int(rng.integers(3, 15))
            t = base + np.timedelta64(int((c - 33) * 24), "h")
            for j in range(n):
                open_dt = t + np.timedelta64(int(j * 40 + rng.integers(0, 20)), "m")
                dur = int(rng.integers(1, 30))
                close_dt = open_dt + np.timedelta64(dur, "m")
                op = 4500 + rng.normal(0, 50)
                has_sl = rng.random() < 0.6
                has_tp = rng.random() < 0.55
                sl = op - rng.uniform(2, 20) if has_sl else np.nan
                tp = op + rng.uniform(2, 25) if has_tp else np.nan
                amt = float(np.round(rng.uniform(0.1, 3.0), 2))
                net = float(rng.normal(0, 50))
                rev = -net - amt * 7
                rows.append(dict(accountId=a, campaign=int(c), openDateTime=open_dt,
                                 closeDateTime=close_dt, openPrice=op, closePrice=op + rng.normal(0, 5),
                                 slPrice=sl, tpPrice=tp, amount=amt, side="BUY" if rng.random() < .5 else "SELL",
                                 profit=net, netProfit=net, commission=amt * 7, swap=0.0,
                                 reverseProfit=rev))
    df = pd.DataFrame(rows)
    df = df.sort_values(["accountId", "campaign", "openDateTime", "closeDateTime"]).reset_index(drop=True)
    return df

panel = S.add_history_labels(make_panel())
panel["is_train"] = panel["campaign"] <= S.TRAIN_MAX_CAMPAIGN
panel["is_eval"]  = panel["campaign"].isin(S.EVAL_CAMPAIGNS)
train = panel[panel["is_train"]]
print(f"panel={len(panel)} train={len(train)} eval={int(panel.is_eval.sum())} accts={panel.accountId.nunique()}")

# --- ungated: fit on <=52 ----------------------------------------------------
cohort = S.fit_cohort(train)
print("cohort:", {k: round(v, 3) for k, v in cohort.items()})
train_pred = S.predict_all(train, train, cohort, mmap=None)
mmap = S.fit_state_multiplier(train_pred, train, min_support=1)   # min_support=1 for tiny data
train_pred["m_hat"] = [S.apply_state_multiplier(mmap, pl, dd, tn)
                       for pl, dd, tn in zip(train_pred.prior_loss, train_pred.in_drawdown, train_pred.trade_number)]
train_masks = S.build_masks(train_pred)
print("train mask counts:", {c: int(train_masks[c].sum()) for c in train_masks.columns})

# --- leakage self-tests (the whole point) ------------------------------------
trunc = S.stage3_truncation_test(train, cohort, mmap, n_samples=60)
self  = S.stage3_selfrow_test(train, cohort, mmap, n_samples=60)
print("TRUNCATION:", trunc)
print("SELF-ROW  :", self)
assert trunc["passed"], "truncation leakage!"
assert self["passed"], "self-row leakage!"

# --- gated: predict eval from full history, coverage + MDE, then score -------
ev = panel[panel["is_eval"]]
eval_pred = S.predict_all(ev, panel, cohort, mmap=mmap)      # history pool = full timeline
eval_masks = S.build_masks(eval_pred)
cov = {c: int(eval_masks[c].sum()) for c in eval_masks.columns}
print("eval coverage:", cov)

# preflight MDE (train variance + eval coverage; NO eval reverseProfit yet)
c2_train = train[train_masks["C2_X1both"].reindex(train.index).fillna(False)]
n_eval_acc = ev[eval_masks["C2_X1both"]]["accountId"].nunique()
mde = S.mde_preflight(c2_train, n_eval_acc)
print(f"preflight MDE (C2): {mde}")

# now score (this is where reverseProfit of eval is used)
order = ["C2_X1both", "C1_X1all", "C3_X5", "C4_X7"]
pvals = []
for name in order:
    sel = ev[eval_masks[name]]
    th, lo, hi, boot = S.account_clustered_boot(sel, n_boot=300)
    p = S.null_centred_p(th, boot)
    pvals.append(p)
    print(f"{name:11s} n={int(eval_masks[name].sum()):4d} theta={th if th==th else float('nan'):+.2f} p={p}")
adj = S.holm(pvals)
print("holm:", [round(a, 4) if a == a else None for a in adj])

# verdict wiring
H = (adj[0] == adj[0]) and adj[0] < S.ALPHA
c2 = ev[eval_masks["C2_X1both"]]; th = S.theta(c2)
M = (th == th) and th >= S.FLOOR_PER_LOT
print("FLOOR_PER_LOT =", S.FLOOR_PER_LOT, "(must be 26.0)")
print("C2 verdict:", S.c2_verdict(H, M, True))

# P1 descriptive on <=52
p1 = train[train_masks["P1"].reindex(train.index).fillna(False)]
print("P1 <=52 n=", len(p1), "theta=", round(S.theta(p1), 3) if len(p1) else None)
print("\nSMOKE TEST PASSED")
