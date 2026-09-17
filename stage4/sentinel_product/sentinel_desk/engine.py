#!/usr/bin/env python3
"""C22 Sentinel — Campaign Risk Intelligence. THE shared scoring engine.

TWO MODES, AND THE OPPORTUNITY BETWEEN THEM
--------------------------------------------
C22's existing system detects a breach WHEN IT OCCURS -- max-drawdown enforcement is
automatic, and that remains the official source of truth. The trade information Sentinel
needs is available DURING a campaign; C22 simply does not review it before enforcement
fires. That gap is the product.

  MODE 1 -- LIVE SHADOW. Process trades sequentially as a campaign runs, hold one current
  risk state per account, and raise a deduplicated alert only when an account NEWLY enters or
  re-enters Red or Critical. Sentinel may identify elevated risk BEFORE a breach occurs. It
  runs alongside automatic enforcement as decision support: it terminates nothing, changes no
  leverage, alters no routing and modifies no challenge treatment.

  MODE 2 -- POST-CAMPAIGN EVALUATION. Replay each account chronologically, compare the
  warnings against eventual outcomes, and measure warning coverage, lead time, late alerts
  and false alerts -- plus failure pathways and cohort behaviour. This is how C22 decides
  whether the shadow signal is operationally useful, before any intervention policy is even
  contemplated.

The same engine and the same frozen model serve both. The only difference is whether the
replay is of a campaign still running or one already closed.

ONE IMPLEMENTATION, THREE SURFACES
-----------------------------------
The Python API, the command-line runner and the dashboard all call `score_campaign` in this
module. Nothing re-implements the model. A second implementation is how two surfaces come to
disagree about a number that a risk desk is acting on.

THE MODEL IS FROZEN AND IS NOT TOUCHED
---------------------------------------
`stage4/innovation/sentinel/sentinel_model_v1_1.json` is the exact artefact that passed the
Campaign 67-82 one-look evaluation. This module loads it, verifies both of its hashes before
every scoring run, and scores through the frozen `sentinel.py` scorer. It does not retrain,
recalibrate, reorder, re-impute, re-band or re-target anything.

WHAT THE SCORE IS, AND IS NOT
-------------------------------
A RANKING. `class_weight=balanced` inflates the predicted values and the development
calibration curve runs high in the middle deciles, which is exactly why the bands are
quantile-defined. It is not a calibrated probability of anything.

The target is the REALISED-EQUITY BREACH PROXY -- account-campaign realised equity below
$4,800 after the trade opens -- and NOT C22's official platform breach event.

This is analytical decision support. It is not a sanction, a trading instruction, an
enforcement mechanism, or a probability.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PRODUCT = HERE.parent
REPO = PRODUCT.parent.parent
for p in (REPO / "stage4" / "innovation", REPO / "stage4" / "innovation" / "sentinel",
          REPO / "stage4" / "code", REPO / "code"):
    sys.path.insert(0, str(p))

import market as mkt                                   # noqa: E402
import sentinel as S                                   # noqa: E402
import sprint_features as sf                           # noqa: E402

ARTEFACT_PATH = REPO / "stage4/innovation/sentinel/sentinel_model_v1_1.json"
SCORER_PATH = REPO / "stage4/innovation/sentinel/sentinel.py"

# The validated identities. Pinned here and checked before every run.
VALIDATED_MODEL_SHA = "07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564"
VALIDATED_ARTIFACT_SHA = "23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566"
VALIDATED_ARTEFACT_FILE_SHA = "1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297"
VALIDATED_SCORER_FILE_SHA = "3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf"
MODEL_VERSION = "sentinel-risk-model-1.0.0"
# PRODUCT_VERSION is a field INSIDE the frozen artefact and is verified against it, so it is
# not a release number this product may bump -- changing it would mean changing the artefact.
PRODUCT_VERSION = "sentinel-risk-product-1.1.0"
# The product's own release, which does move. It is reported, never verified against the
# artefact, and it never touches a score.
PRODUCT_RELEASE = "1.1.3"

BANDS = ["Green", "Amber", "Red", "Critical"]
ALERT_BANDS = {"Red", "Critical"}
BAND_RANK = {"ABSTAIN": -1, "Green": 0, "Amber": 1, "Red": 2, "Critical": 3}

# Development band mix, from the frozen design. Reference only -- drift is a finding about
# the population, never a reason to move a threshold.
DEV_BAND_REFERENCE = {"Green": 0.50, "Amber": 0.25, "Red": 0.15, "Critical": 0.10}

# Post-campaign REVIEW notes. These describe what the analyst is looking at, not an
# operational instruction: C22 enforces drawdown automatically and reviews after the
# campaign, so nothing here asks anyone to intervene mid-campaign.
REVIEW_NOTES = {
    "Green": "Low ranked risk throughout. No review priority.",
    "Amber": "Elevated ranked risk. Worth including in aggregate pattern review.",
    "Red": "High ranked risk. Review the journey: what changed, and how early was it "
           "visible?",
    "Critical": "Highest ranked risk. Priority case for failure-pathway analysis and "
                "campaign/rule design review.",
    "ABSTAIN": "UNKNOWN -- not safe, not Green. Insufficient resolved history to rank.",
}
RECOMMENDED_ACTIONS = REVIEW_NOTES          # retained name; review-oriented content

BANNED_AT_FEATURE_BOUNDARY = [
    "profit", "netProfit", "reverseProfit", "closePrice", "closeDateTime", "durationSec",
    "slPrice", "tpPrice", "commission", "swap",
    "accountId", "account_key", "person_id", "email", "EMAIL", "ACCOUNT", "IP ADDRESS",
    "ip_address", "device_id", "telegram_username",
    "multiple_account_compliance_breach", "compliance_status", "linked_account_count",
    "identity_review_flag",
]


class SentinelProductError(RuntimeError):
    """Raised when inputs, schema or model artefacts cannot be trusted. Fails closed."""


def sha_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# model health
# ---------------------------------------------------------------------------

def verify_model(strict: bool = True) -> dict:
    """Verify the frozen artefact BEFORE scoring. Refuses on any mismatch."""
    if not ARTEFACT_PATH.exists():
        raise SentinelProductError(f"MODEL ARTEFACT MISSING: {ARTEFACT_PATH}")
    art_file_sha = sha_file(ARTEFACT_PATH)
    scorer_sha = sha_file(SCORER_PATH)
    art = json.loads(ARTEFACT_PATH.read_text())
    checks = {
        "artefact_file_sha256": (art_file_sha, VALIDATED_ARTEFACT_FILE_SHA),
        "scorer_file_sha256": (scorer_sha, VALIDATED_SCORER_FILE_SHA),
        "model_sha256": (art.get("model_sha256"), VALIDATED_MODEL_SHA),
        "artifact_sha256": (art.get("artifact_sha256"), VALIDATED_ARTIFACT_SHA),
        "model_version": (art.get("model_version"), MODEL_VERSION),
        "product_version": (art.get("product_version"), PRODUCT_VERSION),
    }
    bad = {k: {"found": a, "validated": b} for k, (a, b) in checks.items() if a != b}
    if bad and strict:
        raise SentinelProductError(
            f"MODEL INTEGRITY FAILURE -- the artefact is not the one that passed validation:\n"
            + "\n".join(f"  {k}: found {v['found']} expected {v['validated']}"
                        for k, v in bad.items())
            + "\nRefusing to score. A product that scores through an altered model is "
              "reporting numbers no evidence supports.")
    # the frozen scorer re-verifies its own hashes and raises if they disagree
    S.load_artifact(ARTEFACT_PATH)
    return {"ok": not bad, "mismatches": bad,
            "artefact_file_sha256": art_file_sha, "scorer_file_sha256": scorer_sha,
            "model_sha256": art["model_sha256"], "artifact_sha256": art["artifact_sha256"],
            "model_version": art["model_version"],
            "product_version": art["product_version"],
            "product_release": PRODUCT_RELEASE,
            "n_features": art["features"]["n"],
            "band_thresholds": art["bands"]["thresholds"],
            "abstention_rule": art["abstention"]["rule"]}


# ---------------------------------------------------------------------------
# faithful model contributions
# ---------------------------------------------------------------------------

def contributions(feats: pd.DataFrame, art: dict) -> tuple:
    """Per-row (standardised value x frozen coefficient). Reconciles to the logit exactly.

    These are the MODEL DRIVERS -- the actual arithmetic that moved the score. They are a
    different thing from the scorer's threshold-based reason codes, which are readable
    CONTEXT FLAGS. The product never mixes the two, because "you rarely use a stop" can be
    true while contributing almost nothing to this row's score.
    """
    order = art["features"]["order"]
    med = pd.Series(art["features"]["imputation_median"]).reindex(order)
    mu = pd.Series(art["features"]["standardisation_mean"]).reindex(order)
    sd = pd.Series(art["features"]["standardisation_sd"]).reindex(order)
    coef = pd.Series(art["model"]["coefficients"]).reindex(order)
    X = feats[order].astype(float).fillna(med)
    z = (X - mu) / sd
    contrib = z * coef
    logit = art["model"]["intercept"] + contrib.sum(axis=1)
    return contrib, logit


def assert_contributions_reconcile(contrib: pd.DataFrame, logit: pd.Series, art: dict,
                                   risk_score: pd.Series, tol: float = 1e-9) -> float:
    """intercept + sum(contributions) must equal the model logit, and sigmoid(logit) the
    score. An explanation that does not add up to the number is not an explanation."""
    recon = art["model"]["intercept"] + contrib.sum(axis=1)
    d1 = float(np.nanmax(np.abs(recon - logit))) if len(recon) else 0.0
    p = 1.0 / (1.0 + np.exp(-logit))
    m = risk_score.notna().to_numpy()
    d2 = float(np.nanmax(np.abs(p.to_numpy()[m] - risk_score.to_numpy()[m]))) if m.any() else 0.0
    if d1 > tol or d2 > tol:
        raise SentinelProductError(
            f"EXPLANATION RECONCILIATION FAILURE: max |intercept + sum(contrib) - logit| = "
            f"{d1:.3e}, max |sigmoid(logit) - risk_score| = {d2:.3e}. The displayed drivers "
            f"do not add up to the displayed score. Refusing to present them.")
    return max(d1, d2)


def top_drivers(contrib: pd.DataFrame, n_up: int = 3, n_down: int = 2) -> pd.DataFrame:
    """Top positive (risk-raising) and top negative (risk-reducing) contributors per row."""
    cols = list(contrib.columns)
    vals = contrib.to_numpy()
    order = np.argsort(-vals, axis=1)
    up, down = [], []
    for i in range(len(vals)):
        o = order[i]
        pos = [(cols[j], vals[i, j]) for j in o if vals[i, j] > 0][:n_up]
        neg = [(cols[j], vals[i, j]) for j in o[::-1] if vals[i, j] < 0][:n_down]
        up.append("; ".join(f"{k} {v:+.3f}" for k, v in pos) or "none")
        down.append("; ".join(f"{k} {v:+.3f}" for k, v in neg) or "none")
    return pd.DataFrame({"model_drivers_up": up, "model_drivers_down": down},
                        index=contrib.index)


# ---------------------------------------------------------------------------
# input loading -- one campaign, replayed chronologically
# ---------------------------------------------------------------------------

REQUIRED_TRADE_COLUMNS = [
    "accountId", "openDateTime", "closeDateTime", "amount", "side", "openPrice",
    "netProfit", "slPrice", "tpPrice", "durationSec",
]

# The columns must be PRESENT -- the schema is the contract. Their VALUES may be null on a
# trade that has not closed yet, which is the normal state of a live campaign. A null here
# means "not yet known", and this product never lets that become a zero or a closed trade.
NULLABLE_ON_AN_OPEN_TRADE = [
    "closeDateTime", "netProfit", "profit", "reverseProfit", "closePrice", "durationSec",
    "commission", "swap",
]

# What live mode is not allowed to see. In live mode every one of these is nulled on any row
# that had not CLOSED by the cutoff, before the outcome layer runs -- so the suppression is
# structural, not a flag somebody can forget to check.
FUTURE_OUTCOME_FIELDS = list(NULLABLE_ON_AN_OPEN_TRADE)

NOT_AVAILABLE_LIVE = "NOT AVAILABLE UNTIL CAMPAIGN CLOSE"

# `as_of=None` means "this campaign has closed". If unresolved trades are still present, it
# has not, and a complete-looking evaluation would be a false claim rather than a rounding
# error. Score-only output is still produced; everything outcome-derived is withheld under
# this status.
INCOMPLETE_OUTCOMES = "INCOMPLETE OUTCOMES"


def load_campaign_trades(path: str | Path) -> pd.DataFrame:
    """One campaign's User Trades file. Fails closed on schema or timestamp problems."""
    p = Path(path)
    if not p.is_file():
        raise SentinelProductError(f"INPUT MISSING: no trades file at {p}")
    from config import ID_COLS
    dtype = {c: str for c in ID_COLS}
    try:
        df = (pd.read_excel(p, dtype=dtype) if p.suffix.lower() in (".xlsx", ".xls")
              else pd.read_csv(p, dtype=dtype))
    except Exception as e:                                       # noqa: BLE001
        raise SentinelProductError(f"INPUT UNREADABLE: {p.name}: {e}") from e

    missing = [c for c in REQUIRED_TRADE_COLUMNS if c not in df.columns]
    if missing:
        raise SentinelProductError(
            f"SCHEMA ERROR in {p.name}: missing required column(s) {missing}. Found "
            f"{list(df.columns)}. Refusing to score a file whose schema is not understood.")

    m = re.search(r"Campaign\s+(\d+)", p.name)
    if m:
        df["campaign"] = int(m.group(1))
    elif "campaign" in df.columns:
        if df["campaign"].nunique() != 1:
            raise SentinelProductError(
                f"CAMPAIGN AMBIGUITY in {p.name}: {df['campaign'].nunique()} campaigns in one "
                f"file. This product scores ONE campaign at a time. Refusing.")
        df["campaign"] = df["campaign"].astype(int)
    else:
        raise SentinelProductError(
            f"CAMPAIGN AMBIGUITY: cannot determine the campaign for {p.name}. Put the "
            f"campaign number in the filename (\"Campaign 71 ...\") or supply a single-valued "
            f"`campaign` column. Refusing to guess.")

    for c in ("openDateTime", "closeDateTime"):
        df[c] = pd.to_datetime(df[c], utc=True, format="mixed", errors="coerce")
    bad = int(df["openDateTime"].isna().sum())
    if bad:
        raise SentinelProductError(
            f"INVALID TIMESTAMPS in {p.name}: {bad} row(s) have an unparseable openDateTime. "
            f"A trade whose entry time is unknown cannot be replayed. Refusing.")

    sides = sorted({str(v).strip().upper() for v in df["side"].dropna().unique()})
    if set(sides) - {"BUY", "SELL"}:
        raise SentinelProductError(
            f"UNRECOGNISED SIDE VALUE(S) in {p.name}: {sides}. Expected BUY or SELL.")
    if (df["amount"].astype(float) <= 0).any():
        raise SentinelProductError(f"DATA ERROR in {p.name}: non-positive `amount` present.")

    return order_panel(df)


