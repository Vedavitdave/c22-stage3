#!/usr/bin/env python3
"""Feature construction for the innovation sprint. Campaigns 33-66 only.

TWO THINGS MAKE THIS DIFFERENT FROM THE LOCKED PIPELINE
-------------------------------------------------------
1. **Habit geometry is WITHIN-CAMPAIGN only.** Stage 3 shrinks a trader's stop/target
   habits through an ACCOUNT level that pools across campaigns. The User Data audit
   found an accountId is a reused slot rather than a person across campaigns, so that
   middle level mixes different people. This module keeps the same-campaign level and
   shrinks it straight to a cohort constant, and the cohort constant is re-fitted inside
   every training window.

2. **Nothing is fitted here.** Every distribution-dependent constant -- cohort habit
   rates, the volatility cut, imputation values, scaling -- is passed in, fitted by the
   caller on training campaigns only. A module that fits on the data it is handed cannot
   be used safely inside a walk-forward.

The allow-list assertion from the locked pipeline runs on every call, unchanged.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "stage4" / "code"))
sys.path.insert(0, str(REPO / "code"))

import market as mkt                                  # noqa: E402
import s4loader                                       # noqa: E402
from features import build_entry_features             # noqa: E402
from s4config import ALLOWED_CURRENT_COLS, START_BALANCE  # noqa: E402

DEV_MAX_CAMPAIGN = 66
K_SHRINK = 3                    # same shrinkage constant Stage 3 declared
BREACH_EQUITY = 4_800.0         # 4% maximum drawdown
ALLOWANCE = START_BALANCE - BREACH_EQUITY

# Exhaustive, matching the sprint plan. Strict on presence.
STATE_FEATURES = ["size_ratio", "log_size_ratio", "prior_loss", "prior_loss_streak",
                  "trade_number", "n_prior_open_campaign", "n_prior_closed_campaign",
                  "equity_at_open", "in_drawdown", "drawdown_used_frac"]
HABIT_FEATURES = ["p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp", "n_prior_stops_campaign"]
MARKET_FEATURES = ["mkt_vol_30m", "mkt_bar_age_min"]
BANNED_AS_PREDICTOR = ["closePrice", "closeDateTime", "durationSec", "profit", "netProfit",
                       "commission", "swap", "reverseProfit", "slPrice", "tpPrice",
                       "pl_per_lot", "n_prior_stops_account", "ACCOUNT", "EMAIL",
                       "IP ADDRESS"]


def load_dev_panel(trades_dir: str) -> pd.DataFrame:
    """Campaigns 33-66, file-level seal applied before any file is opened."""
    panel = s4loader.load_development(trades_dir)
    mx = int(panel["campaign"].max())
    print(f"[scope] campaigns loaded: {int(panel['campaign'].min())}-{mx} "
          f"({panel['campaign'].nunique()} campaigns, {len(panel):,} trades)")
    assert mx == DEV_MAX_CAMPAIGN, f"SCOPE ERROR: max campaign loaded is {mx}, must be 66"
    assert panel["campaign"].max() <= DEV_MAX_CAMPAIGN
    return panel


# ---------------------------------------------------------------------------
# within-campaign habit geometry
# ---------------------------------------------------------------------------

def _habit_inputs(panel: pd.DataFrame) -> pd.DataFrame:
    """Close-time fields, valid ONLY as labels of trades that have already closed."""
    d = pd.DataFrame(index=panel.index)
    d["accountId"] = panel["accountId"]
    d["campaign"] = panel["campaign"]
    d["to"] = panel["openDateTime"]
    d["tc"] = panel["closeDateTime"]
    d["has_sl"] = panel["slPrice"].notna()
    d["has_tp"] = panel["tpPrice"].notna()
    dsl = (panel["slPrice"] - panel["openPrice"]).abs()
    dtp = (panel["tpPrice"] - panel["openPrice"]).abs()
    with np.errstate(divide="ignore", invalid="ignore"):
        d["ell_sl"] = np.where(d["has_sl"] & (dsl > 0), np.log(dsl / panel["openPrice"]), np.nan)
        d["ell_tp"] = np.where(d["has_tp"] & (dtp > 0), np.log(dtp / panel["openPrice"]), np.nan)
    return d


def fit_cohort_habits(panel_train: pd.DataFrame) -> dict:
    """Cohort fallbacks, fitted on TRAINING campaigns only. Called once per fold."""
    h = _habit_inputs(panel_train)
    return {"p_sl": float(h["has_sl"].mean()),
            "p_tp": float(h["has_tp"].mean()),
            "ell_sl": float(np.nanmedian(h["ell_sl"])) if h["ell_sl"].notna().any() else np.nan,
            "ell_tp": float(np.nanmedian(h["ell_tp"])) if h["ell_tp"].notna().any() else np.nan}


def _shrink(sample, n, prior, k=K_SHRINK):
    if sample != sample or n == 0:
        return prior
    w = n / (n + k)
    return w * sample + (1 - w) * prior


def within_campaign_habit_stats(panel: pd.DataFrame) -> pd.DataFrame:
    """Sufficient statistics for same-campaign habits, from trades that closed strictly
    before the open. Computed ONCE: these depend on the data, not on the fold.

    No account level: see the module docstring. The cohort fallback is applied separately
    by `apply_cohort_habits`, because the cohort constant is fold-dependent and these
    statistics are not.
    """
    h = _habit_inputs(panel)
    rows, index = [], []
    for _, g in h.groupby(["accountId", "campaign"], sort=False):
        to = g["to"].to_numpy(); tc = g["tc"].to_numpy()
        hsl = g["has_sl"].to_numpy(); htp = g["has_tp"].to_numpy()
        esl = g["ell_sl"].to_numpy(float); etp = g["ell_tp"].to_numpy(float)
        for i, ix in enumerate(g.index):
            elig = tc < to[i]                      # strict prior close, same campaign
            n = int(elig.sum())
            st = elig & hsl
            tp = elig & htp
            n_st, n_tp = int(st.sum()), int(tp.sum())
            # INVESTIGATED, not silenced blindly: nanmedian warns "All-NaN slice" when a
            # trader has prior trades WITH a stop whose distance is unusable. 18 trades in
            # campaigns 33-66 set the stop EXACTLY at the open price, so log(0/price) is
            # undefined; that leaves 4 rows of 46,520 (0.009%) where every eligible stop
            # distance is NaN. Those rows correctly fall back to the cohort constant in
            # `_shrink_vec`, which treats a NaN sample as no sample. The warning is a true
            # statement about a real and harmless data condition, so it is suppressed at the
            # exact call rather than left to fill the test log.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                med_sl = float(np.nanmedian(esl[st])) if n_st else np.nan
                med_tp = float(np.nanmedian(etp[tp])) if n_tp else np.nan
            rows.append((
                float(hsl[elig].mean()) if n else np.nan,
                float(htp[elig].mean()) if n else np.nan,
                med_sl, med_tp, n, n_st, n_tp))
            index.append(ix)
    return pd.DataFrame(rows, index=index,
                        columns=["s_p_sl", "s_p_tp", "s_ell_sl", "s_ell_tp",
                                 "n_closed", "n_st", "n_tp"]).reindex(panel.index)


def fit_cohort_habits_from_base(base_train: pd.DataFrame) -> dict:
    """Cohort fallbacks from the cached base matrix, TRAINING campaigns only.

    The lbl_* columns are close-time fields. They are legitimate here because they
    describe trades that have already CLOSED, and they are aggregated over the training
    window only -- never attached to the row being scored. `assert_no_banned_column`
    refuses the whole lbl_ prefix in any design matrix.
    """
    return {"p_sl": float(base_train["lbl_has_sl"].mean()),
            "p_tp": float(base_train["lbl_has_tp"].mean()),
            "ell_sl": float(np.nanmedian(base_train["lbl_ell_sl"])),
            "ell_tp": float(np.nanmedian(base_train["lbl_ell_tp"]))}


def _shrink_vec(sample, n, prior, k=K_SHRINK):
    sample = np.asarray(sample, float); n = np.asarray(n, float)
    w = n / (n + k)
    out = np.where(np.isnan(sample) | (n == 0), prior, w * sample + (1 - w) * prior)
    return out


def apply_cohort_habits(stats: pd.DataFrame, cohort: dict) -> pd.DataFrame:
    """Turn the fold-independent statistics into features using ONE fold's cohort constants."""
    out = pd.DataFrame(index=stats.index)
    out["p_sl"] = _shrink_vec(stats["s_p_sl"], stats["n_closed"], cohort["p_sl"])
    out["p_tp"] = _shrink_vec(stats["s_p_tp"], stats["n_closed"], cohort["p_tp"])
    out["ell_hat_sl"] = _shrink_vec(stats["s_ell_sl"], stats["n_st"], cohort["ell_sl"])
    out["ell_hat_tp"] = _shrink_vec(stats["s_ell_tp"], stats["n_tp"], cohort["ell_tp"])
    out["n_prior_stops_campaign"] = stats["n_st"].astype(int)
    out["habit_source"] = np.where(stats["n_st"] >= K_SHRINK, "campaign",
                          np.where(stats["n_st"] > 0, "shrunk", "cohort"))
    return out


