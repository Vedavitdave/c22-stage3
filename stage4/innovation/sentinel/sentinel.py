#!/usr/bin/env python3
"""C22 Sentinel -- breach-risk scoring from a frozen, versioned artefact.

ONE ROW PER ELIGIBLE TRADE, with the reasons on the face of it.

FAIL-CLOSED, NOT BEST-EFFORT
----------------------------
Scoring is refused -- loudly, with nothing written -- if:
  * a required feature is missing from the input frame
  * a banned or identity column is present (strict on PRESENCE, not use)
  * the feature ORDER differs from the artefact's
  * the artefact's own hash does not match its contents
A monitoring tool that silently scores on the wrong columns is worse than one that stops,
because the desk cannot tell the difference until it matters.

WHAT THIS IS NOT
----------------
Not a breach probability. The label is a realised-equity PROXY and `class_weight=balanced`
inflates the predicted values, so the output is a RANKING and the bands are quantile-defined.
Not a fade signal: fade eligibility is carried alongside, deliberately separate, because
"who should a human look at" and "should we take the other side of this ticket" are different
questions and blending them once would make both unauditable.
Not an instruction: every recommended action is decision support for a human.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

REASONS = [
    # (code, human-readable, predicate over the feature frame)
    ("DRAWDOWN_MOSTLY_CONSUMED", "Drawdown allowance mostly consumed",
     lambda f: f["drawdown_used_frac"] >= 0.50),
    ("IN_DRAWDOWN", "Account below its starting balance",
     lambda f: (f["drawdown_used_frac"] > 0) & (f["drawdown_used_frac"] < 0.50)),
    ("SIZE_UP_AFTER_LOSS", "Position size elevated after a loss",
     lambda f: (f["prior_loss"] == 1) & (f["size_ratio"] > 1.3)),
    ("SIZE_WELL_ABOVE_OWN_NORM", "Position size well above this account's own norm",
     lambda f: f["size_ratio"] > 2.5),
    ("LOSS_STREAK", "Two or more consecutive losing trades",
     lambda f: f["prior_loss_streak"] >= 2),
    ("RARELY_USES_A_STOP", "Rarely sets a stop loss",
     lambda f: f["p_sl"] < 0.5),
    ("WIDE_STOPS", "Habitually wide stop distances",
     lambda f: f["ell_hat_sl"] > f["ell_hat_sl"].median()),
    ("VOLATILE_ENTRY", "Entering into elevated pre-entry volatility",
     lambda f: f["mkt_vol_30m"] > f["mkt_vol_30m"].quantile(0.80)),
]

COMPLIANCE_ALERT = "COMPLIANCE ALERT — multiple accounts/profile detected"

ACTIONS = {
    "Critical": "Review this account before its next ticket. Consider reducing B-book "
                "exposure or routing subsequent fills. Decision support, not an instruction.",
    "Red":      "Put on the desk's live watch list for today.",
    "Amber":    "Include in the end-of-session review.",
    "Green":    "No action.",
    "ABSTAIN":  "No score issued -- no resolved history for this account in this campaign. "
                "Treat as UNKNOWN, never as safe.",
}


class SentinelError(RuntimeError):
    """Raised when scoring cannot be trusted. Nothing is written when this fires."""


def load_artifact(path: str | Path) -> dict:
    art = json.loads(Path(path).read_text(encoding="utf-8"))
    stated = art.pop("artifact_sha256", None)
    # `provenance` (timestamp, git commit, scorer hash) is deliberately OUTSIDE the hash:
    # re-freezing an identical model must reproduce an identical artifact_sha256, or the
    # hash cannot tell tampering from a rebuild.
    prov = art.pop("provenance", None)
    unchanged = art.pop("model_unchanged_since", None)
    # model_sha256 STAYS in the hashed body -- it is part of what was frozen. Only the
    # non-determining metadata is removed before hashing.
    stated_model = art.get("model_sha256")
    body = json.dumps(art, indent=2, sort_keys=True)
    actual = hashlib.sha256(body.encode()).hexdigest()
    if stated != actual:
        raise SentinelError(
            f"ARTEFACT HASH MISMATCH: the file states {stated} but its model-determining "
            f"content hashes to {actual}. The model on disk is not the model that was frozen. "
            f"Refusing to score.")
    if stated_model is not None:
        model_keys = ["target", "model", "features", "cohort_habit_constants", "bands"]
        actual_model = hashlib.sha256(json.dumps(
            {k: art[k] for k in model_keys}, indent=2, sort_keys=True).encode()).hexdigest()
        if stated_model != actual_model:
            raise SentinelError(
                f"MODEL HASH MISMATCH: the file states {stated_model} but its "
                f"score-determining content hashes to {actual_model}. Refusing to score.")
    art["artifact_sha256"], art["provenance"] = stated, prov
    if unchanged is not None:
        art["model_unchanged_since"] = unchanged
    return art


def check_frame(feats: pd.DataFrame, art: dict) -> pd.DataFrame:
    order = art["features"]["order"]
    banned = set(art["features"]["banned_on_presence"])
    present_banned = [c for c in feats.columns if c in banned or "email" in c.lower()]
    if present_banned:
        raise SentinelError(
            f"BANNED COLUMN PRESENT: {present_banned}. Strict on presence, not use: a banned "
            f"column that merely reaches the scorer is one refactor away from being scored on.")
    missing = [c for c in order if c not in feats.columns]
    if missing:
        raise SentinelError(f"MISSING REQUIRED FEATURE(S): {missing}. Refusing to score.")
    if list(feats.columns) != order:
        extra = [c for c in feats.columns if c not in order]
        raise SentinelError(
            f"FEATURE ORDER MISMATCH. Expected {len(order)} columns in the frozen order; got "
            f"{len(feats.columns)}"
            + (f" including unexpected {extra}" if extra else "")
            + ". A reordered frame scores every row against the wrong coefficients and looks "
              "perfectly healthy while doing it. Refusing to score.")
    return feats


def score(feats: pd.DataFrame, art: dict, abstain: np.ndarray,
          fade_eligible: np.ndarray | None = None,
          person_ref: pd.Series | None = None,
          previous_score: pd.Series | None = None,
          compliance_breach: np.ndarray | None = None,
          linked_account_count: np.ndarray | None = None) -> pd.DataFrame:
    """One reason-coded decision row per trade.

    `compliance_breach` is a DIRECT rule finding carried alongside the score. It never
    reaches `feats`, never moves the band, and a test asserts the score is identical with
    and without it.
    """
    check_frame(feats, art)
    order = art["features"]["order"]
    med = pd.Series(art["features"]["imputation_median"]).reindex(order)
    mu = pd.Series(art["features"]["standardisation_mean"]).reindex(order)
    sd = pd.Series(art["features"]["standardisation_sd"]).reindex(order)
    coef = pd.Series(art["model"]["coefficients"]).reindex(order)

    X = feats[order].astype(float).fillna(med)
    z = (X - mu) / sd
    logit = art["model"]["intercept"] + z.to_numpy() @ coef.to_numpy()
    p = 1.0 / (1.0 + np.exp(-logit))

    cuts = art["bands"]["thresholds"]
    band = pd.Series("Green", index=feats.index)
    for name in ("Amber", "Red", "Critical"):
        band[p >= cuts[name]] = name
    band[abstain] = "ABSTAIN"

    out = pd.DataFrame(index=feats.index)
    out["person_ref"] = (person_ref.to_numpy() if person_ref is not None
                         else ["-"] * len(feats))
    out["risk_score"] = np.where(abstain, np.nan, p)
    out["risk_band"] = band
    out["risk_change_since_previous_trade"] = (
        np.where(abstain, np.nan, out["risk_score"].to_numpy()
                 - (previous_score.to_numpy() if previous_score is not None else np.nan))
        if previous_score is not None else np.nan)
    out["scored"] = ~abstain
    out["coverage_flag"] = np.where(abstain, "ABSTAINED_NO_RESOLVED_HISTORY", "SCORED")
    out["fade_eligible"] = (fade_eligible if fade_eligible is not None else False)
    out["fade_note"] = ("fade eligibility is a SEPARATE question from breach risk and is "
                        "never an input to it")
    cb = (np.zeros(len(feats), bool) if compliance_breach is None
          else np.asarray(compliance_breach, bool))
    out["multiple_account_compliance_breach"] = cb
    out["linked_account_count"] = (np.ones(len(feats), int) if linked_account_count is None
                                   else np.asarray(linked_account_count, int))
    out["compliance_status"] = np.where(cb, COMPLIANCE_ALERT, "OK")
    out["compliance_note"] = (
        "deterministic rule finding (one account and one challenge cycle per trader); "
        "NOT a prediction, NOT a model input, and it does not change the risk band")
    fired = {}
    for code, _, pred in REASONS:
        fired[code] = pred(feats).fillna(False).to_numpy()
    codes = []
    for i in range(len(feats)):
        if abstain[i]:
            codes.append("")
            continue
        codes.append("|".join(c for c, _, _ in REASONS if fired[c][i]))
    out["reason_codes"] = codes
    human = {c: h for c, h, _ in REASONS}
    out["reasons"] = [
        "; ".join(human[c] for c in s.split("|") if c) if s else "" for s in codes]
    out["recommended_action"] = band.map(ACTIONS)
    out["model_version"] = art["version"]
    out["model_sha256"] = art["artifact_sha256"][:16]
    return out
