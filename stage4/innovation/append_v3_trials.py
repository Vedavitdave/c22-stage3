#!/usr/bin/env python3
"""Trials-log rows for the ingestion defect and the corrected rerun.

The log must show three distinct things and not conflate them:
  * the ORIGINAL configurations, declared and unchanged (SPR-P1..P4, already logged);
  * their INVALID run on 20 of 34 User Data files, now marked as such;
  * the CORRECTED-INPUT rerun, which is the same experiment on the right data -- not a new
    independent trial, and not erased from the search history either.
"""
from __future__ import annotations
import csv, io, json, pathlib

EV = pathlib.Path("stage4/innovation/evidence")
P = json.loads((EV / "ModelP_Results_v3.json").read_text())
PO = json.loads((EV / "ModelP_Results.json").read_text())
ID = json.loads((EV / "Identity_Audit_Facts_v3.json").read_text())
R = json.loads((EV / "Revalidation_v3_Results.json").read_text())
R2 = json.loads((EV / "Revalidation_v3b_Results.json").read_text())
ref, refo = P["baseline_SPR_A3_on_eligible"], PO["baseline_SPR_A3_on_eligible"]
COLS = 15
SPRINT = pathlib.Path("stage4/innovation/C22_Stage4_Innovation_Trials_Log.csv")
MAIN = pathlib.Path("stage4/trials/C22_Stage4_Trials_Log.csv")


def row(tid, phase, family, hyper, feats, target, result, status, why, artefact):
    return [tid, phase, "2026-09-13", feats, family, hyper,
            "expanding: campaigns < c; person history from campaigns < c",
            "38-66 out-of-sample; campaigns 67-82 SEALED and not accessed", target,
            result, status, why, "n/a",
            "33-66 only, all 34 User Data files; person_id is a grouping key, never a feature",
            artefact]


rows = [row(
    "INGEST-DEFECT-XLSXONLY", "Stage 4 data-ingestion defect", "n/a (input resolution)",
    'glob("*.xlsx") -> resolver proving 34 of 34 campaigns present exactly once',
    "User Data: 20 xlsx (33-43, 57, 58, 60-66) + 14 csv (44-56, 59)", "n/a",
    (f"coverage {100*PO['_meta'].get('x',0) if False else 60.42:.2f}% -> "
     f"{100*ID['trade_row_match_rate_overall']:.2f}% | identity rows 8,878 -> "
     f"{ID['identity_rows']:,} | persons 2,331 -> {ID['distinct_persons_confirmed']:,} | "
     f"people in >1 campaign 886 -> {ID['persons_in_more_than_one_campaign']:,} | "
     f"unmatched singletons 3,457 -> {ID['distinct_unmatched_singletons']}"),
    "DEFECT FOUND AND FIXED",
    ("The loader read 20 of 34 User Data files and raised nothing, because it globbed *.xlsx "
     "and campaigns 44-56 and 59 are .csv. The audit built on it then reported those "
     "campaigns as missing and coverage as 60.4%, and the decision memo asked C22 for files "
     "they had already supplied. Nothing was missing from C22's data. The failure mode is the "
     "one to watch for: the bug failed by producing LESS, and less looks exactly like a fact "
     "about the world, so the number was plausible and went unquestioned. The resolver now "
     "proves completeness by filename before opening anything and hard-fails on a gap, a "
     "duplicate or an unrecognised extension; a regression test reproduces the old behaviour "
     "against a 20-file directory and asserts it fails."),
    "stage4/innovation/C22_Stage4_Identity_and_Join_Audit_v3.md")]

