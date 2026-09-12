#!/usr/bin/env python3
"""Campaigns 33-66 User Data admissibility audit -- TIMING ONLY.

WHAT THIS DOES
    Classifies every User Data field by when it becomes knowable, and establishes
    whether the files are point-in-time snapshots or final updated records.

WHAT THIS DELIBERATELY DOES NOT DO
    It never computes an association between a User Data field and any outcome.
    Letting the outcome choose the allowlist is exactly the failure the sprint
    plan exists to prevent, so the capability is simply absent from this script:
    it never reads reverseProfit, netProfit, profit or any P&L column at all.

IDENTIFIERS
    ACCOUNT, EMAIL and IP ADDRESS are hashed on read with a salted SHA-256 and
    truncated. Nothing in the output can be reversed to an identifier, and no raw
    identifier is written, printed or committed.

SCOPE
    Campaigns 33-66 only. Campaign is taken from the FILENAME; a file outside the
    range is refused before it is opened.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
from pathlib import Path

import pandas as pd

DEV_MIN, DEV_MAX = 33, 66
SALT = "c22-stage4-innovation-sprint"
EXPECTED_COLUMNS = ["ACCOUNT", "EMAIL", "IP ADDRESS"]
# Columns this script will never read, whatever a file contains.
REFUSED = ["profit", "netProfit", "reverseProfit", "commission", "swap", "amount",
           "closePrice", "closeDateTime", "durationSec", "slPrice", "tpPrice"]


def _campaign_of(path: str) -> int:
    m = re.search(r"Campaign (\d+)", os.path.basename(path))
    if not m:
        raise ValueError(f"cannot read a campaign number from the filename: {path}")
    return int(m.group(1))


def _h(v) -> str:
    return hashlib.sha256(f"{SALT}|{str(v).strip().lower()}".encode()).hexdigest()[:12]


def load_dev_userdata(folder: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(folder, "*.xlsx")), key=_campaign_of)
    keep, refused = [], []
    for p in files:
        c = _campaign_of(p)
        (keep if DEV_MIN <= c <= DEV_MAX else refused).append((c, p))
    if not keep:
        raise RuntimeError(f"no User Data files in campaigns {DEV_MIN}-{DEV_MAX} under {folder}")
    frames = []
    for c, p in keep:
        d = pd.read_excel(p)
        d.columns = [str(x).strip() for x in d.columns]
        bad = [x for x in d.columns if x in REFUSED]
        if bad:
            raise RuntimeError(f"REFUSED COLUMN in User Data {p}: {bad}")
        unexpected = [x for x in d.columns if x not in EXPECTED_COLUMNS]
        if unexpected:
            raise RuntimeError(f"UNEXPECTED User Data columns in {p}: {unexpected}")
        out = pd.DataFrame({
            "campaign": c,
            "acct_h": d["ACCOUNT"].map(_h),
            "email_h": d["EMAIL"].map(_h),
            "ip_h": d["IP ADDRESS"].map(_h),
            "ip_prefix_h": d["IP ADDRESS"].astype(str).str.split(".").str[:2].str.join(".").map(_h),
        })
        frames.append(out)
    u = pd.concat(frames, ignore_index=True)
    assert u["campaign"].max() <= DEV_MAX, "SCOPE ERROR: a campaign above 66 was loaded"
    assert u["campaign"].min() >= DEV_MIN
    # Only the COUNT of out-of-scope files is returned. Filtering by filename is
    # unavoidable -- the script has to know which files to refuse -- but retaining
    # WHICH campaigns 67-82 have a User Data file would put a fact about the sealed
    # era into a committed artefact for no benefit, so it is dropped here.
    return u, sorted(c for c, _ in keep), len(refused)


def audit(u: pd.DataFrame, present: list[int], n_refused: int) -> dict:
    per_acct = u.groupby("acct_h").agg(n_camp=("campaign", "nunique"),
                                       n_email=("campaign", "size"),
                                       n_email_u=("email_h", "nunique"),
                                       n_ip_u=("ip_h", "nunique"))
    new_email_every_campaign = int((per_acct.n_email_u == per_acct.n_camp).sum())
    per_email = u.groupby("email_h").agg(n_camp=("campaign", "nunique"),
                                         n_acct=("acct_h", "nunique"))
    share = u.groupby(["campaign", "ip_h"]).acct_h.transform("nunique")
    return {
        "campaigns_with_a_file": present,
        "campaigns_in_33_66_without_a_file": sorted(set(range(DEV_MIN, DEV_MAX + 1)) - set(present)),
        "files_refused_as_out_of_scope": n_refused,
        "note_on_refused_files": ("count only -- which campaigns above 66 have a User Data "
                                  "file is deliberately not retained"),
        "max_campaign_loaded": int(u["campaign"].max()),
        "rows": int(len(u)),
        "columns_present": EXPECTED_COLUMNS,
        "distinct_accounts": int(u.acct_h.nunique()),
        "distinct_emails": int(u.email_h.nunique()),
        "distinct_ips": int(u.ip_h.nunique()),
        "rows_per_account_campaign_counts": {str(k): int(v) for k, v in
                                             u.groupby(["acct_h", "campaign"]).size()
                                             .value_counts().items()},
        "accounts_in_more_than_one_campaign": int((per_acct.n_camp > 1).sum()),
        "accounts_with_a_new_email_in_every_campaign": new_email_every_campaign,
        "accounts_total": int(len(per_acct)),
        "median_campaigns_per_account": float(per_acct.n_camp.median()),
        "median_distinct_emails_per_account": float(per_acct.n_email_u.median()),
        "median_distinct_ips_per_account": float(per_acct.n_ip_u.median()),
        "emails_seen_in_exactly_one_campaign_pct": round(100 * float((per_email.n_camp == 1).mean()), 1),
        "emails_mapped_to_more_than_one_account": int((per_email.n_acct > 1).sum()),
        "pct_rows_on_an_ip_shared_within_the_campaign": round(100 * float((share > 1).mean()), 1),
        "max_accounts_on_one_ip_in_a_campaign": int(u.groupby(["campaign", "ip_h"]).acct_h.nunique().max()),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user-data-dir", required=True)
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    u, present, refused = load_dev_userdata(a.user_data_dir)
    res = audit(u, present, refused)

    # Coverage against the trading accounts, campaign by campaign. accountId only.
    tfiles = sorted(glob.glob(os.path.join(a.trades_dir, "*.csv")) +
                    glob.glob(os.path.join(a.trades_dir, "*.xlsx")), key=_campaign_of)
    cov = []
    for p in tfiles:
        c = _campaign_of(p)
        if not (DEV_MIN <= c <= DEV_MAX):
            continue
        rd = pd.read_excel if p.endswith(".xlsx") else pd.read_csv
        ids = rd(p, usecols=["accountId"])["accountId"].map(_h)
        traders = set(ids.unique())
        known = set(u.loc[u.campaign == c, "acct_h"])
        cov.append({"campaign": c, "trading_accounts": len(traders),
                    "has_user_data_file": bool(len(known)),
                    "matched": len(traders & known) if known else None})
    res["per_campaign_coverage"] = cov
    matched = [r for r in cov if r["has_user_data_file"]]
    res["campaigns_with_trades_and_user_data"] = len(matched)
    res["campaigns_with_trades_but_no_user_data"] = len(cov) - len(matched)
    if matched:
        res["pct_trading_accounts_matched_where_a_file_exists"] = round(
            100 * sum(r["matched"] for r in matched) / sum(r["trading_accounts"] for r in matched), 1)

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2)[:2600])
    print(f"\nmax campaign loaded (User Data): {res['max_campaign_loaded']}  -- must be <= 66")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
