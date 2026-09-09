#!/usr/bin/env python3
"""Stage 4 bounded candidate comparison and secondary readouts. DEVELOPMENT ONLY.

    python run_development.py --trades-dir "<User Trades>" \
        --market-file "<M1 ...csv>" --artifact ../model/stage4_model_artifact.json \
        --out-dir ../evidence

Compares exactly three pre-declared candidates on campaigns 33-66 using the
same walk-forward machinery that will run on the holdout, and prints the
pre-declared secondary readouts. The primary candidate is fixed in
`strategy.PRIMARY_CANDIDATE` and does not change on the strength of anything
printed here.
"""
from __future__ import annotations

import argparse
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import artifact as art_mod           # noqa: E402
import market as mkt                 # noqa: E402
import s4loader                      # noqa: E402
import seal                          # noqa: E402
import strategy                      # noqa: E402
import walkforward as wf             # noqa: E402
from features import build_entry_features  # noqa: E402
from s4config import ALLOWED_CURRENT_COLS  # noqa: E402
from validate import (aggregate_per_lot, cluster_boot_statistic, dose_response,
                      make_stat_winsorised, stat_aggregate_per_lot,
                      stat_mean_per_lot)   # noqa: E402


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

    banner("C22 STAGE 4 -- DEVELOPMENT CANDIDATE COMPARISON (campaigns 33-66 only)")
    print(f"run started (UTC)   : {datetime.now(timezone.utc).isoformat()}")
    print(f"python {platform.python_version()}  pandas {pd.__version__}  numpy {np.__version__}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    art = art_mod.load(a.artifact)
    print(f"artifact sha256     : {art['artifact_sha256']}")
    print(f"locked threshold    : size_ratio > {art['size_ratio_threshold']}")
    print("DISCLOSURE: campaigns 53-66 were opened once in Stage 3. Everything below")
    print("is development evidence. None of it is a validation.")

    panel = s4loader.load_development(a.trades_dir)
    bars = mkt.bar_features(mkt.load_m1(a.market_file)) if a.market_file else None
    campaigns = sorted(int(c) for c in panel.campaign.unique())

    banner("1. WALK-FORWARD ACROSS DEVELOPMENT CAMPAIGNS")
    print("Each campaign is scored using only campaigns at or below it -- the same")
    print("machinery that will run on 67-82, exercised where mistakes are still free.")
    scored = wf.run_walk_forward(panel, campaigns, art, bars=bars)
    print(f"scored {len(scored):,} trades across {len(campaigns)} campaigns")

    # Equivalence check: the primary rule reads only same-campaign history, so a
    # single full-panel pass must give the identical selection. A difference
    # would mean cross-campaign information is leaking into the features.
    feats_full = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    full_mask = strategy.gate_mask(feats_full, art["size_ratio_threshold"]).to_numpy()
    wf_mask = scored.sort_index()["sel_P4_GATE"].to_numpy()
    same = int((full_mask == wf_mask).sum())
    print(f"walk-forward vs single-pass selection agreement: {same:,}/{len(full_mask):,}"
          f"  {'IDENTICAL' if same == len(full_mask) else '*** MISMATCH ***'}")
    if same != len(full_mask):
        raise SystemExit("FATAL: walk-forward and single-pass selections differ")

    banner("2. THE THREE PRE-DECLARED CANDIDATES")
    rows = []
    for cand in strategy.CANDIDATES:
        res = wf.evaluate(scored, cand, campaigns, n_boot=a.n_boot, confirmatory=False)
        marker = "  <-- PRIMARY (fixed in advance)" if cand == strategy.PRIMARY_CANDIDATE else ""
        print(wf.format_result(res) + marker)
        rows.append({k: v for k, v in res.items() if k != "per_campaign"})
    pd.DataFrame(rows).to_csv(out / "Stage4_Development_Candidates.csv", index=False)
    print("\nThe primary is P4_GATE regardless of the ordering above. A candidate that")
    print("looks better on development data has not earned confirmatory status; it has")
    print("only demonstrated that development data can be fitted.")

    banner("3. PRE-DECLARED SECONDARY READOUTS (development values)")
    sel = scored[scored["sel_P4_GATE"].astype(bool)]
    for name, fn in [
        ("primary   equal-weighted mean per-lot", stat_mean_per_lot),
        ("secondary aggregate sum(rP)/sum(amount)", stat_aggregate_per_lot),
        ("secondary winsorised at frozen 1/99 cuts",
         make_stat_winsorised(art["winsor_cut_low"], art["winsor_cut_high"])),
    ]:
        th, lo, hi, boot = cluster_boot_statistic(sel, fn, n_boot=a.n_boot)
        se = float(np.std(boot, ddof=1)) if boot.size else float("nan")
        print(f"  {name:42s} {th:+8.2f}/lot  95% CI [{lo:+8.2f}, {hi:+8.2f}]  SE {se:6.2f}")
    print(f"  frozen winsor cuts: [{art['winsor_cut_low']:,.1f}, {art['winsor_cut_high']:,.1f}]")

    banner("4. DOSE-RESPONSE ACROSS THE PRE-DECLARED ESCALATION BANDS")
    print("Does fade value rise with how far the trader escalated? Bands come from")
    print("the pre-declared threshold grid.\n")
    dr = dose_response(panel, feats_full, art["dose_response_edges"])
    print(dr.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
    dr.to_csv(out / "Stage4_Development_DoseResponse.csv", index=False)
    print("\nCAUTION: seven thresholds were inspected on this data. A nominal p near")
    print("0.05 in any single band does not survive even a crude correction for that,")
    print("and campaigns 53-66 were already opened in Stage 3. Treat the shape as a")
    print("hypothesis for the holdout, never as evidence.")

    banner("5. SEAL CHECK")
    print(f"campaigns read : {campaigns}")
    print(f"Campaigns 67-82 outcome seal: {seal.seal_status()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
