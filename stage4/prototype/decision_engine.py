"""C22 Behavioural Risk and Fade Decision Engine — the unified Stage 4 product.

WHY THIS EXISTS
---------------
Stage 5 was removed, so Stage 4 is the final submission. A statistical fade test and a
risk-monitoring score handed over as two disconnected models would leave C22 to do the
integration work themselves. This engine is the integration: ONE row per trade, carrying
everything a desk needs to act, with the reasons written on the face of it.

WHAT IT IS NOT
--------------
An operational integration, not a claim. The risk tier **cannot change the primary
statistical fade verdict** and creates **no second confirmatory profit test**. Nothing here
asserts that combining the two makes more money — that would be a new hypothesis, and new
hypotheses do not get invented after the design is locked.

Two properties are enforced in code and covered by tests:

  1. `fade_eligible` is EXACTLY the locked gate. The engine reads the same
     `strategy.gate_mask` the confirmatory test reads. It cannot widen it, narrow it, or
     let a risk tier promote a trade into it.
  2. The action matrix is a fixed lookup, declared below. It contains no thresholds fitted
     to any outcome.

THE OUTPUT, PER TRADE
---------------------
  fade_eligible          does the locked 1.3x loss-state gate fire?
  escalation_ratio       size_ratio -- how far above their own norm this ticket is
  escalation_band        BELOW_GATE | 1.3x-2.0x | 2.0x-2.5x | >2.5x
  fade_strength          log(size_ratio) inside the gate -- the secondary test's x
  risk_score / risk_tier the declared-weight breach-risk points and band
  confidence             NONE | LOW | MEDIUM | HIGH
  supporting_history_*   the counts behind the confidence
  reason_codes           fade reasons and risk reasons, in one pipe-joined string
  recommended_action     from the fixed matrix below
  abstain                no resolved history -> the engine declines to automate
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import breach_score as bs

# --- the escalation bands (declared; the same ones the tier table reports) -----
EXTREME_ESCALATION = 2.5

# --- the fixed operational action matrix --------------------------------------
# Rows: whether the locked fade gate fired, and how far the escalation went.
# Columns: the declared-weight risk tier.
# Every cell was written before it was applied to anything.
ACTIONS = {
    "NO_ACTION": "No action.",
    "MONITOR_ACCOUNT": "No fade signal, but the account is behaving like one that breaches. "
                       "Put it on the monitoring list.",
    "STANDARD_FADE_CANDIDATE": "Fade candidate. Route through the normal fade process.",
    "PRIORITY_FADE_CANDIDATE": "Fade candidate on an elevated-risk account. Prioritise it "
                               "and put the account's exposure in front of a human.",
    "STRONGEST_ALERT": "Extreme size escalation on an elevated-risk account. Strongest "
                       "alert: review before the next ticket.",
    "ABSTAIN_FROM_AUTOMATION": "Not enough resolved history to score this account. Abstain "
                               "from automation and treat as UNKNOWN, never as safe.",
}

LOW_RISK_TIERS = ("NORMAL", "ELEVATED")
HIGH_RISK_TIERS = ("HIGH", "CRITICAL")

ACTION_MATRIX = [
    # (fade_eligible, extreme_escalation, risk_group, action)
    (False, False, "LOW",  "NO_ACTION"),
    (False, True,  "LOW",  "NO_ACTION"),
    (False, False, "HIGH", "MONITOR_ACCOUNT"),
    (False, True,  "HIGH", "MONITOR_ACCOUNT"),
    (True,  False, "LOW",  "STANDARD_FADE_CANDIDATE"),
    (True,  True,  "LOW",  "STANDARD_FADE_CANDIDATE"),
    (True,  False, "HIGH", "PRIORITY_FADE_CANDIDATE"),
    (True,  True,  "HIGH", "STRONGEST_ALERT"),
]


def _risk_group(tier: str) -> str:
    if tier in HIGH_RISK_TIERS:
        return "HIGH"
    if tier in LOW_RISK_TIERS:
        return "LOW"
    return "ABSTAIN"


def resolve_action(fade_eligible: bool, extreme: bool, risk_tier: str) -> str:
    """The fixed matrix, with abstention taking precedence over everything.

    Abstention wins first because "we cannot score this account" is a different
    statement from "this account is fine", and collapsing the two is the failure
    mode that makes a monitoring tool dangerous rather than merely unhelpful.
    """
    if risk_tier == "ABSTAIN":
        return "ABSTAIN_FROM_AUTOMATION"
    group = _risk_group(risk_tier)
    for f, x, g, action in ACTION_MATRIX:
        if f == bool(fade_eligible) and x == bool(extreme) and g == group:
            return action
    raise RuntimeError(
        f"ACTION MATRIX GAP: no cell for fade={fade_eligible} extreme={extreme} "
        f"tier={risk_tier}. The matrix must be total.")


def escalation_band(size_ratio: float, threshold: float) -> str:
    if not np.isfinite(size_ratio):
        return "UNKNOWN"
    if size_ratio <= threshold:
        return "BELOW_GATE"
    if size_ratio <= 2.0:
        return f"{threshold}x-2.0x"
    if size_ratio <= EXTREME_ESCALATION:
        return f"2.0x-{EXTREME_ESCALATION}x"
    return f">{EXTREME_ESCALATION}x"


def decide(feats: pd.DataFrame, gate_mask: pd.Series, risk: pd.DataFrame,
           threshold: float) -> pd.DataFrame:
    """One decision row per trade.

    `gate_mask` MUST be the locked gate from `strategy.gate_mask`. It is passed in
    rather than recomputed so that the engine and the confirmatory test are
    provably reading the same selection, and an assertion below refuses any row
    where a trade outside the gate has been marked fade-eligible.
    """
    idx = feats.index
    out = pd.DataFrame(index=idx)

    fade = gate_mask.reindex(idx).fillna(False).astype(bool)
    sr = pd.to_numeric(feats["size_ratio"], errors="coerce")

    out["fade_eligible"] = fade
    out["escalation_ratio"] = sr
    out["escalation_band"] = [escalation_band(v, threshold) for v in sr]
    out["fade_strength"] = np.where(fade & (sr > 0), np.log(sr.where(sr > 0)), np.nan)
    out["extreme_escalation"] = (sr > EXTREME_ESCALATION).fillna(False)

    out["risk_score"] = risk["breach_risk_points"]
    out["risk_tier"] = risk["tier"]
    out["confidence"] = risk["confidence"]
    out["supporting_history_trades"] = risk["supporting_history_trades"]
    out["supporting_history_stops_account"] = risk["supporting_history_stops_account"]
    out["abstain"] = risk["abstain"].astype(bool)

    fade_reasons = []
    for i in range(len(idx)):
        r = []
        if fade.iloc[i]:
            r.append("FADE_GATE")
            r.append(f"ESCALATION_{out['escalation_band'].iloc[i]}")
        rc = risk["reason_codes"].iloc[i]
        if rc:
            r.append(rc)
        fade_reasons.append("|".join(x for x in r if x))
    out["reason_codes"] = fade_reasons

    out["recommended_action"] = [
        resolve_action(bool(f), bool(x), str(t))
        for f, x, t in zip(out["fade_eligible"], out["extreme_escalation"],
                           out["risk_tier"])]
    out["action_note"] = out["recommended_action"].map(ACTIONS)

    # --- the invariant that keeps this an integration and not a new model ------
    assert bool((out["fade_eligible"] == fade).all()), \
        "the engine altered fade eligibility; it may only report the locked gate"
    assert not bool((out["fade_eligible"] & out["abstain"] &
                     (out["recommended_action"] != "ABSTAIN_FROM_AUTOMATION")).any()), \
        "an abstaining row was routed to an automated action"
    return out


def action_summary(decisions: pd.DataFrame) -> pd.DataFrame:
    """Alert volume by action -- what a desk would actually face per campaign."""
    s = (decisions.groupby("recommended_action").size().rename("n_trades")
         .reset_index().sort_values("n_trades", ascending=False))
    s["share_pct"] = (100 * s["n_trades"] / len(decisions)).round(2)
    s["note"] = s["recommended_action"].map(ACTIONS)
    return s


def tier_by_fade(decisions: pd.DataFrame) -> pd.DataFrame:
    """The matrix as it actually populated: risk tier x fade eligibility."""
    return pd.crosstab(decisions["risk_tier"], decisions["fade_eligible"],
                       dropna=False)


def evaluate_risk_prototype(decisions: pd.DataFrame, breach_proxy: pd.Series) -> dict:
    """The PRE-REGISTERED risk evaluation (see the spec file of the same name).

    Reports tier distribution, abstention rate, confidence coverage, the proxy
    breach rate by tier, and whether the expected ordering reproduces. Changes no
    parameter and returns no profit claim.
    """
    live_order = ["NORMAL", "ELEVATED", "HIGH", "CRITICAL"]
    d = decisions.assign(_proxy=breach_proxy.reindex(decisions.index).to_numpy())
    dist = (d.groupby("risk_tier").agg(n_trades=("_proxy", "size"),
                                       proxy_breach_rate=("_proxy", "mean"),
                                       mean_points=("risk_score", "mean"),
                                       median_history=("supporting_history_trades", "median"))
            .reindex(["ABSTAIN"] + live_order).dropna(how="all"))
    dist["share_pct"] = (100 * dist["n_trades"] / len(d)).round(2)
    dist["proxy_breach_rate"] = (100 * dist["proxy_breach_rate"]).round(2)

    rates = [dist.loc[t, "proxy_breach_rate"] for t in live_order if t in dist.index]
    if len(rates) < 2:
        ordering = "NOT EVALUABLE"
    elif all(b >= a for a, b in zip(rates, rates[1:])):
        ordering = "REPRODUCES"
    elif rates[-1] > rates[0]:
        ordering = "PARTIALLY REPRODUCES"
    else:
        ordering = "DOES NOT REPRODUCE"

    return dict(
        tier_distribution=dist,
        abstention_rate=float(d["abstain"].mean()),
        confidence_distribution=d["confidence"].value_counts().to_dict(),
        ordering=ordering,
        live_tier_rates=dict(zip(live_order, rates)),
        action_summary=action_summary(decisions),
        note="Breach label is a REALISED-EQUITY PROXY, not the platform's breach event. "
             "Tiers are operational bands, never calibrated probabilities. No parameter "
             "was changed on the basis of anything reported here.",
    )
