"""Assemble the C22 Stage 3 leakage-safe validation notebook (no execution)."""
import json

cells = []
def md(text): cells.append(("md", text))
def code(text): cells.append(("code", text))

# ----------------------------------------------------------------------------
md(r"""# C22 Stage 3 — Leakage-Safe Validation of the Stage 2 Signals

**Governing document:** `C22_Stage3_Validation_Spec_LOCKED_v1.7.md` (this notebook implements it
section by section). **Status:** DRAFT — *unexecuted*. Run cell-by-cell, top to bottom.

**What this notebook does.** It re-tests four Stage 2 geometry signals — but rebuilt so every input
existed **strictly before each trade opened**, curing the `slPrice`/`tpPrice` close-time
contamination that killed the original results. It also re-estimates the surviving sizing signal
(P1) under an account-clustered bootstrap.

**What it deliberately does *not* do.** No modelling, no feature combination, no optimisation, and —
until you say so — **it does not run the validation at all**. The final orchestration cell is behind
a `RUN = False` switch (see §11). Executing every cell just *defines* functions and freezes the
training-only parameters; nothing scores the holdout until you set `RUN = True`.

**How to read it.** Each section pairs a short explanation with the code it describes. Where a design
choice was contested during the spec reviews, the reason is in the markdown so you can defend it in
Stage 5. If a cell errors on first run, that's expected for a blind first draft — we debug together.
""")

# ----------------------------------------------------------------------------
md(r"""## 0. Reproducibility contract

Deterministic by construction: a single fixed seed (`SEED = 42`, matching Stage 2's `config.py`), no
`Math.random`-style nondeterminism, and no fitted ML. Pinned interpreter deps for Stage 4's frozen
re-run:

```
python >= 3.10
pandas >= 2.0
numpy  >= 1.24
scipy  >= 1.10      # binom sign test only
openpyxl >= 3.1     # campaigns 41 & 66 load from .xlsx
```

The notebook reuses two **already leakage-audited** Stage 2 modules unchanged — `loader.py` (the
campaign 41/66 `.xlsx` handling, string ID columns, decision-order sort) and `market_state.py` (the
pooled price path). Everything downstream of loading is new and written here.
""")

code(r"""import sys, os
from pathlib import Path

# --- point this at your C22 folder if the notebook is moved -------------------
C22_ROOT   = Path.cwd()                      # assumes notebook runs inside Documents/C22/
STAGE2_DIR = C22_ROOT / "c22_stage2"
assert STAGE2_DIR.exists(), f"Cannot find {STAGE2_DIR}. Set C22_ROOT to your C22 folder."
sys.path.insert(0, str(STAGE2_DIR))          # so `import loader` etc. resolve

import numpy as np
import pandas as pd
from scipy.stats import binomtest

# Reuse the audited Stage 2 modules (data + state + market + the truncation leakage test).
import loader
import market_state
from features import build_features          # gives equity_at_open, in_drawdown, trade_number,
                                             # prior_loss, size_ratio, etc. (state + P1 inputs)
import test_leakage                          # the truncation "destroy the future" test

print("Imports OK. Stage 2 modules found at:", STAGE2_DIR)
""")

# ----------------------------------------------------------------------------
md(r"""## 1. Locked constants (spec §5, §7, §8, §9)

None of these are tuned in this notebook. They are declarations copied from the locked spec. The
`$26/lot` floor is 25% of the original contaminated X1 effect (`+$104.17/lot`) and governs **C2
only**.
""")

