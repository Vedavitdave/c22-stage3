# Campaign 67–82 — multiple-account compliance count

> **TEMPLATE. EMPTY ON PURPOSE.** Filled from `ONELOOK_RESULT.json → compliance`.
>
> **This is a direct detection, not a prediction.** No PR-AUC, probability, confidence
> interval or predictive verdict belongs in this document, and none may be added to it.

**Rule:** one account and one challenge cycle per trader (C22 Phase 1 rules).
**Computed on:** the campaign 67–82 identity roster, after exact duplicate identity rows are
resolved. **Scope:** campaigns 67–82.

| | |
|---|---:|
| people with multiple accounts in one campaign | ____ |
| person-campaign breach blocks | ____ |
| campaign-accounts flagged | ____ |
| maximum accounts held by one person in one campaign | ____ |
| campaigns with at least one breach | ____ / 16 |
| flagged accounts that placed XAUUSD trades | ____ |

Per campaign: ____

Development baseline, for comparison only: 51 people, 57 blocks, 118 accounts, max 4, in 31
of 34 campaigns.

## Why it is computed on the roster, not on trades

A person whose **second account never traded** still breaches the rule. On development data,
deriving the flag from the trade panel found 28 accounts where the roster found 118.

## Isolation

This flag is not a feature of any model, not an input to fade eligibility, and not part of
any predictive metric. It reads a stated rule directly off the identity table; including it
anywhere predictive would inflate that metric for free and make every number downstream
meaningless.

## No identifiers

No email, IP address, Telegram handle, raw account id or person id appears here or in any
committed compliance artefact.