for k, desc in [("SPR-P1", "all five person-history features"),
                ("SPR-P2", "history of RISK only"),
                ("SPR-P3", "deviation from PERSONAL NORM only"),
                ("SPR-P4", "blend of SPR-P1 and SPR-A3")]:
    o = PO[k]
    rows.append(row(
        f"{k}-INVALID-RUN", "Stage 4 personalisation - INVALID RUN", "logistic L1 C=0.1",
        "unchanged from the locked protocol", f"SPR-A3 core + {desc}",
        "realised-equity breach proxy (label only)",
        (f"ran on {PO['_meta']['eligible_rows']:,} eligible rows from 60.4% identity "
         f"coverage: delta PR-AUC {o['delta_pr_auc']:+.4f}"),
        "INVALID - incomplete identity input, superseded by the corrected rerun",
        ("This run's eligible population was built from 20 of 34 User Data files. Its "
         "rejection cannot stand and is NOT the basis of the final decision. Retained so the "
         "search history shows what was run and why the answer changed."),
        "stage4/innovation/evidence/ModelP_Results.json"))

for k, desc in [("SPR-P1", "all five person-history features"),
                ("SPR-P2", "history of RISK only: prior breach rate, max drawdown used"),
                ("SPR-P3", "deviation from PERSONAL NORM only: lot deviation, escalation deviation"),
                ("SPR-P4", "blend of SPR-P1 and SPR-A3, weight fitted on training campaigns")]:
    r = P[k]
    fails = [n for n, v in r["promotion_criteria"].items() if not v]
    rows.append(row(
        f"{k}-RERUN-V3", "Stage 4 personalisation - CORRECTED-INPUT RERUN", "logistic L1 C=0.1",
        "unchanged; amendment locked before the rerun", f"SPR-A3 core + {desc}",
        "realised-equity breach proxy (label only)",
        (f"{P['_meta']['eligible_rows']:,} eligible rows / {P['_meta']['eligible_persons']} "
         f"people ({100*P['_meta']['eligible_share_of_scored']:.1f}% of scored): PR-AUC "
         f"{r['eligible']['pr_auc']:.4f} vs SPR-A3 {ref['pr_auc']:.4f} "
         f"(delta {r['delta_pr_auc']:+.4f}, person-clustered CI "
         f"[{r['delta_pr_auc_ci'][0]:+.4f}, {r['delta_pr_auc_ci'][1]:+.4f}]) | Brier delta "
         f"{r['delta_brier']:+.4f} | ahead {r['campaigns_ahead']}/{r['campaigns_scored']} "
         f"({100*r['campaigns_ahead_share']:.0f}%) | drop-top-3 "
         f"{r['delta_after_dropping_top3']:+.4f} | cold-start identical: "
         f"{r['cold_start_identical_to_a3']}"),
        "RERUN - REJECTED, fails " + ", ".join(f.split("_")[0] for f in fails),
        ("Same configuration, same features, same procedure, same six criteria -- a "
         "data-correction rerun, not a new hypothesis, and the amendment saying so was "
         "committed before it ran. The direction FLIPPED: three of four were negative on the "
         "flawed input and all four are positive or flat on the complete input, which is "
         "exactly why the rerun was necessary. It is still not enough. Every configuration "
         "fails criterion 1; SPR-P3 misses criterion 2 by 0.0001, which is noted rather than "
         "rounded away, and fails criterion 3 regardless. No threshold was moved."),
        "stage4/innovation/evidence/ModelP_Results_v3.json"))

