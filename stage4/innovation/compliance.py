#!/usr/bin/env python3
"""Deterministic multiple-account compliance detection. Campaigns 33-66 only.

THE RULE, FROM C22's PHASE 1 RULES
-----------------------------------
One account and one challenge cycle per trader. Multiple accounts or profiles are a hard
breach.

WHAT THIS IS
------------
A DIRECT, RULE-BASED FINDING, not a prediction. For each (campaign, person_id) we count
distinct account ids after exact-duplicate identity rows have been resolved. More than one
is a breach of a stated rule -- there is no model, no threshold, no probability and no
uncertainty interval, and describing it as a "detection rate" or an "alert" would be
category error.

WHAT IT IS NOT, AND MUST NEVER BECOME
-------------------------------------
It is NOT a feature of SPR-A3 or of any personalised model, NOT an input to fade
eligibility, and NOT a component of any predictive metric. Letting a deterministic rule
that reads the answer key feed a predictive score would inflate PR-AUC for free and make
every number downstream meaningless. `assert_not_a_feature` enforces that at runtime and a
test asserts it fires.

DUPLICATE RESOLUTION COMES FIRST
--------------------------------
Two identity rows that are byte-identical for (campaign, account, person) are ONE account,
not two, and counting them as two would manufacture a breach out of a spreadsheet artefact.
Resolution happens before counting, and the count of collapsed rows is reported.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

COMPLIANCE_COLUMNS = ["multiple_account_compliance_breach", "linked_account_count"]
ALERT_TEXT = "COMPLIANCE ALERT — multiple accounts/profile detected"


class ComplianceError(RuntimeError):
    pass


def detect(user_data: pd.DataFrame) -> pd.DataFrame:
    """One row per (campaign, person_id) with a confirmed person.

    Returns campaign, person_id, linked_account_count, multiple_account_compliance_breach.
    Accounts with no confirmed person are excluded: an unmatched account cannot be shown to
    belong to anyone, so asserting a breach against it would be an accusation built on a
    gap in the data.
    """
    for c in ("campaign", "accountId", "person_id"):
        if c not in user_data.columns:
            raise ComplianceError(f"identity table is missing {c!r}")
    u = user_data[user_data["person_id"].notna()]
    # exact duplicates first -- same campaign, same account, same person is ONE account
    u = u.drop_duplicates(subset=["campaign", "accountId", "person_id"])
    g = (u.groupby(["campaign", "person_id"])["accountId"].nunique()
         .rename("linked_account_count").reset_index())
    g["multiple_account_compliance_breach"] = g["linked_account_count"] > 1
    return g


def flag_accounts(user_data: pd.DataFrame, per_person: pd.DataFrame) -> pd.DataFrame:
    """Every campaign-account belonging to a breaching person, flagged.

    The rule is breached by a PERSON, but the desk acts on ACCOUNTS, so all of that
    person's accounts in that campaign carry the flag.
    """
    breaching = per_person[per_person["multiple_account_compliance_breach"]]
    keys = set(zip(breaching["campaign"], breaching["person_id"]))
    u = user_data[user_data["person_id"].notna()].drop_duplicates(
        subset=["campaign", "accountId", "person_id"]).copy()
    u["multiple_account_compliance_breach"] = [
        (c, p) in keys for c, p in zip(u["campaign"], u["person_id"])]
    cnt = per_person.set_index(["campaign", "person_id"])["linked_account_count"]
    u["linked_account_count"] = [
        int(cnt.get((c, p), 1)) for c, p in zip(u["campaign"], u["person_id"])]
    return u[["campaign", "accountId", "person_id"] + COMPLIANCE_COLUMNS]


def summarise(per_person: pd.DataFrame, flagged: pd.DataFrame,
              user_data: pd.DataFrame) -> dict:
    b = per_person[per_person["multiple_account_compliance_breach"]]
    by_campaign = (b.groupby("campaign").size().rename("people_in_breach")
                   .reindex(sorted(per_person["campaign"].unique()), fill_value=0))
    return dict(
        rule="one account and one challenge cycle per trader (C22 Phase 1 rules)",
        finding_type="deterministic rule-based compliance finding, NOT a prediction",
        people_examined=int(per_person["person_id"].nunique()),
        person_campaign_blocks=int(len(per_person)),
        person_campaign_blocks_in_breach=int(len(b)),
        distinct_people_in_breach=int(b["person_id"].nunique()),
        accounts_flagged=int(flagged["multiple_account_compliance_breach"].sum()),
        max_accounts_one_person_held_in_one_campaign=int(
            per_person["linked_account_count"].max()),
        linked_account_count_distribution={
            int(k): int(v) for k, v in
            per_person["linked_account_count"].value_counts().sort_index().items()},
        campaigns_with_at_least_one_breach=int((by_campaign > 0).sum()),
        breaches_by_campaign={int(k): int(v) for k, v in by_campaign.items()},
        exact_duplicate_identity_rows_collapsed=int(
            len(user_data[user_data["person_id"].notna()])
            - len(user_data[user_data["person_id"].notna()].drop_duplicates(
                subset=["campaign", "accountId", "person_id"]))),
        excluded_unmatched_accounts=int(user_data["person_id"].isna().sum()),
        isolation=("never a feature of SPR-A3 or any personalised model; never an input to "
                   "fade eligibility; never a component of a predictive metric"),
    )


def assert_not_a_feature(df: pd.DataFrame) -> pd.DataFrame:
    """Refuse, on presence, any compliance column in a model feature frame.

    Strict on presence rather than use: a deterministic breach flag sitting in a design
    matrix is one refactor away from being scored on, and it reads the answer key.
    """
    hit = [c for c in df.columns if c in COMPLIANCE_COLUMNS or "compliance" in c.lower()]
    if hit:
        raise ComplianceError(
            f"COMPLIANCE ISOLATION GUARD: compliance column(s) reached a model feature "
            f"frame: {hit}. The multiple-account flag is a direct rule finding, not a "
            f"predictor; feeding it to a model would inflate every predictive metric "
            f"downstream for free.")
    return df