code(r"""# --- challenge economics (mirror c22_stage2/config.py) -----------------------
START_BALANCE  = 5_000.0
TARGET_EQUITY  = 5_400.0
BREACH_EQUITY  = 4_800.0
COST_PER_LOT   = 7.0            # already inside reverseProfit; hurdle is exactly zero

# --- train / test boundary (spec §7) -----------------------------------------
TRAIN_MAX_CAMPAIGN = 52         # fit/freeze ALL global params on campaigns <= 52
EVAL_CAMPAIGNS     = list(range(53, 67))   # 53..66 inclusive: 14 campaigns, opened once

# --- estimator (spec §4-§5) --------------------------------------------------
K_SHRINK      = 3               # w = n/(n+k); DECLARED, not tuned. Robustness only over {1,3,10}.
K_ROBUST      = (1, 3, 10)
PRESENCE_CUT  = 0.5             # natural decision boundary for p_hat_sl / p_hat_tp

# --- C4 / X7' state multiplier (spec §2a) ------------------------------------
M_MIN_SUPPORT = 50             # min eligible training trades per state cell
M_THRESHOLD   = 1.5            # X7' fires if m_hat(state) >= 1.5

# --- verdict (spec §9), C2 ONLY ----------------------------------------------
X1_ORIGINAL_PER_LOT = 104.17
FLOOR_PER_LOT       = round(0.25 * X1_ORIGINAL_PER_LOT, 2)   # 26.04  ~ "$26/lot"
CAMPAIGN_SIGN_MIN   = 9        # >= 9 of 14 test campaigns positive
ALPHA               = 0.05     # Holm-Bonferroni family-wise level

# --- bootstrap (spec §8, matches config.py) ----------------------------------
SEED    = 42
N_BOOT  = 2000

print(f"Floor = ${FLOOR_PER_LOT}/lot | train<=C{TRAIN_MAX_CAMPAIGN} | "
      f"eval C{EVAL_CAMPAIGNS[0]}-{EVAL_CAMPAIGNS[-1]} | k={K_SHRINK} | seed={SEED}")
""")

# ----------------------------------------------------------------------------
md(r"""## 2. The admissible / banned column ledger (spec §1)

This is the enforceable version of the field ledger. Any feature builder in this notebook is handed
a DataFrame containing **only** `ADMISSIBLE` columns — so if a builder ever references a banned
close-time field (`slPrice`/`tpPrice` of the *current* trade, `netProfit`, `reverseProfit`, …) it
raises `KeyError` instead of silently leaking. That is the guard that would have caught the original
`slPrice` mistake.

Note the subtlety the spec insists on: *historical* `slPrice`/`tpPrice` are admissible as the
**habit labels** used to fit the predictor on training data; only the **current trade's** close-time
geometry is banned. We enforce this by computing history aggregates first, then restricting the
per-trade feature frame.
""")

code(r"""# Columns that may appear in a per-trade feature-construction frame (spec 1a).
# openPrice is admissible (C22 20-Aug: immutable entry price; one position at a time).
ADMISSIBLE_CURRENT = [
    "accountId", "campaign", "openDateTime", "closeDateTime",
    "openPrice", "amount", "side", "trade_seq",
]
# Banned as CURRENT-trade inputs (spec 1b). Present in the raw panel, never fed to a builder.
BANNED_CURRENT = [
    "slPrice", "tpPrice", "closePrice", "durationSec",
    "profit", "netProfit", "commission", "swap",
    "reverseProfit", "pl_per_lot",
]

def assert_no_banned(df, context):
    leaked = [c for c in BANNED_CURRENT if c in df.columns]
    if leaked:
        raise AssertionError(f"[{context}] banned current-trade columns present: {leaked}")
    print(f"[{context}] column-allowlist OK ({len(df.columns)} cols, no banned fields)")
""")

# ----------------------------------------------------------------------------
md(r"""## 3. Load the panel and split the eras

`loader.load_panel()` returns every trade sorted into **decision order** (by open time within an
account-challenge) with a `trade_seq`. We add the target-era split and a couple of raw geometry
helpers here (raw distances are needed to *fit* the predictor on training data; they never enter a
current-trade feature frame).

Recall C22's execution rule (20 Aug): **one position at a time, no scale-in/modify** — so the
concurrency count is essentially zero, which is what lets us treat equity at any open as free of
floating P&L.
""")

