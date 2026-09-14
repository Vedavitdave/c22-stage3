#!/usr/bin/env python3
"""Sentinel evaluation on a sealed campaign set, exactly as the v2 protocol specifies.

NOTHING IS FITTED HERE. Every constant -- coefficients, preprocessing, band thresholds,
cohort habit constants, the hand score's two cuts -- is LOADED from a hashed artefact that
was frozen on campaigns 33-66. The only thing computed on the evaluation data is the
metrics.

NOTHING IS FITTED HERE, AND THAT NOW INCLUDES THE PLATT MAPPING. Arm B emits points rather
than a probability, so its Brier needs a points->probability mapping. That mapping was
fitted ONCE, on campaigns 33-66, by `freeze_baseline_constants.py`, and only its slope and
intercept survive into the hashed baseline constants. Here it is applied algebraically. No
estimator object is constructed anywhere on this path, so there is nothing that could
silently retrain on evaluation rows. The mapping is descriptive only: the PRIMARY PR-AUC
criterion is computed on the raw ranking and is invariant to any strictly monotone mapping.

This module returns a dict. It prints nothing, which is how the runner can guarantee that
no result becomes visible before every computation has finished.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

HERE = Path(__file__).resolve().parent
INNOV = HERE.parent
sys.path.insert(0, str(INNOV))
sys.path.insert(0, str(INNOV / "sentinel"))
sys.path.insert(0, str(INNOV.parent / "code"))

import market as mkt                       # noqa: E402
import person_cluster as pc                # noqa: E402
import run_model_a as MA                   # noqa: E402
import sentinel as S                       # noqa: E402
import sprint_features as sf               # noqa: E402

N_BOOT, SEED = 2000, 42
BANDS = ["Green", "Amber", "Red", "Critical"]


# ---------------------------------------------------------------------------
# feature construction -- frozen constants only
# ---------------------------------------------------------------------------

def assert_feature_order(feats: pd.DataFrame, art: dict) -> pd.DataFrame:
    """The built frame must match the artefact's frozen order exactly, BEFORE scoring.

    The scorer checks this too. Checking it here as well means a mismatch is caught at the
    place it was introduced rather than one layer later, and it is a unit that can be tested
    without standing up the whole pipeline.
    """
    order = art["features"]["order"]
    if list(feats.columns) != order:
        raise RuntimeError(
            f"FEATURE ORDER MISMATCH before scoring: built {list(feats.columns)}, "
            f"artefact requires {order}")
    return feats


def build_features(panel: pd.DataFrame, bars, art: dict) -> tuple:
    """State, habits and market features using the artefact's FROZEN cohort constants."""
    state = sf.build_state(panel)
    stats = sf.within_campaign_habit_stats(panel)
    hab = sf.apply_cohort_habits(stats, art["cohort_habit_constants"])
    market = sf.build_market(panel, bars)
    frame = pd.concat([state, stats, market], axis=1)
    feats = MA.design(frame, hab, use_spline=False)
    assert_feature_order(feats, art)
    abstain = (state["n_prior_closed_campaign"] == 0).to_numpy()
    return feats, hab, frame, abstain


def hand_score(frame: pd.DataFrame, hab: pd.DataFrame, baseline: dict) -> pd.Series:
    """Arm B: declared weights, within-campaign habits, both cuts frozen on 33-66."""
    return MA.hand_score(frame, hab, baseline["wide_stop_ell_cut"], baseline["vol_cut"])


def apply_frozen_platt(scores, baseline: dict) -> np.ndarray:
    """Apply the FROZEN points->probability mapping. No estimator, no fitting, no data.

    This is `LogisticRegression.predict_proba` for a one-feature model written out by hand:
    for a single feature the class-1 probability IS the logistic of (coef * x + intercept),
    so the algebra below reproduces the frozen fit exactly rather than approximating it.
    Verified bit-for-bit against the estimator on all 46,520 development rows.
    """
    cal = baseline["platt_calibration"]
    if not isinstance(cal, dict):
        raise RuntimeError(
            "FROZEN CALIBRATION MISSING: the baseline constants carry a prose note where "
            "the frozen Platt slope and intercept must be. Re-freeze with "
            "freeze_baseline_constants.py before the run; the holdout path may not fit.")
    for k in ("platt_slope", "platt_intercept"):
        if not isinstance(cal.get(k), float):
            raise RuntimeError(f"FROZEN CALIBRATION MISSING: baseline has no float {k!r}")
    z = cal["platt_slope"] * np.asarray(scores, dtype=float) + cal["platt_intercept"]
    return 1.0 / (1.0 + np.exp(-z))


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------