def within_campaign_behaviour_stats(panel: pd.DataFrame, market: pd.DataFrame) -> pd.DataFrame:
    """Behaviour summaries from SAME-CAMPAIGN trades that closed strictly before the open.

    WHY SAME-CAMPAIGN AND NOT "THIS TRADER'S HISTORY"
    The User Data audit found that an accountId is a reused slot rather than a person
    across campaigns. There is therefore no such thing as "what this trader did before
    this campaign started" -- before the campaign, this account was somebody else. The
    only behaviour attributable to the person now holding the account is what they have
    done inside this campaign, and that is what these columns measure.

    Every input is a completed prior trade. Durations, stop placements and outcomes of
    trades that have already closed are legitimate history; none of them is the current
    trade's own.
    """
    d = pd.DataFrame(index=panel.index)
    d["accountId"] = panel["accountId"]; d["campaign"] = panel["campaign"]
    d["to"] = panel["openDateTime"]; d["tc"] = panel["closeDateTime"]
    d["amount"] = panel["amount"]; d["net"] = panel["netProfit"]
    d["dur"] = panel["durationSec"]
    d["vol"] = market["mkt_vol_30m"].to_numpy()

    rows, index = [], []
    for _, g in d.groupby(["accountId", "campaign"], sort=False):
        to = g["to"].to_numpy(); tc = g["tc"].to_numpy()
        amt = g["amount"].to_numpy(float); net = g["net"].to_numpy(float)
        dur = g["dur"].to_numpy(float); vol = g["vol"].to_numpy(float)
        for i, ix in enumerate(g.index):
            t = to[i]
            closed = tc < t                      # strict prior close
            opened = to < t                      # strict prior open
            n_c = int(closed.sum()); n_o = int(opened.sum())
            if n_o:
                a = amt[opened]
                lot_mean = float(a.mean()); lot_cv = float(a.std(ddof=0) / a.mean()) if a.mean() > 0 else np.nan
            else:
                lot_mean, lot_cv = np.nan, np.nan
            # escalation-after-loss: among prior CLOSED trades, how often the next
            # trade the trader opened was bigger than their running average after a loss
            esc = np.nan
            if n_c >= 2:
                order = np.argsort(tc[closed], kind="stable")
                idxs = np.where(closed)[0][order]
                hits = tot = 0
                for j in range(len(idxs) - 1):
                    if net[idxs[j]] < 0:
                        tot += 1
                        run = amt[idxs[:j + 1]].mean()
                        if run > 0 and amt[idxs[j + 1]] > run:
                            hits += 1
                esc = hits / tot if tot else np.nan
            span_h = ((t - to[opened].min()) / np.timedelta64(1, "h")) if n_o else np.nan
            rows.append((lot_mean, lot_cv, esc,
                         float(np.nanmedian(dur[closed])) if n_c else np.nan,
                         (n_o / span_h) if (span_h == span_h and span_h > 0.5) else np.nan,
                         float(np.nanmean(vol[opened])) if n_o else np.nan))
            index.append(ix)
    return pd.DataFrame(rows, index=index,
                        columns=["b_lot_mean", "b_lot_cv", "b_escalate_after_loss",
                                 "b_median_hold_sec", "b_trades_per_hour",
                                 "b_mean_prior_vol"]).reindex(panel.index)