code(r"""panel = loader.load_panel()
print(f"Loaded {len(panel):,} trades | {panel['accountId'].nunique()} accounts | "
      f"campaigns {panel['campaign'].min()}-{panel['campaign'].max()}")

# Concurrency sanity (expect ~0 given the one-position rule).
conc = loader.concurrency_report(panel)
print(f"Concurrent-open rows: {int(conc.sum())} / {len(panel)} "
      f"({100*conc.mean():.4f}%) -> excluded where they affect outcome eligibility")

# Era labels.
panel["is_train"] = panel["campaign"] <= TRAIN_MAX_CAMPAIGN
panel["is_eval"]  = panel["campaign"].isin(EVAL_CAMPAIGNS)

# Raw geometry helpers (TRAINING-label material; not current-trade features).
panel["has_sl"] = panel["slPrice"].notna()
panel["has_tp"] = panel["tpPrice"].notna()
d_sl = (panel["slPrice"] - panel["openPrice"]).abs()
d_tp = (panel["tpPrice"] - panel["openPrice"]).abs()
panel["d_sl"] = d_sl
panel["d_tp"] = d_tp
with np.errstate(divide="ignore", invalid="ignore"):
    panel["ell_sl"] = np.where(panel["has_sl"] & (d_sl > 0), np.log(d_sl / panel["openPrice"]), np.nan)
    panel["ell_tp"] = np.where(panel["has_tp"] & (d_tp > 0), np.log(d_tp / panel["openPrice"]), np.nan)

print("Train trades:", int(panel.is_train.sum()), "| Eval trades:", int(panel.is_eval.sum()))
""")

# ----------------------------------------------------------------------------
md(r"""## 4. The eligibility rule — two clocks (spec §1, §2c)

Every historical aggregate obeys one rule: a prior record is eligible for trade *t* iff
**`closeDateTime < t.openDateTime`** (strict). Equal timestamps are **excluded and counted** — never
tie-broken by trade-ID, because IDs are not proven chronological (spec §1, v1.5 fix).

The **sole exception** is P1's `prior_lot_mean`, which may use the **`openDateTime < t.openDateTime`**
clock, because `amount` is a ticket-time field known the moment an earlier trade opens (spec §2c).

Given one-position-at-a-time, the two clocks coincide for all but a handful of timestamp artefacts;
we still implement the strict rule explicitly rather than trusting sequence order.
""")

code(r"""def shrink(own, n, fallback, k=K_SHRINK):
    '''James-Stein-style shrink of an own-history estimate toward a fallback.
    w = n/(n+k): more history -> trust own estimate more. n=0 or own is nan -> fallback.'''
    if n == 0 or own is None or (isinstance(own, float) and np.isnan(own)):
        return fallback
    w = n / (n + k)
    return w * own + (1.0 - w) * fallback

def _mean(vals, mask):
    return vals[mask].mean() if mask.any() else np.nan

def _median(vals, mask):
    v = vals[mask]
    v = v[~np.isnan(v)]
    return np.median(v) if len(v) else np.nan
""")

# ----------------------------------------------------------------------------
md(r"""## 5. Cohort priors — frozen on campaigns ≤ 52 (spec §5, §7)

The final cold-start fallback. Four scalars, estimated **once** on the training era and never
recomputed on test data. Everything shrinks toward these when a trader has no personal history yet.
""")

code(r"""def fit_cohort(panel, train_mask):
    tr = panel[train_mask]
    cohort = {
        "p_sl":   tr["has_sl"].mean(),
        "p_tp":   tr["has_tp"].mean(),
        "ell_sl": np.nanmedian(tr["ell_sl"].to_numpy()),
        "ell_tp": np.nanmedian(tr["ell_tp"].to_numpy()),
    }
    return cohort

COHORT = fit_cohort(panel, panel["is_train"].to_numpy())
print("Frozen cohort prior (<=52):",
      {k: round(float(v), 4) for k, v in COHORT.items()})
""")

# ----------------------------------------------------------------------------
md(r"""## 6. Predicted geometry: p̂_sl, p̂_tp, ℓ̂_sl, ℓ̂_tp (spec §2, §4-§5)

For each trade we predict the trader's *habitual* geometry from their own eligible history, via a
nested hybrid shrinkage: **same-campaign → account (cross-campaign) → frozen cohort**, all with
`k = 3`.

- **Presence** `p̂_sl, p̂_tp`: shrunken usage rates (no `openPrice`).
- **Distance** `ℓ̂_sl, ℓ̂_tp`: shrunken medians of `log(distance/openPrice)` — **on the log scale**,
  so `r̂ = exp(ℓ̂_tp − ℓ̂_sl)` is a genuine risk:reward ratio.

`geometry_source` records which tier supplied the estimate (spec §5 diagnostic). We also carry
`M_sl` — the account-level median of *raw* prior stop distances — which C4 needs (§7).

This is written as an explicit per-account loop for auditability, not speed. It runs once.
""")

