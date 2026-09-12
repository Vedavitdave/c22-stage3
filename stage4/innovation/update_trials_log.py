#!/usr/bin/env python3
"""Write the realised result of every declared configuration into the sprint trials log.

The rows already exist as PLANNED. This fills in `result` and `status` and never adds a
configuration that was not declared.
"""
from __future__ import annotations
import csv, json, pathlib

P = pathlib.Path("stage4/innovation/C22_Stage4_Innovation_Trials_Log.csv")
A = json.loads(pathlib.Path("stage4/innovation/evidence/ModelA_Results.json").read_text())
B = json.loads(pathlib.Path("stage4/innovation/evidence/ModelB_Results.json").read_text())
C = json.loads(pathlib.Path("stage4/innovation/evidence/ModelC_Results.json").read_text())

hand = A["h_matched"]
req = C["v13_baseline"]["campaigns_required"]

res, sta, why = {}, {}, {}
for k in ["SPR-A1", "SPR-A2", "SPR-A3", "SPR-A4"]:
    r = A[k]
    res[k] = (f"PR-AUC {r['pr_auc']:.4f} (hand {hand['pr_auc']:.4f}) | ROC {r['roc_auc']:.4f} "
              f"(hand {hand['roc_auc']:.4f}) | Brier {r['brier']:.4f} (hand {hand['brier']:.4f}) | "
              f"top-band lift {r['top_band_lift']:.3f} | bands monotone {r['band_monotone']} | "
              f"per-campaign PR-AUC min {r['campaign_pr_auc_min']:.3f} median "
              f"{r['campaign_pr_auc_med']:.3f} | abstention {100*r['abstention_rate']:.1f}%")
    beats = r["pr_auc"] > hand["pr_auc"] and r["brier"] < hand["brier"]
    sta[k] = "RAN - beats the hand score on PR-AUC and Brier" if beats else "RAN - does not clear the bar"
best = max(["SPR-A1", "SPR-A2", "SPR-A3", "SPR-A4"], key=lambda k: A[k]["pr_auc"])
for k in ["SPR-A1", "SPR-A2", "SPR-A3", "SPR-A4"]:
    why[k] = (("SELECTED as the risk-model candidate: best PR-AUC and best Brier of the four, "
               "and the L1 penalty zeroes the features that carry nothing, which is what makes "
               "it desk-explainable. ") if k == best else
              "Declared configuration, run and reported. Not selected. ") + \
             ("The lift is real but its SOURCE must travel with it: permutation importance "
              "gives drawdown_used_frac a PR-AUC drop of 0.076 and every other feature 0.015 "
              "or less. The trained model beats the hand score mainly by treating how much of "
              "the 4% allowance is already spent as a continuous quantity instead of the hand "
              "score's two coarse steps. That is a genuine improvement and it is not a "
              "discovery of rich behavioural structure.")

for k, kk in [("SPR-B3", "K3"), ("SPR-B4", "K4"), ("SPR-B5", "K5")]:
    r = B[kk]
    res[k] = (f"mean ARI between consecutive training windows {r['mean_ari_consecutive_windows']:.3f} | "
              f"median population shares {[round(x,3) for x in r['median_population_share']]} | "
              f"breach-proxy rate by archetype {[round(x,3) for x in r['breach_proxy_rate_by_archetype']]}")
    sta[k] = ("RAN - usable by the declared stability rule" if r["usable_by_declared_rule"]
              else "RAN - FAILS the declared stability rule")
why["SPR-B4"] = ("PRIMARY, declared in advance. Usable by the rule fixed before the numbers "
                 "existed. Redesigned as trader-STATE archetypes rather than persistent trader "
                 "types, because the User Data audit showed an accountId is a reused slot across "
                 "campaigns. Archetype 0 holds 43% of rows and 34% of it has no closed history at "
                 "all, so a large part of the primary cluster is 'we do not know this trader yet' "
                 "rather than a behaviour type - reported, not hidden.")