def order_panel(df: pd.DataFrame) -> pd.DataFrame:
    """Replay order and per-account sequence. Called again after a live-mode mask.

    `closeDateTime` breaks ties between trades opened in the same instant, so the ordering
    must be recomputed once future closes have been nulled -- otherwise a trade's position in
    the replay would depend on when it eventually closed, which is exactly the kind of
    information live mode is not allowed to use.
    """
    df = df.sort_values(["accountId", "campaign", "openDateTime", "closeDateTime"],
                        kind="mergesort").reset_index(drop=True)
    df["trade_seq"] = df.groupby(["accountId", "campaign"]).cumcount()
    df["row_id"] = (df["accountId"].astype(str) + "|" + df["campaign"].astype(str)
                    + "|" + df["trade_seq"].astype(str))
    return df


def mask_future_outcomes(panel: pd.DataFrame, cutoff: pd.Timestamp) -> tuple:
    """Null every outcome field on any trade that had not CLOSED by `cutoff`.

    This is the live-mode firewall. A trade opened before the cutoff may close long after it,
    and its eventual profit, close price, close time and duration are simply not knowable at
    the cutoff. Truncating on `openDateTime` alone -- which is what this product used to do --
    left those future values sitting on the panel where the review, pathway, cohort and
    evaluation layers would happily read them.

    Nulling them here means no downstream code CAN see them, whether or not it remembers to
    ask what mode it is in. A trade with no close time is treated exactly as the live file
    would present it: still open, outcome unknown. It is never treated as closed at zero.

    Returns the masked panel and the number of rows masked.
    """
    out = panel.copy()
    unresolved = out["closeDateTime"].isna() | (out["closeDateTime"] > cutoff)
    n = int(unresolved.sum())
    if n:
        for c in FUTURE_OUTCOME_FIELDS:
            if c in out.columns:
                if pd.api.types.is_datetime64_any_dtype(out[c]):
                    out.loc[unresolved, c] = pd.NaT
                else:
                    out[c] = out[c].astype("float64") if pd.api.types.is_numeric_dtype(
                        out[c]) else out[c].astype("object")
                    out.loc[unresolved, c] = np.nan
    return out, n


