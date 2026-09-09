#!/usr/bin/env python3
"""Score the risk-desk breach-risk prototype on development data and check tier order.

    python run_prototype.py --trades-dir "<User Trades>" \
        --market-file "<M1 ...csv>" --artifact ../model/stage4_model_artifact.json \
        --out-dir ../evidence

Development data only (campaigns 33-66). The sealed loader cannot reach 67-82.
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
sys.path.insert(0, str(HERE.parents[1] / "code"))          # frozen Stage 3 package

import breach_score as bs            # noqa: E402
import artifact as art_mod           # noqa: E402
import market as mkt                 # noqa: E402
import s4loader                      # noqa: E402
import seal                          # noqa: E402
from features import build_entry_features  # noqa: E402
from s4config import ALLOWED_CURRENT_COLS  # noqa: E402

import model as s3model              # noqa: E402  (frozen Stage 3 habit reconstruction)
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
                         "score file; omitted by default because those rows carry real "
                         "client account ids and must not enter version control")
    a = ap.parse_args(argv)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    banner("C22 STAGE 4 -- RISK-DESK BREACH-RISK PROTOTYPE (development data only)")
    print(f"run started (UTC): {datetime.now(timezone.utc).isoformat()}")
    print(f"Campaigns 67-82 seal: {seal.seal_status()}")
    art = art_mod.load(a.artifact)

    panel = s4loader.load_development(a.trades_dir)
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)

    banner("1. HABIT GEOMETRY from the frozen Stage 3 reconstruction")
    print("Reusing the audited Stage 3 predictor rather than rebuilding it: the same")
    print("shrunken stop/target habits, estimated only from trades that had already")
    print("CLOSED before the trade being scored opened.")
    hist = s3model.build_history(panel)
    cohort = s3model.fit_cohort(hist[hist.campaign <= 52])
    geom = s3model.predict_all(hist[S3_COLS], hist, cohort, mmap=None)
    print(f"geometry_source: {geom.geometry_source.value_counts().to_dict()}")

    market_state = None
    if a.market_file:
        bars = mkt.bar_features(mkt.load_m1(a.market_file))
        market_state = mkt.attach(panel, bars, vol_cut=art["market_vol_cut"])

    banner("2. FREEZE THE DECLARED CONSTANTS")
    const = bs.fit_constants(feats, geom, market_state, art["market_vol_cut"],
                             art["size_ratio_threshold"])
    print(json.dumps({k: v for k, v in const.items() if k != "points"}, indent=2, default=str))
    (out.parent / "prototype" / "breach_score_constants.json").write_text(
        json.dumps(const, indent=2, default=str))

    banner("3. SCORE EVERY DEVELOPMENT TRADE")
    scored = bs.score(feats, geom, market_state, const)
    print(scored.tier.value_counts().reindex(
        ["ABSTAIN", "NORMAL", "ELEVATED", "HIGH", "CRITICAL"]).fillna(0).astype(int).to_string())
    print(f"\nconfidence: {scored.confidence.value_counts().to_dict()}")

    banner("4. TIER ORDER CHECK against the realised-equity breach PROXY")
    print("The proxy is NOT the platform's breach event. It sees only realised")
    print("close-to-close equity, so an intraday dip that recovered is invisible, and")
    print("accounts that breach stop trading, truncating the panel. It is used here")
    print("only to check that the declared tiers come out in the right order, and it")
    print("fitted none of the weights.\n")
    label = bs.breach_proxy_label(panel)
    tbl = pd.DataFrame({"tier": scored.tier, "breach_proxy": label.to_numpy(),
                        "points": scored.breach_risk_points})
    summ = tbl.groupby("tier").agg(n=("breach_proxy", "size"),
                                   proxy_breach_rate=("breach_proxy", "mean"),
                                   mean_points=("points", "mean"))
    summ = summ.reindex(["ABSTAIN", "NORMAL", "ELEVATED", "HIGH", "CRITICAL"]).dropna()
    summ["proxy_breach_rate"] = (100 * summ["proxy_breach_rate"]).round(2)
    print(summ.to_string(float_format=lambda x: f"{x:,.2f}"))
    ordered = summ.drop(index=["ABSTAIN"], errors="ignore")["proxy_breach_rate"]
    mono = bool((ordered.diff().dropna() >= 0).all())
    print(f"\ntiers monotone in the proxy breach rate: {mono}")
    print("A monotone ordering means the declared weights rank risk sensibly. It is")
    print("NOT a calibration and NOT a validation, and the tier is never reported as")
    print("a probability.")
    summ.to_csv(out / "Stage4_Prototype_TierOrder.csv")

    banner("5. WORKED ALERTS -- what the desk would actually see")
    # Account ids are MASKED in this printed evidence: the alerts illustrate the format a
    # desk would see, not which client it was. The unmasked scores go only to
    # --full-scores-path, outside version control.
    import hashlib
    def mask(acct):
        return "ACCT-" + hashlib.sha256(str(acct).encode()).hexdigest()[:8].upper()

    hot = scored[scored.tier.isin(["CRITICAL", "HIGH"])].head(5)
    for ix in hot.index:
        r = scored.loc[ix]
        print(f"  account {mask(panel.at[ix,'accountId'])}  "
              f"campaign {panel.at[ix,'campaign']}  {panel.at[ix,'openDateTime']}")
        print(f"    tier {r.tier} ({int(r.breach_risk_points)} pts)  confidence {r.confidence}"
              f"  support {int(r.supporting_history_trades)} closed trades")
        print(f"    reasons: {r.reason_codes}")
        print(f"    action : {r.recommended_action}")

    # Identifier-free aggregate for the repository. The per-trade file is keyed by
    # real client account ids, so it is written only on explicit request and only
    # to a path outside version control.
    agg = (pd.DataFrame({"campaign": panel["campaign"].to_numpy(),
                         "tier": scored["tier"].to_numpy(),
                         "confidence": scored["confidence"].to_numpy()})
           .groupby(["campaign", "tier", "confidence"]).size()
           .rename("n_trades").reset_index())
    agg.to_csv(out / "Stage4_Prototype_TierCounts_ByCampaign.csv", index=False)
    print(f"\nidentifier-free tier counts written ({len(agg):,} rows).")
    if a.full_scores_path:
        cols = ["tier", "breach_risk_points", "reason_codes", "confidence", "abstain",
                "supporting_history_trades", "supporting_history_stops_account",
                "geometry_source", "recommended_action"]
        outp = panel[["accountId", "campaign", "openDateTime"]].join(scored[cols])
        Path(a.full_scores_path).parent.mkdir(parents=True, exist_ok=True)
        outp.to_csv(a.full_scores_path, index=False)
        print(f"account-keyed scores written to {a.full_scores_path} "
              f"({len(outp):,} rows). This file must stay in the private environment "
              f"and must never be committed.")

    banner("6. SEAL CHECK")
    print(f"Campaigns 67-82 outcome seal: {seal.seal_status()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
