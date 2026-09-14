#!/usr/bin/env python3
"""Freeze the corrected hand score's two distribution-dependent cuts on campaigns 33-66.

WHY THIS EXISTS
---------------
The v2 holdout protocol's arm B is the identity-corrected hand score "with its two
distribution-dependent cuts frozen at their campaign-33-66 values". Those two cuts --
the wide-stop threshold and the volatility threshold -- are the only quantities in that
arm that depend on a distribution rather than on a declared weight. If they were computed
at run time from campaigns 67-82 the comparison arm would be fitted on the evaluation
data, which would flatter or damage it for reasons that have nothing to do with the model.

So they are computed here, on development data only, and frozen into a hashed file BEFORE
the seal opens. The declared point weights are not touched: they were never fitted.

THE PLATT MAPPING IS FROZEN HERE TOO
-----------------------------------
Arm B emits POINTS, not a probability, so a Brier score needs a points->probability
mapping. Fitting that mapping during the holdout run would be estimator training inside
the one-look path: a thing that is allowed to look at run-time data and change. It is
therefore fitted ONCE here, on campaigns 33-66, and only its slope and intercept are
carried forward. At run time the mapping is applied algebraically --
p = 1 / (1 + exp(-(slope * score + intercept))) -- and no estimator is constructed.

This changes only the descriptive Brier and calibration columns. The PRIMARY criterion is
PR-AUC, which is computed on the raw ranking and is invariant to any monotone mapping, so
freezing the mapping cannot move it by construction.

Campaigns 33-66 only. This script cannot reach the holdout.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))

from sklearn.linear_model import LogisticRegression   # noqa: E402  DEVELOPMENT ONLY

import run_model_a as MA                  # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
OUT = HERE / "sentinel" / "sentinel_baseline_constants.json"
VERSION = "sentinel-baseline-handscore-1.1.0"
PLATT_SOLVER = {"C": 1e6, "solver": "liblinear", "max_iter": 1000}


def main() -> int:
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert int(base["campaign"].max()) == 66, "SCOPE ERROR: baseline cuts are development-only"
    cohort = sf.fit_cohort_habits_from_base(base)
    hab = sf.apply_cohort_habits(base, cohort)

    wide_stop_ell_cut = float(np.nanquantile(hab["ell_hat_sl"], 0.75))
    vol_cut = float(np.nanquantile(base["mkt_vol_30m"].dropna(), 0.80))

    # --- the Platt mapping, fitted here and NOWHERE ELSE, on 33-66 only -------------
    hs = MA.hand_score(base, hab, wide_stop_ell_cut, vol_cut).to_numpy()
    y = base["breach_proxy"].to_numpy().astype(int)
    ok = np.isfinite(hs)
    lr = LogisticRegression(**PLATT_SOLVER)
    lr.fit(hs[ok].reshape(-1, 1), y[ok])
    slope, intercept = float(lr.coef_[0][0]), float(lr.intercept_[0])

    art = {
        "version": VERSION,
        "purpose": ("the two distribution-dependent cuts of the identity-corrected hand "
                    "score (arm B of the v2 holdout protocol), frozen on campaigns 33-66 "
                    "so the comparison arm has no free parameter at run time"),
        "fitted_on_campaigns": [int(base["campaign"].min()), int(base["campaign"].max())],
        "campaigns_67_82": "SEALED - not read, not used",
        "wide_stop_ell_cut": wide_stop_ell_cut,
        "vol_cut": vol_cut,
        "declared_weights": {k: int(v) for k, v in MA.POINTS.items()},
        "weights_note": "declared, never fitted; unchanged from prototype/breach_score.py",
        "cohort_habit_constants": {k: float(v) for k, v in cohort.items()},
        "platt_calibration": {
            "purpose": ("the hand score emits POINTS, not a probability. The Brier and "
                        "calibration columns of arm B need a points->probability mapping. "
                        "It is FITTED ONCE HERE on campaigns 33-66 and frozen; the holdout "
                        "path applies it algebraically and constructs no estimator."),
            "form": "p = 1 / (1 + exp(-(platt_slope * hand_score + platt_intercept)))",
            "platt_slope": slope,
            "platt_intercept": intercept,
            "fitted_on_campaigns": [int(base["campaign"].min()), int(base["campaign"].max())],
            "n_rows_fitted": int(ok.sum()),
            "n_positive": int(y[ok].sum()),
            "n_rows_dropped_non_finite_score": int((~ok).sum()),
            "estimator": "sklearn.linear_model.LogisticRegression",
            "estimator_params": PLATT_SOLVER,
            "sklearn_version": __import__("sklearn").__version__,
            "affects": ("Brier and calibration deciles of arm B only. The PRIMARY PR-AUC "
                        "criterion is computed on the raw ranking and is invariant to any "
                        "strictly monotone mapping, so this cannot move it."),
            "campaigns_67_82": "not read, not used",
        },
    }
    body = json.dumps(art, indent=2, sort_keys=True)
    art["constants_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    art["provenance"] = {"created_utc": datetime.now(timezone.utc).isoformat(),
                         "note": "excluded from constants_sha256 so a re-freeze reproduces it"}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(art, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT}")
    print(f"  wide_stop_ell_cut {art['wide_stop_ell_cut']:.8f}")
    print(f"  vol_cut           {art['vol_cut']:.10f}")
    print(f"  platt_slope       {slope:.12f}")
    print(f"  platt_intercept   {intercept:.12f}")
    print(f"  platt rows        {int(ok.sum()):,} ({int(y[ok].sum()):,} positive)")
    print(f"  constants_sha256  {art['constants_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
