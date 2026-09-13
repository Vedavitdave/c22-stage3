# Identity and join audit — campaigns 33–66

> **SUPERSEDED — XLSX-ONLY INGESTION DEFECT.** The User Data loader behind this document
> resolved its input with `glob("*.xlsx")` and read **20 of the 34** development campaigns;
> C22 supplies all 34, with campaigns 44–56 and 59 as `.csv`. Every identity count, coverage
> figure and personalisation result below is therefore built on 60.4% coverage instead of
> **99.69%**. This file is preserved unchanged as the historical record of that run
> (commit `254b96c`). The corrected versions are
> `C22_Stage4_Identity_and_Join_Audit_v3.md`,
> `C22_Stage4_Identity_Before_After_Report_v3.md`,
> `C22_Stage4_Identity_Correction_Decision_Memo_v3.md` and
> `C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md`.


**Ground truth, confirmed by C22 on 11 September 2026:** trading account ids are reused and
reassigned randomly each campaign to new users; **email identifies the same individual across
campaigns**.

**Scope: campaigns 33–66 only. Max campaign loaded: 66**, asserted in code. Campaigns 67–82
were not opened, loaded, inspected, hashed or copied.

**No raw email appears anywhere in this audit, in any artefact it produces, or in any test.**
Addresses are normalized, hashed and discarded inside `identity.load_user_data`, which returns
a `person_id` and never an address. Reproduce with `stage4/innovation/run_identity_audit.py`;
facts in `evidence/Identity_Audit_Facts.json` and `evidence/Identity_Audit_PerCampaign.csv`.

---

## 1. The confirmation, computed rather than assumed

Of the **886** people who appear in more than one campaign, **886 of 886 used more than one
account id**. Not most. All of them.

That is the cleanest possible mechanical confirmation of what C22 told us, and it settles the
matter: `accountId` is a seat, not a person.

| | |
|---|---|
| distinct campaign-accounts, `(campaign, accountId)` | **8,165** |
| distinct confirmed persons behind them | **2,331** |
| persons in more than one campaign | 886 |
| …of those, using more than one account id | **886 (100%)** |
| persons in exactly one campaign | 1,445 |
| median campaigns per person | 1 |
| longest-running person | 15 campaigns |

**Campaigns per person**

| campaigns | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| persons | 1,445 | 369 | 179 | 104 | 74 | 64 | 33 | 29 | 15 | 9 | 3 | 2 | 1 | 3 | 1 |

The long tail is thin. 62% of people appear once and can never contribute a cross-campaign
history; the population that a personalised model could possibly serve is the other 38%, and
it shrinks fast. That shapes what Phase 4 can honestly claim before Phase 4 runs.

## 2. Join quality

The join is validated as **many trades → one identity row** (`validate="many_to_one"`), and
it **hard-fails** rather than expanding if a `(campaign, accountId)` key maps to more than one
person. It never did.

| | |
|---|---|
| identity rows read | 8,878 |
| malformed or missing emails | **4** (0.05%) |
| duplicate `(campaign, accountId)` keys | **4** — every one an exact duplicate agreeing on the person, collapsed with a printed note |
| keys mapping to **more than one person** | **0** — the condition that would have hard-failed |
| persons holding more than one account **within a single campaign** | **26**, max **4** accounts, in 17 of the 20 covered campaigns |

That last row matters and is easy to miss: within a campaign, one person can sit behind up to
four accounts. So `(campaign, accountId)` is an *account*, not a person, even inside a single
campaign — person-level clustering is strictly coarser than account-level clustering
everywhere, not only across campaigns.

## 3. Coverage — and what is done about the gap

A User Data file exists for **20 of the 34** development campaigns. Missing: **44–56 and 59**.

| | |
|---|---|
| trade rows total | 46,520 |
| trade rows with a confirmed person | 28,107 (**60.4%**) |
| trade-row match rate **where a file exists** | **99.9%** |
| worst account match rate where a file exists | 97.8% (campaign 33) |
| unmatched campaign-accounts given a singleton id | 3,457 |

**No row is deleted.** An account with no confirmed person receives a campaign-scoped singleton
id of the form `ACCT:<campaign>:<accountId>`, which by construction cannot join to any other
campaign, so an unmatched account is never silently promoted into a persistent person. The
cost is explicit: those rows behave as independent clusters in a person-clustered bootstrap,
which **mildly understates** correlated uncertainty for the 39.6% of rows they cover. That is
the conservative direction for identity and the anti-conservative direction for uncertainty,
so both the person-clustered figure and the `(campaign, accountId)` sensitivity are reported
side by side everywhere it matters, and the gap between them is the honest error bar on the
error bar.

## 4. Normalization — exactly two operations

1. strip surrounding whitespace
2. lowercase

That is the complete list. No gmail dot-folding, no `+tag` stripping, no domain
canonicalisation, no fuzzy or edit-distance matching. A value that does not have the shape of
an address is reported as malformed and is **never guessed at**; it becomes an unmatched
singleton like any other.

Inventing a match would manufacture identity, and a manufactured identity is worse than a
missing one because nothing downstream can see it. Four addresses out of 8,878 fail the shape
check; that is the entire cost of refusing to guess.

## 5. person_id is anonymous, and the salt is not committed

`person_id = SHA-256(salt ‖ normalized_email)`, truncated, prefixed `P`. The salt is 32 random
bytes generated once into the out-of-repository cache directory at mode 0600 and is **never
committed**. An unsalted hash of an email is reversible by guessing addresses, which is no
protection at all; salted, it is not.

No email-to-person mapping is written inside the repository, and `identity.load_user_data`
returns no address, so a caller cannot leak what it never receives.

**Email and `person_id` are join and grouping keys, never features.**
`identity.assert_no_email_derived_column` refuses, on presence, any frame carrying `email`,
`person_id`, `accountId`, `account_key`, `IP ADDRESS` or any column whose name contains
"email", and it runs on every model feature frame at runtime. A test asserts it fires.

## 6. What this changes

| | |
|---|---|
| **campaign-local** work — the locked v1.3 fade rule, entry-time state, within-campaign habits | group by `(campaign, accountId)`. **Unaffected.** Both of v1.3's clocks are same-campaign, so no locked result depends on cross-campaign identity. |
| **cross-campaign** work — person history, archetypes claiming persistence | group by `person_id`. Previously impossible to do correctly; now possible for the 60.4% of rows with a confirmed person. |
| **resampling** | cluster by `person_id` as primary, with `(campaign, accountId)` reported as a sensitivity. |

Phase 2 catalogues every place in the Stage 3 and Stage 4 code where `accountId` is used and
what was done about each one.