def _core(y, rank, prob) -> dict:
    return dict(n=int(len(y)), base_rate=float(np.mean(y)),
                pr_auc=float(average_precision_score(y, rank)),
                roc_auc=float(roc_auc_score(y, rank)),
                brier=float(brier_score_loss(y, np.clip(prob, 0, 1))))


def calibration(y, prob, n_bins=10) -> dict:
    q = pd.qcut(pd.Series(prob), n_bins, labels=False, duplicates="drop")
    g = pd.DataFrame({"y": y, "p": prob, "q": q}).groupby("q")
    return {"mean_predicted": [float(x) for x in g["p"].mean()],
            "observed_rate": [float(x) for x in g["y"].mean()],
            "n": [int(x) for x in g.size()]}


def band_table(y, band, campaign) -> pd.DataFrame:
    d = pd.DataFrame({"y": y, "band": band, "campaign": campaign})
    t = (d.groupby("band")
         .agg(alerts=("y", "size"), observed_breach_proxy_rate=("y", "mean"))
         .reindex(BANDS))
    t["share_of_scored"] = t["alerts"] / t["alerts"].sum()
    t["lift_vs_base"] = t["observed_breach_proxy_rate"] / d["y"].mean()
    t["alerts_per_campaign"] = t["alerts"] / d["campaign"].nunique()
    # operational cost: non-breaching alerts per breaching alert, inside the band
    t["false_alerts_per_breach_caught"] = (
        (1 - t["observed_breach_proxy_rate"]) / t["observed_breach_proxy_rate"])
    return t


def alert_volume_by_campaign(band, campaign) -> pd.DataFrame:
    return (pd.crosstab(pd.Series(campaign, name="campaign"),
                        pd.Series(band, name="band"))
            .reindex(columns=BANDS, fill_value=0))


def lead_time(panel: pd.DataFrame, band: np.ndarray, scored_mask: np.ndarray,
              start_balance: float = 5000.0, breach_equity: float = 4800.0) -> dict:
    """How much warning a desk would actually have had.

    For every account-campaign whose realised equity falls below the proxy threshold:
    how many of that account's trades, and how much wall-clock time, separated the first
    Red (and separately the first Critical) alert from the first breach. A model with good
    PR-AUC and no lead time is not operationally useful, and this is where that shows.
    """
    d = panel[["accountId", "campaign", "openDateTime", "closeDateTime", "netProfit"]].copy()
    d["band"] = band
    d["scored"] = scored_mask
    rows = []
    for (_, _), g in d.groupby(["accountId", "campaign"], sort=False):
        g = g.sort_values("closeDateTime", kind="mergesort")
        eq = start_balance + g["netProfit"].cumsum()
        breached = eq < breach_equity
        if not breached.any():
            continue
        t_breach = g.loc[breached, "closeDateTime"].iloc[0]
        before = g[g["openDateTime"] < t_breach]
        rec = {"trades_before_breach": int(len(before))}
        for lvl, names in (("red", ("Red", "Critical")), ("critical", ("Critical",))):
            hit = before[before["scored"] & before["band"].isin(names)]
            if len(hit):
                first = hit["openDateTime"].iloc[0]
                rec[f"{lvl}_flagged"] = True
                rec[f"{lvl}_trades_of_warning"] = int(
                    (before["openDateTime"] >= first).sum())
                rec[f"{lvl}_hours_of_warning"] = float(
                    (t_breach - first) / np.timedelta64(1, "h"))
            else:
                rec[f"{lvl}_flagged"] = False
                rec[f"{lvl}_trades_of_warning"] = 0
                rec[f"{lvl}_hours_of_warning"] = float("nan")
        rows.append(rec)
    if not rows:
        return {"breaching_account_campaigns": 0,
                "note": "no account-campaign reached the proxy threshold"}
    t = pd.DataFrame(rows)
    out = {"breaching_account_campaigns": int(len(t))}
    for lvl in ("red", "critical"):
        f = t[t[f"{lvl}_flagged"]]
        out[f"recall_before_breach_{lvl}"] = float(t[f"{lvl}_flagged"].mean())
        out[f"median_trades_of_warning_{lvl}"] = (float(f[f"{lvl}_trades_of_warning"].median())
                                                  if len(f) else float("nan"))
        out[f"median_hours_of_warning_{lvl}"] = (float(f[f"{lvl}_hours_of_warning"].median())
                                                 if len(f) else float("nan"))
        # "too late" = flagged only on the trade immediately preceding the breach
        out[f"too_late_alert_rate_{lvl}"] = (
            float((f[f"{lvl}_trades_of_warning"] <= 1).mean()) if len(f) else float("nan"))
    return out


