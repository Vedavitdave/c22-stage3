"""C22 Stage 3 leakage-safe validation — CORE (single source of truth).

Every function here is pure (takes DataFrames/arrays, returns values). The notebook
embeds these functions verbatim; a synthetic smoke test exercises them. The design
guarantee that makes the leakage self-tests pass:

    A trade's prediction is a function of ONLY that trade's order-time fields
    (accountId, campaign, openDateTime, amount, side) plus ELIGIBLE PRIOR history.
    The current row's own slPrice/tpPrice/closePrice/outcome are never read when
    predicting that same row.

Two clocks (spec v1.7 §1, §2c):
  * geometry, C4 state, prior_loss, equity, trade_number : strict prior closeDateTime
    (except trade_number, which is an ordinal open-time position — see build below)
  * P1 prior_lot_mean : strict prior openDateTime (amount known at ticket entry)
Equal timestamps are EXCLUDED (never tie-broken by id).
"""
from __future__ import annotations
import numpy as np
import pandas as pd

# === CELL: constants ========================================================
START_BALANCE       = 5_000.0
TRAIN_MAX_CAMPAIGN  = 52
EVAL_CAMPAIGNS      = list(range(53, 67))          # 53..66
K_SHRINK            = 3
K_ROBUST            = (1, 3, 10)
PRESENCE_CUT        = 0.5
M_MIN_SUPPORT       = 50
M_THRESHOLD         = 1.5
FLOOR_PER_LOT       = 26.00                         # spec §9 declared floor (NOT 0.25*104.17)
X1_ORIGINAL_PER_LOT = 104.17
CAMPAIGN_SIGN_MIN   = 9
ALPHA               = 0.05
SEED                = 42
N_BOOT              = 2000

# Columns a per-trade predictor may read about the CURRENT trade (spec 1a).
ORDER_TIME_COLS = ["accountId", "campaign", "openDateTime", "amount", "side"]
# Columns of PRIOR trades used as admissible history labels (spec: historical closed-trade
# SL/TP are the habit labels; prior netProfit is a resolved prior outcome).
HISTORY_LABEL_COLS = ["accountId", "campaign", "openDateTime", "closeDateTime",
                      "amount", "netProfit", "has_sl", "has_tp", "ell_sl", "ell_tp", "d_sl"]
# Never an input for the CURRENT trade, in any form.
BANNED_CURRENT = ["slPrice", "tpPrice", "closePrice", "closeDateTime", "durationSec",
                  "profit", "netProfit", "commission", "swap", "reverseProfit", "pl_per_lot"]

# === CELL: history labels ===================================================
def add_history_labels(panel: pd.DataFrame) -> pd.DataFrame:
    """Attach the raw habit-label columns used ONLY as prior history. Derived from
    slPrice/tpPrice, so they are valid history labels but banned as current-row inputs."""
    df = panel.copy()
    df["has_sl"] = df["slPrice"].notna()
    df["has_tp"] = df["tpPrice"].notna()
    d_sl = (df["slPrice"] - df["openPrice"]).abs()
    d_tp = (df["tpPrice"] - df["openPrice"]).abs()
    df["d_sl"] = d_sl
    df["d_tp"] = d_tp
    with np.errstate(divide="ignore", invalid="ignore"):
        df["ell_sl"] = np.where(df["has_sl"] & (d_sl > 0), np.log(d_sl / df["openPrice"]), np.nan)
        df["ell_tp"] = np.where(df["has_tp"] & (d_tp > 0), np.log(d_tp / df["openPrice"]), np.nan)
    return df

# === CELL: helpers ==========================================================
def shrink(own, n, fallback, k=K_SHRINK):
    if n == 0 or own is None or (isinstance(own, float) and np.isnan(own)):
        return fallback
    w = n / (n + k)
    return w * own + (1.0 - w) * fallback

def _mean(vals, mask):
    return vals[mask].mean() if mask.any() else np.nan

def _median(vals, mask):
    v = vals[mask]; v = v[~np.isnan(v)]
    return np.median(v) if len(v) else np.nan

def _source_label(n_sc_stop, n_acc_stop, cohort_ell):
    if np.isnan(cohort_ell) and n_acc_stop == 0:
        return "unavailable"
    if n_sc_stop >= 3:  return "same_campaign"
    if n_sc_stop >= 1:  return "blended"
    if n_acc_stop >= 1: return "account"
    return "cohort"