why["SPR-B3"] = "Stability comparator only. Cannot be promoted to primary on the basis of results."
why["SPR-B5"] = ("Stability comparator. FAILS the declared rule: one cluster holds 0.7% of the "
                 "median campaign against a 5% floor. Rejected by the rule, not by taste.")

for k in ["SPR-C1", "SPR-C2", "SPR-C3", "SPR-C4"]:
    r = C[k]
    res[k] = (f"n {r['n']:,} | coverage {100*r['coverage']:.2f}% | lot-weighted "
              f"${r['lot_weighted_per_lot']:.2f}/lot CI [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}] | "
              f"MDE ${r['mde_80pct']:.2f} | campaigns positive {r['campaigns_positive']}/"
              f"{r['campaigns_estimable']} (need {req}) | drop-top-3 ${r['drop3_per_lot']:.2f} | "
              f"top-2 share {100*r['share_top2']:.0f}% | paired diff vs v1.3 "
              f"{r['paired_diff_vs_v13']:+.2f} CI [{r['paired_diff_ci'][0]:+.2f}, "
              f"{r['paired_diff_ci'][1]:+.2f}] | equal-weighted ${r['equal_weighted_per_lot']:.2f}")
    fails = []
    if r["mde_80pct"] > r["lot_weighted_per_lot"]: fails.append("4 (MDE exceeds the claimed effect)")
    if r["lot_weighted_per_lot"] <= 0: fails.append("5 (effect not positive)")
    if r["campaigns_positive"] < req: fails.append(f"7 ({r['campaigns_positive']}/{r['campaigns_estimable']} positive, need {req})")
    if r["drop3_per_lot"] <= 0: fails.append("8 (drop-top-3 is not positive)")
    if r["share_top2"] is not None and r["share_top2"] >= 0.50: fails.append(f"9 (top two supply {100*r['share_top2']:.0f}%)")
    sta[k] = "RAN - REJECTED, fails promotion criteria " + ", ".join(fails) if fails else "RAN - clears every criterion"
    why[k] = "Fails " + "; ".join(fails) + ". "
why["SPR-C1"] += ("The best of the four and still not close. Its point estimate is higher than "
                  "v1.3's on the same rows, but the paired difference interval spans zero by a "
                  "wide margin, 85% of the pooled result comes from two campaigns, and removing "
                  "the top three turns it negative. This is what a lucky backtest looks like.")
why["SPR-C2"] += ("Adding the out-of-sample breach risk to C1 changes the economics by 26 cents "
                  "per lot. This is the direct answer to whether risk and fade combine: they do "
                  "not. The risk model rearranges which accounts a human looks at; it does not "
                  "tell you which trades to fade.")
why["SPR-C3"] += ("The archetype split looked striking descriptively -- two archetypes at +$21.6 "
                  "and +$23.1 per lot against two at -$9.5 and -$12.5. Used predictively and "
                  "out-of-sample it is the WORST of the four. The descriptive split did not "
                  "survive being asked to make a decision in advance.")
why["SPR-C4"] += "Everything at once is worse than C1 alone, which is the usual fate of everything at once."

rows = list(csv.reader(P.open(encoding="utf-8")))
hdr, body = rows[0], rows[1:]
for r in body:
    k = r[0]
    if k in res:
        r[9], r[10] = res[k], sta[k]
        r[11] = why[k] + " " + r[11]
        r[14] = ("stage4/innovation/evidence/ModelA_Results.json" if k.startswith("SPR-A") else
                 "stage4/innovation/evidence/ModelB_Results.json" if k.startswith("SPR-B") else
                 "stage4/innovation/evidence/ModelC_Results.json")
    elif k == "SPR-C5":
        r[9] = "not run"
        r[10] = "UNUSED - the contingency slot was never spent"
        r[11] = ("Every declared configuration fitted without error, so the contingency slot was "
                 "not needed. The sprint plan says an unused slot stays unused and is not "
                 "reallocated to more searching. 11 of the 12 permitted fits were used. " + r[11])
with P.open("w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(hdr); w.writerows(body)
assert all(len(r) == 15 for r in body)
print(f"updated {len(body)} rows; Model A winner = {best}")