def paired_pr_auc_bootstrap(y, a, b, cluster, n_boot=N_BOOT, seed=SEED) -> dict:
    """Difference in PR-AUC between two arms, resampling whole clusters."""
    codes, uniq = pd.factorize(pd.Series(cluster))
    groups = [np.where(codes == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    y = np.asarray(y); a = np.asarray(a); b = np.asarray(b)
    point = float(average_precision_score(y, a) - average_precision_score(y, b))
    draws = np.empty(n_boot); draws[:] = np.nan
    for i in range(n_boot):
        ix = np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))])
        if len(np.unique(y[ix])) < 2:
            continue
        draws[i] = (average_precision_score(y[ix], a[ix])
                    - average_precision_score(y[ix], b[ix]))
    g = draws[np.isfinite(draws)]
    return {"difference": point, "n_clusters": int(len(uniq)),
            "ci": [float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))],
            "n_boot_effective": int(len(g))}


def band_rate_bootstrap(y, band, cluster, n_boot=N_BOOT, seed=SEED) -> dict:
    codes, uniq = pd.factorize(pd.Series(cluster))
    groups = [np.where(codes == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    y = np.asarray(y); band = np.asarray(band)
    out = {}
    draws = {b: [] for b in BANDS}
    for _ in range(n_boot):
        ix = np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))])
        for b in BANDS:
            m = band[ix] == b
            draws[b].append(float(y[ix][m].mean()) if m.any() else np.nan)
    for b in BANDS:
        v = np.asarray(draws[b], float)
        v = v[np.isfinite(v)]
        out[b] = {"ci": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
                  if len(v) > 1 else [float("nan"), float("nan")]}
    return out


# ---------------------------------------------------------------------------
# the whole evaluation
# ---------------------------------------------------------------------------

