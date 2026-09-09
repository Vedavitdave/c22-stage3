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
from s4config import (ALLOWED_CURRENT_COLS, ALPHA, BANNED_CURRENT_COLS,
                      CAMPAIGN_SIGN_MIN, COVERAGE_BAND, COVERAGE_TARGET,
                      DEV_CAMPAIGNS, HOLDOUT_CAMPAIGNS, MATERIALITY_FLOOR_BASIS,
                      MATERIALITY_FLOOR_PER_LOT, MIN_COVERAGE_FOR_VERDICT,
                      MODEL_VERSION, N_BOOT, SEED, SIZE_RATIO_GRID,
                      SIZE_RATIO_THRESHOLD, SPEC_VERSION)


def calibrate_threshold(feats: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    """Choose the size-ratio threshold from COVERAGE ONLY. No outcome is read.

    The rule, declared before the numbers were computed:
      1. keep grid values whose all-trade coverage falls in the C22-directed band
      2. among those, minimise the distance to the 12.5% target
      3. tie-break A: fewer decimal places (a threshold a desk can remember)
      4. tie-break B: the larger threshold (more escalation required to fire)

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
            in_c22_band=bool(COVERAGE_BAND[0] <= cov <= COVERAGE_BAND[1]),
            abs_distance_to_target=abs(cov - COVERAGE_TARGET),
            decimals=len(str(tau).split(".")[1].rstrip("0")) or 0,
        ))
    table = pd.DataFrame(rows)
    band = table[table["in_c22_band"]]
    if band.empty:
        raise RuntimeError(
            f"CALIBRATION FAILURE: no threshold in {SIZE_RATIO_GRID} gives coverage "
            f"inside the C22-directed band {COVERAGE_BAND}. This is a redesign "
            f"condition, not something to solve by widening the grid after the fact.")
    best = band.sort_values(
        ["abs_distance_to_target", "decimals", "threshold"],
        ascending=[True, True, False]).iloc[0]
    table["selected"] = table["threshold"] == best["threshold"]
    return float(best["threshold"]), table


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
        "coverage_band": list(COVERAGE_BAND),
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
        "estimand": "equal-weighted mean of per-trade reverseProfit / amount",
        "hurdle_per_lot": 0.0,
        "hurdle_note": "reverseProfit is already net of spreads and commission; "
                       "the $7/lot is inside it and is never subtracted again",
        "materiality_floor_per_lot": MATERIALITY_FLOOR_PER_LOT,
        "materiality_floor_basis": MATERIALITY_FLOOR_BASIS,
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