def _trade_bucket(tn):
    tn = np.asarray(tn)
    return np.where(tn <= 3, "1-3", np.where(tn <= 10, "4-10", "11+"))

# === CELL: cohort ===========================================================
def fit_cohort(hist_labeled: pd.DataFrame) -> dict:
    """Frozen cold-start prior. Fit on TRAINING history only."""
    return {
        "p_sl":   float(hist_labeled["has_sl"].mean()),
        "p_tp":   float(hist_labeled["has_tp"].mean()),
        "ell_sl": float(np.nanmedian(hist_labeled["ell_sl"].to_numpy())),
        "ell_tp": float(np.nanmedian(hist_labeled["ell_tp"].to_numpy())),
    }

# === CELL: point predictor ==================================================
def _predict_point(to_i, camp_i, amt_i, H, cohort, mmap, k=K_SHRINK):
    """Predict geometry + state + P1 inputs for ONE trade from its account's history H.

    H is a dict of numpy arrays over the account's candidate history rows:
      to, tc (open/close datetimes), cp (campaign), amount, net (netProfit),
      hsl, htp (bool), esl, etp (log-dist, nan if none), dsl (raw stop dist).
    Reads NONE of the current trade's own labels.
    """
    close_elig = H["tc"] < to_i                       # strict prior close (equal excluded)
    open_elig  = H["to"] < to_i                       # strict prior open
    sc_close   = close_elig & (H["cp"] == camp_i)     # same-campaign, close clock
    sc_open    = open_elig  & (H["cp"] == camp_i)     # same-campaign, open clock

    # --- geometry (account-level cross-campaign + same-campaign preference) ---
    n_sc_all, n_acc_all = int(sc_close.sum()), int(close_elig.sum())
    sc_st, ac_st = sc_close & H["hsl"], close_elig & H["hsl"]
    sc_tp, ac_tp = sc_close & H["htp"], close_elig & H["htp"]
    n_sc_stop, n_acc_stop = int(sc_st.sum()), int(ac_st.sum())

    p_sl = shrink(_mean(H["hsl"], sc_close), n_sc_all,
                  shrink(_mean(H["hsl"], close_elig), n_acc_all, cohort["p_sl"], k), k)
    p_tp = shrink(_mean(H["htp"], sc_close), n_sc_all,
                  shrink(_mean(H["htp"], close_elig), n_acc_all, cohort["p_tp"], k), k)
    ell_sl = shrink(_median(H["esl"], sc_st), n_sc_stop,
                    shrink(_median(H["esl"], ac_st), n_acc_stop, cohort["ell_sl"], k), k)
    ell_tp = shrink(_median(H["etp"], sc_tp), int(sc_tp.sum()),
                    shrink(_median(H["etp"], ac_tp), int(ac_tp.sum()), cohort["ell_tp"], k), k)
    M_sl = _median(H["dsl"], ac_st)                   # raw account prior-stop median (C4)
    gsrc = _source_label(n_sc_stop, n_acc_stop, cohort["ell_sl"])
    rhat = np.exp(ell_tp - ell_sl)

    # --- state / P1 (same-campaign challenge) --------------------------------
    trade_number = int(sc_open.sum()) + 1             # ordinal position (open clock)
    plm = _mean(H["amount"], sc_open)                 # prior_lot_mean (OPEN clock)  <-- exception
    size_ratio = (amt_i / plm) if (plm == plm and plm > 0) else np.nan
    equity = START_BALANCE + (H["net"][sc_close].sum() if sc_close.any() else 0.0)
    in_dd = int(equity < START_BALANCE)
    if sc_close.any():
        idxs = np.where(sc_close)[0]
        last = idxs[np.argmax(H["tc"][idxs])]         # most recent by close time
        prior_loss = 1.0 if H["net"][last] < 0 else 0.0
    else:
        prior_loss = np.nan
    m_hat = apply_state_multiplier(mmap, prior_loss, in_dd, trade_number) if mmap else np.nan

    return dict(p_sl=p_sl, p_tp=p_tp, ell_hat_sl=ell_sl, ell_hat_tp=ell_tp, rhat=rhat,
                M_sl=M_sl, geometry_source=gsrc, trade_number=trade_number,
                prior_lot_mean=plm, size_ratio=size_ratio, in_drawdown=in_dd,
                prior_loss=prior_loss, m_hat=m_hat)

