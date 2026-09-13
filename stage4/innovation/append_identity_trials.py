#!/usr/bin/env python3
"""Append the identity-correction and personalisation rows to the trials logs."""
from __future__ import annotations
import csv, io, json, pathlib

EV = pathlib.Path("stage4/innovation/evidence")
P = json.loads((EV / "ModelP_Results.json").read_text())
R = json.loads((EV / "Revalidation_v2_Results.json").read_text())
R2 = json.loads((EV / "Revalidation_v2b_Results.json").read_text())
ref = P["baseline_SPR_A3_on_eligible"]
COLS = 15
SPRINT = pathlib.Path("stage4/innovation/C22_Stage4_Innovation_Trials_Log.csv")
MAIN = pathlib.Path("stage4/trials/C22_Stage4_Trials_Log.csv")

def row(tid, family, hyper, feats, target, result, status, why, artefact):
    return [tid, "Stage 4 identity-corrected development (v2)", "2026-09-12", feats, family,
            hyper, "expanding: campaigns < c, person history from campaigns < c",
            "38-66 out-of-sample; campaigns 67-82 SEALED and not accessed", target,
            result, status, why, "n/a",
            "33-66 only; person_id is a grouping key and never a feature", artefact]

rows = []
for k, desc in [("SPR-P1", "all five person-history features"),
                ("SPR-P2", "history of RISK only: prior breach rate, max drawdown used"),
                ("SPR-P3", "deviation from PERSONAL NORM only: lot deviation, escalation deviation"),
                ("SPR-P4", "blend of SPR-P1 and SPR-A3, weight fitted on training campaigns")]:
    r = P[k]
    res = (f"on {P['_meta']['eligible_rows']:,} eligible rows ({P['_meta']['eligible_persons']} people): "
           f"PR-AUC {r['eligible']['pr_auc']:.4f} vs SPR-A3 {ref['pr_auc']:.4f} "
           f"(delta {r['delta_pr_auc']:+.4f}, person-clustered CI "
           f"[{r['delta_pr_auc_ci'][0]:+.4f}, {r['delta_pr_auc_ci'][1]:+.4f}]) | "
           f"Brier {r['eligible']['brier']:.4f} (delta {r['delta_brier']:+.4f}) | "
           f"ahead in {r['campaigns_ahead']}/{r['campaigns_scored']} campaigns | "
           f"delta after dropping the top 3 campaigns {r['delta_after_dropping_top3']:+.4f} | "
           f"cold-start rows identical to SPR-A3: {r['cold_start_identical_to_a3']}")
    fails = []
    if not (r["delta_pr_auc"] >= 0.010 and r["delta_pr_auc_ci"][0] > 0):
        fails.append("1 (needs delta >= +0.010 with an interval excluding zero)")
    if r["delta_brier"] > 0.002:
        fails.append("2 (Brier worsens by more than 0.002)")
    if r["campaigns_ahead"] / r["campaigns_scored"] < 0.70:
        fails.append(f"3 (ahead in {r['campaigns_ahead']}/{r['campaigns_scored']}, needs 70%)")
    rows.append(row(k, "personalised Sentinel extension (logistic L1, C=0.1)",
                    "declared in the locked protocol; no grid, no re-selection",
                    f"SPR-A3 core + {desc}",
                    "realised-equity breach proxy (label only)", res,
                    "RAN - REJECTED, fails promotion criteria " + ", ".join(fails),
                    ("Personal history did not help. The protocol named the bar before the fit: "
                     "SPR-A3 already scores PR-AUC 0.6296 on returning people against 0.5154 on "
                     "first appearances, so personalisation had to beat a strong incumbent on its "
                     "strongest cohort, on 31.7% of scored rows. It did not come close. "
                     "Cold-start rows are untouched by construction and verified so, and "
                     "operational coverage is unchanged, but criteria 4-6 are irrelevant when 1-3 "
                     "fail."),
                    "stage4/innovation/evidence/ModelP_Results.json"))

