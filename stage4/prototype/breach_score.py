"""C22 risk-desk breach-risk score -- an explainable monitoring prototype.

WHAT THIS IS AND IS NOT
-----------------------
IS      an operational BREACH-RISK TIER: a declared, transparent points score
        that flags accounts behaving the way accounts behave shortly before they
        blow their 4% drawdown allowance, with the reasons written on the face
        of every alert.
IS NOT  a calibrated breach probability. The supplied data contains only
        realised close-to-close P&L, so the only breach label constructible from
        it is a PROXY -- see `breach_proxy_label` for exactly why it is a proxy
        and what it misses. Calling a tier "a 35% chance of breach" would be an
        unearned claim, so this prototype never does.

WHY IT IS SEPARATE FROM THE FADE TEST
-------------------------------------
The fade strategy answers "should C22 take the other side of this trade?" This
answers "which accounts should a human look at today?" Mixing them would let a
monitoring tool quietly become a second headline result, which is exactly the
multiple-comparisons habit Stage 3 was built to avoid. It is scored, reported
and judged separately, and it can never change the primary verdict.

WEIGHTS ARE DECLARED, NOT FITTED
--------------------------------
Every point value below was written down before the score was evaluated against
anything. Fitting them would (a) invite overfitting on 34 campaigns of
development data and (b) destroy the property that makes the tool usable: a risk
manager can read the reason codes and see precisely why an account is flagged.
The same discipline Stage 3 applied to its shrinkage constant k = 3.

ADMISSIBILITY
-------------
Every input is entry-time or resolved-prior history. The CURRENT trade's
slPrice and tpPrice remain banned -- they are close-time fields, which is what
invalidated eight of nine Stage 2 signals. Historical SL/TP values are used only
from trades that closed STRICTLY BEFORE the current trade opened.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# --- declared point weights (never fitted) -----------------------------------
POINTS = {
    "SIZE_ESCALATION":      25,   # ticket above the locked escalation threshold
    "SIZE_ESCALATION_HIGH": 35,   # ticket above 2.5x the trader's campaign norm
    "LOSS_STATE":           15,   # last resolved trade in this campaign lost
    "LOSS_STREAK":          10,   # two or more consecutive resolved losses
    "NO_STOP_HABIT":        15,   # historically trades without a stop more often than with
    "WIDE_STOP_HABIT":      10,   # habitual stop distance in the frozen top quartile
    "IN_DRAWDOWN":          15,   # equity at open below the $5,000 start balance
    "NEAR_BREACH":          25,   # more than half the 4% allowance already used
    "VOL_SPIKE":            10,   # pre-entry 30-minute volatility in the frozen top quintile
}
SCORE_CAP = 100

TIERS = [(70, "CRITICAL"), (50, "HIGH"), (25, "ELEVATED"), (0, "NORMAL")]

ACTIONS = {
    "CRITICAL": "Escalate now: review the account before the next ticket; consider "
                "reducing B-book exposure or routing subsequent fills.",
    "HIGH":     "Watch actively today: put the account on the desk's live list.",
    "ELEVATED": "Note it: include in the end-of-session review.",
    "NORMAL":   "No action.",
    "ABSTAIN":  "No score issued -- not enough resolved history for this account yet. "
                "Treat as UNKNOWN, never as safe.",
}

START_BALANCE = 5_000.0
BREACH_EQUITY = 4_800.0                       # 4% maximum drawdown
HALF_ALLOWANCE_EQUITY = 4_900.0               # half the allowance consumed


def fit_constants(dev_feats: pd.DataFrame, dev_geometry: pd.DataFrame,
                  dev_market: pd.DataFrame, vol_cut: float,
                  size_threshold: float) -> dict:
    """Freeze the two distribution-dependent cuts on development data only."""
    ell = dev_geometry["ell_hat_sl"].replace([np.inf, -np.inf], np.nan).dropna()
    return {
        "size_threshold": float(size_threshold),
        "size_threshold_high": 2.5,
        "no_stop_habit_cut": 0.5,
        "wide_stop_ell_cut": float(np.quantile(ell, 0.75)) if len(ell) else float("nan"),
        "vol_cut": float(vol_cut),
        "points": dict(POINTS),
        "score_cap": SCORE_CAP,
        "tiers": [list(t) for t in TIERS],
    }


def score(feats: pd.DataFrame, geometry: pd.DataFrame, market: pd.DataFrame | None,
          const: dict) -> pd.DataFrame:
    """One explainable row per trade: tier, points, reasons, support, confidence.

    A trade with no resolved prior history ABSTAINS. Scoring it as zero would
    tell the desk an unknown account is a safe account, which is the opposite of
    the truth: a brand-new account is the one you know least about.
    """
    idx = feats.index
    out = pd.DataFrame(index=idx)
    pts = pd.DataFrame(0, index=idx, columns=list(POINTS))

    sr = feats["size_ratio"]
    high = (sr > const["size_threshold_high"]).fillna(False)
    mid = ((sr > const["size_threshold"]) & ~high).fillna(False)
    pts.loc[mid, "SIZE_ESCALATION"] = POINTS["SIZE_ESCALATION"]
    pts.loc[high, "SIZE_ESCALATION_HIGH"] = POINTS["SIZE_ESCALATION_HIGH"]

    pts.loc[(feats["prior_loss"] == 1).fillna(False), "LOSS_STATE"] = POINTS["LOSS_STATE"]
    pts.loc[feats["prior_loss_streak"] >= 2, "LOSS_STREAK"] = POINTS["LOSS_STREAK"]

    p_sl = geometry["p_sl"]
    pts.loc[(p_sl < const["no_stop_habit_cut"]).fillna(False), "NO_STOP_HABIT"] = \
        POINTS["NO_STOP_HABIT"]
    pts.loc[(geometry["ell_hat_sl"] > const["wide_stop_ell_cut"]).fillna(False),
            "WIDE_STOP_HABIT"] = POINTS["WIDE_STOP_HABIT"]

    eq = feats["equity_at_open"]
    near = (eq < HALF_ALLOWANCE_EQUITY).fillna(False)
    dd = ((eq < START_BALANCE) & ~near).fillna(False)
    pts.loc[dd, "IN_DRAWDOWN"] = POINTS["IN_DRAWDOWN"]
    pts.loc[near, "NEAR_BREACH"] = POINTS["NEAR_BREACH"]

    if market is not None and "mkt_vol_30m_pctile" in market:
        pts.loc[(market["mkt_vol_30m_pctile"] == 1).fillna(False), "VOL_SPIKE"] = \
            POINTS["VOL_SPIKE"]

    raw = pts.sum(axis=1)
    out["breach_risk_points"] = np.minimum(raw, const["score_cap"])

    # --- support and confidence ------------------------------------------------
    n_closed = feats["n_prior_closed_campaign"].astype(int)
    n_stops_acct = geometry["n_prior_stops_account"].fillna(0).astype(int)
    out["supporting_history_trades"] = n_closed
    out["supporting_history_stops_account"] = n_stops_acct
    out["geometry_source"] = geometry["geometry_source"]

    abstain = (n_closed == 0)
    out["abstain"] = abstain

    conf = pd.Series("LOW", index=idx)
    conf[(n_closed >= 3) & (n_stops_acct >= 3)] = "HIGH"
    conf[((n_closed >= 3) & (n_stops_acct < 3)) |
         ((n_closed < 3) & (n_stops_acct >= 3))] = "MEDIUM"
    conf[geometry["geometry_source"].eq("cohort")] = "LOW"
    conf[abstain] = "NONE"
    out["confidence"] = conf

    # TIERS is written highest-first for readability, so apply it lowest-first:
    # each higher band then overwrites the rows that reach it.
    tier = pd.Series("NORMAL", index=idx)
    for cut, name in sorted(TIERS, key=lambda t: t[0]):
        tier[out["breach_risk_points"] >= cut] = name
    tier[abstain] = "ABSTAIN"
    out["tier"] = tier
    out["recommended_action"] = tier.map(ACTIONS)

    fired = pts.gt(0)
    out["reason_codes"] = [
        "" if abstain.iloc[i] else "|".join(fired.columns[fired.iloc[i].to_numpy()])
        for i in range(len(idx))
    ]
    for c in POINTS:
        out[f"pts_{c}"] = pts[c]
    return out


def breach_proxy_label(panel: pd.DataFrame) -> pd.Series:
    """PROXY label: does this account-campaign ever go below $4,800 realised equity
    AFTER the current trade opens?

    THIS IS A PROXY, NOT THE PLATFORM'S BREACH EVENT. Three limitations, all of
    which must travel with any number computed from it:

    1. Only REALISED P&L is observable here. A live platform breaches on floating
       equity, so a trade that dipped below the threshold and recovered before
       closing is invisible to this label.
    2. Accounts that breach stop trading, so the panel is truncated at exactly the
       moment of interest -- the label is defined on the trades that exist.
    3. It is forward-looking by construction (it asks what happens after t), which
       is correct for a monitoring label and wrong for a fade estimand. It is
       never used in the fade validation.

    It is used here for ONE purpose: checking that the declared tiers come out in
    the right order. It is not used to fit any weight.
    """
    out = pd.Series(False, index=panel.index)
    for _, g in panel.groupby(["accountId", "campaign"], sort=False):
        g = g.sort_values("closeDateTime", kind="mergesort")
        equity = START_BALANCE + g["netProfit"].cumsum()
        breached_by_close = (equity < BREACH_EQUITY)
        if not breached_by_close.any():
            continue
        first_breach_time = g.loc[breached_by_close, "closeDateTime"].iloc[0]
        out.loc[g.index] = (g["openDateTime"] < first_breach_time).to_numpy()
    return out
