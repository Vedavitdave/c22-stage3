#!/usr/bin/env python3
"""One-command demonstration of C22 Sentinel. Synthetic data only.

    python demo/run_demo.py

Shows, in order: a scored campaign with Green / Amber / Red-transition /
Critical-transition / ABSTAIN accounts; the account queue; transition alerts;
a missing-field refusal; an altered-model refusal; and an identity-review flag
that provably does not move any score.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCT = HERE.parent
sys.path.insert(0, str(PRODUCT))

import make_synthetic                                   # noqa: E402
from sentinel_desk import SentinelProductError, score_campaign  # noqa: E402
from sentinel_desk import engine as E                    # noqa: E402

DATA = HERE / "synthetic_campaign"
TRADES = DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
BROKEN = DATA / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
MARKET = DATA / "M1_XAUUSD_synthetic.csv"
UDATA = DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"
UHIST = DATA / "history"


def rule(t):
    print("\n" + "=" * 76 + f"\n{t}\n" + "=" * 76)


def main() -> int:
    if not TRADES.exists():
        make_synthetic.main()

    rule("1. SCORE THE SYNTHETIC CAMPAIGN")
    r = score_campaign(trades_path=TRADES, market_path=MARKET)
    s = r.summary
    print(f"campaign {s['campaign']} · {s['trades_processed']} trades · "
          f"{s['accounts']} accounts · coverage {100*s['scoring_coverage']:.0f}%")
    print(f"model {r.health['model_version']} · model_sha256 "
          f"{r.health['model_sha256'][:16]}… VERIFIED against the validated value")

    rule("2. THE ACCOUNT QUEUE -- one current row per account, Critical first")
    cols = ["accountId", "risk_band", "risk_score", "risk_change_since_previous_trade",
            "new_alert_transition", "context_flags"]
    q = r.queue[cols].copy()
    q["risk_score"] = q["risk_score"].map(lambda v: "—" if v != v else f"{v:.4f}")
    q["risk_change_since_previous_trade"] = q["risk_change_since_previous_trade"].map(
        lambda v: "—" if v != v else f"{v:+.4f}")
    print(q.to_string(index=False))
    print(f"\n{len(r.events)} trade-level events collapse to {len(r.queue)} account rows.")
    print("ABSTAIN means UNKNOWN, NOT SAFE -- it is never shown as Green.")

    rule("3. TRANSITION ALERTS -- fire on the upward crossing, not on every high-risk trade")
    for _, row in r.events[r.events["new_alert_transition"]].iterrows():
        print(f"  {row['openDateTime']}  {row['accountId']:<18} → {row['risk_band']:<8} "
              f"({row['alert_reason']})")
    print(f"\n{s['new_alert_transitions']} alert(s) across "
          f"{s['unique_accounts_with_a_transition']} unique account(s), from "
          f"{int((r.events['risk_band'].isin(['Red','Critical'])).sum())} high-risk "
          f"trade-level rows. That difference is the whole point of the queue design.")

    rule("4. FAIL CLOSED -- a missing required column")
    try:
        score_campaign(trades_path=BROKEN, market_path=MARKET)
        print("  UNEXPECTED: the broken file was accepted")
        return 1
    except SentinelProductError as e:
        print(f"  REFUSED, as designed:\n    {str(e)[:220]}")

    rule("5. FAIL CLOSED -- an altered model artefact")
    tmp = Path(tempfile.mkdtemp()) / "tampered.json"
    art = json.loads(E.ARTEFACT_PATH.read_text())
    art["model"]["intercept"] = art["model"]["intercept"] + 0.5
    tmp.write_text(json.dumps(art, indent=2))
    real = E.ARTEFACT_PATH
    try:
        backup = Path(tempfile.mkdtemp()) / "real.json"
        shutil.copy2(real, backup)
        shutil.copy2(tmp, real)
        try:
            score_campaign(trades_path=TRADES, market_path=MARKET)
            print("  UNEXPECTED: a tampered model was accepted")
            return 1
        except Exception as e:                                   # noqa: BLE001
            print(f"  REFUSED, as designed:\n    {str(e)[:220]}")
    finally:
        shutil.copy2(backup, real)
    assert E.sha_file(real) == E.VALIDATED_ARTEFACT_FILE_SHA, "artefact not restored"
    print("  frozen artefact restored and re-verified.")

    rule("6. IDENTITY REVIEW -- a flag that provably does not move the score")
    r2 = score_campaign(trades_path=TRADES, market_path=MARKET, user_data_path=UDATA)
    same = r.events["risk_score"].fillna(-1).equals(r2.events["risk_score"].fillna(-1))
    print(f"  identity review flags: {len(r2.identity_review)}")
    if len(r2.identity_review):
        row = r2.identity_review.iloc[0]
        print(f"    {row['person_ref']} · {row['n_account_ids']} account ids · "
              f"{row['status']}")
        print(f"    \"{row['wording'][:150]}…\"")
    print(f"\n  scores identical with and without User Data: {same}")
    if not same:
        print("  UNEXPECTED: identity review changed a score")
        return 1

    rule("7. LIVE SHADOW vs POST-CAMPAIGN EVALUATION -- two modes, one frozen model")
    cutoff = "2026-04-06 12:00:00"
    live = score_campaign(trades_path=TRADES, market_path=MARKET, as_of=cutoff)
    print(f"  as_of cutoff            : {cutoff}")
    print(f"  live shadow  : {live.summary['mode']}")
    print(f"                 {live.summary['trades_processed']} trades visible, "
          f"{live.summary['accounts_currently_critical']} account(s) currently Critical, "
          f"{live.summary['accounts_currently_red']} currently Red")
    print(f"  full replay  : {r.summary['mode']}")
    print(f"                 {r.summary['trades_processed']} trades visible")

    key = ["accountId", "openDateTime", "trade_seq"]
    m = live.events.merge(r.events, on=key, suffixes=("_l", "_f"))
    import numpy as _np
    identical = (len(m) == len(live.events)
                 and bool(_np.allclose(m["risk_score_l"], m["risk_score_f"],
                                       rtol=0, atol=1e-12, equal_nan=True)))
    print(f"\n  every trade visible in both modes scored identically: {identical}")
    if not identical:
        print("  UNEXPECTED: the mode changed a model score")
        return 1

    evl = r.evaluation
    print("\n  post-campaign evaluation -- counted in ACCOUNTS, against the realised-equity "
          "PROXY:")
    print(f"    accounts                     : {evl['accounts']}")
    print(f"    hit the proxy                : {evl['accounts_hitting_proxy']}")
    print(f"    warned BEFORE the proxy      : {evl['warned_before_proxy']}")
    wc = evl["warning_coverage"]
    print(f"    warning coverage             : "
          f"{'—' if wc != wc else f'{100*wc:.0f}%'}")
    print(f"    late alerts                  : {evl['late_alerts']}")
    print(f"    alerted, no proxy hit        : {evl['false_alert_accounts']}")
    print(f"    basis                        : {evl['basis']}")

    rule("8. LIVE MODE WITHHOLDS OUTCOMES -- it does not invent them")
    lr = score_campaign(trades_path=TRADES, market_path=MARKET, as_of=cutoff)
    print(f"  trades still open at the cutoff : {lr.summary['trades_still_open_at_as_of']} "
          f"(every outcome field on them is blanked before anything reads the panel)")
    print(f"  outcome availability            : {lr.summary['outcome_availability']}")
    print(f"  evaluation                      : {lr.evaluation['status']}")
    rvl = lr.review
    print(f"  breach_proxy_hit                : "
          f"{'all unknown' if rvl['breach_proxy_hit'].isna().all() else 'LEAKED'} "
          f"(never False -- 'not yet known' is not 'did not happen')")
    print(f"  flagged_before_proxy            : "
          f"{'all unknown' if rvl['flagged_before_proxy'].isna().all() else 'LEAKED'}")
    print(f"  lowest_realised_equity          : "
          f"{'withheld' if rvl['lowest_realised_equity'].isna().all() else 'LEAKED'}")
    print(f"  still reported, because knowable: peak band, first Red/Critical, trades since "
          f"alert, drivers, context flags")
    if not (rvl["breach_proxy_hit"].isna().all()
            and rvl["flagged_before_proxy"].isna().all()):
        print("  UNEXPECTED: an outcome survived into live mode")
        return 1

    rule("9. PRIOR APPEARANCE -- claimed only as far as the history actually reaches")
    print("  C22 reassigns account ids every campaign, so identity cannot travel on an id;")
    print("  the link is the normalised email. And the VALIDATED returning / first-appearance")
    print(f"  cohort is defined against the COMPLETE observable history: every campaign from")
    print(f"  {E.HISTORY_START_CAMPAIGN} through C-1.\n")

    nohist = score_campaign(trades_path=TRADES, market_path=MARKET, user_data_path=UDATA)
    print(f"  (a) no history at all : {nohist.summary['cohort_identity_status']['status']}")

    partial = score_campaign(trades_path=TRADES, market_path=MARKET,
                             user_data_path=UDATA, user_data_history=UHIST)
    st = partial.summary["cohort_identity_status"]
    miss = st["missing_campaigns"]
    print(f"\n  (b) campaign 99 with campaigns {st['supplied_campaigns']} supplied:")
    print(f"      status              : {st['status']}")
    print(f"      missing             : {len(miss)} campaign(s) "
          f"({miss[0]}-{miss[-1]} minus the supplied ones)")
    print(f"      validated cohort    : "
          f"{'available' if st['validated_cohort_available'] else 'WITHHELD'}")
    for name in (E.COHORT_SEEN_IN_PARTIAL, E.COHORT_UNKNOWN_PARTIAL):
        row = partial.cohorts[partial.cohorts["cohort"] == name]
        if len(row):
            print(f"      {name:<45}: {int(row['accounts'].iloc[0])} account(s)")
    print("      -> absence from a partial window is NOT a first appearance. If a")
    print("         participant traded in one of the missing campaigns, that label is false.")

    comp = DATA / "complete_history_campaign_35"
    full = score_campaign(
        trades_path=comp / "Campaign 35 Data 09 Mar 2026 XAUUSD only (1D).csv",
        market_path=MARKET,
        user_data_path=comp / "Campaign 35 Data 09 Mar 2026 Traders only (1D).csv",
        user_data_history=comp / "history")
    st2 = full.summary["cohort_identity_status"]
    print(f"\n  (c) campaign 35 with campaigns {st2['supplied_campaigns']} supplied "
          f"-- a COMPLETE window:")
    print(f"      status              : {st2['status']}")
    print(f"      validated cohort    : "
          f"{'available' if st2['validated_cohort_available'] else 'WITHHELD'}")
    for name in (E.COHORT_RETURNING, E.COHORT_FIRST):
        row = full.cohorts[full.cohorts["cohort"] == name]
        if len(row):
            print(f"      {name:<45}: {int(row['accounts'].iloc[0])} account(s)")
    print("      -> trader00 and trader02 appeared in 33 and 34 under account ids that no")
    print("         longer exist; the email is what recognised them.")
    if st2["validated_cohort_available"] is not True or st["validated_cohort_available"]:
        print("  UNEXPECTED: the completeness rule did not behave as described")
        return 1

    same = partial.events["risk_score"].fillna(-1).equals(nohist.events["risk_score"].fillna(-1))
    print(f"\n  scores identical with and without the identity history: {same}")
    if not same:
        print("  UNEXPECTED: identity changed a score")
        return 1

    rule("DEMONSTRATION COMPLETE")
    print("Every account id above uses the synthetic SYNTH- prefix and every email uses an "
          "RFC 2606 documentation domain.\nNo real user or trading record appears anywhere "
          "in this demo.\n\nOpen the dashboard with:  ./run_dashboard.sh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