def _account_arrays(sub: pd.DataFrame) -> dict:
    return dict(to=sub["openDateTime"].to_numpy(), tc=sub["closeDateTime"].to_numpy(),
                cp=sub["campaign"].to_numpy(), amount=sub["amount"].to_numpy(float),
                net=sub["netProfit"].to_numpy(float), hsl=sub["has_sl"].to_numpy(bool),
                htp=sub["has_tp"].to_numpy(bool), esl=sub["ell_sl"].to_numpy(float),
                etp=sub["ell_tp"].to_numpy(float), dsl=sub["d_sl"].to_numpy(float))

def predict_all(targets: pd.DataFrame, hist: pd.DataFrame, cohort: dict,
                mmap=None, k=K_SHRINK) -> pd.DataFrame:
    """Predict for every row of `targets`, using `hist` (same or larger pool) as history.
    Grouped by account; a trade never sees itself (its own close is after its open)."""
    if len(targets) == 0:
        raise RuntimeError(
            "ENVIRONMENT/INPUT ERROR: predict_all() received an EMPTY target set. "
            "This is an environment or input-scope fault (e.g. required campaign files "
            "absent from the data directory) and is NOT selector zero-coverage. "
            "It must never be reported as NON-ESTIMABLE.")
    if len(hist) == 0:
        raise RuntimeError(
            "ENVIRONMENT/INPUT ERROR: predict_all() received an EMPTY history pool. "
            "Check the source-scope preconditions before calling.")
    hist_by = {a: _account_arrays(g) for a, g in hist.groupby("accountId", sort=False)}
    rows, idx = [], []
    for a, g in targets.groupby("accountId", sort=False):
        H = hist_by.get(a)
        if H is None:                                  # no history at all for this account
            H = dict(to=np.array([], "datetime64[ns]"), tc=np.array([], "datetime64[ns]"),
                     cp=np.array([]), amount=np.array([]), net=np.array([]),
                     hsl=np.array([], bool), htp=np.array([], bool),
                     esl=np.array([]), etp=np.array([]), dsl=np.array([]))
        to = g["openDateTime"].to_numpy(); cp = g["campaign"].to_numpy()
        amt = g["amount"].to_numpy(float)
        for i in range(len(g)):
            rows.append(_predict_point(to[i], cp[i], amt[i], H, cohort, mmap, k))
            idx.append(g.index[i])
    return pd.DataFrame(rows, index=idx).reindex(targets.index)

def predict_one(target: pd.Series, hist: pd.DataFrame, cohort: dict, mmap=None, k=K_SHRINK) -> dict:
    """Single-trade prediction (used by the leakage self-tests)."""
    same = hist[hist["accountId"] == target["accountId"]]
    H = _account_arrays(same) if len(same) else _account_arrays(hist.iloc[0:0])
    return _predict_point(target["openDateTime"], target["campaign"], float(target["amount"]),
                          H, cohort, mmap, k)

# === CELL: C4 state multiplier ==============================================
def fit_state_multiplier(train_pred: pd.DataFrame, train_raw: pd.DataFrame,
                         min_support=M_MIN_SUPPORT) -> dict:
    """Fit m_hat(state) on TRAINING rows only. train_pred has prior_loss/in_drawdown/
    trade_number/M_sl; train_raw has has_sl/d_sl aligned by index."""
    d = train_pred.join(train_raw[["has_sl", "d_sl"]])
    d = d[d["has_sl"].fillna(False) & d["M_sl"].notna() & (d["M_sl"] > 0) & d["prior_loss"].notna()]
    if not len(d):
        return {"full": {}, "pl_dd": {}, "pl": {}, "global": 1.0}
    d = d.copy()
    d["rho"]    = d["d_sl"] / d["M_sl"]
    d["pl"]     = d["prior_loss"].map({1.0: "loss", 0.0: "nonloss"})
    d["dd"]     = d["in_drawdown"].astype(int)
    d["bucket"] = _trade_bucket(d["trade_number"].to_numpy())
    def med_map(cols):
        g = d.groupby(cols)["rho"]; med, cnt = g.median(), g.size()
        return {kk: float(med[kk]) for kk in med.index if cnt[kk] >= min_support}
    return {"full": med_map(["pl", "dd", "bucket"]), "pl_dd": med_map(["pl", "dd"]),
            "pl": med_map(["pl"]), "global": float(d["rho"].median())}

