#!/usr/bin/env python3
"""Stage 4 v1.1 development evidence. Campaigns 33-66 ONLY.

    python run_development.py --trades-dir "<User Trades>" \
        --market-file "<M1 ...csv>" --artifact ../model/stage4_model_artifact.json \
        --out-dir ../evidence

Runs, in this order:
  1. the walk-forward machinery that will run on the holdout, exercised where
     mistakes are still free
  2. the three pre-declared candidates
  3. the PRE-REGISTERED concentration check on the 2x step-up, which decides
     whether the secondary slope test survives to the holdout
  4. the secondary slope test itself
  5. the descriptive escalation tiers
  6. the Campaigns 33-66 historical walk-forward with the threshold recalibrated
     from PRIOR CAMPAIGNS ONLY, coverage only, never profit
  7. the after-a-win do-not-fade counterpart

Everything here is development evidence. None of it is a validation.
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import artifact as art_mod           # noqa: E402
import historical                    # noqa: E402
import market as mkt                 # noqa: E402
import s4loader                      # noqa: E402
import seal                          # noqa: E402
import strategy                      # noqa: E402
import walkforward as wf             # noqa: E402
from features import build_entry_features  # noqa: E402
from s4config import (ALLOWED_CURRENT_COLS, ECONOMIC_HURDLE_PER_LOT,
                      PRIMARY_ESTIMAND_FORMULA)  # noqa: E402
from validate import (cluster_boot_statistic, concentration_check, escalation_tiers,
                      secondary_slope_test, stat_equal_weighted, stat_lot_weighted)  # noqa: E402


def banner(t):
    print("\n" + "=" * 78); print(t); print("=" * 78)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--market-file", default=None)
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n-boot", type=int, default=2000)
    a = ap.parse_args(argv)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    banner("C22 STAGE 4 v1.1 -- DEVELOPMENT EVIDENCE (campaigns 33-66 only)")
    print(f"run started (UTC)   : {datetime.now(timezone.utc).isoformat()}")
    print(f"python {platform.python_version()}  pandas {pd.__version__}  numpy {np.__version__}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    art = art_mod.load(a.artifact)
    print(f"artifact sha256     : {art['artifact_sha256']}")
    print(f"locked threshold    : size_ratio > {art['size_ratio_threshold']}")
    print(f"PRIMARY estimand    : {PRIMARY_ESTIMAND_FORMULA}")
    print(f"hurdle              : exactly {ECONOMIC_HURDLE_PER_LOT} "
          f"(the $7/lot is already inside reverseProfit)")
    print("DISCLOSURE: campaigns 53-66 were opened once in Stage 3. Everything below")
    print("is development evidence. None of it is a validation.")

    panel = s4loader.load_development(a.trades_dir)
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    bars = mkt.bar_features(mkt.load_m1(a.market_file)) if a.market_file else None
    campaigns = sorted(int(c) for c in panel.campaign.unique())
    tau = art["size_ratio_threshold"]

    banner("1. WALK-FORWARD MACHINERY CHECK")
    scored = wf.run_walk_forward(panel, campaigns, art, bars=bars)
    full_mask = strategy.gate_mask(feats, tau).to_numpy()
    same = int((full_mask == scored.sort_index()["sel_P4_GATE"].to_numpy()).sum())
    print(f"walk-forward vs single-pass selection: {same:,}/{len(full_mask):,}"
          f"  {'IDENTICAL' if same == len(full_mask) else '*** MISMATCH ***'}")
    if same != len(full_mask):
        raise SystemExit("FATAL: walk-forward and single-pass selections differ")

    banner("2. THE THREE PRE-DECLARED CANDIDATES (primary fixed in advance)")
    rows = []
    for cand in strategy.CANDIDATES:
        res = wf.evaluate(scored, cand, campaigns, n_boot=a.n_boot, confirmatory=False)
        print(wf.format_result(res) +
              ("   <-- PRIMARY" if cand == strategy.PRIMARY_CANDIDATE else ""))
        rows.append({k: v for k, v in res.items()
                     if k not in ("per_campaign", "equal_weighted_ci")})
    pd.DataFrame(rows).to_csv(out / "Stage4_Development_Candidates.csv", index=False)

    banner("3. PRE-REGISTERED CONCENTRATION CHECK on the 2x step-up")
    print("Defined and committed BEFORE these numbers existed:")
    print("  stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md")
    print("Drop the confirmatory secondary slope if EITHER")
    print("  (a) removing the top-3 CONTRIBUTING campaigns takes the pooled result <= 0")
    print("  (b) the top 2 campaigns alone account for >= 50% of the pooled result\n")
    m2 = ((feats.size_ratio > 2.0) & (feats.prior_loss == 1)).fillna(False).to_numpy()
    cc = concentration_check(panel[m2], campaigns, n_boot=a.n_boot)
    print(f"  population              : n={cc['n']:,}  accounts={cc['accounts']}")
    print(f"  pooled lot-weighted     : {cc['pooled_per_lot']:+.2f}/lot  "
          f"95% CI [{cc['pooled_ci'][0]:+.2f}, {cc['pooled_ci'][1]:+.2f}]")
    print(f"  campaigns positive      : {cc['campaigns_positive']}/{cc['campaigns_with_trades']}"
          f"  (sign-test p = {cc['sign_test_p']:.4f})  [reported, not a trigger]")
    print(f"  top-3 contributors      : campaigns {cc['top3_campaigns']}")
    print(f"  after removing top 3    : {cc['drop3_per_lot']:+.2f}/lot  "
          f"95% CI [{cc['drop3_ci'][0]:+.2f}, {cc['drop3_ci'][1]:+.2f}]")
    print(f"  top-2 share of pooled   : {cc['share_top2']:.3f}")
    print(f"  trigger (a) disappearance: {cc['trigger_a_disappearance']}")
    print(f"  trigger (b) concentration: {cc['trigger_b_concentration']}")
    print(f"\n  DECISION: {cc['decision']}")
    cc["per_campaign"].to_csv(out / "Stage4_Concentration_Check.csv", index=False)
    json.dump({k: (float(v) if isinstance(v, (np.floating, np.integer)) else v)
               for k, v in cc.items() if k != "per_campaign"},
              open(out / "Stage4_Concentration_Check.json", "w"), default=str, indent=2)

    banner("4. THE ONE PRE-REGISTERED SECONDARY TEST (one-sided, positive direction)")
    sel = panel[full_mask]
    if cc["drop"]:
        print("DROPPED by the concentration check above. Not carried to the holdout.")
        slope = dict(dropped=True, reason=cc["decision"])
    else:
        slope = secondary_slope_test(sel, feats.loc[sel.index, "size_ratio"],
                                     n_boot=a.n_boot)
        print(f"  statistic  : {slope['statistic']}")
        print(f"  slope      : {slope['slope_per_log_unit']:+.2f} $/lot per unit of "
              f"log(size_ratio)")
        print(f"  95% CI     : [{slope['ci_low']:+.2f}, {slope['ci_high']:+.2f}]  "
              f"one-sided 95% lower bound {slope['one_sided_lower_95']:+.2f}")
        print(f"  one-sided p: {slope['p_value_one_sided']:.4f}  "
              f"(alpha = {slope['alpha']})")
        print(f"  development verdict: "
              f"{'supported' if slope['supported'] else 'NOT supported on development data'}")
        print("\n  Retention was decided by the concentration check, NOT by this p-value.")
        print("  A development p-value cannot promote or demote a pre-registered test.")
        slope["dropped"] = False
    json.dump({k: (float(v) if isinstance(v, (np.floating, np.integer)) else v)
               for k, v in slope.items()},
              open(out / "Stage4_Secondary_Slope.json", "w"), default=str, indent=2)

    banner("5. DESCRIPTIVE ESCALATION TIERS (no verdict; cannot replace the primary)")
    tiers = escalation_tiers(panel, feats["size_ratio"], feats["prior_loss"],
                             n_boot=a.n_boot)
    print(tiers.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
    tiers.to_csv(out / "Stage4_Escalation_Tiers.csv", index=False)
    print("\nNote the gap between the two columns in the top tier. Under equal trade")
    print("weighting the >2.5x cell looks far stronger than it is: its large tickets")
    print("did worse than its small ones, and only the lot-weighted column reflects")
    print("what C22's book would actually have earned.")

    banner("6. HISTORICAL WALK-FORWARD 33-66 -- threshold recalibrated per campaign")
    print("For each campaign the threshold is derived from campaigns STRICTLY BEFORE it,")
    print("from COVERAGE ALONE -- never profit. The rule FORM is fixed; only its one")
    print("free parameter tracks the data, the way it would in production.\n")
    hwf = historical.walk_forward_calibrated(panel, feats)
    hs = historical.summarise(panel, hwf, n_boot=a.n_boot)
    print(f"excluded for want of calibration history: {hs['campaigns_excluded_no_history']}")
    print(f"scoreable trades: {hs['n_scoreable_trades']:,}")
    th = hs["thresholds"]
    print(f"thresholds actually used: {th.tau.value_counts().sort_index().to_dict()}")
    th.to_csv(out / "Stage4_Historical_Thresholds.csv", index=False)
    g = hs["gate"]
    print(f"\n  LOSS-STATE GATE (the fade side)")
    print(f"    n={g['n']:,}  accounts={g['accounts']}  coverage={100*g['coverage_all']:.2f}%")
    print(f"    lot-weighted {g['lot_weighted_per_lot']:+.2f}/lot  95% CI "
          f"[{g['ci_low']:+.2f}, {g['ci_high']:+.2f}]  p={g['p_value']:.4f}")
    print(f"    equal-weighted (comparability) {g['equal_weighted_per_lot']:+.2f}/lot")
    print(f"    campaigns positive {g['campaigns_positive']}/{g['n_campaigns']}")
    g["per_campaign"].to_csv(out / "Stage4_Historical_PerCampaign.csv", index=False)

    banner("7. AFTER-A-WIN ESCALATION -- registered DO-NOT-FADE, descriptive only")
    w = hs["after_win"]
    print(f"  n={w['n']:,}  accounts={w['accounts']}  coverage={100*w['coverage_all']:.2f}%")
    print(f"  lot-weighted {w['lot_weighted_per_lot']:+.2f}/lot  95% CI "
          f"[{w['ci_low']:+.2f}, {w['ci_high']:+.2f}]  p={w['p_value']:.4f}")
    print(f"  equal-weighted (comparability) {w['equal_weighted_per_lot']:+.2f}/lot")
    print(f"  campaigns positive {w['campaigns_positive']}/{w['n_campaigns']}")
    print(f"\n  loss-state minus after-win gap: "
          f"{g['lot_weighted_per_lot'] - w['lot_weighted_per_lot']:+.2f}/lot")
    print("\n  C22 registered this as a DO-NOT-FADE result. It is reported and evaluated")
    print("  descriptively and carries NO confirmatory profit test and no verdict. The")
    print("  p-value above is descriptive and is not multiplicity-controlled.")
    json.dump({k: {kk: (float(vv) if isinstance(vv, (np.floating, np.integer)) else vv)
                   for kk, vv in v.items() if kk != "per_campaign"}
               if isinstance(v, dict) else v
               for k, v in hs.items() if k != "thresholds"},
              open(out / "Stage4_Historical_WalkForward.json", "w"), default=str, indent=2)

    banner("8. SEAL CHECK")
    print(f"campaigns read : {campaigns}")
    print(f"Campaigns 67-82 outcome seal: {seal.seal_status()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
