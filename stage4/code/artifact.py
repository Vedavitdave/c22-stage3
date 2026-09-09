"""Build, hash and verify the frozen Stage 4 model artifact.

Everything the walk-forward run needs in order to score a trade lives in this
one JSON file: the threshold, the standardisation constants, the market
volatility cut, the allowlist and the era definitions. It is fitted on campaigns
33-66 and then frozen.

The sha256 exists so that "the model we locked" and "the model that produced the
holdout numbers" can be shown to be the same object, rather than asserted.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import market as mkt
import strategy
from s4config import (AFTER_WIN_IS_CONFIRMATORY, ALLOWED_CURRENT_COLS, ALPHA,
                      BANNED_CURRENT_COLS, CAMPAIGN_SIGN_MIN, COVERAGE_BAND,
                      COVERAGE_BAND_IS_A_HARD_FILTER, COVERAGE_TARGET, DEV_CAMPAIGNS,
                      ECONOMIC_HURDLE_BASIS, ECONOMIC_HURDLE_PER_LOT, ESCALATION_TIERS,
                      HOLDOUT_CAMPAIGNS, MIN_COVERAGE_FOR_VERDICT, MODEL_VERSION,
                      N_BOOT, PRIMARY_ESTIMAND, PRIMARY_ESTIMAND_FORMULA, SEED,
                      SECONDARY_SLOPE_ALPHA, SECONDARY_SLOPE_ONE_SIDED,
                      SIZE_RATIO_GRID, SIZE_RATIO_THRESHOLD, SPEC_VERSION)


def calibrate_threshold(feats: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    """Choose the size-ratio threshold from COVERAGE ONLY. No outcome is read.

    The rule, as revised by C22's ruling of 9 September 2026:
      1. compute each grid value's coverage over ALL trades
      2. pick the value minimising the distance to the 12.5% target
      3. tie-break A: fewer decimal places (a threshold a desk can remember)
      4. tie-break B: the larger threshold (more escalation required to fire)

    v1.0 filtered the grid to C22's 10-15% band first. C22 clarified that the band
    was a TARGET, not a strict requirement -- its purpose was to avoid Stage 3's
    enormous MDE at 1-2% coverage, not to fence off a range. The filter is
    therefore gone and the band is reported for context only.

    Removing it does not change the answer: 1.3 wins on distance to target with or
    without the filter. That matters, because a rule change adopted after the fact
    is only safe when it demonstrably moves nothing.

    Returns (threshold, the full considered table including rejected values).
    """
    n_all = len(feats)
    n_elig = int(feats["history_eligible"].astype(bool).sum())
    rows = []
    for tau in SIZE_RATIO_GRID:
        m = strategy.gate_mask(feats, tau)
        n = int(m.sum())
        cov = n / n_all
        rows.append(dict(
            threshold=tau, n_selected=n, coverage_all_trades=cov,
            coverage_history_eligible=n / n_elig if n_elig else np.nan,
            in_c22_target_band=bool(COVERAGE_BAND[0] <= cov <= COVERAGE_BAND[1]),
            abs_distance_to_target=abs(cov - COVERAGE_TARGET),
            decimals=len(str(tau).split(".")[1].rstrip("0")) or 0,
        ))
    table = pd.DataFrame(rows)
    pool = table[table["in_c22_target_band"]] if COVERAGE_BAND_IS_A_HARD_FILTER else table
    if pool.empty:
        raise RuntimeError(
            f"CALIBRATION FAILURE: no threshold in {SIZE_RATIO_GRID} is admissible. "
            f"This is a redesign condition, not something to solve by widening the "
            f"grid after the fact.")
    best = pool.sort_values(
        ["abs_distance_to_target", "decimals", "threshold"],
        ascending=[True, True, False]).iloc[0]
    table["selected"] = table["threshold"] == best["threshold"]
    return float(best["threshold"]), table


def calibrate_threshold_from_history(feats: pd.DataFrame, campaign_of: pd.Series,
                                     before_campaign: int) -> tuple[float, int]:
    """Calibrate using ONLY campaigns strictly before `before_campaign`.

    This is what makes the historical walk-forward honest: the threshold applied to
    campaign c was derivable on the day campaign c opened, from coverage alone,
    with no knowledge of c or anything after it -- and never from profit.

    Returns (threshold, number of prior trades the calibration saw).
    """
    prior = feats[campaign_of.to_numpy() < before_campaign]
    if len(prior) == 0:
        return float("nan"), 0
    tau, _ = calibrate_threshold(prior)
    return tau, len(prior)

def build(dev_panel: pd.DataFrame, dev_feats: pd.DataFrame,
          bars: pd.DataFrame | None, threshold: float | None = None) -> dict:
    """Fit every frozen quantity on the development era and return the artifact."""
    tau, table = calibrate_threshold(dev_feats)
    if threshold is not None and float(threshold) != tau:
        raise RuntimeError(
            f"ARTIFACT INTEGRITY: s4config declares SIZE_RATIO_THRESHOLD={threshold} "
            f"but the pre-declared calibration rule selects {tau} on this data. "
            f"Refusing to build an artifact whose threshold does not match its own "
            f"calibration rule.")

    std = strategy.fit_score_standardisation(dev_feats)
    gate_cov = int(strategy.gate_mask(dev_feats, tau).sum()) / len(dev_feats)
    cut = strategy.fit_score_cut(dev_feats, std, gate_cov)
    vol_cut = (mkt.fit_vol_cut(mkt.attach(dev_panel, bars))
               if bars is not None else float("nan"))

    # Frozen winsorisation cuts for the pre-declared robustness readout: the 1st
    # and 99th percentiles of the per-lot outcome among DEVELOPMENT trades the
    # primary rule selects. Frozen here so the holdout cannot influence them.
    sel_dev = dev_panel[strategy.gate_mask(dev_feats, tau).to_numpy()]
    pl_dev = (sel_dev["reverseProfit"] / sel_dev["amount"]).replace(
        [np.inf, -np.inf], np.nan).dropna()
    win_lo, win_hi = (float(pl_dev.quantile(0.01)), float(pl_dev.quantile(0.99)))

    # Escalation bands for the pre-declared dose-response readout. Taken from the
    # declared threshold grid so no new cut-point is invented later.
    dose_edges = [1.0, tau, 2.0, 2.5]

    return {
        "model_version": MODEL_VERSION,
        "spec_version": SPEC_VERSION,
        "fitted_on_campaigns": [int(dev_panel["campaign"].min()),
                                int(dev_panel["campaign"].max())],
        "holdout_campaigns": HOLDOUT_CAMPAIGNS,
        "development_campaigns": DEV_CAMPAIGNS,
        "previously_opened_development_campaigns": list(range(53, 67)),
        "primary_candidate": strategy.PRIMARY_CANDIDATE,
        "size_ratio_threshold": tau,
        "size_ratio_grid": SIZE_RATIO_GRID,
        "coverage_target": COVERAGE_TARGET,
        "coverage_target_band": list(COVERAGE_BAND),
        "coverage_band_is_a_hard_filter": COVERAGE_BAND_IS_A_HARD_FILTER,
        "development_coverage_all_trades": gate_cov,
        "score_standardisation": std,
        "score_cut": cut,
        "combo_min_points": strategy.COMBO_MIN_POINTS,
        "market_vol_cut": vol_cut,
        "winsor_cut_low": win_lo,
        "winsor_cut_high": win_hi,
        "dose_response_edges": dose_edges,
        "secondary_readouts": [
            "aggregate_per_lot: sum(reverseProfit)/sum(amount) -- the desk's actual P&L",
            "winsorised_theta: primary estimand clipped at the frozen 1/99 dev cuts",
            "dose_response: fade value by escalation band inside the loss state",
        ],
        "primary_estimand": PRIMARY_ESTIMAND,
        "primary_estimand_formula": PRIMARY_ESTIMAND_FORMULA,
        "secondary_comparability_estimand":
            "equal-weighted mean of per-trade reverseProfit / amount (Stage 3's; "
            "reported for comparability, carries no verdict)",
        "hurdle_per_lot": ECONOMIC_HURDLE_PER_LOT,
        "hurdle_note": ECONOMIC_HURDLE_BASIS,
        "materiality_floor_removed":
            "the additional $7/lot floor proposed in protocol v1.0 was removed by "
            "C22's ruling of 9 September 2026; the hurdle is exactly zero",
        "secondary_slope_test": {
            "statistic": "weighted least-squares slope of reverseProfit/amount on "
                         "log(size_ratio), lot weights w = amount",
            "clustering": "account/person, resampled whole",
            "one_sided": SECONDARY_SLOPE_ONE_SIDED,
            "direction": "positive (pre-declared)",
            "alpha": SECONDARY_SLOPE_ALPHA,
            # RETAINED. The pre-registered concentration check ran on 9 Sep 2026 and
            # triggered neither condition: removing the three largest contributing
            # campaigns left +8.81/lot (not <= 0), and the top two campaigns account
            # for 39.5% of the pooled result (not >= 50%). Recorded here so the
            # holdout run cannot silently proceed with a test that failed its gate.
            "retained": True,
            "retention_gate":
                "stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md",
            "retention_evidence": "stage4/evidence/Stage4_Concentration_Check.json",
        },
        "escalation_tiers": [[a, (None if b == float("inf") else b)]
                             for a, b in ESCALATION_TIERS],
        "escalation_tiers_note":
            "descriptive, reported with confidence intervals; no independent "
            "PASS/FAIL and cannot replace the primary result",
        "after_win_is_confirmatory": AFTER_WIN_IS_CONFIRMATORY,
        "after_win_note":
            "size escalation after a prior WIN is registered as a DO-NOT-FADE "
            "result: reported historically and evaluated descriptively, with no "
            "additional confirmatory profit test",
        "min_coverage_for_verdict": MIN_COVERAGE_FOR_VERDICT,
        "campaign_sign_min": CAMPAIGN_SIGN_MIN,
        "alpha": ALPHA, "n_boot": N_BOOT, "seed": SEED,
        "confirmatory_family_size": 1,
        "allowed_current_cols": ALLOWED_CURRENT_COLS,
        "banned_current_cols": BANNED_CURRENT_COLS,
        "calibration_table": table.to_dict(orient="records"),
    }


def sha256(art: dict) -> str:
    payload = {k: v for k, v in art.items() if k != "artifact_sha256"}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"),
                   default=str).encode()).hexdigest()


def save(art: dict, path: str | Path) -> str:
    art = dict(art)
    art["artifact_sha256"] = sha256(art)
    Path(path).write_text(json.dumps(art, indent=2, sort_keys=True, default=str))
    return art["artifact_sha256"]


def load(path: str | Path) -> dict:
    a = json.loads(Path(path).read_text())
    recorded = a.get("artifact_sha256")
    if recorded and recorded != sha256(a):
        raise RuntimeError(
            "MODEL ARTIFACT INTEGRITY FAILURE: sha256 mismatch. The frozen artifact "
            "has been edited since it was sealed; the run must not proceed.")
    return a
