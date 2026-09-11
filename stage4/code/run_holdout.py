#!/usr/bin/env python3
"""THE ONE-LOOK RUN. Campaigns 67-82, executed exactly once, after authorisation.

    C22_STAGE4_HOLDOUT_AUTHORIZED=VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN \
    python run_holdout.py --trades-dir "<User Trades>" \
        --market-file "<M1 ...csv>" --artifact ../model/stage4_model_artifact.json \
        --out-dir ../evidence

THIS SCRIPT CANNOT RUN UNTIL THE SEAL IS OPENED, AND OPENING THE SEAL TAKES TWO
DELIBERATE ACTS: setting STAGE4_HOLDOUT_AUTHORIZED = True in `seal.py` and
setting the environment phrase above. Neither alone is sufficient. The default
state of the repository is closed.

WHAT THIS SCRIPT MUST NOT BE USED FOR
-------------------------------------
Running it twice, or running it and then changing anything, destroys the only
property that makes its output evidence. If the run errors, fix the error and
say so in the worklog; do not quietly re-run with a different setting. The
verdict is whatever the pre-declared table returns, including FAIL, and
including NON-ESTIMABLE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import artifact as art_mod            # noqa: E402
import market as mkt                  # noqa: E402
import s4loader                       # noqa: E402
import seal                           # noqa: E402
import strategy                       # noqa: E402
import walkforward as wf              # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prototype"))
sys.path.insert(0, str(HERE.parents[1] / "code"))          # frozen Stage 3 package
import breach_score as bs             # noqa: E402
import decision_engine as de          # noqa: E402
import model as s3model               # noqa: E402
from config import ALLOWED_CURRENT_COLS as S3_COLS         # noqa: E402
from features import build_entry_features, eligibility_audit   # noqa: E402
from s4config import (ALLOWED_CURRENT_COLS, CAMPAIGN_SIGN_MIN, ECONOMIC_HURDLE_PER_LOT,
                      HOLDOUT_CAMPAIGNS, N_BOOT as LOCKED_N_BOOT,
                      N_HOLDOUT_CAMPAIGNS, SEED as LOCKED_SEED)   # noqa: E402
from validate import (cluster_boot_statistic, concentration_check, escalation_tiers,
                      secondary_slope_test, stat_equal_weighted,
                      stat_lot_weighted)   # noqa: E402


def banner(t):
    print("\n" + "=" * 78); print(t); print("=" * 78)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--market-file", default=None)
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--rehearse-dev", action="store_true",
                    help="DEVELOPMENT REHEARSAL. Runs this exact code path against the "
                         "last 16 DEVELOPMENT campaigns (51-66) with the seal closed, so "
                         "the whole one-look workflow can be exercised before it matters. "
                         "Refuses to touch any campaign above 66.")
    # B is NOT a free parameter of the official run. It is accepted only so an
    # operator can state it explicitly, and only if it equals the locked value.
    ap.add_argument("--n-boot", type=int, default=None,
                    help=f"optional; must equal the locked {LOCKED_N_BOOT} if given")
    a = ap.parse_args(argv)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    REHEARSAL_CAMPAIGNS = list(range(51, 67))          # 16 development campaigns
    rehearsing = bool(a.rehearse_dev)
    eval_campaigns = REHEARSAL_CAMPAIGNS if rehearsing else HOLDOUT_CAMPAIGNS
    if rehearsing and max(eval_campaigns) > 66:
        raise SystemExit("REHEARSAL SCOPE ERROR: rehearsal may not exceed campaign 66.")

    if a.n_boot is not None and int(a.n_boot) != LOCKED_N_BOOT:
        raise SystemExit(
            f"LOCKED SETTING VIOLATION: the official run uses B = {LOCKED_N_BOOT} "
            f"with seed {LOCKED_SEED}. You supplied B = {a.n_boot}. Refusing. "
            f"Changing the bootstrap size after the protocol is locked would make "
            f"the reported interval a different interval from the one that was "
            f"pre-registered.")
    n_boot, seed = LOCKED_N_BOOT, LOCKED_SEED

    if rehearsing:
        banner("C22 STAGE 4 -- DEVELOPMENT REHEARSAL OF THE ONE-LOOK WORKFLOW")
        print("*** THIS IS A REHEARSAL ON CAMPAIGNS 51-66. NOT THE OFFICIAL RUN. ***")
        print("*** No campaign above 66 is read. The seal stays closed. Every number")
        print("*** below is development data and carries no verdict weight.\n")
    else:
        banner("C22 STAGE 4 -- LOCKED ONE-LOOK WALK-FORWARD, CAMPAIGNS 67-82")
    print(f"run started (UTC): {datetime.now(timezone.utc).isoformat()}")
    print(f"python {platform.python_version()}  pandas {pd.__version__}  numpy {np.__version__}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    if not seal.holdout_authorized() and not rehearsing:
        print("\nThe seal is INTACT. This script will not read campaigns 67-82.")
        print("To open it, BOTH of the following are required:")
        print("  1. set STAGE4_HOLDOUT_AUTHORIZED = True in stage4/code/seal.py")
        print(f"  2. export {seal.AUTH_ENV_VAR}={seal.AUTHORIZATION_PHRASE}")
        print("Neither on its own opens the seal. Do this only after Vedavit has")
        print("locked the protocol and explicitly authorised the run.")
        return 2

    art = art_mod.load(a.artifact)
    print(f"artifact sha256 : {art['artifact_sha256']}")
    print(f"locked rule     : {art['primary_candidate']} -- prior_loss == 1 AND "
          f"size_ratio > {art['size_ratio_threshold']}")
    print(f"PRIMARY estimand: {art['primary_estimand_formula']}")
    print(f"hurdle          : exactly {art['hurdle_per_lot']} -- {art['hurdle_note']}")
    print(f"campaign signs  : >= {art['campaign_sign_min']} of {len(HOLDOUT_CAMPAIGNS)}")
    print(f"family size     : {art['confirmatory_family_size']} (one confirmatory test; "
          f"Holm at family size 1 is an uncorrected alpha = {art['alpha']})")

    banner("1. LOAD")
    if rehearsing:
        panel = s4loader.load_development(a.trades_dir)
        print("REHEARSAL: development loader, campaigns 33-66 only.")
    else:
        panel = s4loader.load_upto(a.trades_dir, max_campaign=82)
    print(f"rows {len(panel):,} | campaigns {panel.campaign.min()}-{panel.campaign.max()} "
          f"| accounts {panel.accountId.nunique()}")
    hold = panel[panel.campaign.isin(eval_campaigns)]
    present = sorted(int(c) for c in hold.campaign.unique())
    if present != eval_campaigns:
        raise SystemExit(f"EVALUATION SCOPE ERROR: campaigns {present} != {eval_campaigns}")
    print(f"holdout rows {len(hold):,} across {len(present)} campaigns, "
          f"{hold.accountId.nunique()} accounts")

    bars = mkt.bar_features(mkt.load_m1(a.market_file)) if a.market_file else None

    banner("2. WALK FORWARD -- campaign 67 first, each step seeing only what preceded it")
    scored = wf.run_walk_forward(panel, eval_campaigns, art, bars=bars)
    print(f"scored {len(scored):,} holdout trades")
    audit = eligibility_audit(hold)
    for k, v in audit.items():
        print(f"  {k:28s} {v:,}")

    banner("3. COVERAGE -- both denominators, as pre-declared")
    feats = scored[["size_ratio", "prior_loss", "history_eligible",
                    "n_prior_open_campaign", "n_prior_closed_campaign"]]
    rep = strategy.coverage_report(scored["sel_P4_GATE"].astype(bool), feats)
    for k, v in rep.items():
        print(f"  {k:28s} {v:,}" if isinstance(v, int) else f"  {k:28s} {v:.5f}")
    print(f"\n  expected from development: ~{art['development_coverage_all_trades']*100:.2f}% "
          f"of all trades")

    banner("4. PRIMARY CONFIRMATORY RESULT")
    res = wf.evaluate(scored, "P4_GATE", eval_campaigns, n_boot=n_boot,
                      confirmatory=not rehearsing)
    print(wf.format_result(res))
    if res["n_selected"]:
        print("\n  per-campaign:")
        print(res["per_campaign"].to_string(index=False,
                                            float_format=lambda x: f"{x:,.2f}"))
        res["per_campaign"].to_csv(out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_PerCampaign.csv"), index=False)

    banner("5. THE ONE PRE-REGISTERED SECONDARY TEST (one-sided, positive)")
    sel = scored[scored["sel_P4_GATE"].astype(bool)]
    sec = []
    hold_feats = build_entry_features(hold[ALLOWED_CURRENT_COLS], panel)
    slope = None
    if len(sel) and art["secondary_slope_test"].get("retained"):
        slope = secondary_slope_test(sel, scored.loc[sel.index, "size_ratio"],
                                     n_boot=n_boot)
        print(f"  slope      : {slope['slope_per_log_unit']:+.2f} $/lot per unit of "
              f"log(size_ratio)")
        print(f"  95% CI     : [{slope['ci_low']:+.2f}, {slope['ci_high']:+.2f}]  "
              f"one-sided 95% lower bound {slope['one_sided_lower_95']:+.2f}")
        print(f"  one-sided p: {slope['p_value_one_sided']:.4f}  "
              f"-> {'SUPPORTED' if slope['supported'] else 'NOT supported'}")
    elif not art["secondary_slope_test"].get("retained"):
        print("  DROPPED before the seal opened by the pre-registered concentration check.")

    banner("6. DESCRIPTIVE ESCALATION TIERS (no verdict; cannot replace the primary)")
    if len(sel):
        tiers = escalation_tiers(hold, hold_feats["size_ratio"],
                                 hold_feats["prior_loss"], n_boot=n_boot)
        print(tiers.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
        tiers.to_csv(out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_Escalation_Tiers.csv"), index=False)

    banner("7. AFTER-A-WIN ESCALATION -- registered DO-NOT-FADE, descriptive only")
    aw = hold[((hold_feats["size_ratio"] > art["size_ratio_threshold"])
               & (hold_feats["prior_loss"] == 0)).fillna(False).to_numpy()]
    if len(aw) and aw["accountId"].nunique() >= 2:
        th, lo, hi, _ = cluster_boot_statistic(aw, stat_lot_weighted, n_boot=n_boot)
        print(f"  n={len(aw):,}  accounts={aw['accountId'].nunique()}  "
              f"lot-weighted {th:+.2f}/lot  95% CI [{lo:+.2f}, {hi:+.2f}]")
        sec.append(dict(readout="after-win escalation (do-not-fade)", value=th,
                        ci_low=lo, ci_high=hi))
    print("  Descriptive. No confirmatory profit test and no verdict attaches.")

    banner("8. STAGE 3 COMPARABILITY READOUT (carries no verdict)")
    if len(sel):
        eq, elo, ehi, _ = cluster_boot_statistic(sel, stat_equal_weighted,
                                                 n_boot=n_boot)
        print(f"  equal-trade-weighted mean per-lot {eq:+.2f}/lot  "
              f"95% CI [{elo:+.2f}, {ehi:+.2f}]")
        sec.append(dict(readout="equal-weighted (Stage 3 comparability)", value=eq,
                        ci_low=elo, ci_high=ehi))

    banner("9. PRE-REGISTERED RISK-PROTOTYPE EVALUATION ON CAMPAIGNS 67-82")
    print("Plan fixed before the seal opened:")
    print("  stage4/spec/C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md")
    print("Frozen constants are LOADED, never fitted. fit_constants() is not called")
    print("anywhere on this path -- the weights, cuts and tier boundaries are the ones")
    print("declared on development data and may not move because of what is seen here.\n")

    const_path = Path(art.get("breach_constants_path",
                              HERE.parent / "prototype" / "breach_score_constants.json"))
    const = json.loads(Path(const_path).read_text())
    const_sha = hashlib.sha256(Path(const_path).read_bytes()).hexdigest()
    print(f"  risk constants   : {const_path.name}  sha256 {const_sha[:16]}...")
    print(f"  frozen cuts      : size {const['size_threshold']} / "
          f"{const['size_threshold_high']}, no-stop {const['no_stop_habit_cut']}, "
          f"wide-stop {const['wide_stop_ell_cut']:.6f}, vol {const['vol_cut']:.8f}")
    print(f"  frozen weights   : {const['points']}")
    print(f"  frozen tiers     : {const['tiers']}")

    # Habit geometry from the AUDITED Stage 3 reconstruction, with the cohort basis
    # fitted on campaigns <= 52 exactly as in Stage 3. Nothing is refitted on 67-82.
    hist_all = s3model.build_history(panel)
    cohort_frozen = s3model.fit_cohort(hist_all[hist_all.campaign <= 52])
    print(f"  frozen cohort    : fitted on campaigns <= 52 "
          f"(p_sl {cohort_frozen['p_sl']:.4f}, p_tp {cohort_frozen['p_tp']:.4f})")
    geom = s3model.predict_all(hist_all.loc[hold.index, S3_COLS], hist_all,
                               cohort_frozen, mmap=None)
    market_state = (mkt.attach(hold, bars, vol_cut=art["market_vol_cut"])
                    if bars is not None else None)
    risk = bs.score(hold_feats, geom, market_state, const)

    gate_series = scored.loc[hold.index, "sel_P4_GATE"].astype(bool)
    dec = de.decide(hold_feats, gate_series, risk, art["size_ratio_threshold"])

    # The invariant, asserted row for row rather than assumed.
    same = int((dec["fade_eligible"].to_numpy() == gate_series.to_numpy()).sum())
    if same != len(dec):
        raise SystemExit(
            f"FATAL: the engine altered fade eligibility on {len(dec)-same} rows. "
            f"The risk tier may only report the locked gate, never change it.")
    print(f"\n  fade eligibility identical to the primary gate: {same:,}/{len(dec):,}")

    proxy = bs.breach_proxy_label(hold)
    ev = de.evaluate_risk_prototype(dec, proxy)
    print("\n  (1) tier distribution, (2) abstention, (3) confidence/history coverage,")
    print("      (4) breach-proxy rate by tier:")
    print(ev["tier_distribution"].to_string(float_format=lambda x: f"{x:,.2f}"))
    print(f"\n  abstention rate      : {100*ev['abstention_rate']:.2f}%")
    print(f"  confidence coverage  : {ev['confidence_distribution']}")
    print(f"  (5) ORDERING CHECK   : {ev['ordering']}")
    print(f"      live-tier rates  : "
          f"{ {k: round(v, 2) for k, v in ev['live_tier_rates'].items()} }")
    print("\n  (6) action distribution:")
    print(ev["action_summary"][["recommended_action", "n_trades", "share_pct"]]
          .to_string(index=False))
    print(f"\n  {ev['note']}")
    print("  No combined fade-plus-risk profit result is computed, and no tier is")
    print("  described as a probability. The breach label is a REALISED-EQUITY PROXY.")

    ev["tier_distribution"].to_csv(out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_Risk_TierDistribution.csv"))
    ev["action_summary"].to_csv(out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_Risk_ActionSummary.csv"), index=False)
    risk_record = {k: v for k, v in ev.items()
                   if k not in ("tier_distribution", "action_summary")}
    risk_record.update(constants_sha256=const_sha,
                       constants_file=Path(const_path).name,
                       fade_eligibility_rows_identical=int(same),
                       constants_were_fitted_here=False)
    (out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_Risk_Evaluation.json")).write_text(
        json.dumps(risk_record, default=str, indent=2))
    # identifier-free per-campaign aggregate only; no account-keyed output is written
    agg = (pd.DataFrame({"campaign": hold["campaign"].to_numpy(),
                         "recommended_action": dec["recommended_action"].to_numpy(),
                         "risk_tier": dec["risk_tier"].to_numpy(),
                         "fade_eligible": dec["fade_eligible"].to_numpy()})
           .groupby(["campaign", "recommended_action", "risk_tier", "fade_eligible"])
           .size().rename("n_trades").reset_index())
    agg.to_csv(out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_Engine_ByCampaign.csv"), index=False)
    print(f"\n  identifier-free per-campaign decision counts written ({len(agg):,} rows).")

    banner("11. RESULT RECORD")
    record = {k: v for k, v in res.items() if k != "per_campaign"}
    record.update(run_utc=datetime.now(timezone.utc).isoformat(),
                  artifact_sha256=art["artifact_sha256"],
                  python=platform.python_version(), pandas=pd.__version__,
                  numpy=np.__version__, secondary=sec, coverage_report=rep,
                  eligibility_audit=audit,
                  seal=("REHEARSAL - SEAL CLOSED" if rehearsing else "AUTHORIZED OPEN"),
                  rehearsal=bool(rehearsing), evaluation_campaigns=eval_campaigns,
                  risk_evaluation=risk_record,
                  secondary_slope=({k: (float(v) if isinstance(v, (np.floating, np.integer))
                                        else v) for k, v in slope.items()}
                                   if slope else None))
    (out / (("Rehearsal_" if rehearsing else "") + "Stage4_Holdout_Result.json")).write_text(json.dumps(record, indent=2, default=str))
    print(json.dumps({k: record[k] for k in
                      ["candidate", "n_selected", "coverage_all", "accounts",
                       "effect_per_lot", "ci_low", "ci_high", "p_value",
                       "campaigns_positive", "verdict"]}, indent=2, default=str))
    print("\nA null here is a null AT THIS DESIGN'S POWER. Report it as a failure to")
    print("validate, never as proof that no edge exists.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
