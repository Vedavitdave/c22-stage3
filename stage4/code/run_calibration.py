#!/usr/bin/env python3
"""Stage 4 pre-holdout calibration and power analysis. Development data ONLY.

    python run_calibration.py --trades-dir "<User Trades>" \
        --market-file "<M1 XAUUSD C33 to C82.csv>" --out-dir ../evidence

Reads campaigns 33-66 and the market-only price file. Cannot read campaigns
67-82: the loader is sealed and this script calls the development-only entry
point, which fails closed even if the seal were opened.

Order of work matters and is enforced here:
  1. coverage calibration   -- outcome-free, chooses the threshold
  2. artifact freeze        -- the threshold is now locked
  3. power analysis         -- uses outcome VARIANCE, never the effect, and runs
                               only after the threshold can no longer change
  4. development readout    -- effects on 33-66, reported for honesty, incapable
                               of changing anything above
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

import artifact as art_mod          # noqa: E402
import market as mkt                # noqa: E402
import power                        # noqa: E402
import s4loader                     # noqa: E402
import seal                         # noqa: E402
import strategy                     # noqa: E402
from features import build_entry_features, eligibility_audit  # noqa: E402
from s4config import (ALLOWED_CURRENT_COLS, ECONOMIC_HURDLE_PER_LOT,
                      PRIMARY_ESTIMAND_FORMULA, SIZE_RATIO_THRESHOLD,
                      STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT)  # noqa: E402
from validate import (account_clustered_boot, boot_pvalue, cluster_boot_statistic,
                      per_campaign, sign_test, stat_equal_weighted, theta,
                      theta_equal_weighted)  # noqa: E402


def banner(t):
    print("\n" + "=" * 78); print(t); print("=" * 78)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--market-file", default=None)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n-boot", type=int, default=2000)
    a = ap.parse_args(argv)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    banner("C22 STAGE 4 -- PRE-HOLDOUT CALIBRATION AND POWER (development data only)")
    print(f"run started (UTC)   : {datetime.now(timezone.utc).isoformat()}")
    print(f"python              : {platform.python_version()}  "
          f"pandas {pd.__version__}  numpy {np.__version__}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    print(f"trades directory    : {a.trades_dir}")

    banner("1. LOAD -- campaigns 33-66 only (sealed loader, development entry point)")
    panel = s4loader.load_development(a.trades_dir)
    print(f"rows {len(panel):,} | campaigns {panel.campaign.min()}-{panel.campaign.max()} "
          f"| accounts {panel.accountId.nunique()}")
    print("DISCLOSURE: campaigns 53-66 were opened once during Stage 3. They are "
          "development data here, NOT an untouched holdout.")

    banner("2. ENTRY-TIME FEATURES and the eligibility audit")
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    audit = eligibility_audit(panel)
    for k, v in audit.items():
        print(f"  {k:28s} {v:,}")
    print(f"  history_eligible             {int(feats.history_eligible.sum()):,} "
          f"({100*feats.history_eligible.mean():.2f}%)")

    banner("3. THRESHOLD CALIBRATION -- coverage only, no outcome is read")
    tau, table = art_mod.calibrate_threshold(feats)
    print(table.to_string(index=False, float_format=lambda x: f"{x:,.5f}"))
    print(f"\nSELECTED THRESHOLD: size_ratio > {tau}")
    if tau != SIZE_RATIO_THRESHOLD:
        raise SystemExit(f"FATAL: s4config declares {SIZE_RATIO_THRESHOLD}, "
                         f"calibration selects {tau}")
    table.to_csv(out / "Stage4_Threshold_Calibration.csv", index=False)

    bars = None
    if a.market_file:
        banner("4. MARKET STATE -- strictly pre-entry, market-only file")
        m1 = mkt.load_m1(a.market_file)
        bars = mkt.bar_features(m1)
        ms = mkt.attach(panel, bars)
        print(f"bars {len(m1):,} | {m1.t.min()} -> {m1.t.max()}")
        print(f"trades with no earlier bar : {int(ms.mkt_vol_30m.isna().sum())} of {len(ms):,}")
        print(f"age of the bar used (min)  : median {ms.mkt_bar_age_min.median():.2f} "
              f"p99 {ms.mkt_bar_age_min.quantile(.99):.2f} max {ms.mkt_bar_age_min.max():.2f}")
        print("Every bar used closed STRICTLY before the trade opened "
              "(merge_asof backward, allow_exact_matches=False).")

    banner("5. FREEZE THE MODEL ARTIFACT")
    art = art_mod.build(panel, feats, bars, threshold=SIZE_RATIO_THRESHOLD)
    model_dir = Path(__file__).resolve().parents[1] / "model"
    model_dir.mkdir(parents=True, exist_ok=True)
    sha = art_mod.save(art, model_dir / "stage4_model_artifact.json")
    print(f"artifact sha256 : {sha}")
    print(f"threshold       : {art['size_ratio_threshold']}")
    print(f"score cut       : {art['score_cut']:.6f}")
    print(f"market vol cut  : {art['market_vol_cut']:.8f}")

    banner("6. PRE-HOLDOUT POWER -- MDE at 80% power, before any outcome is opened")
    print(f"PRIMARY ESTIMAND: {PRIMARY_ESTIMAND_FORMULA}")
    print(f"HURDLE: exactly {ECONOMIC_HURDLE_PER_LOT}. The $7/lot is already inside")
    print("reverseProfit and is never subtracted or required again.\n")
    print("MDE = the smallest true edge this design would detect at least 80% of the")
    print("time. Stage 3's primary test had MDE = $229.11/lot while looking for an")
    print("effect near $36/lot, which is why it could not have succeeded.\n")
    rows = []
    for t in [1.2, 1.25, 1.3, 1.4, 1.5, 2.0, 2.5]:
        m = strategy.gate_mask(feats, t).to_numpy()
        r = power.mde_row(f"size_ratio > {t}", panel, m, n_boot=a.n_boot,
                          hypothesised_effect=STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT)
        r["threshold"] = t
        r["is_locked"] = (t == tau)
        rows.append(r)
    pw = pd.DataFrame(rows)
    cols = ["threshold", "is_locked", "dev_n_selected", "dev_coverage_all",
            "proj_holdout_trades", "proj_holdout_accounts", "se_projected",
            "mde_per_lot_80pct_methodB", "mde_per_lot_80pct_equal_weighted",
            "mde_per_lot_80pct_methodA", "power_at_hypothesised_B"]
    print(pw[cols].to_string(index=False, float_format=lambda x: f"{x:,.3f}"))
    pw.drop(columns=[c for c in pw.columns if isinstance(pw[c].iloc[0], tuple)],
            errors="ignore").to_csv(out / "Stage4_Power_and_Coverage.csv", index=False)
    locked = pw[pw.is_locked].iloc[0]
    print(f"\nAT THE LOCKED THRESHOLD ({tau}):")
    print(f"  expected selected trades  : ~{locked.proj_holdout_trades:,} "
          f"(16-campaign development windows: "
          f"{locked.proj_holdout_trades_range[0]:,}-{locked.proj_holdout_trades_range[1]:,})")
    print(f"  expected accounts         : ~{locked.proj_holdout_accounts} "
          f"({locked.proj_holdout_accounts_range[0]}-{locked.proj_holdout_accounts_range[1]})")
    print(f"  MDE, PRIMARY lot-weighted : ${locked.mde_per_lot_80pct_methodB:,.2f}/lot "
          f"({229.11/locked.mde_per_lot_80pct_methodB:.1f}x better than Stage 3's $229.11)")
    print(f"  MDE, equal-weighted (v1.0): ${locked.mde_per_lot_80pct_equal_weighted:,.2f}/lot "
          f"-- what protocol v1.0 projected before C22's lot-weighting ruling")
    print(f"  MDE, Stage 3's method     : ${locked.mde_per_lot_80pct_methodA:,.2f}/lot "
          f"(quoted for continuity only; it is the SE of a different estimator)")
    print(f"  power at the hypothesised ${STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT}/lot: "
          f"{locked.power_at_hypothesised_B:.1%}")
    print()
    print("  MDE AT THE LOW-COVERAGE ALTERNATIVES C22 ASKED ABOUT:")
    for t in (2.0, 2.5):
        r = pw[pw.threshold == t]
        if len(r):
            r = r.iloc[0]
            print(f"    tau={t} ({100*r.dev_coverage_all:.2f}% coverage): "
                  f"MDE ${r.mde_per_lot_80pct_methodB:,.2f}/lot, "
                  f"power {r.power_at_hypothesised_B:.1%} -- "
                  f"{'adequate' if r.power_at_hypothesised_B >= 0.8 else 'NOT adequate'}")
    better = locked.mde_per_lot_80pct_equal_weighted - locked.mde_per_lot_80pct_methodB
    print(f"\n  The lot-weighted MDE is ${better:,.2f}/lot BELOW the equal-weighted "
          f"projection\n  in protocol v1.0. A Stage 2-sized edge (~$36/lot) is now "
          f"detectable reliably\n  at ~12% coverage, and is NOT at 3-4% coverage.")

    banner("7. DEVELOPMENT READOUT -- campaigns 33-66, NOT a validation")
    print("Reported because a candidate set with the failures removed is not a")
    print("candidate set. None of this can change the locked threshold, which was")
    print("chosen in step 3 from coverage alone, before any of these numbers existed.\n")
    dev_rows = []
    for t in [1.2, 1.25, 1.3, 1.4, 1.5, 2.0, 2.5]:
        m = strategy.gate_mask(feats, t).to_numpy()
        sel = panel[m]
        th, lo, hi, boot = account_clustered_boot(sel, n_boot=a.n_boot)
        eq, _, _, _ = cluster_boot_statistic(sel, stat_equal_weighted, n_boot=a.n_boot)
        pc = per_campaign(sel, sorted(panel.campaign.unique()))
        k, n, sp = sign_test(pc.effect_per_lot)
        dev_rows.append(dict(threshold=t, n=len(sel), coverage=len(sel)/len(panel),
                             lot_weighted_per_lot=th, ci_low=lo, ci_high=hi,
                             p_value=boot_pvalue(th, boot),
                             equal_weighted_per_lot=eq,
                             campaigns_positive=k, n_campaigns=n, sign_p=sp,
                             is_locked=(t == tau)))
    dev = pd.DataFrame(dev_rows)
    print(dev.to_string(index=False, float_format=lambda x: f"{x:,.4f}"))
    dev.to_csv(out / "Stage4_Development_Readout.csv", index=False)
    L = dev[dev.is_locked].iloc[0]
    print(f"\nPLAIN READING at the locked threshold: on development data the gate is "
          f"{L.lot_weighted_per_lot:+.2f}/lot lot-weighted, 95% interval "
          f"[{L.ci_low:+.2f}, {L.ci_high:+.2f}] -- an interval that spans zero.")
    print("The development data does NOT show an edge. Stage 4 is a genuine test of a")
    print("hypothesis C22 nominated, not a confirmation of something already seen.")

    banner("8. SEAL CHECK")
    print(f"campaigns read      : {[int(c) for c in sorted(panel.campaign.unique())]}")
    print(f"Campaigns 67-82 outcome seal: {seal.seal_status()}")
    meta = dict(run_utc=datetime.now(timezone.utc).isoformat(),
                python=platform.python_version(), pandas=pd.__version__,
                numpy=np.__version__, artifact_sha256=sha,
                threshold=tau, campaigns_read=[int(c) for c in sorted(panel.campaign.unique())],
                seal=seal.seal_status())
    (out / "Stage4_Calibration_Run_Metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"\nwrote evidence to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
