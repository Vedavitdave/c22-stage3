#!/usr/bin/env python3
"""Direction-aware fade sprint: scope guard and the FROZEN feature family.

CAMPAIGNS 33-66 ONLY. A hard runtime assertion refuses any resolved file or loaded row
belonging to campaigns 67-82, before anything is opened.

THE ONE PLACE THIS IS STRICTER THAN THE AUDITED PIPELINE
---------------------------------------------------------
`market.attach` takes the newest bar with `t_bar < t_trade`. A bar stamped `t_bar` covers
`[t_bar, t_bar + 1min)`, so for a trade at 10:30:45 that rule returns the 10:30 bar -- a bar
that had NOT finished when the trade was placed. For a breach-risk model that is a minor
contamination; for a DIRECTIONAL model it is fatal, because the in-progress minute contains
the very move the trade is about to be judged against.

So the directional features anchor on the last bar satisfying `t_bar + 1min <= t_trade`.
The audited function is neither modified nor redefined -- the behavioural features still use
it exactly as locked. Only the new market-direction features use the conservative anchor.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(REPO / "stage4" / "innovation"))
sys.path.insert(0, str(REPO / "stage4" / "code"))
sys.path.insert(0, str(REPO / "code"))


import s4loader                                        # noqa: E402
import seal                                            # noqa: E402
import sprint_features as sf                           # noqa: E402

DEV_MIN, DEV_MAX = 33, 66
BAR_MINUTES = 1
EXT_GUARD = 1e-6

MARKET_DIR_FEATURES = [
    "side_sign", "ret_1m", "ret_5m", "ret_15m", "ret_30m",
    "side_ret_5m", "side_ret_15m", "side_ret_30m",
    "vol_5m", "vol_30m", "extension_15m", "hour_sin", "hour_cos",
]
BEHAVIOUR_FEATURES = [
    "prior_loss", "prior_loss_streak", "log_size_ratio", "prior_loss_x_log_size_ratio",
    "drawdown_used_frac", "in_drawdown", "trade_number", "mins_since_prev_close",
    "p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp",
    "n_prior_closed_campaign", "n_prior_stops_campaign",
]
FROZEN_FEATURES = MARKET_DIR_FEATURES + BEHAVIOUR_FEATURES
SENTINEL_FEATURES = ["sentinel_oos", "sent_x_extension", "sent_x_loss_escalation"]

BANNED_AS_PREDICTOR = [
    "profit", "netProfit", "reverseProfit", "closePrice", "closeDateTime", "durationSec",
    "slPrice", "tpPrice", "commission", "swap", "openTradeCrossPrice",
    "closeTradeCrossPrice", "fade_value_per_lot", "target",
    "accountId", "person_id", "account_key", "email", "EMAIL", "ACCOUNT",
    "ip_address", "IP ADDRESS", "device_id", "telegram_username",
    "multiple_account_compliance_breach", "compliance_status", "linked_account_count",
]


class ScopeError(RuntimeError):
    """Raised when anything outside campaigns 33-66 is about to be touched."""


def assert_dev_scope(campaigns, where: str) -> None:
    """Hard runtime scope assertion. Refuses 67-82 and anything outside the study range."""
    cs = sorted({int(c) for c in campaigns})
    sealed = [c for c in cs if c > DEV_MAX]
    if sealed:
        raise ScopeError(
            f"SCOPE VIOLATION at {where}: campaigns {sealed} are sealed holdout material. "
            f"This sprint is development-only and may never touch campaigns above "
            f"{DEV_MAX}. Refusing.")
    outside = [c for c in cs if c < DEV_MIN]
    if outside:
        raise ScopeError(f"SCOPE VIOLATION at {where}: campaigns {outside} are below "
                         f"{DEV_MIN} and are not part of this study.")


def load_dev_panel(trades_dir: str) -> pd.DataFrame:
    """Campaigns 33-66. The seal runs at path level before any file is opened."""
    resolved = s4loader.resolve_scope(trades_dir, max_campaign=DEV_MAX, allow_holdout=False)
    assert_dev_scope(resolved.keys(), "resolved source files")
    panel = s4loader.load_development(trades_dir)
    assert_dev_scope(panel["campaign"].unique(), "loaded rows")
    seal.require_dev_only(panel["campaign"].unique())
    return panel


def audit_side_values(panel: pd.DataFrame) -> dict:
    """Audit the raw `side` column BEFORE encoding it. Never guess a direction."""
    vals = sorted(str(v).strip().upper() for v in panel["side"].dropna().unique())
    if set(vals) - {"BUY", "SELL"}:
        raise ScopeError(
            f"SIDE AUDIT FAILED: unexpected side value(s) {vals}. A direction-aware model "
            f"cannot guess which way an unrecognised side points. Refusing.")
    counts = panel["side"].str.strip().str.upper().value_counts().to_dict()
    return {"values": vals, "counts": {k: int(v) for k, v in counts.items()}}


def _completed_bar_index(bar_t: np.ndarray, open_t: np.ndarray) -> np.ndarray:
    """Index of the last bar that had FULLY COMPLETED before each trade open.

    A bar stamped `t_bar` completes at `t_bar + 1min`. `searchsorted(..., "right") - 1` on
    the completion times gives the last bar whose completion is <= the open time. -1 means
    no completed bar exists yet.
    """
    completion = bar_t + np.timedelta64(BAR_MINUTES, "m")
    return np.searchsorted(completion, open_t, side="right") - 1


def build_market_direction(panel: pd.DataFrame, m1: pd.DataFrame) -> pd.DataFrame:
    """The frozen market-direction block, from completed bars only."""
    bars = m1.sort_values("t").reset_index(drop=True)
    bar_t = bars["t"].to_numpy("datetime64[ns]")
    close = bars["Close"].to_numpy(float)
    logc = np.log(close)
    r1 = np.concatenate([[np.nan], np.diff(logc)])

    open_t = panel["openDateTime"].to_numpy("datetime64[ns]")
    anchor = _completed_bar_index(bar_t, open_t)
    ok = anchor >= 0

    def ret(mins):
        back = anchor - mins
        good = ok & (back >= 0)
        out = np.full(len(panel), np.nan)
        out[good] = logc[anchor[good]] - logc[back[good]]
        return out

    def vol(mins):
        out = np.full(len(panel), np.nan)
        for i in np.where(ok)[0]:
            lo = max(0, anchor[i] - mins + 1)
            w = r1[lo:anchor[i] + 1]
            w = w[np.isfinite(w)]
            if len(w) >= max(3, mins // 3):
                out[i] = w.std(ddof=0)
        return out

    side = panel["side"].astype(str).str.strip().str.upper()
    sign = np.where(side == "BUY", 1.0, np.where(side == "SELL", -1.0, np.nan))

    d = pd.DataFrame(index=panel.index)
    d["side_sign"] = sign
    for m in (1, 5, 15, 30):
        d[f"ret_{m}m"] = ret(m)
    for m in (5, 15, 30):
        d[f"side_ret_{m}m"] = sign * d[f"ret_{m}m"]
    d["vol_5m"] = vol(5)
    d["vol_30m"] = vol(30)
    d["extension_15m"] = d["side_ret_15m"] / (d["vol_30m"] + EXT_GUARD)
    hour = panel["openDateTime"].dt.hour + panel["openDateTime"].dt.minute / 60.0
    d["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    d["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    d["_anchor_age_min"] = np.where(
        ok, (open_t - bar_t[np.clip(anchor, 0, None)]) / np.timedelta64(1, "m"), np.nan)
    return d


def build_behaviour_fold_independent(panel: pd.DataFrame) -> tuple:
    """Everything in the behavioural block that does NOT depend on the fold.

    `within_campaign_habit_stats` is same-campaign only and its own docstring says the
    statistics are fold-independent -- the cohort FALLBACK is the fold-dependent part, and
    it is applied separately, per fold, by `attach_fold_habits`. Fitting that constant once
    over all of 33-66 would let a late campaign's habits inform an early fold, which is a
    leak even though it never touches an outcome.
    """
    state = sf.build_state(panel)
    stats = sf.within_campaign_habit_stats(panel)
    d = pd.DataFrame(index=panel.index)
    for c in ("prior_loss", "prior_loss_streak", "log_size_ratio", "drawdown_used_frac",
              "in_drawdown", "trade_number", "n_prior_closed_campaign"):
        d[c] = state[c]
    d["prior_loss_x_log_size_ratio"] = (
        state["prior_loss"].fillna(0).astype(float) * state["log_size_ratio"])
    # RUNTIME BUG 1, repaired before any result existed. `within_campaign_habit_stats`
    # returns the SUFFICIENT STATISTIC `n_st`; the feature name `n_prior_stops_campaign` is
    # produced downstream by `apply_cohort_habits`. It is therefore fold-dependent in name
    # only and is attached with the other habit columns. Outcome-independent by
    # construction: it is a count of prior stop placements and cannot depend on any result.
    d["mins_since_prev_close"] = _mins_since_prev_close(panel)
    return d, stats


def attach_fold_habits(base: pd.DataFrame, stats: pd.DataFrame, panel: pd.DataFrame,
                       train_campaigns) -> pd.DataFrame:
    """Apply the cohort fallback fitted on TRAINING campaigns only, then return the matrix.

    Called once per fold. The four habit columns are the only fold-dependent features.
    """
    tr = panel[panel["campaign"].isin(list(train_campaigns))]
    if len(tr) == 0:
        raise ScopeError("cohort habits cannot be fitted on an empty training window")
    assert_dev_scope(tr["campaign"].unique(), "cohort habit training window")
    cohort = sf.fit_cohort_habits(tr)
    hab = sf.apply_cohort_habits(stats, cohort)
    out = base.copy()
    for c in ("p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp", "n_prior_stops_campaign"):
        out[c] = hab[c]
    return out[BEHAVIOUR_FEATURES], cohort


def _mins_since_prev_close(panel: pd.DataFrame) -> pd.Series:
    """Minutes since the most recent STRICTLY earlier close in the same campaign-account."""
    out = pd.Series(np.nan, index=panel.index, dtype=float)
    for _, g in panel.groupby(["accountId", "campaign"], sort=False):
        to = g["openDateTime"].to_numpy("datetime64[ns]")
        tc = g["closeDateTime"].to_numpy("datetime64[ns]")
        for i, ix in enumerate(g.index):
            prior = tc[tc < to[i]]
            if len(prior):
                out.loc[ix] = (to[i] - prior.max()) / np.timedelta64(1, "m")
    return out


def assert_no_banned_column(df: pd.DataFrame, where: str) -> pd.DataFrame:
    """Fail-closed on PRESENCE, not use."""
    bad = [c for c in df.columns if c in BANNED_AS_PREDICTOR]
    if bad:
        raise AssertionError(
            f"LEAKAGE GUARD at {where}: banned column(s) reached the model matrix: {bad}.")
    return df


def assert_allowed_inputs(df: pd.DataFrame, expected: list, where: str) -> pd.DataFrame:
    """Runtime input allow-list: the matrix carries EXACTLY the declared features."""
    got, exp = list(df.columns), list(expected)
    if got != exp:
        extra, missing = sorted(set(got) - set(exp)), sorted(set(exp) - set(got))
        raise AssertionError(
            f"INPUT ALLOW-LIST at {where}: matrix columns do not match the frozen family.\n"
            f"  unexpected: {extra}\n  missing   : {missing}")
    return assert_no_banned_column(df, where)


def target_fade_value_per_lot(panel: pd.DataFrame) -> pd.Series:
    """reverseProfit / amount. Already net of the $7/lot cost; nothing is subtracted again."""
    if (panel["amount"] <= 0).any():
        raise ScopeError("DATA ERROR: non-positive amount would divide by zero")
    return panel["reverseProfit"] / panel["amount"]