code(r"""GEOM_INPUT_COLS = ADMISSIBLE_CURRENT + ["has_sl", "has_tp", "ell_sl", "ell_tp", "d_sl", "d_tp"]
# ^ history label material (has_sl/ell_*/d_*) is admissible for FITTING; the current trade's own
#   slPrice/tpPrice never appear. Verify no banned current-trade field leaks in:
assert_no_banned(panel[GEOM_INPUT_COLS], "geometry-input frame")

def _source_label(n_sc_stop, n_acc_stop, cohort_ell):
    if np.isnan(cohort_ell) and n_acc_stop == 0:
        return "unavailable"
    if n_sc_stop >= 3:  return "same_campaign"
    if n_sc_stop >= 1:  return "blended"
    if n_acc_stop >= 1: return "account"
    return "cohort"

def build_geometry(df, cohort, k=K_SHRINK):
    '''Leakage-safe predicted geometry for every trade. Returns a DataFrame indexed like df.'''
    df = df.sort_values(["accountId", "openDateTime", "closeDateTime"], kind="mergesort")
    n = len(df)
    out = {c: np.full(n, np.nan) for c in ["p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp", "M_sl", "w_sl"]}
    gsrc = np.empty(n, dtype=object)
    pos = {ix: i for i, ix in enumerate(df.index)}

    tc  = df["closeDateTime"].to_numpy()
    to  = df["openDateTime"].to_numpy()
    cp  = df["campaign"].to_numpy()
    hsl = df["has_sl"].to_numpy();  htp = df["has_tp"].to_numpy()
    esl = df["ell_sl"].to_numpy();  etp = df["ell_tp"].to_numpy()
    dsl = df["d_sl"].to_numpy()
    acct = df["accountId"].to_numpy()

    # index ranges per account (df is sorted by accountId first)
    for _, sub_idx in df.groupby("accountId", sort=False).indices.items():
        s = np.asarray(sub_idx)
        tcs, tos, cps = tc[s], to[s], cp[s]
        hsls, htps    = hsl[s], htp[s]
        esls, etps    = esl[s], etp[s]
        dsls          = dsl[s]
        m = len(s)
        for i in range(m):
            elig = tcs < tos[i]                     # strict close < open (equal excluded)
            sc   = elig & (cps == cps[i])           # same-campaign subset
            n_sc_all,  n_acc_all  = int(sc.sum()),  int(elig.sum())
            sc_st, ac_st = sc & hsls, elig & hsls
            sc_tp, ac_tp = sc & htps, elig & htps
            n_sc_stop, n_acc_stop = int(sc_st.sum()), int(ac_st.sum())

            # presence (weights use ALL-prior counts)
            p_sl = shrink(_mean(hsls, sc), n_sc_all,
                          shrink(_mean(hsls, elig), n_acc_all, cohort["p_sl"], k), k)
            p_tp = shrink(_mean(htps, sc), n_sc_all,
                          shrink(_mean(htps, elig), n_acc_all, cohort["p_tp"], k), k)
            # distance (weights use STOP/TARGET-prior counts)
            ell_sl = shrink(_median(esls, sc_st), n_sc_stop,
                            shrink(_median(esls, ac_st), n_acc_stop, cohort["ell_sl"], k), k)
            ell_tp = shrink(_median(etps, sc_tp), int(sc_tp.sum()),
                            shrink(_median(etps, ac_tp), int(ac_tp.sum()), cohort["ell_tp"], k), k)

            gi = pos[df.index[s[i]]]
            out["p_sl"][gi], out["p_tp"][gi] = p_sl, p_tp
            out["ell_hat_sl"][gi], out["ell_hat_tp"][gi] = ell_sl, ell_tp
            out["M_sl"][gi] = _median(dsls, ac_st)     # raw account-level prior stop median (C4)
            out["w_sl"][gi] = n_sc_stop / (n_sc_stop + k)
            gsrc[gi] = _source_label(n_sc_stop, n_acc_stop, cohort["ell_sl"])

    res = pd.DataFrame(out, index=df.index)
    res["geometry_source"] = gsrc
    res["rhat"] = np.exp(res["ell_hat_tp"] - res["ell_hat_sl"])   # predicted R:R
    return res.sort_index()

# NB: DEFINED here; actually built inside run_validation() (§11) so nothing heavy runs on import.
""")