def build_features(panel: pd.DataFrame, bars: pd.DataFrame, art: dict) -> tuple:
    """The frozen 18-feature frame, built from strictly pre-entry information only.

    Every definition is the audited one, reused unchanged: `sprint_features.build_state`
    wraps the locked `build_entry_features`, the habit statistics are same-campaign and use
    only trades with `closeDateTime < t`, and the market state is attached from bars strictly
    earlier than the open. Cohort habit constants come from the FROZEN artefact, not from the
    file being scored -- scoring must not depend on the population it is handed.
    """
    state = sf.build_state(panel)
    stats = sf.within_campaign_habit_stats(panel)
    hab = sf.apply_cohort_habits(stats, art["cohort_habit_constants"])
    market = sf.build_market(panel, bars)
    frame = pd.concat([state, stats, hab.drop(columns=[c for c in hab.columns
                                                       if c in stats.columns]), market],
                      axis=1)
    frame = frame.loc[:, ~frame.columns.duplicated()]

    order = art["features"]["order"]
    feats = pd.DataFrame(index=panel.index)
    for c in order:
        if c in state.columns:
            feats[c] = state[c]
        elif c in hab.columns:
            feats[c] = hab[c]
        elif c in market.columns:
            feats[c] = market[c]
        elif c == "history_eligible":
            feats[c] = (state["n_prior_closed_campaign"] > 0).astype(float)
        else:
            raise SentinelProductError(
                f"FEATURE CONSTRUCTION FAILURE: the frozen model requires {c!r} and this "
                f"product does not know how to build it. Refusing to score.")
    feats = feats[order]
    assert_no_banned_at_boundary(feats)
    abstain = (state["n_prior_closed_campaign"] == 0).to_numpy()
    return feats, abstain, frame


def assert_no_banned_at_boundary(feats: pd.DataFrame) -> pd.DataFrame:
    """Fail closed on PRESENCE at the feature boundary, before the scorer sees the frame."""
    bad = [c for c in feats.columns
           if c in BANNED_AT_FEATURE_BOUNDARY or "email" in str(c).lower()]
    if bad:
        raise SentinelProductError(
            f"BANNED FIELD AT THE FEATURE BOUNDARY: {bad}. Strict on presence, not use.")
    return feats


# ---------------------------------------------------------------------------
# the account queue and transition alerts
# ---------------------------------------------------------------------------

def build_account_queue(events: pd.DataFrame) -> pd.DataFrame:
    """ONE CURRENT ROW PER ACCOUNT -- the operational view.

    The one-look run produced thousands of trade-level rows in Red and Critical. That is not
    a queue anybody can work. The desk needs to know which ACCOUNTS need attention now, so
    the queue carries the latest eligible event per account and the event history sits
    underneath it.
    """
    if events.empty:
        return events.copy()
    idx = (events.sort_values(["campaign", "accountId", "openDateTime", "trade_seq"],
                              kind="mergesort")
           .groupby(["campaign", "accountId"], sort=False).tail(1).index)
    q = events.loc[idx].copy()
    q["band_rank"] = q["risk_band"].map(BAND_RANK).fillna(-1)
    q = q.sort_values(["band_rank", "risk_change_since_previous_trade"],
                      ascending=[False, False], kind="mergesort").drop(columns="band_rank")
    return q.reset_index(drop=True)


def mark_transitions(events: pd.DataFrame) -> pd.DataFrame:
    """Flag the trade at which an account NEWLY ENTERS or RE-ENTERS Red or Critical.

    An alert fires on the UPWARD CROSSING, not on every subsequent high-risk trade. An
    account that stays Critical for forty trades is one alert, not forty. If it drops out of
    the alert bands and later returns, that is a new alert -- the desk needs to know the
    situation recurred.
    """
    ev = events.sort_values(["campaign", "accountId", "openDateTime", "trade_seq"],
                            kind="mergesort").copy()
    new_alert, prev_rank = [], {}
    for camp, acct, band in zip(ev["campaign"], ev["accountId"], ev["risk_band"]):
        key = (camp, acct)
        was = prev_rank.get(key)
        now_alert = band in ALERT_BANDS
        was_alert = was in ALERT_BANDS if was is not None else False
        escalated = (now_alert and was in ALERT_BANDS
                     and BAND_RANK[band] > BAND_RANK[was])
        new_alert.append(bool(now_alert and (not was_alert or escalated)))
        prev_rank[key] = band
    ev["new_alert_transition"] = new_alert
    ev["alert_reason"] = np.where(
        ev["new_alert_transition"],
        "newly entered or escalated within Red/Critical", "")
    out = events.copy()
    out["new_alert_transition"] = ev["new_alert_transition"].reindex(out.index)
    out["alert_reason"] = ev["alert_reason"].reindex(out.index)
    return out


def context_flags(frame: pd.DataFrame, events: pd.DataFrame) -> pd.Series:
    """Human-readable behavioural conditions. NOT the model's arithmetic.

    Kept deliberately separate from the model drivers. These describe the TRADER; the
    drivers describe the SCORE. Presenting one as the other is how a risk desk ends up
    defending a number with a reason that did not produce it -- a threshold flag can be true
    while contributing almost nothing to this row.
    """
    n = len(events)
    parts = [pd.Series([""] * n, index=events.index) for _ in range(6)]

    def col(name):
        return (frame[name].reindex(events.index) if name in frame.columns
                else pd.Series(np.nan, index=events.index))

    pl, sr = col("prior_loss"), col("size_ratio")
    idd, du = col("in_drawdown"), col("drawdown_used_frac")
    ps, ls = col("p_sl"), col("prior_loss_streak")

    parts[0] = np.where(pl.fillna(0) == 1, "came off a loss", "")
    parts[1] = np.where(sr.notna() & (sr > 1.3),
                        "sized up " + sr.round(2).astype(str) + "x vs own average", "")
    parts[2] = np.where(idd.fillna(0) == 1, "in drawdown", "")
    parts[3] = np.where(du.notna() & (du > 0.5),
                        (100 * du).round(0).astype("Int64").astype(str)
                        + "% of allowance used", "")
    parts[4] = np.where(ps.notna() & (ps < 0.25), "rarely sets a stop", "")
    parts[5] = np.where(ls.notna() & (ls >= 3),
                        ls.fillna(0).astype(int).astype(str) + " losses in a row", "")
    joined = ["; ".join([x for x in row if x]) or "nothing notable"
              for row in zip(*parts)]
    return pd.Series(joined, index=events.index)


# ---------------------------------------------------------------------------
# the public API
# ---------------------------------------------------------------------------

@dataclass
class SentinelResult:
    """Everything the three surfaces need. All of them read this, none re-computes it."""
    events: pd.DataFrame
    queue: pd.DataFrame
    summary: dict
    audit: dict
    health: dict
    identity_review: pd.DataFrame = field(default_factory=pd.DataFrame)
    review: pd.DataFrame = field(default_factory=pd.DataFrame)
    pathways: pd.DataFrame = field(default_factory=pd.DataFrame)
    cohorts: pd.DataFrame = field(default_factory=pd.DataFrame)
    evaluation: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"summary": self.summary, "audit": self.audit, "health": self.health}


