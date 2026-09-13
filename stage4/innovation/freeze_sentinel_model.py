#!/usr/bin/env python3
"""Phase 5 -- freeze the winning risk model into a deployable, versioned artefact.

WHAT IS FROZEN AND WHY IT IS FITTED ON EVERYTHING
--------------------------------------------------
The walk-forward validates the PROCEDURE: for every campaign 38-66, a model trained only on
earlier campaigns ranked that campaign out of sample. The artefact shipped is the same
procedure applied once to all of campaigns 33-66, which is the standard and the honest thing
to deploy -- a model deliberately starved of a third of its training data would be worse for
no reason. What must never be claimed is that the artefact's own fit was validated on data it
had not seen; its first unseen test is campaigns 67-82, once, under the pre-registered
protocol.

Everything a scorer needs is inside the file: feature names IN ORDER, imputation medians,
scaling constants, coefficients, band thresholds, cohort habit constants, cold-start and
abstention logic, and hashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "code"))

import identity as I                      # noqa: E402
import run_model_a as MA                  # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
OUT = Path("stage4/innovation/sentinel/sentinel_model_v1.json")
VERSION = "sentinel-risk-1.0.0"
BAND_QUANTILES = {"Green": 0.00, "Amber": 0.50, "Red": 0.75, "Critical": 0.90}


def main() -> int:
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert int(base["campaign"].max()) == 66, "SCOPE ERROR: the frozen model is fitted on 33-66"
    cohort = sf.fit_cohort_habits_from_base(base)
    hab = sf.apply_cohort_habits(base, cohort)

    X = MA.design(base, hab, use_spline=False)
    I.assert_no_email_derived_column(X)
    feature_order = list(X.columns)
    med = X.median()
    Xf = X.fillna(med)
    mu, sd = Xf.mean(), Xf.std().replace(0, 1.0)
    y = base["breach_proxy"]
    model = LogisticRegression(penalty="l1", C=0.1, solver="liblinear",
                               class_weight="balanced", max_iter=2000, random_state=42)
    model.fit((Xf - mu) / sd, y)
    p = model.predict_proba((Xf - mu) / sd)[:, 1]

    abstain = (base["n_prior_closed_campaign"] == 0).to_numpy()
    cuts = {b: float(np.quantile(p[~abstain], q)) for b, q in BAND_QUANTILES.items() if q > 0}

    art = {
        "version": VERSION,
        "trained_on_campaigns": [int(base["campaign"].min()), int(base["campaign"].max())],
        "campaigns_67_82": "SEALED - never loaded, never scored, never used to fit anything",
        "target": {
            "name": "realised_equity_breach_proxy",
            "definition": ("account-campaign realised equity falls below $4,800 (4% of the "
                           "$5,000 start balance) at some point AFTER this trade opens"),
            "is_a_proxy": True,
            "caveat": ("NOT the platform's breach event. Only realised close-to-close P&L is "
                       "observable, so a float-through-and-recover is invisible; breached "
                       "accounts stop trading, so the panel truncates at the moment of "
                       "interest. Treat the output as a RANKING, not as a breach probability.")},
        "model": {
            "form": "logistic regression, L1 penalty, C=0.1, class_weight=balanced",
            "interpret_as": "ranking score",
            "why_not_a_probability": ("class_weight=balanced inflates predicted values; the "
                                      "development calibration curve runs high in the middle "
                                      "deciles. Bands are quantile-defined for this reason."),
            "intercept": float(model.intercept_[0]),
            "coefficients": {k: float(v) for k, v in zip(feature_order, model.coef_[0])}},
        "features": {
            "order": feature_order,
            "n": len(feature_order),
            "imputation_median": {k: (None if pd.isna(v) else float(v)) for k, v in med.items()},
            "standardisation_mean": {k: float(v) for k, v in mu.items()},
            "standardisation_sd": {k: float(v) for k, v in sd.items()},
            # The identity columns are listed EXPLICITLY. Without accountId here, a frame
            # carrying it was still refused -- by the column-count check -- but with a
            # misleading message about ordering. A guard that fires for the wrong stated
            # reason teaches the next reader the wrong lesson.
            "banned_on_presence": sorted(set(sf.BANNED_AS_PREDICTOR) |
                                         {"person_id", "person_matched", "email", "EMAIL",
                                          "email_ok", "normalized_email", "email_domain",
                                          "accountId", "ACCOUNT", "account_key",
                                          "IP ADDRESS"})},
        "cohort_habit_constants": {k: float(v) for k, v in cohort.items()},
        "bands": {
            "definition": "quantiles of the development score distribution over non-abstaining rows",
            "quantiles": BAND_QUANTILES,
            "thresholds": cuts,
            "order": ["Green", "Amber", "Red", "Critical"]},
        "abstention": {
            "rule": "n_prior_closed_campaign == 0",
            "meaning": ("no resolved history for this account in this campaign. The output is "
                        "UNKNOWN, never SAFE: a brand-new account is the one you know least "
                        "about."),
            "development_rate": float(abstain.mean())},
        "cold_start": {
            "rule": ("this model is campaign-local, so it needs no person history and has no "
                     "cold-start penalty beyond abstention"),
            "personalisation": ("REJECTED on campaigns 33-66. All four personalised "
                                "configurations failed the pre-registered promotion criteria; "
                                "see C22_Stage4_Personalised_Sentinel_Protocol_LOCKED.md and "
                                "evidence/ModelP_Results.json.")},
        "identity": {
            "campaign_local_key": "(campaign, accountId)",
            "person_key": "person_id (salted hash of the normalized email; salt not committed)",
            "person_id_is_a_feature": False,
            "note": ("accountId is reused across campaigns and is never a persistent key. This "
                     "model uses only campaign-local history, so it is unaffected by that.")},
    }
    # The hash covers the MODEL-DETERMINING content only. Timestamps and the git commit
    # live in `provenance`, outside the hash, because a model hash that changes every time
    # an identical model is re-frozen cannot distinguish tampering from re-freezing -- which
    # is the only thing it exists to do. Re-running this script on unchanged data now
    # reproduces the same artifact_sha256 exactly.
    body = json.dumps(art, indent=2, sort_keys=True)
    art["artifact_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    scorer = Path("stage4/innovation/sentinel/sentinel.py")
    art["provenance"] = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scorer_sha256": hashlib.sha256(scorer.read_bytes()).hexdigest()
        if scorer.exists() else None,
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                     text=True).stdout.strip() or None,
        "note": "excluded from artifact_sha256 on purpose; see the comment in this script",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(art, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT}")
    print(f"  version   {VERSION}")
    print(f"  features  {len(feature_order)}")
    print(f"  nonzero coefficients {sum(1 for v in art['model']['coefficients'].values() if v != 0)}")
    print(f"  bands     {json.dumps(cuts)}")
    print(f"  abstention rate {abstain.mean():.4f}")
    print(f"  artifact sha256 {art['artifact_sha256'][:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