# ----------------------------------------------------------------------------
md(r"""## 7. C4 / X7′ — the pre-trade state multiplier m̂(state) (spec §2a)

Original X7 is non-reconstructible (our predicted distance *is* the prior median, so the naive ratio
is ≈1 by construction). C4 instead asks the strictly weaker question: *are the pre-trade states in
which traders systematically widen their stops fadeable?*

We estimate one population-pooled map on training data: the median ratio of a trade's stop distance
to the trader's own prior median stop distance, within 12 discrete pre-trade state cells
(`prior_loss × in_drawdown × trade_bucket`). Cells below 50 support collapse through a fixed
hierarchy. Frozen on ≤52; at test time we only look it up. **X7′ fires if `m̂(state) ≥ 1.5`.**
""")

code(r"""def _trade_bucket(tn):
    return np.where(tn <= 3, "1-3", np.where(tn <= 10, "4-10", "11+"))

def _cell(prior_loss, in_dd, bucket):
    # prior_loss in {0,1,nan}; in_dd in {0,1}; bucket str
    pl = "loss" if prior_loss == 1 else "nonloss"
    return (pl, int(in_dd), bucket)

def fit_state_multiplier(feat, geom, train_mask, min_support=M_MIN_SUPPORT):
    '''Fit m_hat(state) on training rows. feat has prior_loss/in_drawdown/trade_number;
    geom has M_sl. Uses raw d_sl (training label) for the ratio numerator.'''
    d = feat.copy()
    d["M_sl"]  = geom["M_sl"]
    d["d_sl"]  = panel.loc[d.index, "d_sl"]
    d["has_sl"] = panel.loc[d.index, "has_sl"]
    tr = d[train_mask & d["has_sl"].values & d["M_sl"].notna() & (d["M_sl"] > 0)].copy()
    tr = tr[tr["prior_loss"].notna()]
    tr["rho"]    = tr["d_sl"] / tr["M_sl"]
    tr["pl"]     = tr["prior_loss"].map({1.0: "loss", 0.0: "nonloss"})
    tr["dd"]     = tr["in_drawdown"].astype(int)
    tr["bucket"] = _trade_bucket(tr["trade_number"].to_numpy())

    # granular -> collapse trade_bucket -> collapse in_drawdown -> global
    def med_map(cols):
        g = tr.groupby(cols)["rho"]
        med, cnt = g.median(), g.size()
        return {k: float(med[k]) for k in med.index if cnt[k] >= min_support}

    return {
        "full":   med_map(["pl", "dd", "bucket"]),   # keys: (pl, dd, bucket)
        "pl_dd":  med_map(["pl", "dd"]),             # keys: (pl, dd)
        "pl":     med_map(["pl"]),                   # keys: pl (scalar)
        "global": float(tr["rho"].median()),
    }

def apply_state_multiplier(mmap, prior_loss, in_dd, trade_number):
    if pd.isna(prior_loss):
        return np.nan   # no eligible prior -> state undefined -> X7' cannot fire
    pl = "loss" if prior_loss == 1 else "nonloss"
    dd = int(in_dd)
    b  = str(_trade_bucket(np.array([trade_number]))[0])
    # descend the fallback hierarchy: 12-cell -> (pl,dd) -> pl -> global
    if (pl, dd, b) in mmap["full"]:   return mmap["full"][(pl, dd, b)]
    if (pl, dd)    in mmap["pl_dd"]:  return mmap["pl_dd"][(pl, dd)]
    if pl          in mmap["pl"]:     return mmap["pl"][pl]
    return mmap["global"]
""")

# ----------------------------------------------------------------------------
md(r"""## 8. The four confirmatory tests (spec §2)

Masks over the eval set. C2 is primary (anchors the $26 verdict); C1/C3/C4 report on their own
terms. A trade is only testable where it has a geometry/state estimate (`geometry_source !=
"unavailable"`; state defined).
""")