def score_campaign(trades_path, market_path, user_data_path=None, as_of=None,
                   user_data_history=None, strict_model: bool = True) -> SentinelResult:
    """Score one campaign as a chronological replay. THE entry point for every surface.

    Each trade receives the score that would have been available at its own opening time:
    historical features use only trades eligible before that open, market features only bars
    completed before it.

    TWO MODES, ONE FROZEN MODEL.

    `as_of=None` is POST-CAMPAIGN EVALUATION: the campaign has closed, outcomes exist, and
    the review, failure-pathway, cohort and evaluation layers report them.

    `as_of=<timestamp>` is LIVE SHADOW, and it is a strict contract, not a filter. Trades
    opened after the cutoff are dropped, AND every outcome field is nulled on any trade that
    had not closed by the cutoff (see `mask_future_outcomes`). Nothing downstream can read a
    future profit, close price, close time or duration, because those values are no longer on
    the panel. Outcome-dependent results -- the breach proxy, realised equity, lead times,
    breach rates and the whole evaluation layer -- are reported as
    NOT AVAILABLE UNTIL CAMPAIGN CLOSE rather than as zero or "no breach". Scores, bands,
    drivers, context flags, transitions and the queue are unaffected: they never depended on
    an outcome in the first place.

    `user_data_path` is OPTIONAL and is used for identity review and cohort labelling only.
    Sentinel scoring never requires it and is never changed by it. It must belong to the same
    campaign as the trades file.

    `user_data_history` is OPTIONAL: a directory, or a list of User Data files, from campaigns
    STRICTLY EARLIER than this one. It is the only way to know whether a participant has
    appeared before -- one current-campaign file cannot establish that. Without it the
    returning / first-appearance cohort is reported as unavailable rather than guessed.
    """
    started = datetime.now(timezone.utc)
    health = verify_model(strict=strict_model)
    art = S.load_artifact(ARTEFACT_PATH)

    panel = load_campaign_trades(trades_path)
    live = as_of is not None
    masked_rows = 0
    cutoff = None
    if live:
        try:
            ts = pd.Timestamp(as_of)
        except Exception as e:                                   # noqa: BLE001
            raise SentinelProductError(
                f"INVALID as_of: {as_of!r} is not a timestamp this product can read "
                f"({type(e).__name__}: {e}). Use a value like \"2026-09-16 14:00:00\". "
                f"Refusing to guess a cutoff -- the wrong one would silently change which "
                f"trades are visible.") from e
        if ts is pd.NaT or pd.isna(ts):
            raise SentinelProductError(
                f"INVALID as_of: {as_of!r} parsed to a null timestamp. Use a value like "
                f"\"2026-09-16 14:00:00\", or omit as_of for post-campaign evaluation.")
        cutoff = ts.tz_localize("UTC") if ts.tz is None else ts
        panel = panel[panel["openDateTime"] <= cutoff].copy()
        if panel.empty:
            raise SentinelProductError(
                f"NOTHING TO SCORE: no trade opened at or before as_of={cutoff}.")
        panel, masked_rows = mask_future_outcomes(panel, cutoff)
        panel = order_panel(panel)
    campaign = int(panel["campaign"].iloc[0])

    # Post-campaign mode asserts the campaign has CLOSED. Verify it rather than assume it.
    unresolved_rows = int((panel["closeDateTime"].isna()
                           | panel["netProfit"].isna()).sum()) if not live else 0
    outcomes_complete = live or unresolved_rows == 0

    m1 = mkt.load_m1(market_path)
    bars = mkt.bar_features(m1)
    feats, abstain, frame = build_features(panel, bars, art)

    decisions = S.score(feats, art, abstain, fade_eligible=None, person_ref=None)

    contrib, logit = contributions(feats, art)
    recon = assert_contributions_reconcile(contrib, logit, art, decisions["risk_score"])
    drivers = top_drivers(contrib)

    events = pd.DataFrame(index=panel.index)
    events["campaign"] = panel["campaign"]
    events["accountId"] = panel["accountId"]
    events["trade_seq"] = panel["trade_seq"]
    events["openDateTime"] = panel["openDateTime"]
    events["amount"] = panel["amount"]
    events["side"] = panel["side"].astype(str).str.upper()
    events["risk_score"] = decisions["risk_score"]
    events["risk_band"] = decisions["risk_band"]
    events["scored"] = decisions["scored"]
    events["coverage_flag"] = decisions["coverage_flag"]
    events["model_drivers_up"] = drivers["model_drivers_up"]
    events["model_drivers_down"] = drivers["model_drivers_down"]
    events["context_flags"] = context_flags(frame, events)
    events["n_prior_closed_campaign"] = frame["n_prior_closed_campaign"]
    events["drawdown_used_frac"] = frame["drawdown_used_frac"]
    events["size_ratio"] = frame["size_ratio"]

    # change since the account's PREVIOUS trade, computed on the replay order
    events = events.sort_values(["campaign", "accountId", "openDateTime", "trade_seq"],
                                kind="mergesort")
    events["risk_change_since_previous_trade"] = (
        events.groupby(["campaign", "accountId"], sort=False)["risk_score"].diff())
    events["previous_risk_band"] = (
        events.groupby(["campaign", "accountId"], sort=False)["risk_band"].shift())
    events = mark_transitions(events)
    events["recommended_action"] = events["risk_band"].map(RECOMMENDED_ACTIONS)

    queue = build_account_queue(events)
    identity = review_identity(user_data_path, panel, campaign)
    # An incomplete closed campaign is treated exactly like a live one for outcome purposes:
    # the outcomes do not exist yet, so nothing may be derived from them.
    withhold = live or not outcomes_complete
    status_text = NOT_AVAILABLE_LIVE if live else INCOMPLETE_OUTCOMES
    review = build_account_review(events, panel, live=withhold,
                                  outcome_status_text=status_text)
    pathways = failure_pathways(events, frame, review, live=withhold,
                                outcome_status_text=status_text)
    cohort_labels, cohort_status = resolve_participant_cohorts(
        user_data_path, user_data_history, campaign)
    cohorts = cohort_comparison(review, cohort_labels, live=withhold,
                                outcome_status_text=status_text)
    if live:
        evaluation = {"status": NOT_AVAILABLE_LIVE,
                      "reason": "Warning quality can only be measured once the campaign has "
                                "closed and its outcomes exist."}
    elif not outcomes_complete:
        evaluation = {
            "status": INCOMPLETE_OUTCOMES,
            "reason": (f"{unresolved_rows} of {len(panel)} trade(s) have no close time or no "
                       f"realised profit, so this campaign has not closed. Post-campaign "
                       f"evaluation would be reporting a complete result over incomplete "
                       f"data. Scores, bands and drivers are unaffected and are shown; "
                       f"breach-proxy results, realised equity and warning-quality metrics "
                       f"are withheld. Score it with an `as_of` cutoff while it is running, "
                       f"and re-run without one once every trade has closed."),
            "unresolved_trades": unresolved_rows,
            "trades": int(len(panel)),
        }
    else:
        evaluation = evaluate_warnings(review, events)

    scored_n = int(events["scored"].sum())
    band_mix = (events.loc[events["scored"], "risk_band"].value_counts(normalize=True)
                .reindex(BANDS).fillna(0.0).to_dict())
    q_bands = queue["risk_band"].value_counts().reindex(BANDS + ["ABSTAIN"]).fillna(0)
    summary = {
        "campaign": campaign,
        "as_of": str(as_of) if as_of is not None else "full file",
        "input_time_range": [str(panel["openDateTime"].min()),
                             str(panel["openDateTime"].max())],
        "trades_processed": int(len(panel)),
        "accounts": int(panel["accountId"].nunique()),
        "scored_events": scored_n,
        "abstained_events": int(len(events) - scored_n),
        "scoring_coverage": float(scored_n / len(events)) if len(events) else 0.0,
        "accounts_by_current_band": {k: int(v) for k, v in q_bands.items()},
        "accounts_currently_red": int(q_bands.get("Red", 0)),
        "accounts_currently_critical": int(q_bands.get("Critical", 0)),
        "accounts_abstained": int(q_bands.get("ABSTAIN", 0)),
        "new_alert_transitions": int(events["new_alert_transition"].sum()),
        "unique_accounts_with_a_transition": int(
            events.loc[events["new_alert_transition"], "accountId"].nunique()),
        "event_band_mix_scored": band_mix,
        "development_band_reference": DEV_BAND_REFERENCE,
        "identity_review_flags": int(len(identity)),
        "accounts_reaching_red_or_critical": int(
            review["first_high_risk_time"].notna().sum()),
        # Outcome-dependent. In live mode these are NOT computed -- not zeroed, not assumed.
        "accounts_hitting_breach_proxy": (
            (NOT_AVAILABLE_LIVE if live else INCOMPLETE_OUTCOMES) if withhold
            else int(review["breach_proxy_hit"].sum())),
        "flagged_before_breach_proxy": (
            (NOT_AVAILABLE_LIVE if live else INCOMPLETE_OUTCOMES) if withhold
            else int(review["flagged_before_proxy"].sum())),
        "median_trades_of_warning": (
            (NOT_AVAILABLE_LIVE if live else INCOMPLETE_OUTCOMES) if withhold else
            (float(review.loc[review["flagged_before_proxy"], "trades_of_warning"].median())
             if review["flagged_before_proxy"].any() else None)),
        "outcome_availability": (
            NOT_AVAILABLE_LIVE if live else
            ("resolved from closed trades" if outcomes_complete else INCOMPLETE_OUTCOMES)),
        "trades_still_open_at_as_of": (masked_rows if live else None),
        "unresolved_trades_in_file": (None if live else unresolved_rows),
        "cohort_identity_status": cohort_status,
        "mode": ("live shadow (campaign in progress)" if live
                 else "post-campaign evaluation (full file)"),
    }
    audit = {
        "run_started_utc": started.isoformat(),
        "run_finished_utc": datetime.now(timezone.utc).isoformat(),
        "trades_file": str(Path(trades_path).name),
        "trades_file_sha256": sha_file(Path(trades_path)),
        "market_file": str(Path(market_path).name),
        "user_data_file": (str(Path(user_data_path).name) if user_data_path else None),
        "user_data_history_campaigns": cohort_status.get("history_campaigns"),
        "as_of": str(as_of) if as_of is not None else None,
        "outcome_availability": (
            NOT_AVAILABLE_LIVE if live else
            ("resolved from closed trades" if outcomes_complete else INCOMPLETE_OUTCOMES)),
        "future_outcome_rows_masked": (masked_rows if live else 0),
        "unresolved_trades_in_file": (None if live else unresolved_rows),
        "model_version": health["model_version"],
        "product_version": health["product_version"],
        "product_release": PRODUCT_RELEASE,
        "model_sha256": health["model_sha256"],
        "artifact_sha256": health["artifact_sha256"],
        "scorer_file_sha256": health["scorer_file_sha256"],
        "explanation_reconciliation_max_error": recon,
        "feature_order": art["features"]["order"],
        "band_thresholds": art["bands"]["thresholds"],
        "abstention_rule": art["abstention"]["rule"],
        "target": "realised-equity breach PROXY (equity < $4,800 after the trade opens); "
                  "NOT C22's official platform breach event",
        "score_meaning": "RANKING, not a calibrated probability",
        "local_processing": True,
        "network_calls": 0,
    }
    health["feature_missingness"] = {c: float(feats[c].isna().mean())
                                     for c in art["features"]["order"]}
    health["scored_share"] = summary["scoring_coverage"]
    health["band_mix_vs_development"] = {
        b: {"observed": band_mix.get(b, 0.0), "development": DEV_BAND_REFERENCE[b]}
        for b in BANDS}
    health["guards"] = {
        "model_integrity": "PASS",
        "feature_order": "PASS",
        "banned_fields_at_boundary": "PASS",
        "explanation_reconciliation": f"PASS (max error {recon:.2e})",
    }
    return SentinelResult(events=events.reset_index(drop=True), queue=queue,
                          summary=summary, audit=audit, health=health,
                          identity_review=identity, review=review, pathways=pathways,
                          cohorts=cohorts, evaluation=evaluation)


