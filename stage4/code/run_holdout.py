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
from features import build_entry_features, eligibility_audit   # noqa: E402
from s4config import ALLOWED_CURRENT_COLS, HOLDOUT_CAMPAIGNS   # noqa: E402
from validate import (cluster_boot_statistic, dose_response, make_stat_winsorised,
                      stat_aggregate_per_lot, stat_mean_per_lot)   # noqa: E402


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

    banner("C22 STAGE 4 -- LOCKED ONE-LOOK WALK-FORWARD, CAMPAIGNS 67-82")
    print(f"run started (UTC): {datetime.now(timezone.utc).isoformat()}")
    print(f"python {platform.python_version()}  pandas {pd.__version__}  numpy {np.__version__}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    if not seal.holdout_authorized():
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
    print(f"estimand        : {art['estimand']}, hurdle {art['hurdle_per_lot']}")
    print(f"materiality     : ${art['materiality_floor_per_lot']}/lot")
    print(f"campaign signs  : >= {art['campaign_sign_min']} of {len(HOLDOUT_CAMPAIGNS)}")
    print(f"family size     : {art['confirmatory_family_size']} (one confirmatory test; "
          f"Holm at family size 1 is an uncorrected alpha = {art['alpha']})")

    banner("1. LOAD -- campaigns 33-82, sealed loader, authorisation verified")
    panel = s4loader.load_upto(a.trades_dir, max_campaign=82)
    print(f"rows {len(panel):,} | campaigns {panel.campaign.min()}-{panel.campaign.max()} "
          f"| accounts {panel.accountId.nunique()}")
    hold = panel[panel.campaign.isin(HOLDOUT_CAMPAIGNS)]
    present = sorted(int(c) for c in hold.campaign.unique())
    if present != HOLDOUT_CAMPAIGNS:
        raise SystemExit(f"HOLDOUT SCOPE ERROR: campaigns {present} != {HOLDOUT_CAMPAIGNS}")
    print(f"holdout rows {len(hold):,} across {len(present)} campaigns, "
          f"{hold.accountId.nunique()} accounts")

    bars = mkt.bar_features(mkt.load_m1(a.market_file)) if a.market_file else None

    banner("2. WALK FORWARD -- campaign 67 first, each step seeing only what preceded it")
    scored = wf.run_walk_forward(panel, HOLDOUT_CAMPAIGNS, art, bars=bars)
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
    res = wf.evaluate(scored, "P4_GATE", HOLDOUT_CAMPAIGNS, n_boot=a.n_boot,
                      confirmatory=True)
    print(wf.format_result(res))
    if res["n_selected"]:
        print("\n  per-campaign:")
        print(res["per_campaign"].to_string(index=False,
                                            float_format=lambda x: f"{x:,.2f}"))
        res["per_campaign"].to_csv(out / "Stage4_Holdout_PerCampaign.csv", index=False)

    banner("5. PRE-DECLARED SECONDARY READOUTS (cannot change the primary verdict)")
    sel = scored[scored["sel_P4_GATE"].astype(bool)]
    sec = []
    if len(sel):
        for name, fn in [
            ("aggregate sum(rP)/sum(amount)", stat_aggregate_per_lot),
            ("winsorised at frozen dev 1/99 cuts",
             make_stat_winsorised(art["winsor_cut_low"], art["winsor_cut_high"])),
        ]:
            th, lo, hi, boot = cluster_boot_statistic(sel, fn, n_boot=a.n_boot)
            print(f"  {name:38s} {th:+8.2f}/lot  95% CI [{lo:+8.2f}, {hi:+8.2f}]")
            sec.append(dict(readout=name, value=th, ci_low=lo, ci_high=hi))
        print("\n  dose-response across the pre-declared escalation bands:")
        dr = dose_response(hold, build_entry_features(hold[ALLOWED_CURRENT_COLS], panel),
                           art["dose_response_edges"])
        print(dr.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
        dr.to_csv(out / "Stage4_Holdout_DoseResponse.csv", index=False)

    banner("6. EXPLORATORY CANDIDATES (never confirmatory)")
    for cand in ["P4_SCORE", "P4_COMBO"]:
        print(wf.format_result(wf.evaluate(scored, cand, HOLDOUT_CAMPAIGNS,
                                           n_boot=a.n_boot, confirmatory=False)))

    banner("7. RESULT RECORD")
    record = {k: v for k, v in res.items() if k != "per_campaign"}
    record.update(run_utc=datetime.now(timezone.utc).isoformat(),
                  artifact_sha256=art["artifact_sha256"],
                  python=platform.python_version(), pandas=pd.__version__,
                  numpy=np.__version__, secondary=sec, coverage_report=rep,
                  eligibility_audit=audit, seal="AUTHORIZED OPEN")
    (out / "Stage4_Holdout_Result.json").write_text(json.dumps(record, indent=2, default=str))
    print(json.dumps({k: record[k] for k in
                      ["candidate", "n_selected", "coverage_all", "accounts",
                       "effect_per_lot", "ci_low", "ci_high", "p_value",
                       "campaigns_positive", "verdict"]}, indent=2, default=str))
    print("\nA null here is a null AT THIS DESIGN'S POWER. Report it as a failure to")
    print("validate, never as proof that no edge exists.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