code(r"""def build_test_masks(geom, feat, mmap):
    r_lt_1  = geom["rhat"] < 1.0
    both    = (geom["p_sl"] > PRESENCE_CUT) & (geom["p_tp"] > PRESENCE_CUT)
    has_geo = geom["geometry_source"] != "unavailable"

    m_hat = np.array([apply_state_multiplier(mmap, pl, dd, tn)
                      for pl, dd, tn in zip(feat["prior_loss"], feat["in_drawdown"],
                                            feat["trade_number"])])
    masks = pd.DataFrame(index=geom.index)
    masks["C2_X1both"] = has_geo & r_lt_1 & both
    masks["C1_X1all"]  = has_geo & r_lt_1
    masks["C3_X5"]     = has_geo & (geom["p_sl"] > PRESENCE_CUT) & (geom["p_tp"] < PRESENCE_CUT)
    masks["C4_X7"]     = pd.Series(m_hat >= M_THRESHOLD, index=geom.index) & feat["prior_loss"].notna()
    return masks
""")

# ----------------------------------------------------------------------------
md(r"""## 9. Estimand + account-clustered null-centred bootstrap + Holm (spec §8)

**Estimand** (locked to Stage 2's `validation.py`): the equal-weighted mean of per-trade
`reverseProfit / amount` over the selected trades — size-neutral, hurdle exactly zero.

**Uncertainty:** resample whole accounts (not trades) with replacement, 2000 times, `seed = 42`.

**Significance:** a two-sided **null-centred** bootstrap p-value, then **Holm–Bonferroni** across the
four tests. A confirmatory PASS needs Holm-adjusted `p < .05` (plus §9's magnitude and campaign-sign
conditions). Percentile CIs are reported but are descriptive only.
""")

code(r"""def per_lot(df):
    return (df["reverseProfit"] / df["amount"]).replace([np.inf, -np.inf], np.nan)

def theta(df_sel):
    v = per_lot(df_sel).dropna()
    return float(v.mean()) if len(v) else np.nan

def account_clustered_boot(df_sel, n_boot=N_BOOT, seed=SEED):
    '''Return (theta_hat, lo, hi, boot_array). Resamples ACCOUNTS whole.'''
    v = per_lot(df_sel)
    d = df_sel.assign(_pl=v).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2:
        return np.nan, np.nan, np.nan, np.array([])
    groups = [g["_pl"].to_numpy() for _, g in d.groupby("accountId")]
    rng = np.random.default_rng(seed)
    A = len(groups)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, A, A)
        boot[b] = np.concatenate([groups[j] for j in pick]).mean()
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(d["_pl"].mean()), float(lo), float(hi), boot

def null_centred_p(theta_hat, boot):
    if not len(boot) or np.isnan(theta_hat):
        return np.nan
    centred = boot - theta_hat                       # ~ null distribution of the statistic
    return (1 + int(np.sum(np.abs(centred) >= abs(theta_hat)))) / (len(boot) + 1)

def holm(pvals):
    '''Holm-Bonferroni adjusted p-values, preserving input order.'''
    items = [(p, i) for i, p in enumerate(pvals)]
    items.sort(key=lambda x: (np.inf if np.isnan(x[0]) else x[0]))
    m = len(items); adj = [np.nan]*m; running = 0.0
    for rank, (p, i) in enumerate(items):
        val = (m - rank) * p if not np.isnan(p) else np.nan
        running = max(running, val) if not np.isnan(val) else running
        adj[i] = min(running, 1.0) if not np.isnan(val) else np.nan
    return adj
""")

# ----------------------------------------------------------------------------
md(r"""## 10. Verdict table (C2 only), MDE, and robustness (spec §8, §9)

The exhaustive H×M×S verdict applies to **C2**. C1/C3/C4 report Holm-p, effect, 14-campaign sign
pattern, coverage, and a construct read — no $26 verdict. The MDE uses **only** ≤52 account-level
variance and pre-outcome holdout coverage; no test-period `reverseProfit` touches it.
""")

