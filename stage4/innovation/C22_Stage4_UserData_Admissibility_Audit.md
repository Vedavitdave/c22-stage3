# Campaigns 33–66 User Data — admissibility audit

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


**Scope: campaigns 33–66 only.** Max campaign loaded: **66**, asserted in code.
Campaigns 67–82 User Data: **not opened**. Files above 66 were refused by filename before any
was read, and *which* of them exist is deliberately not retained in any artefact here.

**Identifiers:** `ACCOUNT`, `EMAIL` and `IP ADDRESS` are hashed on read (salted SHA-256,
truncated). No raw identifier is printed, written or committed. Reproduce with
`stage4/innovation/audit_userdata.py`; facts in `evidence/UserData_Audit_Facts.json`.

**This audit classifies fields on timing only.** It never computes an association between a
User Data field and any outcome — the script cannot, because it never reads a P&L column at
all. Letting an outcome choose the allowlist is the failure the sprint plan exists to prevent.

---

## 1. What is actually in the file

Three columns. That is the whole schema.

| column | content |
|---|---|
| `ACCOUNT` | the trading account id, matching `accountId` in the trades files |
| `EMAIL` | an email address |
| `IP ADDRESS` | an IPv4 address |

There are **no account attributes**: no country, no experience level, no deposit, no
registration date, no account tier, no timestamps of any kind. The expectation going in was a
trader-profile table. It is an identity table.

**8,878 rows across 20 files; 501 distinct accounts; 5,210 distinct emails; 2,445 distinct IPs.**

## 2. Field-by-field classification

| field | class | admissible as a predictor? |
|---|---|---|
| `ACCOUNT` | static account information — the join key | **No.** It is an identifier, not a behaviour. Usable only to join. |
| `EMAIL` | **ambiguous** — no timestamp, and §4 shows it changes every campaign | **No.** Ambiguous by the plan's rule, and PII regardless. |
| `IP ADDRESS` | **ambiguous** — plausibly last-seen, and no field says otherwise | **No.** Could have been updated after the campaign. Banned by §3.2 of the plan. |

There is no field in the "known before the trade opens" class and no field in the "historical,
usable after a strict time condition" class, because there is no field with a time attached to
it at all.

## 3. Snapshot or final updated record?

**Undecidable from the file, and therefore banned.**

The plan's rule is: *if a record could contain information updated after the campaign, ban it
from modelling.* Nothing in these files establishes as-of semantics — no snapshot date, no
version, no `last_seen` column. The IP for a given account does change from campaign to
campaign, which is consistent with a per-campaign snapshot but equally consistent with a
last-seen value re-exported each time. Consistent-with is not provably-known-before, so the
ambiguity is resolved by exclusion rather than by a guess in our own favour.

## 4. The finding that matters more than the admissibility verdict

**An `accountId` does not identify the same person across campaigns.**

| evidence | value |
|---|---|
| accounts appearing in more than one campaign | 500 of 501 |
| accounts carrying a **different email in every campaign they appear in** | **488 of 501 (97.4%)** |
| median campaigns per account / median distinct emails per account | 18 / **18** |
| emails seen in exactly one campaign | 71.0% |
| rows per (account, campaign) | 1, for 8,874 of 8,878 |

The account universe is a fixed pool of ~500 ids reused every campaign, and a different email
address sits behind the id nearly every time. The trades data agrees: 502 distinct account ids
across all 34 development campaigns, ~241 trading in any one of them.

The natural reading is that these are **challenge slots, not persistent traders**: a
participant is issued an account for a campaign, and the number is re-issued to someone else
next campaign. Emails look like ordinary personal addresses (8,665 of 8,878 at gmail.com, with
name-plus-digits local parts), so this is not an artefact of per-file pseudonymisation.

**This should be confirmed with C22 before it is relied on outside this sprint.** An alternative
explanation — a join error in how the files were produced — cannot be ruled out from the data
alone. But the conservative reading is the one that constrains us, so the sprint takes it.

### What follows from it

1. **Within a campaign, `accountId` is a person.** The locked v1.3 rule is same-campaign only
   on both clocks, so **v1.3 is unaffected**. Nothing here is a reason to change it, and
   nothing here has been used to change it.
2. **Across campaigns, pooling by `accountId` mixes different people.** Every cross-campaign
   account aggregate is banned from this sprint, `n_prior_stops_account` included. This is not
   future leakage; it is identity contamination, and it would make a "trader archetype" built
   on pooled account history a fiction about a composite person who does not exist.
3. **Model B is redesigned around it.** Archetypes are defined per (account, campaign) — the
   identity the data supports — and are built from behaviour in **earlier campaigns by the
   cohort**, never from an account's own supposed history in earlier campaigns.
4. **It bears on v1.3's account-clustered bootstrap, and is disclosed rather than acted on.**
   v1.3 resamples whole accounts across campaigns. If an id is a slot, that clusters unrelated
   people together. The sprint reports an (account, campaign)-clustered sensitivity alongside
   the account-clustered figure so the size of the issue is visible. **v1.3 is not modified.**

## 5. Coverage — a second, independent reason to exclude

A User Data file exists for **20 of the 34** development campaigns. Missing: **44–56 and 59**.
Where a file exists, it covers the traders well — **99.9%** of trading accounts match.

So even if a field here were admissible, it would be missing for 14 of 34 development campaigns,
and a walk-forward feature that vanishes for a contiguous block of campaigns is worse than no
feature. Two independent reasons point the same way.

## 6. Verdict

**No User Data field is admissible as a predictor in this sprint.** The sprint proceeds on
trade-history features alone, exactly as §3.5 of the plan anticipated. The identity finding in
§4 is carried forward as a constraint on Model B and as a disclosure to C22 — which is a more
valuable thing to have learned from this folder than a feature would have been.

## 7. What was and was not touched

| | |
|---|---|
| read | `ACCOUNT`, `EMAIL`, `IP ADDRESS` from campaigns 33–66 only, hashed on read |
| never read | every P&L, price, size, timestamp and outcome column — the script refuses them by name |
| never computed | any association between a User Data field and any outcome |
| never written | any raw account id, email address or IP address |
| campaigns 67–82 | not opened; files above 66 refused by filename, and which of them exist is not retained |