def cohort_comparison(review: pd.DataFrame, cohort_labels=None, live: bool = False,
                      outcome_status_text: str = NOT_AVAILABLE_LIVE) -> pd.DataFrame:
    """Predeclared cohorts only: peak band, coverage, and returning vs first appearance.

    The returning / first-appearance split is the one the frozen model was validated on
    (returning PR-AUC 0.6170, first appearance 0.5628). It appears here only when
    `cohort_labels` was established from historical User Data -- see
    `resolve_participant_cohorts`. No cohort is invented from the data in front of us, which
    is how a subgroup search starts.

    Outcome columns (`breach_proxy_rate`, `median_trades_of_warning`) are NaN in live mode
    with `outcome_basis` saying why. Account counts and median peak score are knowable at any
    moment and are reported in both modes.
    """
    basis_outcome = (outcome_status_text if live
                     else "realised-equity proxy, closed campaign")

    def _rate(sub, col):
        if live or sub.empty:
            return np.nan
        v = sub[col]
        v = v[v.notna()]
        return float(v.astype(bool).mean()) if len(v) else np.nan

    def _warn(sub):
        if live or sub.empty:
            return np.nan
        f = sub["flagged_before_proxy"]
        m = f.notna() & f.astype("boolean").fillna(False)
        return float(sub.loc[m, "trades_of_warning"].median()) if m.any() else np.nan

    def _row(name, sub, basis):
        return {"cohort": name, "accounts": int(len(sub)),
                "breach_proxy_rate": _rate(sub, "breach_proxy_hit"),
                "median_peak_score": (float(sub["peak_score"].median())
                                      if sub["peak_score"].notna().any() else np.nan),
                "median_trades_of_warning": _warn(sub),
                "basis": basis, "outcome_basis": basis_outcome}

    rows = []
    for b in BANDS:
        sub = review[review["peak_band"] == b]
        if len(sub):
            rows.append(_row(f"peak band {b}", sub, "predeclared band cohort"))
    ab = review[review["peak_band"] == "ABSTAIN"]
    if len(ab):
        r = _row("never scored (ABSTAIN)", ab, "coverage cohort -- unknown, not safe")
        r["median_peak_score"] = np.nan
        rows.append(r)

    if cohort_labels:
        lab = review["accountId"].astype(str).map(cohort_labels)
        for name in (COHORT_RETURNING, COHORT_FIRST,
                     COHORT_SEEN_IN_PARTIAL, COHORT_UNKNOWN_PARTIAL):
            sub = review[lab == name]
            if len(sub):
                validated = name in (COHORT_RETURNING, COHORT_FIRST)
                rows.append(_row(name, sub, (
                    "validated cohort -- complete observable history, linked across "
                    "campaigns by normalised email" if validated else
                    "PARTIAL HISTORY -- linked by normalised email across the supplied "
                    "campaigns only. NOT the validated cohort; the validated 0.6170 / "
                    "0.5628 evidence does not apply to this label")))
        unknown = int(lab.isna().sum())
        if unknown:
            rows.append({"cohort": "cohort not established", "accounts": unknown,
                         "breach_proxy_rate": np.nan, "median_peak_score": np.nan,
                         "median_trades_of_warning": np.nan,
                         "basis": "account absent from the current campaign's User Data",
                         "outcome_basis": basis_outcome})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# returning vs first appearance: the one identity-derived cohort, done properly
# ---------------------------------------------------------------------------
# C22 confirmed two facts that decide this design:
#   * `account_id` is simply the renamed `account` -- one field, two spellings;
#   * account IDs are RANDOMLY REASSIGNED each campaign.
# The second is the important one. An account ID cannot carry identity across campaigns, so
# the only honest cross-campaign link is the normalised email address. And one current-campaign
# User Data file cannot establish that anybody appeared before -- it has no earlier campaign in
# it. Without historical files the answer is "unavailable", never a guess.
#
# Emails are read locally, normalised, and used only to compute a set membership. They are
# never returned, displayed or persisted, and the per-run salt below is random, so no hash
# leaving this function can be matched against any other run.

# The validated labels. These may be emitted ONLY when the observable history is complete.
COHORT_RETURNING = "returning participant"
COHORT_FIRST = "first appearance"

# The honest labels for an incomplete window. They are deliberately NOT the validated pair,
# and they are never compared with the validated 0.6170 / 0.5628 cohort evidence.
#
# The distinction is the whole point of this section. "Absent from the four historical files
# somebody happened to pass in" is not "first appearance". If campaign 40 is missing and the
# participant traded in campaign 40, calling them a first appearance is simply false -- and
# false in the direction that flatters the product, because it manufactures a cohort the
# validation evidence attaches performance numbers to.
COHORT_SEEN_IN_PARTIAL = "observed previously in supplied history"
COHORT_UNKNOWN_PARTIAL = "history incomplete -- prior appearance unknown"

COHORT_UNAVAILABLE = ("cohort unavailable -- no historical User Data supplied, and one "
                      "current-campaign file cannot establish a prior appearance")

# C22's observable history begins here. A campaign earlier than this cannot be supplied
# because it does not exist in the data C22 provided.
HISTORY_START_CAMPAIGN = 33

_USER_DATA_SUFFIXES = (".xlsx", ".xls", ".csv")


def user_data_campaign(path: Path) -> int:
    """The campaign a User Data file belongs to, inferred from its name and then validated.

    Refusing to guess is the whole point: attributing a file to the wrong campaign would
    silently move a participant between the returning and first-appearance cohorts.
    """
    m = re.search(r"Campaign\s+(\d+)", Path(path).name)
    if not m:
        raise SentinelProductError(
            f"USER DATA CAMPAIGN UNKNOWN: cannot tell which campaign {Path(path).name!r} "
            f"belongs to. Put the campaign number in the filename "
            f"(\"Campaign 71 Data ... Traders only ...\"). Refusing to guess.")
    return int(m.group(1))


def resolve_history_files(user_data_history, campaign: int) -> dict:
    """Normalise the historical input and report exactly how complete it is.

    Accepts a directory or an explicit list of files. Returns a dict describing the window,
    which the caller uses to decide whether the VALIDATED cohort may be emitted at all:

        expected            every campaign from HISTORY_START_CAMPAIGN through campaign - 1
        supplied            the campaigns actually resolved, sorted
        missing             expected minus supplied -- the reason a window is incomplete
        duplicates          campaigns supplied more than once (refused before returning)
        current_or_future   campaigns >= the one being scored (refused before returning)
        history_start/end   the observable span this window covers
        complete            True only when nothing is missing and the span is the full one

    Fails closed, by name, on: a file whose campaign cannot be inferred; the same campaign
    twice; and any file from the current campaign or a later one. Those are input errors, not
    incompleteness, and an incomplete window is a reportable state rather than an error.
    """
    expected = list(range(HISTORY_START_CAMPAIGN, campaign))
    empty = {"expected": expected, "supplied": [], "missing": expected, "duplicates": [],
             "current_or_future": [], "history_start": None, "history_end": None,
             "complete": False, "files": []}
    if user_data_history is None:
        return empty

    if isinstance(user_data_history, (str, Path)):
        root = Path(user_data_history)
        if root.is_dir():
            paths = sorted(q for q in root.iterdir()
                           if q.is_file() and q.suffix.lower() in _USER_DATA_SUFFIXES
                           and not q.name.startswith("~$"))
        elif root.is_file():
            paths = [root]
        else:
            raise SentinelProductError(
                f"USER DATA HISTORY MISSING: no file or directory at {root}")
    else:
        paths = [Path(q) for q in user_data_history]
        absent = [str(q) for q in paths if not q.is_file()]
        if absent:
            raise SentinelProductError(f"USER DATA HISTORY MISSING: no file at {absent}")
    if not paths:
        raise SentinelProductError(
            f"USER DATA HISTORY EMPTY: no User Data file found in {user_data_history}. "
            f"Supply earlier campaigns' files, or omit the argument and accept that the "
            f"returning / first-appearance cohort is unavailable.")

    resolved, seen = [], {}
    for q in paths:
        c = user_data_campaign(q)
        if c >= campaign:
            raise SentinelProductError(
                f"HISTORICAL IDENTITY REFUSED: {q.name} is campaign {c}, and this run scores "
                f"campaign {campaign}. Historical identity may use STRICTLY EARLIER "
                f"campaigns only -- a current or future file would let a later appearance "
                f"decide whether a participant is 'returning'.")
        if c < HISTORY_START_CAMPAIGN:
            raise SentinelProductError(
                f"HISTORICAL IDENTITY REFUSED: {q.name} is campaign {c}, earlier than the "
                f"observable history start (campaign {HISTORY_START_CAMPAIGN}). Refusing a "
                f"file from outside the window this product can reason about.")
        if c in seen:
            raise SentinelProductError(
                f"DUPLICATE HISTORICAL CAMPAIGN: campaign {c} supplied twice "
                f"({seen[c]} and {q.name}). Refusing to double-count a campaign.")
        seen[c] = q.name
        resolved.append((c, q))

    resolved.sort()
    supplied = [c for c, _ in resolved]
    missing = [c for c in expected if c not in set(supplied)]
    return {
        "expected": expected,
        "supplied": supplied,
        "missing": missing,
        "duplicates": [],
        "current_or_future": [],
        "history_start": supplied[0] if supplied else None,
        "history_end": supplied[-1] if supplied else None,
        "complete": bool(expected) and not missing,
        "files": resolved,
    }