def apply_state_multiplier(mmap, prior_loss, in_dd, trade_number):
    if mmap is None or pd.isna(prior_loss):
        return np.nan
    pl = "loss" if prior_loss == 1 else "nonloss"
    dd = int(in_dd); b = str(_trade_bucket([trade_number])[0])
    if (pl, dd, b) in mmap["full"]:  return mmap["full"][(pl, dd, b)]
    if (pl, dd)    in mmap["pl_dd"]: return mmap["pl_dd"][(pl, dd)]
    if pl          in mmap["pl"]:    return mmap["pl"][pl]
    return mmap["global"]

# === CELL: masks ============================================================
def build_masks(pred: pd.DataFrame) -> pd.DataFrame:
    has_geo = pred["geometry_source"] != "unavailable"
    r_lt_1  = pred["rhat"] < 1.0
    m = pd.DataFrame(index=pred.index)
    m["C2_X1both"] = has_geo & r_lt_1 & (pred["p_sl"] > PRESENCE_CUT) & (pred["p_tp"] > PRESENCE_CUT)
    m["C1_X1all"]  = has_geo & r_lt_1
    m["C3_X5"]     = has_geo & (pred["p_sl"] > PRESENCE_CUT) & (pred["p_tp"] < PRESENCE_CUT)
    m["C4_X7"]     = (pred["m_hat"] >= M_THRESHOLD) & pred["prior_loss"].notna()
    m["P1"]        = (pred["size_ratio"] > 2.5) & (pred["prior_loss"] == 1)
    return m.fillna(False)

# === CELL: estimand + bootstrap + holm ======================================
def per_lot(df):
    return (df["reverseProfit"] / df["amount"]).replace([np.inf, -np.inf], np.nan)

def theta(df_sel):
    v = per_lot(df_sel).dropna()
    return float(v.mean()) if len(v) else np.nan

def account_clustered_boot(df_sel, n_boot=N_BOOT, seed=SEED):
    v = per_lot(df_sel)
    d = df_sel.assign(_pl=v).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2:
        return np.nan, np.nan, np.nan, np.array([])
    groups = [g["_pl"].to_numpy() for _, g in d.groupby("accountId")]
    rng = np.random.default_rng(seed); A = len(groups); boot = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, A, A)
        boot[b] = np.concatenate([groups[j] for j in pick]).mean()
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(d["_pl"].mean()), float(lo), float(hi), boot

def null_centred_p(theta_hat, boot):
    if not len(boot) or np.isnan(theta_hat):
        return np.nan
    centred = boot - theta_hat
    return (1 + int(np.sum(np.abs(centred) >= abs(theta_hat)))) / (len(boot) + 1)

def holm(pvals):
    items = sorted([(p, i) for i, p in enumerate(pvals)],
                   key=lambda x: (np.inf if np.isnan(x[0]) else x[0]))
    m = len(items); adj = [np.nan] * m; running = 0.0
    for rank, (p, i) in enumerate(items):
        if np.isnan(p):
            adj[i] = np.nan; continue
        running = max(running, (m - rank) * p)
        adj[i] = min(running, 1.0)
    return adj

def format_result_row(name, r):
    """REPORTING ONLY. Applies to ANY selector in the family, primary or not: if it has
    zero coverage (n == 0) it is NON-ESTIMABLE — effect, CI and p-value are reported as
    'undefined'. It is never described as null, zero-effect, PASS or FAIL. Its p-value is
    retained as NaN in the Holm input and the declared family size stays at four."""
    if r["n"] == 0:
        return (f"{name:11s} n=0      status=NON-ESTIMABLE   effect=undefined  "
                f"CI=undefined  p=undefined   [Holm input retained as NaN; family size = 4]")
    return (f"{name:11s} n={r['n']:6d}  theta={r['theta']:+7.2f}/lot  "
            f"CI[{r['ci'][0]:+6.2f},{r['ci'][1]:+6.2f}]  p={r['p']:.4f}  "
            f"holm={r['holm_p']:.4f}  signs={r['signs'][0]}/{r['signs'][1]}")

def c2_verdict(H, M, S):
    if H and M and S:         return "PASS"
    if H and M and not S:     return "INCONSISTENT"
    if H and not M:           return "SIGNIFICANT-BUT-NEGLIGIBLE"
    if not H and M and S:     return "PARTIAL"
    if not H and M and not S: return "INDETERMINATE"
    return "FAIL"