rows.append(row("SPR-A3-V2", "identity-corrected revalidation of the frozen risk model",
                "unchanged form: logistic L1 C=0.1, class_weight=balanced",
                "unchanged: campaign-local state, within-campaign habits, pre-entry market",
                "realised-equity breach proxy",
                (f"predictions BIT-IDENTICAL to v1 (max abs change "
                 f"{R['spr_a3_max_abs_prediction_change']:.2e}); PR-AUC "
                 f"{R['SPR-A3']['overall']['pr_auc']:.4f}; corrected hand-score baseline "
                 f"{R['hand_local']['overall']['pr_auc']:.4f} vs uncorrected "
                 f"{R['hand_crosscampaign']['overall']['pr_auc']:.4f}; ahead in "
                 f"{R['per_campaign_wins_vs_hand_local']}/{R['per_campaign_n']} campaigns, "
                 f"smallest margin {R['smallest_winning_margin_vs_hand_local']:+.4f}"),
                "SURVIVED the identity correction unchanged",
                ("Every SPR-A3 input is campaign-local, so cross-campaign identity could not "
                 "reach it -- verified rather than argued. The BASELINE was the part that used "
                 "Stage 3 geometry pooling a seat across campaigns; rebuilt correctly it moves "
                 "by 0.0004 PR-AUC, so essentially the whole +0.075 edge survives. The 29/29 "
                 "claim is now backed by a committed identifier-free per-campaign table."),
                "stage4/innovation/evidence/V2_PerCampaign_Risk_Evidence.csv"))

f_p, f_a = R["fade"]["person_id"], R["fade"]["account_key"]
rows.append(row("FADE-V13-V2", "locked v1.3 fade rule, re-clustered by person",
                "tau = 1.3, unchanged; person-clustered bootstrap B=2000 seed 42",
                "unchanged: prior_loss AND size_ratio > 1.3",
                "lot-weighted sum(reverseProfit)/sum(amount)",
                (f"selections MECHANICALLY IDENTICAL ({R2['fade_selection_n']:,} selected, "
                 f"{R2['fade_selection_differences']} differences) | person-clustered "
                 f"${f_p['lot_weighted_per_lot']:.2f}/lot CI [{f_p['ci'][0]:.2f}, {f_p['ci'][1]:.2f}] "
                 f"SE {f_p['se']:.3f} MDE ${f_p['mde_80pct']:.2f} over {f_p['clusters']:,} persons | "
                 f"account-clustered sensitivity SE {f_a['se']:.3f} MDE ${f_a['mde_80pct']:.2f}"),
                "UNCHANGED; intervals slightly WIDER under person clustering",
                ("Both v1.3 clocks are same-campaign, so (campaign, accountId) was always the "
                 "right key for selection and nothing moved. Account clustering was wrong in "
                 "both directions -- a person with four seats counted as four clusters, a seat "
                 "reused by eighteen people counted as one -- so the sign of the correction was "
                 "an empirical question. It widened the interval, mildly. Locked v1.3 is not "
                 "altered on the strength of this; the sensitivity is reported beside it."),
                "stage4/innovation/evidence/Revalidation_v2_Results.json"))

rows.append(row("SENTINEL-FREEZE-1.0.0", "deployable artefact freeze", "no fitting decision - the winning form applied once to campaigns 33-66",
                "18 features, 16 non-zero after L1", "realised-equity breach proxy (RANKING, not a probability)",
                ("sentinel-risk-1.0.0, artifact_sha256 c30eabd53d619fc1..., bands at the 50/75/90 "
                 "development quantiles; dev band rates 0.302 / 0.448 / 0.582 / 0.704, "
                 "monotone, abstention 17.6%"),
                "FROZEN, pre-registered for campaigns 67-82, NOT RUN",
                ("Two defects found and fixed in this artefact before it was committed: accountId "
                 "was missing from the banned-on-presence list (a frame carrying it still failed "
                 "closed, but with a misleading message about column order), and a timestamp "
                 "inside the hashed body meant re-freezing an identical model produced a different "
                 "hash -- which defeats the only thing a model hash is for. Re-freezing now "
                 "reproduces the hash exactly, and a test asserts it."),
                "stage4/innovation/sentinel/sentinel_model_v1.json"))

for path in (SPRINT, MAIN):
    t = path.read_text(encoding="utf-8")
    new = [r for r in rows if r[0] not in t]
    if not new:
        print(f"{path.name}: nothing to add")
        continue
    if not t.endswith("\n"):
        t += "\n"
    b = io.StringIO()
    csv.writer(b, lineterminator="\n").writerows(new)
    path.write_text(t + b.getvalue(), encoding="utf-8")
    chk = list(csv.reader(path.open(encoding="utf-8")))
    bad = [len(r) for r in chk if len(r) != COLS]
    assert not bad, (path, bad)
    print(f"{path.name}: +{len(new)} rows -> {len(chk)-1} total")
