"""C22 Stage 3 — leakage-safe habit reconstruction and the frozen abstention policy.

WHAT THIS MODEL DOES
--------------------
It reconstructs, from strictly pre-trade information, the stop/target geometry a trader
*habitually* ends up with, emits the four pre-declared candidate selectors for MONITORING,
and then abstains.

WHY IT ABSTAINS
---------------
Under the locked validation (spec v1.9) none of the pre-declared candidate signals was
successfully validated on the once-opened holdout: the primary leakage-safe X1
reconstruction (C2) FAILED. Promoting C3, P1 or any other candidate after seeing the
holdout would be post-hoc. The frozen operational decision is therefore NO_ACTION on every
trade. Candidate flags are emitted for monitoring and explainability only and must never be
read as recommended actions.

THE LEAKAGE GUARANTEE
---------------------
A trade's prediction is a function of ONLY that trade's order-time fields plus ELIGIBLE
PRIOR history. The current row's own slPrice/tpPrice/closePrice/outcome can never enter its
own prediction -- enforced structurally (the current-feature function is handed only the
allowlisted columns) AND by a runtime assertion (spec 6).

TWO HISTORY CLOCKS (spec 1, 2c)
-------------------------------
  * geometry, C4 state, and P1 prior_loss : prior.closeDateTime <  current.openDateTime
  * P1 prior_lot_mean (same campaign)     : prior.openDateTime  <  current.openDateTime
Equal timestamps are EXCLUDED from close-clock history. There is no trade-ID tie-break,
because trade IDs are not proven chronological.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from config import (ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS, DECISION_NO_ACTION,
                    EVAL_CAMPAIGNS, K_SHRINK, M_MIN_SUPPORT, M_THRESHOLD, MODEL_VERSION,
                    PRESENCE_CUT, REASON_NO_SIGNAL, SPEC_VERSION, START_BALANCE,
                    TRAIN_MAX_CAMPAIGN)
from loader import load_panel, resolve_source_files

# ---------------------------------------------------------------------------
# 1. Runtime column-allowlist enforcement (spec 6 -- the assertion the frozen
#    confirmatory artefact declared but never executed)
# ---------------------------------------------------------------------------

class LeakageError(AssertionError):
    """Raised when a banned current-trade field reaches current-feature construction."""


def assert_current_allowlist(df: pd.DataFrame) -> pd.DataFrame:
    """Reject any banned current-trade column; require exactly the allowed set.

    This is the runtime guard required by spec 6. It is deliberately strict: it fails on a
    banned column being *present*, not merely on it being *used*.
    """
    cols = list(df.columns)
    banned = [c for c in cols if c in BANNED_CURRENT_COLS]
    if banned:
        raise LeakageError(
            f"LEAKAGE GUARD: banned current-trade column(s) reached current-feature "
            f"construction: {banned}. Permitted: {ALLOWED_CURRENT_COLS}")
    missing = [c for c in ALLOWED_CURRENT_COLS if c not in cols]
    if missing:
        raise LeakageError(f"LEAKAGE GUARD: missing required current columns: {missing}")
    extra = [c for c in cols if c not in ALLOWED_CURRENT_COLS]
    if extra:
        raise LeakageError(
            f"LEAKAGE GUARD: unexpected current-trade column(s): {extra}. "
            f"The current-feature function accepts exactly {ALLOWED_CURRENT_COLS}.")
    return df


# ---------------------------------------------------------------------------
# 2. Historical label layer (kept strictly separate from current-trade features)
# ---------------------------------------------------------------------------

HISTORY_COLS = ["accountId", "campaign", "openDateTime", "closeDateTime", "amount",
                "netProfit", "has_sl", "has_tp", "ell_sl", "ell_tp", "d_sl"]


def build_history(panel: pd.DataFrame) -> pd.DataFrame:
    """Derive the habit labels used ONLY as prior history.

    These columns come from slPrice/tpPrice and are therefore valid *historical* labels but
    are never admissible as current-trade inputs. `closeDateTime` lives here -- inside the
    historical eligibility layer -- and never reaches current-feature construction.
    """
    df = panel.copy()
    df["has_sl"] = df["slPrice"].notna()
    df["has_tp"] = df["tpPrice"].notna()
    d_sl = (df["slPrice"] - df["openPrice"]).abs()
    d_tp = (df["tpPrice"] - df["openPrice"]).abs()
    df["d_sl"], df["d_tp"] = d_sl, d_tp
    with np.errstate(divide="ignore", invalid="ignore"):
        df["ell_sl"] = np.where(df["has_sl"] & (d_sl > 0),
                                np.log(d_sl / df["openPrice"]), np.nan)
        df["ell_tp"] = np.where(df["has_tp"] & (d_tp > 0),
                                np.log(d_tp / df["openPrice"]), np.nan)
    return df


def _account_arrays(sub: pd.DataFrame) -> dict:
    return dict(to=sub["openDateTime"].to_numpy(), tc=sub["closeDateTime"].to_numpy(),
                cp=sub["campaign"].to_numpy(), amount=sub["amount"].to_numpy(float),
                net=sub["netProfit"].to_numpy(float), hsl=sub["has_sl"].to_numpy(bool),
                htp=sub["has_tp"].to_numpy(bool), esl=sub["ell_sl"].to_numpy(float),
                etp=sub["ell_tp"].to_numpy(float), dsl=sub["d_sl"].to_numpy(float))


# ---------------------------------------------------------------------------
# 3. Shrinkage helpers
# ---------------------------------------------------------------------------

def shrink(own, n, fallback, k=K_SHRINK):
    """estimate = w*own + (1-w)*fallback, w = n/(n+k). More history -> trust own more."""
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


def _source_label(n_sc_stop, n_acc_stop, cohort_ell):
    if np.isnan(cohort_ell) and n_acc_stop == 0:
        return "unavailable"
    if n_sc_stop >= 3:
        return "same_campaign"
    if n_sc_stop >= 1:
        return "blended"
    if n_acc_stop >= 1:
        return "account"
    return "cohort"


def _trade_bucket(tn):
    tn = np.asarray(tn)
    return np.where(tn <= 3, "1-3", np.where(tn <= 10, "4-10", "11+"))


def apply_state_multiplier(mmap, prior_loss, in_dd, trade_number):
    """Look up the frozen m_hat(state); descend the fixed fallback hierarchy."""
    if mmap is None or pd.isna(prior_loss):
        return np.nan
    pl = "loss" if prior_loss == 1 else "nonloss"
    dd, b = int(in_dd), str(_trade_bucket([trade_number])[0])
    for key, table in ((f"{pl}|{dd}|{b}", mmap["full"]),
                       (f"{pl}|{dd}", mmap["pl_dd"]),
                       (pl, mmap["pl"])):
        if key in table:
            return table[key]
    return mmap["global"]


# ---------------------------------------------------------------------------
# 4. The per-trade predictor -- the core leakage guarantee
# ---------------------------------------------------------------------------

def _predict_point(to_i, camp_i, amt_i, H, cohort, mmap, k=K_SHRINK):
    """Predict habitual geometry + state + P1 inputs for ONE trade.

    Reads only (to_i, camp_i, amt_i) -- the target's order-time fields -- plus eligible
    prior history H. The target's own labels are structurally unreachable here.
    """
    close_elig = H["tc"] < to_i          # strict prior close; equal timestamps excluded
    open_elig  = H["to"] < to_i          # strict prior open
    sc_close   = close_elig & (H["cp"] == camp_i)
    sc_open    = open_elig  & (H["cp"] == camp_i)

    n_sc_all, n_acc_all = int(sc_close.sum()), int(close_elig.sum())
    sc_st, ac_st = sc_close & H["hsl"], close_elig & H["hsl"]
    sc_tp, ac_tp = sc_close & H["htp"], close_elig & H["htp"]
    n_sc_stop, n_acc_stop = int(sc_st.sum()), int(ac_st.sum())

    p_sl = shrink(_mean(H["hsl"], sc_close), n_sc_all,
                  shrink(_mean(H["hsl"], close_elig), n_acc_all, cohort["p_sl"], k), k)
    p_tp = shrink(_mean(H["htp"], sc_close), n_sc_all,
                  shrink(_mean(H["htp"], close_elig), n_acc_all, cohort["p_tp"], k), k)
    # Distances are shrunk on the LOG scale, then compared -- so r_hat = exp(l_tp - l_sl)
    # is a genuine risk:reward ratio.
    ell_sl = shrink(_median(H["esl"], sc_st), n_sc_stop,
                    shrink(_median(H["esl"], ac_st), n_acc_stop, cohort["ell_sl"], k), k)
    ell_tp = shrink(_median(H["etp"], sc_tp), int(sc_tp.sum()),
                    shrink(_median(H["etp"], ac_tp), int(ac_tp.sum()), cohort["ell_tp"], k), k)
    M_sl = _median(H["dsl"], ac_st)
    gsrc = _source_label(n_sc_stop, n_acc_stop, cohort["ell_sl"])

    trade_number = int(sc_open.sum()) + 1
    plm = _mean(H["amount"], sc_open)          # P1 prior_lot_mean -- OPEN clock (spec 2c)
    size_ratio = (amt_i / plm) if (plm == plm and plm > 0) else np.nan
    equity = START_BALANCE + (H["net"][sc_close].sum() if sc_close.any() else 0.0)
    in_dd = int(equity < START_BALANCE)
    if sc_close.any():                          # P1 prior_loss -- CLOSE clock (spec 2c)
        idxs = np.where(sc_close)[0]
        last = idxs[np.argmax(H["tc"][idxs])]
        prior_loss = 1.0 if H["net"][last] < 0 else 0.0
    else:
        prior_loss = np.nan

    return dict(
        p_sl=p_sl, p_tp=p_tp, ell_hat_sl=ell_sl, ell_hat_tp=ell_tp,
        rhat=np.exp(ell_tp - ell_sl), M_sl=M_sl, geometry_source=gsrc,
        trade_number=trade_number, prior_lot_mean=plm, size_ratio=size_ratio,
        in_drawdown=in_dd, prior_loss=prior_loss,
        m_hat=apply_state_multiplier(mmap, prior_loss, in_dd, trade_number),
        n_prior_stops_campaign=n_sc_stop, n_prior_stops_account=n_acc_stop,
        w_campaign=n_sc_stop / (n_sc_stop + k), w_account=n_acc_stop / (n_acc_stop + k),
    )


def predict_all(current_trades: pd.DataFrame, history: pd.DataFrame, cohort: dict,
                mmap=None, k: int = K_SHRINK) -> pd.DataFrame:
    """Predict for every current trade. `current_trades` must carry ONLY the allowlist."""
    if len(current_trades) == 0:
        raise RuntimeError(
            "ENVIRONMENT/INPUT ERROR: empty current-trade set. This is an input-scope "
            "fault, not selector zero-coverage, and is never NON-ESTIMABLE.")
    if len(history) == 0:
        raise RuntimeError("ENVIRONMENT/INPUT ERROR: empty history pool.")
    assert_current_allowlist(current_trades)          # spec 6 runtime guard

    hist_by = {a: _account_arrays(g) for a, g in history.groupby("accountId", sort=False)}
    empty = dict(to=np.array([], "datetime64[ns]"), tc=np.array([], "datetime64[ns]"),
                 cp=np.array([]), amount=np.array([]), net=np.array([]),
                 hsl=np.array([], bool), htp=np.array([], bool),
                 esl=np.array([]), etp=np.array([]), dsl=np.array([]))
    rows, idx = [], []
    for a, g in current_trades.groupby("accountId", sort=False):
        H = hist_by.get(a, empty)
        to = g["openDateTime"].to_numpy(); cp = g["campaign"].to_numpy()
        amt = g["amount"].to_numpy(float)
        for i in range(len(g)):
            rows.append(_predict_point(to[i], cp[i], amt[i], H, cohort, mmap, k))
            idx.append(g.index[i])
    return pd.DataFrame(rows, index=idx).reindex(current_trades.index)


# ---------------------------------------------------------------------------
# 5. Candidate selectors -- MONITORING ONLY, never actions
# ---------------------------------------------------------------------------

def build_candidate_flags(pred: pd.DataFrame) -> pd.DataFrame:
    """The four pre-declared candidate selectors plus P1. None triggers an action."""
    has_geo = pred["geometry_source"] != "unavailable"
    r_lt_1 = pred["rhat"] < 1.0
    m = pd.DataFrame(index=pred.index)
    m["C2_X1both"] = has_geo & r_lt_1 & (pred["p_sl"] > PRESENCE_CUT) & (pred["p_tp"] > PRESENCE_CUT)
    m["C1_X1all"] = has_geo & r_lt_1
    m["C3_X5"] = has_geo & (pred["p_sl"] > PRESENCE_CUT) & (pred["p_tp"] < PRESENCE_CUT)
    m["C4_X7"] = (pred["m_hat"] >= M_THRESHOLD) & pred["prior_loss"].notna()
    m["P1"] = (pred["size_ratio"] > 2.5) & (pred["prior_loss"] == 1)
    return m.fillna(False)


# ---------------------------------------------------------------------------
# 6. Fitting (training campaigns only) and the frozen artifact
# ---------------------------------------------------------------------------

def fit_cohort(train_history: pd.DataFrame) -> dict:
    return {"p_sl": float(train_history["has_sl"].mean()),
            "p_tp": float(train_history["has_tp"].mean()),
            "ell_sl": float(np.nanmedian(train_history["ell_sl"].to_numpy())),
            "ell_tp": float(np.nanmedian(train_history["ell_tp"].to_numpy()))}


def fit_state_multiplier(train_pred: pd.DataFrame, train_history: pd.DataFrame,
                         min_support: int = M_MIN_SUPPORT) -> dict:
    """Pooled median stop-widening ratio in 12 pre-trade state cells. Training only."""
    d = train_pred.join(train_history[["has_sl", "d_sl"]])
    d = d[d["has_sl"].fillna(False) & d["M_sl"].notna() & (d["M_sl"] > 0)
          & d["prior_loss"].notna()].copy()
    if not len(d):
        return {"full": {}, "pl_dd": {}, "pl": {}, "global": 1.0}
    d["rho"] = d["d_sl"] / d["M_sl"]
    d["pl"] = d["prior_loss"].map({1.0: "loss", 0.0: "nonloss"})
    d["dd"] = d["in_drawdown"].astype(int)
    d["bucket"] = _trade_bucket(d["trade_number"].to_numpy())

    def med_map(cols, joiner):
        g = d.groupby(cols)["rho"]
        med, cnt = g.median(), g.size()
        return {joiner(kk): float(med[kk]) for kk in med.index if cnt[kk] >= min_support}

    return {"full": med_map(["pl", "dd", "bucket"], lambda t: f"{t[0]}|{t[1]}|{t[2]}"),
            "pl_dd": med_map(["pl", "dd"], lambda t: f"{t[0]}|{t[1]}"),
            "pl": med_map(["pl"], lambda t: t),
            "global": float(d["rho"].median())}


def fit_model_artifact(trades_dir: str | Path,
                       train_max_campaign: int = TRAIN_MAX_CAMPAIGN) -> dict:
    """Fit every quantity on training campaigns only and return the frozen artifact."""
    train = build_history(load_panel(trades_dir, max_campaign=train_max_campaign))
    cohort = fit_cohort(train)
    tr_pred = predict_all(train[ALLOWED_CURRENT_COLS], train, cohort, mmap=None)
    mmap = fit_state_multiplier(tr_pred, train)
    return {
        "model_version": MODEL_VERSION,
        "spec_version": SPEC_VERSION,
        "decision_policy": DECISION_NO_ACTION,
        "reason_code": REASON_NO_SIGNAL,
        "fitted_on_campaigns_max": train_max_campaign,
        "eval_campaigns": EVAL_CAMPAIGNS,
        "k_shrink": K_SHRINK,
        "presence_cut": PRESENCE_CUT,
        "m_threshold": M_THRESHOLD,
        "m_min_support": M_MIN_SUPPORT,
        "floor_per_lot": 26.00,
        "campaign_sign_min": 9,
        "alpha": 0.05,
        "n_boot": 2000,
        "seed": 42,
        "cohort_prior": cohort,
        "state_multiplier": mmap,
        "allowed_current_cols": ALLOWED_CURRENT_COLS,
        "banned_current_cols": BANNED_CURRENT_COLS,
    }


def artifact_sha256(artifact: dict) -> str:
    payload = {k: v for k, v in artifact.items() if k != "artifact_sha256"}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def save_artifact(artifact: dict, path: str | Path) -> str:
    artifact = dict(artifact)
    artifact["artifact_sha256"] = artifact_sha256(artifact)
    Path(path).write_text(json.dumps(artifact, indent=2, sort_keys=True))
    return artifact["artifact_sha256"]


def load_artifact(path: str | Path) -> dict:
    a = json.loads(Path(path).read_text())
    recorded = a.get("artifact_sha256")
    if recorded and recorded != artifact_sha256(a):
        raise RuntimeError("MODEL ARTIFACT INTEGRITY FAILURE: sha256 mismatch")
    return a


# ---------------------------------------------------------------------------
# 7. THE ENTRY POINT
# ---------------------------------------------------------------------------

def predict_decisions(current_trades: pd.DataFrame, history: pd.DataFrame,
                      model_artifact: dict) -> pd.DataFrame:
    """One decision row per input trade. The decision is ALWAYS NO_ACTION.

    `current_trades` -- rows to score; must contain the allowlist columns (plus an
                        optional `row_id`, which is carried through untouched).
    `history`        -- the historical pool (already passed through build_history()).
    `model_artifact` -- frozen quantities fitted on campaigns <= 52.

    Candidate flags are emitted for MONITORING ONLY. They are never recommended actions.
    """
    cohort = model_artifact["cohort_prior"]
    mmap = model_artifact["state_multiplier"]
    k = int(model_artifact["k_shrink"])

    row_id = (current_trades["row_id"] if "row_id" in current_trades.columns
              else pd.Series(current_trades.index.astype(str), index=current_trades.index))

    feats = current_trades[ALLOWED_CURRENT_COLS]          # allowlist slice -> guard runs
    pred = predict_all(feats, history, cohort, mmap=mmap, k=k)
    flags = build_candidate_flags(pred)

    out = pd.DataFrame(index=current_trades.index)
    out["row_id"] = row_id
    out["accountId"] = current_trades["accountId"]
    out["campaign"] = current_trades["campaign"]
    out["openDateTime"] = current_trades["openDateTime"]
    # --- the frozen operational decision -----------------------------------
    out["decision"] = DECISION_NO_ACTION
    out["fade_flag"] = 0
    out["reason_code"] = REASON_NO_SIGNAL
    # --- monitoring only ----------------------------------------------------
    for c in ["C2_X1both", "C1_X1all", "C3_X5", "C4_X7", "P1"]:
        out[f"monitor_{c}"] = flags[c].astype(int)
    # --- provenance / coverage diagnostics (spec 5 publication requirement) --
    out["geometry_source"] = pred["geometry_source"]
    out["n_prior_stops_campaign"] = pred["n_prior_stops_campaign"]
    out["n_prior_stops_account"] = pred["n_prior_stops_account"]
    out["w_campaign"] = pred["w_campaign"].round(6)
    out["w_account"] = pred["w_account"].round(6)
    out["coverage_status"] = np.where(
        pred["geometry_source"].eq("unavailable"), "no_geometry_estimate", "estimated")
    out["model_version"] = model_artifact["model_version"]
    out["spec_version"] = model_artifact["spec_version"]
    out["model_artifact_sha256"] = model_artifact.get(
        "artifact_sha256", artifact_sha256(model_artifact))

    assert (out["decision"] == DECISION_NO_ACTION).all(), "decision column must be NO_ACTION"
    assert (out["fade_flag"] == 0).all(), "fade_flag must be 0"
    assert len(out) == len(current_trades), "one output row per input trade"
    return out


def score_directory(trades_dir: str | Path, model_artifact: dict) -> pd.DataFrame:
    """Convenience: load a directory, score every trade, return the decision frame."""
    panel = build_history(load_panel(trades_dir))
    return predict_decisions(panel, panel, model_artifact)


# ---------------------------------------------------------------------------
# 8. Locked evaluation machinery (used by the backtest; not by scoring)
# ---------------------------------------------------------------------------

def per_lot(df: pd.DataFrame) -> pd.Series:
    """reverseProfit per lot. Already net of the $7/lot -- NEVER subtract it again."""
    return (df["reverseProfit"] / df["amount"]).replace([np.inf, -np.inf], np.nan)


def theta(df_sel: pd.DataFrame) -> float:
    """The locked estimand: equal-weighted mean of per-trade reverseProfit/amount."""
    v = per_lot(df_sel).dropna()
    return float(v.mean()) if len(v) else float("nan")


def account_clustered_boot(df_sel: pd.DataFrame, n_boot: int = 2000, seed: int = 42):
    """Percentile bootstrap clustered by ACCOUNT (accounts resampled whole)."""
    d = df_sel.assign(_pl=per_lot(df_sel)).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2:
        return float("nan"), float("nan"), float("nan"), np.array([])
    groups = [g["_pl"].to_numpy() for _, g in d.groupby("accountId")]
    rng = np.random.default_rng(seed)
    A = len(groups)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, A, A)
        boot[b] = np.concatenate([groups[j] for j in pick]).mean()
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(d["_pl"].mean()), float(lo), float(hi), boot


def mde_preflight(train_sel: pd.DataFrame, n_eval_accounts: int,
                  alpha: float = 0.05, power: float = 0.8) -> float:
    """Minimum detectable per-lot effect: TRAIN variance + EVAL coverage only."""
    from scipy.stats import norm
    d = train_sel.assign(_pl=per_lot(train_sel)).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2 or n_eval_accounts < 2:
        return float("nan")
    sd = d.groupby("accountId")["_pl"].mean().std(ddof=1)
    return float((norm.ppf(1 - alpha / 2) + norm.ppf(power)) * sd / np.sqrt(n_eval_accounts))