def _account_email_frame(path: Path):
    """The account + email columns only, via the audited innovation reader."""
    try:
        sys.path.insert(0, str(REPO / "stage4" / "innovation"))
        import identity as I
        return I._read_account_email(Path(path)), I
    except SentinelProductError:
        raise
    except Exception as e:                                       # noqa: BLE001
        raise SentinelProductError(
            f"USER DATA UNREADABLE: {Path(path).name}: {e}") from e


def account_email_map(path: Path, salt: bytes) -> tuple:
    """{account_id: salted email key} for one User Data file. Fails closed on a conflict.

    Identical duplicate rows are deduplicated and counted -- the same person listed twice is
    a data-entry artefact, not an ambiguity. Two DIFFERENT valid emails on the same account
    id is an ambiguity, and it is refused rather than resolved. "Last row wins" would pick a
    person's identity by row order, which is how one participant's history silently becomes
    another's.

    Returns (mapping, n_rows_read, n_duplicate_rows_collapsed). No address survives the
    function: keys are salted hashes and the salt belongs to one call.
    """
    d, I = _account_email_frame(path)
    norm = d["email"].map(I.normalize_email)
    ok = norm.notna()
    accounts = d.loc[ok, "account"].astype(str).to_numpy()
    emails = norm[ok].to_numpy()

    pairs = {}
    duplicates = 0
    for a, e in zip(accounts, emails):
        if a in pairs:
            if pairs[a] == e:
                duplicates += 1
                continue
            raise SentinelProductError(
                f"AMBIGUOUS ACCOUNT IDENTITY in {Path(path).name}: account {a!r} is mapped "
                f"to more than one distinct email address. Identical duplicate rows are "
                f"collapsed, but a conflicting mapping cannot be resolved -- picking one by "
                f"row order would assign this account to whichever participant happened to "
                f"be listed last. Refusing.")
        pairs[a] = e
    keyed = {a: hashlib.sha256(salt + e.encode()).hexdigest() for a, e in pairs.items()}
    return keyed, int(ok.sum()), duplicates


def resolve_participant_cohorts(user_data_path, user_data_history, campaign: int):
    """Label each CURRENT account by prior appearance. Returns (labels, status).

    THE COMPLETENESS RULE. The validated cohort -- `returning participant` versus
    `first appearance` -- is defined against C22's COMPLETE observable history: every
    campaign from 33 through C-1. "First appearance" means no appearance anywhere in that
    window, and it is the label the validation evidence attaches 0.5628 PR-AUC to.

    Absence from whichever files somebody happened to supply is a much weaker statement. If
    campaign 40 is missing and the participant traded in campaign 40, calling them a first
    appearance is false. So when the window is incomplete this function emits a different,
    honest pair of labels -- `observed previously in supplied history` and
    `history incomplete -- prior appearance unknown` -- and the status says which campaigns
    are missing. The validated pair is withheld entirely, and the caller must not place the
    validated cohort evidence beside these.

    The link is the normalised email and nothing else: C22 reassigns account IDs every
    campaign, so treating one as a person would merge strangers and split individuals.
    Nothing identifying leaves this function -- the labels are keyed by the current
    campaign's own account ids, and the interim hashes use a salt generated fresh for this
    call, so they cannot be matched against any other run.
    """
    window = resolve_history_files(user_data_history, campaign)

    def _status(**kw):
        base = {"history_start": window["history_start"],
                "history_end": window["history_end"],
                "expected_campaigns": window["expected"],
                "supplied_campaigns": window["supplied"],
                "missing_campaigns": window["missing"],
                "history_complete": window["complete"],
                "observable_history_starts_at": HISTORY_START_CAMPAIGN,
                "validated_cohort_available": False,
                "linked_on": "normalised email only (account IDs are reassigned each "
                             "campaign)"}
        base.update(kw)
        return base

    if not user_data_path:
        return None, _status(status=COHORT_UNAVAILABLE,
                             reason="no current-campaign User Data supplied")
    if not window["files"]:
        return None, _status(status=COHORT_UNAVAILABLE,
                             reason="no historical User Data supplied")

    cur_campaign = user_data_campaign(Path(user_data_path))
    if cur_campaign != campaign:
        raise SentinelProductError(
            f"USER DATA CAMPAIGN MISMATCH: {Path(user_data_path).name} is campaign "
            f"{cur_campaign}, but the trades file is campaign {campaign}. Refusing to label "
            f"one campaign's accounts with another campaign's identities.")

    salt = secrets.token_bytes(32)          # per-run: no reusable cross-campaign hash
    seen_before = set()
    for _, q in window["files"]:
        keyed, _, _ = account_email_map(q, salt)
        seen_before.update(keyed.values())

    current, rows_read, duplicate_rows = account_email_map(Path(user_data_path), salt)
    complete = window["complete"]
    hit, miss = ((COHORT_RETURNING, COHORT_FIRST) if complete
                 else (COHORT_SEEN_IN_PARTIAL, COHORT_UNKNOWN_PARTIAL))
    labels = {a: (hit if k in seen_before else miss) for a, k in current.items()}
    del seen_before, current, salt

    if complete:
        status = _status(
            status="validated cohort -- complete observable history "
                   f"({HISTORY_START_CAMPAIGN}-{campaign - 1})",
            validated_cohort_available=True,
            accounts_labelled=len(labels),
            identity_rows_read=rows_read,
            duplicate_identity_rows_collapsed=duplicate_rows)
    else:
        status = _status(
            status="history incomplete -- validated cohort withheld",
            reason=(f"the validated returning / first-appearance cohort requires every "
                    f"campaign from {HISTORY_START_CAMPAIGN} through {campaign - 1}; "
                    f"{len(window['missing'])} are missing: {window['missing']}. Absence "
                    f"from a partial window does not establish a first appearance, so the "
                    f"validated labels are withheld and the validated cohort evidence does "
                    f"not apply to the labels below."),
            accounts_labelled=len(labels),
            identity_rows_read=rows_read,
            duplicate_identity_rows_collapsed=duplicate_rows)
    return labels, status


def review_identity(user_data_path, panel: pd.DataFrame, campaign: int) -> pd.DataFrame:
    """OPTIONAL identity review. Never a model input, never a score, never a band.

    WORDING IS DELIBERATE AND POLICY-PENDING. C22 has not yet confirmed how to interpret one
    email-linked participant holding more than one account id within a campaign. Until they
    do, this is an IDENTITY REVIEW FLAG and nothing stronger: it does not assert simultaneity,
    it does not say "held at once", and it is not called a compliance breach. Retries,
    replacements and administrative duplicates are indistinguishable from prohibited parallel
    accounts in this data.

    Emails are hashed on read and never returned. The frame carries an opaque REVIEW-nnnn
    reference, never the person id and never the address.
    """
    cols = ["campaign", "person_ref", "n_account_ids", "account_ids", "status", "wording"]
    empty = pd.DataFrame(columns=cols)
    if not user_data_path:
        return empty
    p = Path(user_data_path)
    if not p.is_file():
        raise SentinelProductError(f"IDENTITY REVIEW: no User Data file at {p}")
    # The User Data file must be THIS campaign's. Account IDs are reassigned every campaign,
    # so another campaign's file would link this campaign's accounts to strangers.
    ud_campaign = user_data_campaign(p)
    if ud_campaign != campaign:
        raise SentinelProductError(
            f"USER DATA CAMPAIGN MISMATCH: {p.name} is campaign {ud_campaign}, but the "
            f"trades file is campaign {campaign}. C22 reassigns account IDs each campaign, "
            f"so pairing them across campaigns would link unrelated participants. Refusing.")
    try:
        sys.path.insert(0, str(REPO / "stage4" / "innovation"))
        import identity as I
        d = I._read_account_email(p)                  # account + email VALUES only
    except SentinelProductError:
        raise
    except Exception as e:                                       # noqa: BLE001
        raise SentinelProductError(
            f"IDENTITY REVIEW REFUSED for {p.name}: {e}") from e

    norm = d["email"].map(I.normalize_email)
    d = d.assign(_norm=norm)
    d = d[d["_norm"].notna()]
    if d.empty:
        return empty
    # hash immediately; no address survives past this line
    salt = hashlib.sha256(b"c22-sentinel-identity-review").digest()
    d["_ref"] = [hashlib.sha256(salt + e.encode()).hexdigest()[:16] for e in d["_norm"]]
    d = d.drop(columns=["_norm", "email"])

    g = d.groupby("_ref")["account"].agg(["nunique", lambda x: sorted(set(x))])
    g.columns = ["n_account_ids", "account_ids"]
    g = g[g["n_account_ids"] > 1].reset_index(drop=True)
    if g.empty:
        return empty
    return pd.DataFrame({
        "campaign": campaign,
        "person_ref": [f"REVIEW-{i+1:04d}" for i in range(len(g))],
        "n_account_ids": g["n_account_ids"].to_numpy(),
        "account_ids": [", ".join(map(str, a)) for a in g["account_ids"]],
        "status": "PENDING C22 POLICY INTERPRETATION",
        "wording": ("The same email-linked participant is associated with more than one "
                    "account ID within the same campaign. Operational review is required to "
                    "distinguish prohibited parallel accounts from retries, replacements or "
                    "administrative duplicates."),
    })[cols]