def evaluate(panel, bars, art, baseline, identity, *,
             n_boot=N_BOOT, seed=SEED) -> dict:
    """Returns every number the v2 protocol asks for. Prints nothing.

    `identity` carries person_id / person_matched / account_key aligned to `panel`, plus
    `first_seen` (earliest campaign per person, computed across development AND evaluation
    campaigns) so the returning / first-appearance split is well defined.

    Arm B's points->probability mapping comes frozen from `baseline`. There is no
    development-data argument any more, and no estimator is fitted on this path.
    """
    feats, hab, frame, abstain = build_features(panel, bars, art)
    dec = S.score(feats, art, abstain,
                  fade_eligible=None, person_ref=None)
    rank = dec["risk_score"].to_numpy()
    band = dec["risk_band"].to_numpy()
    y_all = sf.breach_proxy_label(panel).to_numpy().astype(int)

    hs = hand_score(frame, hab, baseline).to_numpy()
    hs_prob = apply_frozen_platt(hs, baseline)

    m = ~abstain
    y, r, p = y_all[m], rank[m], np.clip(rank[m], 0, 1)
    campaign = panel["campaign"].to_numpy()[m]
    person = np.where(identity["person_matched"].to_numpy()[m],
                      identity["person_id"].to_numpy()[m],
                      identity["account_key"].to_numpy()[m])
    acct = identity["account_key"].to_numpy()[m]

    res: dict = {}
    res["scope"] = {
        "campaigns": sorted(int(c) for c in pd.unique(panel["campaign"])),
        "trades": int(len(panel)), "scored": int(m.sum()),
        "abstained": int((~m).sum()), "abstention_rate": float((~m).mean()),
        "abstention_rule": art["abstention"]["rule"]}
    res["identity_coverage"] = {
        "trade_rows_matched": int(identity["person_matched"].sum()),
        "trade_row_match_rate": float(identity["person_matched"].mean()),
        "distinct_persons": int(identity.loc[identity["person_matched"],
                                             "person_id"].nunique()),
        "distinct_campaign_accounts": int(identity["account_key"].nunique())}

    # --- primary and comparison arms, identical rows ---------------------------------
    res["arm_A_sentinel"] = _core(y, r, p)
    res["arm_B_hand_score_corrected"] = _core(y, hs[m], hs_prob[m])
    res["arm_C_note"] = ("campaign-local SPR-A3 is the frozen artefact itself; arm C is "
                         "identical to arm A by construction and is stated so that no "
                         "third thing can later be claimed to have been tested")

    pra, prb = res["arm_A_sentinel"]["pr_auc"], res["arm_B_hand_score_corrected"]["pr_auc"]
    res["primary"] = {
        "metric": "PR-AUC of the frozen Sentinel ranking against the realised-equity "
                  "breach proxy, non-abstaining rows",
        "value": pra,
        "criterion": "PR-AUC >= 0.55 AND strictly greater than the corrected hand score",
        "threshold": 0.55,
        "hand_score_pr_auc": prb,
        "meets_threshold": bool(pra >= 0.55),
        "beats_hand_score": bool(pra > prb),
        "SUCCESS": bool(pra >= 0.55 and pra > prb)}

    # --- calibration, bands, volume ---------------------------------------------------
    res["calibration_deciles"] = {"sentinel": calibration(y, p),
                                  "hand_score_platt": calibration(y, hs_prob[m])}
    bt = band_table(y, band[m], campaign)
    res["band_table"] = bt.round(6).to_dict(orient="index")
    res["alert_volume_by_campaign"] = alert_volume_by_campaign(
        band[m], campaign).to_dict(orient="index")
    res["band_share_vs_development_design"] = {
        "development_design": {"Green": 0.50, "Amber": 0.25, "Red": 0.15, "Critical": 0.10},
        "observed": {b: float(bt.loc[b, "share_of_scored"]) for b in BANDS},
        "note": "a drifted share is a finding about the population, not a model failure"}
    res["mean_predicted_shift_vs_development"] = {
        "development_mean_predicted_by_band": None,
        "holdout_mean_predicted": float(np.mean(p)),
        "note": "development band means are in evidence/V2_RiskBand_Calibration_v3.csv"}

    # --- cohorts ----------------------------------------------------------------------
    fs = identity["first_seen"]
    matched = identity["person_matched"].to_numpy()[m]
    returning = matched & (fs.to_numpy()[m] < campaign)
    first_app = matched & ~returning
    res["cohorts"] = {}
    for name, mask in (("returning_person", returning),
                       ("first_appearance", first_app),
                       ("unmatched_account", ~matched)):
        if mask.sum() < 30 or len(np.unique(y[mask])) < 2:
            res["cohorts"][name] = {"n": int(mask.sum()),
                                    "note": "too few rows or one class only to read"}
            continue
        c = _core(y[mask], r[mask], p[mask])
        c["band_table"] = band_table(y[mask], band[m][mask],
                                     campaign[mask]).round(6).to_dict(orient="index")
        res["cohorts"][name] = c
    res["cohorts"]["_expectation"] = (
        "development: returning 0.6141, first appearance 0.5493. If returning does not "
        "score highest here, that is a finding to report, not a number to explain away.")

    # --- lead time --------------------------------------------------------------------
    res["lead_time"] = lead_time(panel, band, m)

    # --- uncertainty ------------------------------------------------------------------
    res["uncertainty"] = {
        "primary_person_clustered": paired_pr_auc_bootstrap(y, r, hs[m], person,
                                                            n_boot=n_boot, seed=seed),
        "primary_account_clustered_sensitivity": paired_pr_auc_bootstrap(
            y, r, hs[m], acct, n_boot=n_boot, seed=seed),
        "band_rates_person_clustered": band_rate_bootstrap(y, band[m], person,
                                                           n_boot=n_boot, seed=seed),
        "unmatched_row_share": float((~matched).mean()),
        "note": ("unmatched rows form singleton clusters, which mildly understates "
                 "correlated uncertainty; their share is stated above")}

    res["statements"] = {
        "ranking_not_probability": (
            "The Sentinel output is a RANKING, not a literal probability. "
            "class_weight=balanced inflates predicted values and the development "
            "calibration curve runs high in the middle deciles; the bands are "
            "quantile-defined for this reason."),
        "proxy_not_platform_event": (
            "The target is the REALISED-EQUITY PROXY -- account-campaign realised equity "
            "below $4,800 after the trade opens -- and NOT C22's official platform breach "
            "event. Only realised close-to-close P&L is observable, so a float-through-and-"
            "recover is invisible, and breached accounts stop trading so the panel truncates "
            "at the moment of interest."),
        "isolation": (
            "Fade eligibility is not an input to any number above. The compliance flag is "
            "not an input to any number above.")}
    res["frozen_calibration"] = {
        "platt_slope": baseline["platt_calibration"]["platt_slope"],
        "platt_intercept": baseline["platt_calibration"]["platt_intercept"],
        "fitted_on_campaigns": baseline["platt_calibration"]["fitted_on_campaigns"],
        "applied": "algebraically; no estimator constructed on this path",
        "affects": "arm B Brier and calibration deciles only; the PR-AUC criterion is "
                   "invariant to any strictly monotone mapping"}
    res["settings"] = {"n_boot": int(n_boot), "seed": int(seed),
                       "model_sha256": art["model_sha256"],
                       "artifact_sha256": art["artifact_sha256"],
                       "baseline_constants_sha256": baseline["constants_sha256"]}
    return res