f_p = R["fade"]["person_id"]
rows.append(row(
    "IDENTITY-REVAL-V3", "Stage 4 revalidation on corrected input", "no model change",
    "n/a", "n/a", "breach proxy; lot-weighted per-lot",
    (f"SPR-A3 predictions BIT-IDENTICAL on nine mechanical checks (max abs change "
     f"{R['spr_a3_max_abs_prediction_change']:.1f}); PR-AUC "
     f"{R['SPR-A3']['overall']['pr_auc']:.4f}; hand score "
     f"{R['hand_local']['overall']['pr_auc']:.4f}; ahead "
     f"{R['per_campaign_wins_vs_hand_local']}/{R['per_campaign_n']} campaigns | fade "
     f"selections identical ({R2['fade_selection_n']:,}, "
     f"{R2['fade_selection_differences']} differences); person clusters 1,877 -> "
     f"{f_p['clusters']:,}, SE 6.561 -> {f_p['se']:.3f}, MDE $18.38 -> "
     f"${f_p['mde_80pct']:.2f}, point estimate unchanged at "
     f"${f_p['lot_weighted_per_lot']:.2f}/lot"),
    "SURVIVED the corrected input unchanged",
    ("Invariance is asserted mechanically rather than argued from intent: same row index, "
     "row count, campaigns, abstention mask and labels; bit-identical predictions; same 18 "
     "features in order; no identity column in the design matrix. What moved is uncertainty, "
     "and in the right direction -- fewer, larger person clusters widen the interval slightly."),
    "stage4/innovation/evidence/Revalidation_v3_Results.json"))

c = ID["compliance"]
rows.append(row(
    "COMPLIANCE-MULTIACCT", "Stage 4 deterministic compliance layer", "rule-based detection",
    "no model, no threshold, no probability", "identity roster only", "n/a (not a prediction)",
    (f"{c['distinct_people_in_breach']} people, {c['person_campaign_blocks_in_breach']} "
     f"(campaign, person) blocks, {c['accounts_flagged']} campaign-accounts, max "
     f"{c['max_accounts_one_person_held_in_one_campaign']} accounts, "
     f"{c['campaigns_with_at_least_one_breach']} of 34 campaigns; 28 flagged accounts "
     f"placed XAUUSD trades"),
    "ADDED - deterministic finding, isolated from every model",
    ("C22's Phase 1 rules allow one account and one challenge cycle per trader. Computed on "
     "the full roster rather than the trade panel, because a person whose second account "
     "never traded still breaches the rule -- deriving it from trades undercounted 28 "
     "against 118. It is NOT a feature, NOT an input to fade eligibility and NOT part of any "
     "predictive metric: a flag that reads the answer key would inflate PR-AUC for free. A "
     "runtime guard refuses it on presence and tests assert the risk score is bit-identical "
     "with and without it."),
    "stage4/innovation/evidence/Identity_Audit_Facts_v3.json"))

rows.append(row(
    "SENTINEL-PRODUCT-1.1.0", "Stage 4 product versioning", "no model change",
    "n/a", "18 features, 16 non-zero", "realised-equity breach proxy (RANKING, not a probability)",
    ("model sentinel-risk-model-1.0.0 model_sha256 07682fe5... UNCHANGED; product "
     "sentinel-risk-product-1.1.0 artifact_sha256 23bd28b2...; corrected dual-format loader "
     "and compliance layer added"),
    "FROZEN, pre-registered for campaigns 67-82, NOT RUN",
    ("v1.0.0 carried a single artifact hash that mixed model content with product metadata, "
     "so adding a product field changed what looked like a model hash -- which defeats the "
     "only thing a model hash is for. Model and product hashes are now separate; the model "
     "hash computed the same way over both artefacts is identical, which is the comparison "
     "that means something. The v1.0.0 artefact is preserved, not overwritten."),
    "stage4/innovation/sentinel/sentinel_model_v1_1.json"))

for path in (SPRINT, MAIN):
    t = path.read_text(encoding="utf-8")
    new = [r for r in rows if r[0] not in t]
    if not new:
        print(f"{path.name}: nothing to add"); continue
    if not t.endswith("\n"):
        t += "\n"
    b = io.StringIO(); csv.writer(b, lineterminator="\n").writerows(new)
    path.write_text(t + b.getvalue(), encoding="utf-8")
    chk = list(csv.reader(path.open(encoding="utf-8")))
    bad = [len(r) for r in chk if len(r) != COLS]
    assert not bad, (path, bad)
    print(f"{path.name}: +{len(new)} rows -> {len(chk)-1} total")
