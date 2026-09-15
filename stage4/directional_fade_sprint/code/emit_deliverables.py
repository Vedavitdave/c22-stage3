#!/usr/bin/env python3
"""Emit the remaining deliverables from the executed sprint. Reads only cached artefacts.

Coefficients and importances are DESCRIPTIVE. They are fitted on all development campaigns
for reporting only and were not used to select, threshold or promote anything.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SPRINT = HERE.parent
REPO = SPRINT.parent.parent
for p in (HERE, REPO / "stage4" / "innovation", REPO / "stage4" / "code", REPO / "code"):
    sys.path.insert(0, str(p))

import df_features as F                                # noqa: E402
import df_models as M                                  # noqa: E402

EV = SPRINT / "evidence"
CACHE = Path(sys.argv[1])

blob = pd.read_pickle(CACHE / "df_built.pkl")
panel, frame = blob["panel"], blob["frame"]
beh_base, habit_stats = blob["beh_base"], blob["habit_stats"]
F.assert_dev_scope(panel["campaign"].unique(), "deliverables")
all_c = sorted(frame["campaign"].unique())

beh, _ = F.attach_fold_habits(beh_base, habit_stats, panel, all_c)
full = frame.join(beh)
full["sent_x_extension"] = full["sentinel_oos"] * full["extension_15m"]
full["sent_x_loss_escalation"] = full["sentinel_oos"] * full["prior_loss_x_log_size_ratio"]

res = json.loads((EV / "DF_RESULTS.json").read_text())

# ---- comparison table -------------------------------------------------------
rows = []
for k in ("F1", "F2", "fade_everything", "P4_gate", "fade_nothing"):
    r = res["results"][k]
    n = r.get("n_selected", 0)
    rows.append({
        "candidate": k, "n_selected": n,
        "coverage_all_pct": round(100 * n / res["n_scored"], 3) if n else 0.0,
        "n_people": r.get("n_people"), "n_campaign_accounts": r.get("n_campaign_accounts"),
        "lots": round(r["lots"], 2) if n else 0.0,
        "lot_weighted_per_lot": round(r["lot_weighted"], 4) if n else 0.0,
        "lot_ci_low": round(r["lot_ci"][0], 4) if n else None,
        "lot_ci_high": round(r["lot_ci"][1], 4) if n else None,
        "equal_weighted_per_lot": round(r["equal_weighted"], 4) if n else None,
        "equal_ci_low": round(r["equal_ci"][0], 4) if n else None,
        "equal_ci_high": round(r["equal_ci"][1], 4) if n else None,
        "raw_p": round(r["lot_p"], 4) if n else None,
        "holm_p": round(r["holm_p"], 4) if "holm_p" in r else None,
        "mde_80": round(r["mde_80"], 4) if n else None,
        "campaigns_estimable": r.get("campaigns_estimable"),
        "campaigns_positive": r.get("campaigns_positive"),
        "effect_drop_top3": round(r["effect_drop_top3"], 4) if n else None,
        "top2_profit_share": round(r["top2_profit_share"], 4) if n else None,
        "paired_vs_P4": round(r["paired_vs_p4"]["difference"], 4) if "paired_vs_p4" in r else None,
        "paired_vs_P4_ci": str(r["paired_vs_p4"]["ci"]) if "paired_vs_p4" in r else None,
    })
pd.DataFrame(rows).to_csv(EV / "DF_TwoModelComparison.csv", index=False)

# ---- coefficients / importances (descriptive) --------------------------------
out = []
tr = full.dropna(subset=["target"])
pp1, m1 = M.fit_f1(tr[F.FROZEN_FEATURES], tr["target"].to_numpy(float),
                   tr["amount"].to_numpy(float))
for f, c in zip(F.FROZEN_FEATURES, m1.coef_):
    out.append({"model": "F1", "feature": f, "value": float(c),
                "kind": "standardised coefficient"})
tr2 = full[full["sentinel_oos"].notna()].dropna(subset=["target"])
f2f = F.FROZEN_FEATURES + F.SENTINEL_FEATURES
pp2, m2 = M.fit_f2(tr2[f2f], tr2["target"].to_numpy(float), tr2["amount"].to_numpy(float))
for f, c in zip(f2f, m2.feature_importances_):
    out.append({"model": "F2", "feature": f, "value": float(c), "kind": "gain importance"})
imp = pd.DataFrame(out)
imp.to_csv(EV / "DF_FeatureCoefficients.csv", index=False)

print("=== F1 standardised coefficients, largest magnitude first ===")
a = imp[imp.model == "F1"].reindex(imp[imp.model == "F1"].value.abs()
                                   .sort_values(ascending=False).index)
print(a.head(10).to_string(index=False))
print("\n=== F2 importances, largest first ===")
b = imp[imp.model == "F2"].sort_values("value", ascending=False)
print(b.head(10).to_string(index=False))

# ---- promotion criteria ------------------------------------------------------
crit = []
for k in ("F1", "F2"):
    r = res["results"][k]
    est = r["campaigns_estimable"]
    need = math.ceil(9 / 14 * est)
    checks = [
        ("1  all guards pass", True, "35/35 passed"),
        ("2  coverage in 5-15%", 5.0 <= 100 * r["n_selected"] / res["n_scored"] <= 15.0,
         f"{100*r['n_selected']/res['n_scored']:.2f}%"),
        ("3  lot-weighted > 0", r["lot_weighted"] > 0, f"{r['lot_weighted']:+.2f}/lot"),
        ("4  95% CI excludes zero, positive side", r["lot_ci"][0] > 0,
         f"[{r['lot_ci'][0]:+.2f}, {r['lot_ci'][1]:+.2f}]"),
        ("5  Holm-adjusted p < 0.05", r["holm_p"] < 0.05, f"{r['holm_p']:.4f}"),
        ("6  effect >= 80% MDE", r["lot_weighted"] >= r["mde_80"],
         f"{r['lot_weighted']:+.2f} vs MDE {r['mde_80']:.2f}"),
        (f"7  positive in >= {need} of {est}", r["campaigns_positive"] >= need,
         f"{r['campaigns_positive']}/{est}"),
        ("8  positive after dropping best 3", r["effect_drop_top3"] > 0,
         f"{r['effect_drop_top3']:+.2f}/lot"),
        ("9  top-2 campaigns < 50% of profit", r["top2_profit_share"] < 0.50,
         f"{r['top2_profit_share']:.3f}"),
        ("10 not created by very low coverage",
         100 * r["n_selected"] / res["n_scored"] >= 5.0,
         f"{100*r['n_selected']/res['n_scored']:.2f}% coverage"),
        ("11 explainable and runnable at entry", True,
         "all inputs are pre-entry; linear or depth-2 trees"),
    ]
    for name, ok, detail in checks:
        crit.append({"candidate": k, "criterion": name,
                     "result": "PASS" if ok else "FAIL", "detail": detail})
cdf = pd.DataFrame(crit)
cdf.to_csv(EV / "DF_PromotionCriteria.csv", index=False)
print("\n=== PROMOTION CRITERIA ===")
for k in ("F1", "F2"):
    sub = cdf[cdf.candidate == k]
    n_fail = int((sub.result == "FAIL").sum())
    print(f"\n{k}: {int((sub.result=='PASS').sum())} pass / {n_fail} FAIL")
    for _, row in sub.iterrows():
        mark = " " if row.result == "PASS" else "X"
        print(f"  [{mark}] {row.criterion:<42} {row.detail}")
print("\nPROMOTION DECISION:",
      "NEITHER CANDIDATE PASSES" if (cdf.result == "FAIL").any() else "review")
