#!/usr/bin/env python3
"""Run the unified C22 Behavioural Risk and Fade Decision Engine. DEVELOPMENT ONLY.

    python run_engine.py --trades-dir "<User Trades>" --market-file "<M1 ...csv>" \
        --artifact ../model/stage4_model_artifact.json --out-dir ../evidence \
        [--full-scores-path <path OUTSIDE the repo>]

This is the runnable half of the Stage 4 submission: one decision row per trade,
carrying fade eligibility, escalation strength, risk tier, confidence, reason
codes, a recommended action from the fixed matrix, and an explicit abstain state.

Campaigns 33-66 only. The sealed loader cannot reach 67-82.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))
sys.path.insert(0, str(HERE.parents[1] / "code"))

import breach_score as bs            # noqa: E402
import decision_engine as de         # noqa: E402
import artifact as art_mod           # noqa: E402
import market as mkt                 # noqa: E402
import s4loader                      # noqa: E402
import seal                          # noqa: E402
import strategy                      # noqa: E402
from features import build_entry_features  # noqa: E402
from s4config import ALLOWED_CURRENT_COLS  # noqa: E402

import model as s3model              # noqa: E402
from config import ALLOWED_CURRENT_COLS as S3_COLS   # noqa: E402


def banner(t):
    print("\n" + "=" * 78); print(t); print("=" * 78)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--market-file", default=None)
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--full-scores-path", default=None,
                    help="optional path OUTSIDE the repository for the account-keyed "
                         "decision file")
    a = ap.parse_args(argv)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    banner("C22 BEHAVIOURAL RISK AND FADE DECISION ENGINE (development data only)")
    print(f"run started (UTC): {datetime.now(timezone.utc).isoformat()}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    art = art_mod.load(a.artifact)
    tau = art["size_ratio_threshold"]
    print(f"artifact sha256 : {art['artifact_sha256']}")
    print(f"locked gate     : prior_loss == 1 AND size_ratio > {tau}")

    panel = s4loader.load_development(a.trades_dir)
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    gate = strategy.gate_mask(feats, tau)

    hist = s3model.build_history(panel)
    geom = s3model.predict_all(hist[S3_COLS], hist,
                               s3model.fit_cohort(hist[hist.campaign <= 52]), mmap=None)
    ms = (mkt.attach(panel, mkt.bar_features(mkt.load_m1(a.market_file)),
                     vol_cut=art["market_vol_cut"]) if a.market_file else None)
    const = bs.fit_constants(feats, geom, ms, art["market_vol_cut"], tau)
    risk = bs.score(feats, geom, ms, const)

    banner("1. THE UNIFIED DECISION")
    dec = de.decide(feats, gate, risk, tau)
    print(f"scored {len(dec):,} trades")
    print(f"fade-eligible          : {int(dec.fade_eligible.sum()):,} "
          f"({100*dec.fade_eligible.mean():.2f}%)")
    print(f"abstaining             : {int(dec.abstain.sum()):,} "
          f"({100*dec.abstain.mean():.2f}%)")
    print("\nThe engine reports the LOCKED gate and cannot alter it: fade-eligible count")
    print(f"here ({int(dec.fade_eligible.sum()):,}) equals the confirmatory selection "
          f"({int(gate.sum()):,}).")
    assert int(dec.fade_eligible.sum()) == int(gate.sum())

    banner("2. THE FIXED ACTION MATRIX, AS IT POPULATED")
    summ = de.action_summary(dec)
    print(summ[["recommended_action", "n_trades", "share_pct"]].to_string(index=False))
    print("\nrisk tier x fade eligibility:")
    print(de.tier_by_fade(dec).to_string())
    summ.to_csv(out / "Stage4_Engine_Action_Summary.csv", index=False)

    banner("3. PRE-REGISTERED RISK-PROTOTYPE EVALUATION (development dry run)")
    print("The same report that will run on campaigns 67-82, exercised here where")
    print("mistakes are still free. Plan: stage4/spec/"
          "C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md\n")
    proxy = bs.breach_proxy_label(panel)
    ev = de.evaluate_risk_prototype(dec, proxy)
    print(ev["tier_distribution"].to_string(float_format=lambda x: f"{x:,.2f}"))
    print(f"\nabstention rate      : {100*ev['abstention_rate']:.2f}%")
    print(f"confidence coverage  : {ev['confidence_distribution']}")
    print(f"live-tier proxy rates: "
          f"{ {k: round(v,2) for k,v in ev['live_tier_rates'].items()} }")
    print(f"ORDERING CHECK       : {ev['ordering']}")
    print(f"\n{ev['note']}")
    ev["tier_distribution"].to_csv(out / "Stage4_Engine_Risk_Evaluation.csv")
    json.dump({k: v for k, v in ev.items()
               if k not in ("tier_distribution", "action_summary")},
              open(out / "Stage4_Engine_Risk_Evaluation.json", "w"),
              default=str, indent=2)

    banner("4. WORKED DECISIONS -- what a desk sees (account ids masked)")
    import hashlib

    def mask(x):
        return "ACCT-" + hashlib.sha256(str(x).encode()).hexdigest()[:8].upper()

    for action in ["STRONGEST_ALERT", "PRIORITY_FADE_CANDIDATE",
                   "STANDARD_FADE_CANDIDATE", "MONITOR_ACCOUNT",
                   "ABSTAIN_FROM_AUTOMATION"]:
        rows = dec[dec.recommended_action == action]
        if not len(rows):
            print(f"\n  [{action}] no trades")
            continue
        ix = rows.index[0]
        r = dec.loc[ix]
        print(f"\n  [{action}]  {len(rows):,} trades")
        print(f"    account {mask(panel.at[ix,'accountId'])}  "
              f"campaign {panel.at[ix,'campaign']}  {panel.at[ix,'openDateTime']}")
        esc = (f"{r.escalation_ratio:.2f}x" if np.isfinite(r.escalation_ratio)
               else "undefined")
        print(f"    fade_eligible={r.fade_eligible}  escalation={esc} "
              f"({r.escalation_band})  risk={r.risk_tier} ({int(r.risk_score)} pts)  "
              f"confidence={r.confidence}")
        print(f"    reasons: {r.reason_codes}")
        print(f"    action : {r.action_note}")

    cols = ["fade_eligible", "escalation_ratio", "escalation_band", "fade_strength",
            "risk_score", "risk_tier", "confidence", "supporting_history_trades",
            "reason_codes", "recommended_action", "abstain"]
    agg = (pd.DataFrame({"campaign": panel["campaign"].to_numpy(),
                         "recommended_action": dec["recommended_action"].to_numpy(),
                         "risk_tier": dec["risk_tier"].to_numpy(),
                         "fade_eligible": dec["fade_eligible"].to_numpy()})
           .groupby(["campaign", "recommended_action", "risk_tier", "fade_eligible"])
           .size().rename("n_trades").reset_index())
    agg.to_csv(out / "Stage4_Engine_Decisions_ByCampaign.csv", index=False)
    print(f"\nidentifier-free per-campaign decision counts written ({len(agg):,} rows).")
    if a.full_scores_path:
        full = panel[["accountId", "campaign", "openDateTime"]].join(dec[cols])
        Path(a.full_scores_path).parent.mkdir(parents=True, exist_ok=True)
        full.to_csv(a.full_scores_path, index=False)
        print(f"account-keyed decisions written to {a.full_scores_path} "
              f"({len(full):,} rows). Must stay outside version control.")

    banner("5. SEAL CHECK")
    print(f"Campaigns 67-82 outcome seal: {seal.seal_status()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
