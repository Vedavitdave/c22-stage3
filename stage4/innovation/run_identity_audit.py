#!/usr/bin/env python3
"""Phase 1 -- identity and join audit, campaigns 33-66. No raw email leaves this script.

Everything reported here is an aggregate or a count. The raw EMAIL column is read,
normalized, hashed and discarded inside `identity.load_user_data`; this script never
sees an address.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))

import compliance as CMP                  # noqa: E402
import identity as I                      # noqa: E402
import sprint_features as sf              # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--user-data-dir", required=True)
    ap.add_argument("--out-dir", default="stage4/innovation/evidence")
    ap.add_argument("--tag", default="v3",
                    help="version suffix; the flawed xlsx-only run is preserved untagged")
    a = ap.parse_args()

    panel = sf.load_dev_panel(a.trades_dir)
    ud_raw = I.load_user_data(a.user_data_dir)
    print(f"[scope] User Data campaigns {int(ud_raw.campaign.min())}-{int(ud_raw.campaign.max())}, "
          f"{len(ud_raw):,} identity rows")

    # ---- identity-table quality, before the join ----------------------------------
    dup_keys = ud_raw.duplicated(subset=["campaign", "accountId"], keep=False)
    dup_groups = (ud_raw[dup_keys].groupby(["campaign", "accountId"])["person_id"]
                  .nunique(dropna=False)) if dup_keys.any() else pd.Series(dtype=int)
    acct_multi_person = int((dup_groups > 1).sum()) if len(dup_groups) else 0

    ok = ud_raw[ud_raw["email_ok"]]
    email_multi_acct = (ok.groupby(["campaign", "person_id"])["accountId"].nunique()
                        .pipe(lambda s: s[s > 1]))

    joined = I.attach_person_id(panel, ud_raw)
    assert int(joined["campaign"].max()) == 66

    rows = []
    for c in sorted(panel["campaign"].unique()):
        tp = panel[panel["campaign"] == c]
        ud = ud_raw[ud_raw["campaign"] == c]
        j = joined[joined["campaign"] == c]
        traders = tp["accountId"].nunique()
        matched_accts = j.loc[j["person_matched"], "accountId"].nunique()
        rows.append(dict(
            campaign=int(c),
            trade_rows=int(len(tp)),
            trade_accounts=int(traders),
            user_data_rows=int(len(ud)),
            user_data_accounts=int(ud["accountId"].nunique()) if len(ud) else 0,
            has_user_data_file=bool(len(ud)),
            matched_accounts=int(matched_accts),
            account_match_rate=round(matched_accts / traders, 4) if traders else None,
            trade_row_match_rate=round(float(j["person_matched"].mean()), 4) if len(j) else None,
            malformed_or_missing_emails=int((~ud["email_ok"]).sum()) if len(ud) else 0,
            duplicate_campaign_account_keys=int(
                ud.duplicated(subset=["campaign", "accountId"], keep=False).sum()) if len(ud) else 0,
            emails_on_multiple_accounts_this_campaign=int(
                (ok[ok.campaign == c].groupby("person_id")["accountId"].nunique() > 1).sum())
            if len(ok[ok.campaign == c]) else 0,
        ))
    per_campaign = pd.DataFrame(rows)

    # ---- persistence ---------------------------------------------------------------
    real = joined[joined["person_matched"]]
    camps_per_person = real.groupby("person_id")["campaign"].nunique()
    dist = camps_per_person.value_counts().sort_index()

    # a person who traded in >1 campaign, under DIFFERENT account ids -- the direct
    # confirmation of C22's statement, computed on trades rather than on the roster
    acct_per_person = real.groupby("person_id")["accountId"].nunique()
    both = pd.DataFrame({"campaigns": camps_per_person, "accounts": acct_per_person})
    multi = both[both.campaigns > 1]

    covered = per_campaign[per_campaign.has_user_data_file]
    summary = dict(
        max_campaign_loaded=int(panel["campaign"].max()),
        campaigns_total=int(panel["campaign"].nunique()),
        campaigns_with_user_data=int(covered.shape[0]),
        campaigns_without_user_data=[int(c) for c in
                                     per_campaign.loc[~per_campaign.has_user_data_file, "campaign"]],
        trade_rows_total=int(len(panel)),
        trade_rows_matched=int(joined["person_matched"].sum()),
        trade_row_match_rate_overall=round(float(joined["person_matched"].mean()), 4),
        trade_row_match_rate_where_a_file_exists=round(
            float(joined.loc[joined.campaign.isin(covered.campaign), "person_matched"].mean()), 4),
        distinct_campaign_accounts=int(joined["account_key"].nunique()),
        distinct_persons_confirmed=int(real["person_id"].nunique()),
        distinct_unmatched_singletons=int(joined.loc[~joined["person_matched"], "person_id"].nunique()),
        identity_rows=int(len(ud_raw)),
        identity_rows_with_malformed_or_missing_email=int((~ud_raw["email_ok"]).sum()),
        duplicate_campaign_account_keys=int(dup_keys.sum()),
        campaign_account_keys_mapping_to_more_than_one_person=acct_multi_person,
        persons_on_more_than_one_account_within_a_campaign=int(len(email_multi_acct)),
        max_accounts_one_person_held_in_one_campaign=int(email_multi_acct.max())
        if len(email_multi_acct) else 1,
        persons_in_more_than_one_campaign=int((camps_per_person > 1).sum()),
        persons_in_exactly_one_campaign=int((camps_per_person == 1).sum()),
        campaigns_per_person_distribution={int(k): int(v) for k, v in dist.items()},
        median_campaigns_per_person=float(camps_per_person.median()),
        persons_in_multiple_campaigns_who_used_more_than_one_account_id=int((multi.accounts > 1).sum()),
        persons_in_multiple_campaigns_total=int(len(multi)),
    )

    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    # --- compliance: deterministic, and kept out of every model ----------------------
    per_person = CMP.detect(ud_raw)
    flagged = CMP.flag_accounts(ud_raw, per_person)
    summary["compliance"] = CMP.summarise(per_person, flagged, ud_raw)
    summary["source_format_counts"] = {k: int(v) for k, v in
                                       ud_raw["source_format"].value_counts().items()}
    summary["user_data_files_resolved"] = int(ud_raw["campaign"].nunique())
    summary["rejected_header_rows"] = int(ud_raw.attrs.get("rejected_header_rows", 0))
    summary["nonconforming_account_ids"] = int(ud_raw.attrs.get("nonconforming_account_ids", 0))
    # identifier-free: counts per campaign only, no person_id and no account id
    (per_person.groupby("campaign")
     .agg(people=("person_id", "nunique"),
          people_in_breach=("multiple_account_compliance_breach", "sum"),
          max_linked_accounts=("linked_account_count", "max"))
     .to_csv(out / f"Compliance_MultipleAccounts_PerCampaign_{a.tag}.csv"))

    tag = a.tag
    per_campaign.to_csv(out / f"Identity_Audit_PerCampaign_{tag}.csv", index=False)
    (out / f"Identity_Audit_Facts_{tag}.json").write_text(json.dumps(summary, indent=2))
    pd.Series(summary["campaigns_per_person_distribution"]).rename("persons").to_csv(
        out / f"Identity_Audit_CampaignsPerPerson_{tag}.csv", index_label="campaigns")

    for k, v in summary.items():
        if k == "compliance":
            continue
        print(f"{k:<62} {v}")
    print("\n--- compliance (deterministic, isolated from every model) ---")
    for k, v in summary["compliance"].items():
        print(f"{k:<62} {v}")
    print("\nper-campaign table written; first 6 rows:")
    print(per_campaign.head(6).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