code(r"""def campaign_sign_count(df_all, mask):
    pos = 0; tot = 0
    for c in EVAL_CAMPAIGNS:
        sel = df_all[(df_all["campaign"] == c) & mask.reindex(df_all.index).fillna(False)]
        t = theta(sel)
        if not np.isnan(t):
            tot += 1; pos += int(t > 0)
    return pos, tot

def c2_verdict(H, M, S):
    if H and M and S:            return "PASS"
    if H and M and not S:        return "INCONSISTENT"
    if H and not M:              return "SIGNIFICANT-BUT-NEGLIGIBLE"
    if not H and M and S:        return "PARTIAL"
    if not H and M and not S:    return "INDETERMINATE"
    return "FAIL"                # not H and not M

def mde_per_lot(df_train_sel, coverage_n, alpha=ALPHA, power=0.8):
    '''Min detectable per-lot effect at 80% power, from TRAINING account-level variance and
    a pre-outcome coverage count. No test outcomes used.'''
    from scipy.stats import norm
    v = per_lot(df_train_sel)
    d = df_train_sel.assign(_pl=v).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2 or coverage_n < 2:
        return np.nan
    acc_means = d.groupby("accountId")["_pl"].mean().to_numpy()
    sd = acc_means.std(ddof=1)
    A_eff = max(d["accountId"].nunique(), 1)
    se = sd / np.sqrt(A_eff)                          # account-clustered SE proxy
    return float((norm.ppf(1 - alpha/2) + norm.ppf(power)) * se)
""")

# ----------------------------------------------------------------------------
md(r"""## 11. Orchestration — **guarded**. Set `RUN = True` only when you want to score the holdout.

Everything above only *defines* functions and freezes the ≤52 cohort. This cell is the single place
the holdout (53–66) is ever touched. It is behind `RUN = False`, so running the whole notebook still
executes nothing here until you deliberately flip it — matching the spec's "do not run until
instructed" gate.

When you do run it, it will: build features + geometry, fit the frozen state map, form the four test
masks, score them on 53–66 with the account-clustered null-centred bootstrap, apply Holm, print the
C2 verdict + MDE + per-campaign signs + `geometry_source` breakdown, and separately re-estimate P1
on ≤52 (descriptive).
""")

code(r"""RUN = False   # <--- leave False. Set True ONLY when you have decided to score the holdout.

def run_validation(panel):
    # ---- features (state + P1 inputs) via the audited Stage 2 builder --------
    feat = build_features(panel)                     # index-aligned to panel
    feat = feat.join(panel[["campaign", "is_train", "is_eval", "reverseProfit", "amount"]])

    # ---- predicted geometry (leakage-safe) -----------------------------------
    geom = build_geometry(panel[GEOM_INPUT_COLS], COHORT)

    # ---- C4 state multiplier, frozen on <=52 ---------------------------------
    mmap = fit_state_multiplier(feat, geom, panel["is_train"].to_numpy())

    # ---- four test masks -----------------------------------------------------
    masks = build_test_masks(geom, feat, mmap)

    # ---- score on the eval era ----------------------------------------------
    ev = panel[panel["is_eval"]]
    results, pvals, order = {}, [], ["C2_X1both", "C1_X1all", "C3_X5", "C4_X7"]
    for name in order:
        mk = masks[name].reindex(ev.index).fillna(False)
        sel = ev[mk]
        th, lo, hi, boot = account_clustered_boot(sel)
        p = null_centred_p(th, boot)
        pos, tot = campaign_sign_count(panel[panel.is_eval], masks[name])
        results[name] = dict(n=int(mk.sum()), theta=th, ci=(lo, hi), p=p,
                             camp_pos=pos, camp_tot=tot,
                             coverage_pct=100*int(mk.sum())/len(ev))
        pvals.append(p)
    adj = holm(pvals)
    for name, a in zip(order, adj):
        results[name]["holm_p"] = a

    # ---- C2 verdict (primary) + MDE -----------------------------------------
    c2 = results["C2_X1both"]
    H = (not np.isnan(c2["holm_p"])) and c2["holm_p"] < ALPHA
    M = (not np.isnan(c2["theta"]))  and c2["theta"] >= FLOOR_PER_LOT
    S = c2["camp_pos"] >= CAMPAIGN_SIGN_MIN
    c2["verdict"] = c2_verdict(H, M, S)
    tr_sel = panel[panel.is_train & masks["C2_X1both"].reindex(panel.index).fillna(False)]
    c2["mde"] = mde_per_lot(tr_sel, coverage_n=c2["n"])

    # ---- P1 descriptive re-estimation on <=52 (outside the family) -----------
    p1_mask = (feat["size_ratio"] > 2.5) & (feat["prior_loss"] == 1)
    p1_tr = panel[panel.is_train & p1_mask.reindex(panel.index).fillna(False)]
    p1_th, p1_lo, p1_hi, _ = account_clustered_boot(p1_tr)
    p1 = dict(n=int((panel.is_train & p1_mask.reindex(panel.index).fillna(False)).sum()),
              theta=p1_th, ci=(p1_lo, p1_hi))

    return dict(results=results, c2=c2, p1=p1, geom=geom, masks=masks,
                geom_source=geom.loc[ev.index, "geometry_source"].value_counts().to_dict())

def report(out):
    print("="*72, "\nCONFIRMATORY FAMILY (eval 53-66, account-clustered, Holm a=0.05)\n" + "="*72)
    for name, r in out["results"].items():
        print(f"{name:11s} n={r['n']:6d} ({r['coverage_pct']:4.1f}%)  "
              f"theta={r['theta']:+7.2f}/lot  CI[{r['ci'][0]:+6.2f},{r['ci'][1]:+6.2f}]  "
              f"p={r['p']:.4f}  holm={r['holm_p']:.4f}  signs={r['camp_pos']}/{r['camp_tot']}")
    c2 = out["c2"]
    print("-"*72)
    print(f"PRIMARY C2 verdict: {c2['verdict']}   (floor ${FLOOR_PER_LOT}/lot, "
          f"MDE~${c2['mde']:.2f}/lot @80% power)")
    print(f"geometry_source (eval): {out['geom_source']}")
    p1 = out["p1"]
    print("-"*72)
    print(f"P1 (descriptive, <=52 only, OUTSIDE family): n={p1['n']} "
          f"theta={p1['theta']:+.2f}/lot CI[{p1['ci'][0]:+.2f},{p1['ci'][1]:+.2f}]")

if RUN:
    _out = run_validation(panel)
    report(_out)
else:
    print("RUN is False -> nothing scored. Flip RUN=True when you decide to run the validation.")
""")