# ---------------------------------------------------------------------------
# assembly
# ---------------------------------------------------------------------------

def build_state(panel: pd.DataFrame) -> pd.DataFrame:
    """Entry-time state. The allow-list assertion runs inside build_entry_features."""
    f = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    out = f.copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        out["log_size_ratio"] = np.log(f["size_ratio"].where(f["size_ratio"] > 0))
    out["drawdown_used_frac"] = (START_BALANCE - f["equity_at_open"]) / ALLOWANCE
    return out


def build_market(panel: pd.DataFrame, bars: pd.DataFrame) -> pd.DataFrame:
    return mkt.attach(panel, bars, vol_cut=None)[["mkt_vol_30m", "mkt_bar_age_min"]]


def assert_no_banned_column(df: pd.DataFrame) -> pd.DataFrame:
    """Fail-closed on PRESENCE, not use -- the same discipline as the locked pipeline."""
    bad = [c for c in df.columns if c in BANNED_AS_PREDICTOR or c.startswith("lbl_")]
    if bad:
        raise AssertionError(
            f"LEAKAGE GUARD: banned column(s) reached the sprint model matrix: {bad}. "
            f"Permitted: {STATE_FEATURES + HABIT_FEATURES + MARKET_FEATURES} plus declared "
            f"model outputs.")
    return df


def breach_proxy_label(panel: pd.DataFrame) -> pd.Series:
    """The already-declared realised-equity breach PROXY. Label only, never a predictor.

    Identical in definition to prototype/breach_score.breach_proxy_label -- a test
    asserts the two agree row for row on the development panel, so the sprint is not
    quietly scoring a different target from the hand-built score it is compared against.
    """
    out = pd.Series(False, index=panel.index)
    for _, g in panel.groupby(["accountId", "campaign"], sort=False):
        g = g.sort_values("closeDateTime", kind="mergesort")
        equity = START_BALANCE + g["netProfit"].cumsum()
        breached = equity < BREACH_EQUITY
        if not breached.any():
            continue
        first = g.loc[breached, "closeDateTime"].iloc[0]
        out.loc[g.index] = (g["openDateTime"] < first).to_numpy()
    return out