# ---------------------------------------------------------------------------
# the immutable validation evidence
# ---------------------------------------------------------------------------
# Fixed facts from the completed Campaign 67-82 one-look run. NOT recomputed here, NOT
# recomputable here: the seal is spent and the run is immutable. Displayed so the product
# never quietly substitutes today's monitoring numbers for validation numbers.
ONE_LOOK_EVIDENCE = {
    "status": "Validated prototype ready for C22 shadow-mode evaluation.",
    "campaigns": "67-82 (16 campaigns), one authorised evaluation, seal spent",
    "primary": {
        "sentinel_pr_auc": 0.6039,
        "corrected_hand_score_pr_auc": 0.5250,
        "difference": 0.0790,
        "difference_ci_person_clustered": [0.0591, 0.0984],
        "criterion": "PR-AUC >= 0.55 AND strictly greater than the corrected hand score",
        "result": "PASSED",
    },
    "band_observed_proxy_rate": {"Green": 0.265, "Amber": 0.428, "Red": 0.536,
                                 "Critical": 0.693},
    "critical_to_green_separation": "approximately 2.6x",
    "cohorts": {"returning_person_pr_auc": 0.6170, "first_appearance_pr_auc": 0.5628},
    "lead_time": {
        "red_recall_before_proxy": 0.624,
        "red_median_warning": "3 trades / approximately 23 minutes",
        "critical_recall_before_proxy": 0.404,
        "critical_median_warning": "2 trades / approximately 6 minutes",
        "late_alert_rate": "approximately 30-38% of Red/Critical alerts were too late "
                           "for intervention",
    },
    "caveats": [
        "The score is a RANKING, not a calibrated probability. class_weight=balanced "
        "inflates predicted values; bands are quantile-defined for that reason.",
        "The target is a REALISED-EQUITY PROXY (equity below $4,800 after the trade "
        "opens), NOT C22's official platform breach event.",
        "There is no intraday floating-equity label; a float-through-and-recover is "
        "invisible, and breached accounts stop trading so the panel truncates at the "
        "moment of interest.",
        "Approximately 30-38% of Red/Critical alerts historically arrived too late to act "
        "on.",
        "Critical warning time was short -- a median of about 6 minutes.",
        "Decision support, not automatic enforcement.",
        "KNOWN LIVE-TIME TIMING LIMITATION: the frozen market join takes the newest bar "
        "stamped STRICTLY EARLIER than the trade; it does not enforce t_bar + 1min <= "
        "t_trade. The frozen evaluation and this product may therefore attach the final "
        "OHLC values of the candle CONTAINING the trade when the trade occurs after that "
        "candle's timestamp but before the minute closes. Affected frozen features: "
        "mkt_vol_30m and mkt_bar_age_min. Their frozen coefficients are small, but the "
        "effect on the validated PR-AUC has NOT been quantified. Before operational shadow "
        "use, C22 should either provide only fully closed candles at each scoring instant "
        "or the integration should enforce a completed-candle cutoff, followed by "
        "appropriate revalidation.",
    ],
    "fade_research": {
        "locked_p4_gate": "FAILED its confirmatory one-look test: -5.84/lot, 95% CI "
                          "[-15.46, +4.30], p=0.2554, positive in 6 of 16 campaigns "
                          "against a required 11.",
        "direction_aware_sprint": "Both pre-registered candidates REJECTED on development "
                                  "walk-forward data. F1 +0.13/lot (Holm p 0.9860), F2 "
                                  "-12.91/lot (Holm p 0.7170); neither beat the failed P4 "
                                  "gate.",
        "product_position": "Fade is NOT an active strategy in this product. It appears "
                            "only as an honest negative research result.",
    },
}


# ---------------------------------------------------------------------------
# post-campaign review: how and when each account became high risk
# ---------------------------------------------------------------------------

def realised_equity_proxy_outcome(panel: pd.DataFrame) -> pd.DataFrame:
    """Per-account realised-equity PROXY outcome, reconstructed after the campaign.

    THIS IS AN OUTCOME AND IT IS NEVER A MODEL INPUT. It is computed here only because a
    completed campaign HAS outcomes, and a post-campaign review that cannot say what
    eventually happened is not a review. It is built from closed trades in close order, and
    it never touches the feature path -- a test asserts scores are identical whether or not
    this is computed.

    It is the PROXY C22 Sentinel was validated against -- account-campaign realised equity
    below $4,800 after a trade opens -- and **not** C22's official platform breach event.
    C22's automatic disqualification remains the source of truth; this column is an
    analytical reconstruction, not an adjudication.
    """
    from s4config import START_BALANCE
    BREACH_EQUITY = 4_800.0
    rows = []
    for (acct, camp), g in panel.groupby(["accountId", "campaign"], sort=False):
        # ONLY RESOLVED TRADES. A trade with no close time or no realised profit has not
        # happened yet as far as realised equity is concerned. Letting pandas skip the NaNs
        # in a cumulative sum would quietly treat an open trade as a closed one worth zero,
        # which is the same mistake as imputing a future outcome.
        resolved = g[g["closeDateTime"].notna() & g["netProfit"].notna()]
        unresolved = int(len(g) - len(resolved))
        if resolved.empty:
            rows.append({
                "accountId": acct, "campaign": camp,
                "breach_proxy_hit": False, "breach_proxy_time": pd.NaT,
                "final_realised_equity": float(START_BALANCE),
                "lowest_realised_equity": float(START_BALANCE),
                "resolved_trades": 0, "unresolved_trades": unresolved,
            })
            continue
        resolved = resolved.sort_values("closeDateTime", kind="mergesort")
        equity = START_BALANCE + resolved["netProfit"].astype(float).cumsum()
        hit = equity < BREACH_EQUITY
        rows.append({
            "accountId": acct, "campaign": camp,
            "breach_proxy_hit": bool(hit.any()),
            "breach_proxy_time": (resolved.loc[hit, "closeDateTime"].iloc[0] if hit.any()
                                  else pd.NaT),
            "final_realised_equity": float(equity.iloc[-1]),
            "lowest_realised_equity": float(equity.min()),
            "resolved_trades": int(len(resolved)), "unresolved_trades": unresolved,
        })
    return pd.DataFrame(rows)


def build_account_review(events: pd.DataFrame, panel: pd.DataFrame,
                         live: bool = False,
                         outcome_status_text: str = NOT_AVAILABLE_LIVE) -> pd.DataFrame:
    """ONE ROW PER ACCOUNT: peak band, final band, when risk first turned, and what happened.

    Post-campaign this answers the question C22 actually asks once a campaign closes -- *how
    and when did this participant become high risk, and was it visible in advance?*

    In LIVE mode the first half of that question is answerable and the second half is not.
    The score-only columns -- peak and final band, peak score, when risk first turned, how
    many trades have passed since, principal drivers, context flags, drawdown used, coverage
    -- are all built from information available at the cutoff and are reported normally.
    Every outcome column is left explicitly unknown: `breach_proxy_hit` is `pd.NA`, not
    False; `breach_proxy_time` and `lowest_realised_equity` are null; `flagged_before_proxy`
    is `pd.NA`, not False; and `trades_of_warning` -- a lead time that is only meaningful
    against an outcome -- is NaN. `outcome_status` says so in words on every row.

    "Not yet known" is never rendered as "did not happen".
    """
    ev = events.sort_values(["campaign", "accountId", "openDateTime", "trade_seq"],
                            kind="mergesort")
    out = (pd.DataFrame(columns=["accountId", "campaign"]).set_index(["accountId",
                                                                     "campaign"])
           if live else
           realised_equity_proxy_outcome(panel).set_index(["accountId", "campaign"]))
    rows = []
    for (camp, acct), g in ev.groupby(["campaign", "accountId"], sort=False):
        scored = g[g["scored"]]
        bands = scored["risk_band"].tolist()
        peak = max(bands, key=lambda b: BAND_RANK[b]) if bands else "ABSTAIN"
        first_red = g.loc[g["risk_band"].isin(ALERT_BANDS), "openDateTime"]
        first_crit = g.loc[g["risk_band"] == "Critical", "openDateTime"]
        o = out.loc[(acct, camp)] if (acct, camp) in out.index else None
        bt = o["breach_proxy_time"] if o is not None else pd.NaT
        # trades since the first high-risk alert -- knowable at any moment, outcome-free
        since_alert = int((g["openDateTime"] >= first_red.min()).sum()) if len(first_red) \
            else 0
        if live:
            warn_red = np.nan          # a lead time needs an outcome to lead to
        else:
            warn_red = since_alert
            if pd.notna(bt) and len(first_red):
                warn_red = int(((g["openDateTime"] >= first_red.min())
                                & (g["openDateTime"] <= bt)).sum())
        drivers = (scored["model_drivers_up"].iloc[-1] if len(scored) else "")
        rows.append({
            "campaign": camp, "accountId": acct,
            "trades": int(len(g)),
            "peak_band": peak,
            "final_band": g["risk_band"].iloc[-1],
            "peak_score": float(scored["risk_score"].max()) if len(scored) else np.nan,
            "final_score": float(g["risk_score"].iloc[-1]),
            "first_high_risk_time": (first_red.min() if len(first_red) else pd.NaT),
            "first_critical_time": (first_crit.min() if len(first_crit) else pd.NaT),
            "trades_of_warning": warn_red,
            "trades_since_first_high_risk": since_alert,
            "principal_drivers": drivers,
            "context_flags": (scored["context_flags"].iloc[-1] if len(scored) else ""),
            "max_drawdown_used_frac": float(g["drawdown_used_frac"].max()),
            "scored_trades": int(g["scored"].sum()),
            "abstained_trades": int((~g["scored"]).sum()),
            "breach_proxy_hit": (
                pd.NA if live else (bool(o["breach_proxy_hit"]) if o is not None else False)),
            "breach_proxy_time": bt,
            "flagged_before_proxy": (
                pd.NA if live else bool(
                    len(first_red) and pd.notna(bt) and first_red.min() < bt)),
            "lowest_realised_equity": (
                np.nan if live else
                (float(o["lowest_realised_equity"]) if o is not None else np.nan)),
            "unresolved_trades": (
                np.nan if live else (int(o["unresolved_trades"]) if o is not None else 0)),
            "outcome_status": (outcome_status_text if live
                               else "resolved from closed trades"),
        })
    r = pd.DataFrame(rows)
    r["peak_rank"] = r["peak_band"].map(BAND_RANK)
    return r.sort_values(["peak_rank", "peak_score"], ascending=[False, False]) \
            .drop(columns="peak_rank").reset_index(drop=True)


