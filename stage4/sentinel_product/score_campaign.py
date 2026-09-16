#!/usr/bin/env python3
"""C22 Sentinel — command-line runner. Calls the SAME engine as the API and dashboard.

    python score_campaign.py \
        --trades /path/to/campaign_trades.xlsx \
        --market /path/to/M1.csv \
        --as-of "2026-09-16 14:00:00" \
        --output-dir /path/to/output

`--user-data` is optional and is used for identity review only; Sentinel scoring never
requires it. Write outputs OUTSIDE the repository: real account-keyed results must not be
committed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from sentinel_desk import SentinelProductError, score_campaign   # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Score one C22 campaign with frozen Sentinel.")
    ap.add_argument("--trades", required=True)
    ap.add_argument("--market", required=True)
    ap.add_argument("--user-data", default=None,
                    help="OPTIONAL, identity review and cohort labelling only. Not required "
                         "for scoring. Must be the SAME campaign as --trades.")
    ap.add_argument("--user-data-history", default=None, nargs="*",
                    help="OPTIONAL: a folder, or one User Data file per EARLIER campaign. "
                         "Required for the returning / first-appearance cohort; without it "
                         "that cohort is reported unavailable, never guessed.")
    ap.add_argument("--as-of", default=None,
                    help='LIVE SHADOW cutoff, e.g. "2026-09-16 14:00:00". Trades opened '
                         'after it are dropped AND outcome fields are blanked on any trade '
                         'not closed by it, so no future outcome can be read. Outcome-based '
                         'results are withheld, not zeroed. Omit for post-campaign '
                         'evaluation over the full file.')
    ap.add_argument("--output-dir", required=True,
                    help="Write OUTSIDE the repository. Real outputs are never committed.")
    a = ap.parse_args(argv)

    try:
        hist = a.user_data_history
        if isinstance(hist, list):
            hist = (hist[0] if len(hist) == 1 else hist) if hist else None
        r = score_campaign(trades_path=a.trades, market_path=a.market,
                           user_data_path=a.user_data, as_of=a.as_of,
                           user_data_history=hist)
    except SentinelProductError as e:
        print(f"\nREFUSED -- Sentinel did not score this input.\n\n  {e}\n")
        print("No partial scores were produced. Fix the input and run again.")
        return 2

    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    r.events.to_csv(out / "sentinel_event_scores.csv", index=False)
    r.queue.to_csv(out / "sentinel_account_queue.csv", index=False)
    r.review.to_csv(out / "sentinel_account_review.csv", index=False)
    (out / "sentinel_campaign_summary.json").write_text(
        json.dumps(r.summary, indent=2, default=str), encoding="utf-8")
    (out / "sentinel_audit_record.json").write_text(
        json.dumps(r.audit, indent=2, default=str), encoding="utf-8")
    if len(r.identity_review):
        r.identity_review.to_csv(out / "sentinel_identity_review.csv", index=False)

    s = r.summary
    print(f"\nC22 SENTINEL -- campaign {s['campaign']}  ({s['as_of']})")
    print(f"  trades processed        : {s['trades_processed']:,}")
    print(f"  accounts                : {s['accounts']:,}")
    print(f"  scoring coverage        : {100*s['scoring_coverage']:.1f}%")
    print(f"  accounts Critical       : {s['accounts_currently_critical']}")
    print(f"  accounts Red            : {s['accounts_currently_red']}")
    print(f"  accounts ABSTAIN        : {s['accounts_abstained']}  (unknown, not safe)")
    print(f"  new alert transitions   : {s['new_alert_transitions']} "
          f"across {s['unique_accounts_with_a_transition']} unique account(s)")
    print(f"  identity review flags   : {s['identity_review_flags']} "
          f"(pending C22 policy interpretation)")
    print(f"  outcome availability    : {s['outcome_availability']}")
    if s["as_of"] != "full file":
        print(f"  trades still open at as_of: {s['trades_still_open_at_as_of']} "
              f"(their outcome fields are blanked, never zeroed)")
    print(f"  cohort identity         : {s['cohort_identity_status']['status']}")
    print(f"\n  model {r.health['model_version']} / {r.health['product_version']}")
    print(f"  model_sha256 {r.health['model_sha256'][:16]}...  VERIFIED")
    print(f"  score is a RANKING, not a probability; target is the realised-equity PROXY")
    print(f"\n  written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