# ----------------------------------------------------------------------------
md(r"""## 12. Leakage self-tests (spec §6) — safe to run any time

Two independent guards. Run these *before* you ever set `RUN = True`. Neither touches the holdout
outcome.
""")

code(r"""# (1) Truncation "destroy the future" test on the Stage 2 state/P1 features (reused, audited).
trunc = test_leakage.run(panel, n_samples=100, seed=SEED)
print("Truncation leakage test:")
print(trunc.to_string(index=False))
assert trunc["passed"].all(), "TRUNCATION LEAK DETECTED — stop and investigate before running."

# (2) Column-allowlist assertion on the geometry-input frame (already checked in §6).
assert_no_banned(panel[GEOM_INPUT_COLS], "geometry-input frame (recheck)")
print("\nBoth leakage guards passed on the feature inputs.")
""")

# ----------------------------------------------------------------------------
md(r"""---
### Notes for the run

- This is a **first, unexecuted draft**. On first run some cells may need small fixes (dtype edges,
  a `groupby` quirk) — that's normal for code written against a schema without a live kernel. Bring
  me the traceback and we fix it together.
- The heavy cell is `build_geometry` (an explicit per-account loop for auditability). If it's slow on
  the full panel, we vectorise it *after* confirming it's correct on one campaign — never before.
- Nothing here optimises anything or combines features. That is Phase 2/3, and out of scope until
  this validation has a verdict.
""")

# ----------------------------------------------------------------------------
def to_cell(kind, src):
    lines = src.splitlines(keepends=True)
    base = {"metadata": {}, "source": lines}
    if kind == "md":
        base["cell_type"] = "markdown"
    else:
        base["cell_type"] = "code"
        base["outputs"] = []
        base["execution_count"] = None
    return base

nb = {
    "cells": [to_cell(k, s) for k, s in cells],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

out_path = "/tmp/C22_Stage3_Validation.ipynb"
with open(out_path, "w") as f:
    json.dump(nb, f, indent=1)
print("wrote", out_path, "with", len(cells), "cells")
