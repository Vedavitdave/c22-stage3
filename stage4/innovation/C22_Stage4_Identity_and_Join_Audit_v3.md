# Identity and join audit — campaigns 33–66 (v3, corrected input)

**Supersedes `C22_Stage4_Identity_and_Join_Audit.md`,** which was built on a loader that read
20 of the 34 User Data files. That document is preserved and marked superseded.

**Ground truth, confirmed by C22:** account ids are reused and reassigned randomly each
campaign; a normalized email identifies the same individual across campaigns. C22's Phase 1
rules also state one account and one challenge cycle per trader.

**Scope: campaigns 33–66 only. Max campaign loaded: 66**, asserted in code. Campaigns 67–82
were not opened, read, inspected, hashed, copied or scored; their filenames were resolved
away before any file was opened.

**No raw email, IP address or Telegram username appears anywhere.** `ip_address`,
`telegram_username` and `challenge_type_id` are never loaded at all. Reproduce with
`run_identity_audit.py --tag v3`; facts in `evidence/Identity_Audit_Facts_v3.json`.

---

## 1. The defect that produced the superseded numbers

`identity.load_user_data` resolved its input with `glob.glob(os.path.join(folder, "*.xlsx"))`.

| format | campaigns | files |
|---|---|---:|
| `.xlsx` | 33–43, 57, 58, 60–66 | 20 |
| `.csv` | **44–56, 59** | **14** |
| | | **34 of 34** |

The loader read the Excel files and ignored the CSVs **silently** — no error, no warning, just
a smaller set. The audit built on it then concluded those campaigns "have no User Data file"
and reported 60.4% coverage, and the decision memo asked C22 for files they had already
supplied.

**Nothing was missing from C22's data. The gap was in my loader**, and the shape of the bug is
worth naming: it failed by producing *less*, and less looks exactly like a fact about the
world. The resolver now proves, by filename and before opening anything, that every campaign
33–66 is present exactly once, and hard-fails on a gap, a duplicate or an unrecognised
extension. A regression test reproduces the old behaviour against a 20-file directory and
asserts it now fails, naming the missing campaigns.

## 2. Corrected coverage

| | superseded | **corrected** |
|---|---:|---:|
| User Data campaigns loaded | 20 of 34 | **34 of 34** |
| identity rows | 8,878 | **15,874** |
| trade rows matched to a person | 60.4% | **99.69%** |
| trade rows matched | 28,107 | **46,376 of 46,520** |
| distinct persons in the trade panel | 2,331 | **3,550** |
| people in more than one campaign | 886 | **1,313** |
| unmatched singleton accounts | 3,457 | **29** |

Rows by source format: 8,874 from `.xlsx`, 7,000 from `.csv`. Worst per-campaign account match
rate: **95.8%** (campaign 44). **28 of 34 campaigns match at 100%.**

## 3. The confirmation, recomputed

Of the **1,313** people appearing in more than one campaign, **1,313 used more than one
account id.** Not most. All of them, on the complete data as on the partial data.

| | |
|---|---:|
| distinct campaign-accounts `(campaign, accountId)` | 8,165 |
| distinct persons behind them (trade panel) | **3,550** |
| people in exactly one campaign | 2,237 |
| people in more than one campaign | 1,313 |
| median campaigns per person | 1 |
| longest-running person | 27 campaigns |

## 4. Join quality

Validated as **many trades → one identity row**, hard-failing rather than expanding if a
`(campaign, accountId)` key maps to more than one person.

| | |
|---|---:|
| identity rows read | 15,874 |
| duplicate `(campaign, accountId)` keys | **0** |
| keys mapping to more than one person | **0** — the condition that would hard-fail |
| account ids not matching `D#<digits>` | **0** |
| scientific-notation-corrupted ids | **0** |

Two data conditions, both reported rather than swallowed:

- **391 identity rows have a blank email** — all from `.csv` campaigns 44, 50, 51, 56 and 59
  (campaign 51 alone accounts for 136 of 500). They become unmatched singletons; they are not
  guessed at and not deleted.
- **4 rows in campaign 57 carry the literal string `account`** in the account column — a header
  line repeated inside the sheet. They are rejected with a printed count, not silently dropped.

Account ids are read as **strings**. A reader that infers a numeric dtype turns `D#<7 digits>`
into something else, and a mangled id joins to nothing while looking perfectly healthy — the
same fault that forced campaigns 41 and 66 of the *trades* data to be re-issued as `.xlsx`.

## 5. What is read, and what is never read

| | |
|---|---|
| read | `account`, `email` — **selected at file-read time** |
| never loaded | `ip_address`, `telegram_username`, `challenge_type_id` |
| normalisation (columns) | trim, lowercase, spaces → underscores. Nothing else |
| normalisation (email) | trim, lowercase. **No** dot-folding, plus-tag stripping, domain rewriting or fuzzy matching |
| returned | `person_id` = salted SHA-256 of the normalized email. The raw address is never returned |

The salt is 32 random bytes in the out-of-repository cache at mode 0600 and is never
committed. Email and `person_id` are **join and grouping keys, never features**; a runtime
guard refuses them, and anything containing "email", in any model feature frame.

## 6. Multiple accounts within one campaign — a compliance finding

C22's Phase 1 rules allow one account and one challenge cycle per trader. After resolving
exact duplicate identity rows:

| | |
|---|---:|
| people in breach | **51** |
| (campaign, person) blocks in breach | **57** |
| campaign-accounts flagged | **118** |
| maximum accounts one person held in one campaign | **4** |
| campaigns with at least one breach | **31 of 34** |
| linked-account distribution | 2 accounts: 54 · 3 accounts: 2 · 4 accounts: 1 |
| of the flagged accounts, how many placed XAUUSD trades | **28** |

The superseded audit saw 26 such people; the complete data shows **51**, because a person's
second account frequently sat in a campaign whose file was never read.

This is a **direct rule-based finding, not a prediction** — no model, no threshold, no
probability, no interval. It is computed on the full roster rather than on the trade panel,
because a person whose second account never traded still breaches the rule. It is isolated
from everything predictive by a runtime guard, and tests assert the risk score is bit-identical
with and without it.

## 7. What this changes downstream

| | |
|---|---|
| locked v1.3 fade selections | **unchanged** — 5,650 selected, zero differences, across two successive identity changes |
| SPR-A3 predictions | **bit-identical**, asserted on nine separate checks |
| person-clustered uncertainty | clusters 1,877 → **1,436** as accounts correctly collapse into people; fade SE 6.561 → **6.664** |
| cohort sizes | returning 13,427 → **26,431**; unmatched 18,385 → **116** |
| personalisation | eligible rows 10,678 → **21,047**; **rerun, and rejected again** on criteria fixed beforehand |