def mde_preflight(train_sel_df, n_eval_accounts, alpha=ALPHA, power=0.8):
    """Min detectable per-lot effect. Uses TRAIN account-level variance + EVAL coverage
    (a pre-outcome count). No test-period reverseProfit is read here."""
    from scipy.stats import norm
    v = per_lot(train_sel_df); d = train_sel_df.assign(_pl=v).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2 or n_eval_accounts < 2:
        return np.nan
    sd = d.groupby("accountId")["_pl"].mean().std(ddof=1)
    se = sd / np.sqrt(n_eval_accounts)
    return float((norm.ppf(1 - alpha / 2) + norm.ppf(power)) * se)

# === CELL: eligibility audit ================================================
def eligibility_audit(df):
    """Count what the strict-time rule EXCLUDES (spec 1/5: ties are excluded AND counted).

    equal_timestamp_excluded : prior close == this open exactly -> ineligible (no ID tie-break)
    prior_still_open_at_t    : an earlier-opened trade had not closed when t opened
    """
    ties = 0; still_open = 0
    for _, g in df.groupby("accountId", sort=False):
        to = g["openDateTime"].to_numpy(); tc = g["closeDateTime"].to_numpy()
        n = len(g)
        for i in range(n):
            other = np.ones(n, dtype=bool); other[i] = False
            ties       += int(np.sum((tc == to[i]) & other))
            still_open += int(np.sum((to < to[i]) & (tc > to[i]) & other))
    return {"rows": len(df), "accounts": int(df["accountId"].nunique()),
            "equal_timestamp_excluded": ties, "prior_still_open_at_t": still_open}

# === CELL: stage-3 leakage self-tests =======================================
def stage3_truncation_test(panel_labeled, cohort, mmap, n_samples=100, seed=SEED):
    """For sampled trades: predictions from full history == predictions from history
    truncated to closeDateTime < t.openDateTime. Proves nothing later leaks in."""
    rng = np.random.default_rng(seed)
    cand = panel_labeled.index.to_numpy()
    take = rng.choice(cand, size=min(n_samples, len(cand)), replace=False)
    keys = ["p_sl", "p_tp", "rhat", "m_hat", "prior_loss", "size_ratio", "trade_number"]
    fails = 0
    for ix in take:
        t = panel_labeled.loc[ix]
        acct = panel_labeled[panel_labeled["accountId"] == t["accountId"]]
        full = predict_one(t, acct, cohort, mmap)
        trunc = acct[acct["closeDateTime"] < t["openDateTime"]]
        cut = predict_one(t, trunc, cohort, mmap)
        for kk in keys:
            a, b = full[kk], cut[kk]
            if pd.isna(a) and pd.isna(b): continue
            if pd.isna(a) != pd.isna(b) or not np.isclose(float(a), float(b), rtol=1e-9, atol=1e-9):
                fails += 1; break
    return dict(n=len(take), failures=fails, passed=(fails == 0))

def stage3_selfrow_test(panel_labeled, cohort, mmap, n_samples=100, seed=SEED):
    """Mutate a trade's OWN slPrice/tpPrice/close/outcome-derived labels; its own
    prediction must not change (the predictor never reads them)."""
    rng = np.random.default_rng(seed + 1)
    cand = panel_labeled.index.to_numpy()
    take = rng.choice(cand, size=min(n_samples, len(cand)), replace=False)
    keys = ["p_sl", "p_tp", "rhat", "m_hat", "prior_loss", "size_ratio", "trade_number"]
    fails = 0
    for ix in take:
        t = panel_labeled.loc[ix]
        acct = panel_labeled[panel_labeled["accountId"] == t["accountId"]]
        base = predict_one(t, acct, cohort, mmap)
        mut = acct.copy()
        for col, bad in [("has_sl", not bool(mut.at[ix, "has_sl"])), ("has_tp", not bool(mut.at[ix, "has_tp"])),
                         ("ell_sl", 999.0), ("ell_tp", -999.0), ("d_sl", 1e9), ("d_tp", 1e9)]:
            mut.at[ix, col] = bad
        t_mut = mut.loc[ix]
        after = predict_one(t_mut, mut, cohort, mmap)
        for kk in keys:
            a, b = base[kk], after[kk]
            if pd.isna(a) and pd.isna(b): continue
            if pd.isna(a) != pd.isna(b) or not np.isclose(float(a), float(b), rtol=1e-9, atol=1e-9):
                fails += 1; break
    return dict(n=len(take), failures=fails, passed=(fails == 0))