FAILURE_PATHWAY_RULES = {
    "drawdown consumed": lambda f: f["drawdown_used_frac"] > 0.5,
    "loss streak (3+)": lambda f: f["prior_loss_streak"] >= 3,
    "sizing escalation (>1.3x)": lambda f: f["size_ratio"] > 1.3,
    "weak stop-loss habit": lambda f: f["p_sl"] < 0.25,
    "already in drawdown": lambda f: f["in_drawdown"] == 1,
}


def failure_pathways(events: pd.DataFrame, frame: pd.DataFrame,
                     review: pd.DataFrame, live: bool = False,
                     outcome_status_text: str = NOT_AVAILABLE_LIVE) -> pd.DataFrame:
    """Which behavioural combinations co-occur at the moment risk first turns.

    Descriptive, not causal, and not a model: these are the declared context conditions
    evaluated at each account's FIRST high-risk trade. They describe what the population did,
    which is what campaign and rule design needs.

    The conditions themselves are knowable the moment risk turns, so the pathway names,
    account counts and shares are reported in BOTH modes. `breach_proxy_rate` is not: it is
    an outcome, and in live mode it is NaN with the reason stated in the row, never 0.0.
    """
    firsts = review.dropna(subset=["first_high_risk_time"])
    if firsts.empty:
        return pd.DataFrame(columns=["pathway", "accounts", "share_of_high_risk",
                                     "breach_proxy_rate", "outcome_basis"])
    idx = []
    for _, r in firsts.iterrows():
        m = ((events["accountId"] == r["accountId"])
             & (events["campaign"] == r["campaign"])
             & (events["openDateTime"] == r["first_high_risk_time"]))
        if m.any():
            idx.append(events.index[m][0])
    if not idx:
        return pd.DataFrame(columns=["pathway", "accounts", "share_of_high_risk",
                                     "breach_proxy_rate", "outcome_basis"])
    f = frame.reindex(events.loc[idx].index)
    hit = (np.zeros(0, dtype=bool) if live
           else firsts["breach_proxy_hit"].astype(bool).to_numpy()[:len(idx)])
    basis = (outcome_status_text if live else "realised-equity proxy, closed campaign")
    rows = []
    for name, rule in FAILURE_PATHWAY_RULES.items():
        try:
            mask = rule(f).fillna(False).to_numpy().astype(bool)
        except Exception:                                        # noqa: BLE001
            continue
        n = int(mask.sum())
        rows.append({"pathway": name, "accounts": n,
                     "share_of_high_risk": float(n / len(f)) if len(f) else 0.0,
                     "breach_proxy_rate": (float(hit[mask].mean())
                                           if n and len(hit) == len(mask) else np.nan),
                     "outcome_basis": basis})
    # the most common PAIRS, which is where design insight usually sits
    names = list(FAILURE_PATHWAY_RULES)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            try:
                a = FAILURE_PATHWAY_RULES[names[i]](f).fillna(False).to_numpy().astype(bool)
                b = FAILURE_PATHWAY_RULES[names[j]](f).fillna(False).to_numpy().astype(bool)
            except Exception:                                    # noqa: BLE001
                continue
            m = a & b
            n = int(m.sum())
            if n >= 2:
                rows.append({"pathway": f"{names[i]} + {names[j]}", "accounts": n,
                             "share_of_high_risk": float(n / len(f)),
                             "breach_proxy_rate": (float(hit[m].mean())
                                                   if len(hit) == len(m) else np.nan),
                             "outcome_basis": basis})
    return (pd.DataFrame(rows).sort_values("accounts", ascending=False)
            .reset_index(drop=True))


# ---------------------------------------------------------------------------
# Mode 2: did the warnings actually warn?
# ---------------------------------------------------------------------------

def evaluate_warnings(review: pd.DataFrame, events: pd.DataFrame) -> dict:
    """Compare Sentinel's alerts with eventual outcomes on a completed campaign.

    Measured against the realised-equity PROXY, because that is the only outcome
    reconstructible from trade data. C22's official automatic breach record is the source of
    truth, and the shadow pilot exists precisely to repeat this comparison against that
    record instead of the proxy.

    Counted in ACCOUNTS, never in repeated trade-level alert rows -- the whole point of the
    transition design.
    """
    if review.empty:
        return {}
    alerted = review["first_high_risk_time"].notna()
    hit = review["breach_proxy_hit"].astype(bool)
    before = review["flagged_before_proxy"].astype(bool)
    late = alerted & hit & ~before
    false_alerts = alerted & ~hit
    warned = before.sum()
    return {
        "accounts": int(len(review)),
        "accounts_alerted": int(alerted.sum()),
        "accounts_hitting_proxy": int(hit.sum()),
        "warning_coverage": float(warned / hit.sum()) if hit.sum() else np.nan,
        "warned_before_proxy": int(warned),
        "late_alerts": int(late.sum()),
        "late_alert_rate": float(late.sum() / alerted.sum()) if alerted.sum() else np.nan,
        "false_alert_accounts": int(false_alerts.sum()),
        "false_alerts_per_proxy_caught": (float(false_alerts.sum() / warned)
                                          if warned else np.nan),
        "median_trades_of_warning": (
            float(review.loc[before, "trades_of_warning"].median()) if warned else np.nan),
        "alert_rate": float(alerted.sum() / len(review)),
        "basis": "realised-equity PROXY, not C22's official automatic breach record",
    }


# The phrases this product must never use about itself. This module is the ONE place they
# are spelled out; the scanner, the tests and the evidence script all import them from here,
# so a file that contains one of these strings is a file making the claim. `engine.py` is
# therefore the single named exemption in `test_the_product_never_claims_production_deployment`
# -- a scanner that trips on its own vocabulary is a scanner nobody keeps.
FORBIDDEN_CLAIMS = (
    "production deployed",
    "proven profitable",
    "validated fade strategy",
    "confirmed on unseen data",
)

# Tokens that mark a line as PROHIBITING a phrase rather than asserting it, so documentation
# is still allowed to tell a reader what not to say.
PROHIBITION_TOKENS = ("never", "not ", "no ", "absent", "forbidden", "rejected", "fail")

INTERVENTION_OPTIONS = [
    ("Automated warning",
     "A message to the participant when the account first enters Red or Critical."),
    ("Cooling-off prompt",
     "An optional pause suggestion after a qualifying transition."),
    ("Position-size safeguard",
     "A soft cap or confirmation step while an account sits in Critical."),
    ("Trader education",
     "Targeted material keyed to the failure pathway the account is following."),
    ("Customer-retention intervention",
     "Outreach to participants whose journey suggests they will not complete."),
    ("Internal risk monitoring",
     "Desk visibility only, with no customer-facing action at all."),
]

ROLLOUT = [
    "Shadow-score during campaigns, changing nothing about account treatment.",
    "Compare Sentinel's warnings with C22's official automatic breach records afterwards.",
    "Measure operational usefulness -- coverage, lead time, late and false alerts.",
    "Only then test a single intervention, under separate governance.",
]
