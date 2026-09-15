# Attempt 1 — 14 September 2026 — SCHEMA FAILURE. **THIS IS NOT A MODEL RESULT.**

**Nothing in this directory is a finding about Campaigns 67–82.** No trading outcome was
read, no model was scored, no metric was computed, and no hypothesis was tested. The
authorised one-look evaluation **did not produce a result** and the one-look test is
**not spent**.

## What this directory is

The preserved, byte-for-byte record of the first authorised execution attempt, archived
under a name that cannot be mistaken for a result and in a location the retry cannot
overwrite. `onelook_run/` is the directory a future run writes into; this is not.

| | |
|---|---|
| file | `ONELOOK_FAILURE.txt` |
| sha256 | `900ad38ae6c517c7996dbf610217720302bc550214b7d6967cc32a3053924de1` |
| started (UTC) | 2026-09-14T10:10:08.881184 |
| failed (UTC) | 2026-09-14T10:10:11.643892 |
| elapsed | 2.76 seconds |
| exit code | 3 |
| commit | `45e8f2f47d9d296cd0648e24d0c103f57b65baad` |

## What happened

All twenty preflight checks passed and the seal opened. 2.76 seconds later the run failed
inside the **Stage A identity-only read**, because C22 renamed the User Data account column
from `account` to `account_id` at campaign 78. The loader refused to guess which column
held the identity, which is what it was built to do: guessing wrong would silently merge or
split traders' histories.

C22 confirmed on 15 September 2026, verbatim: *"Yes that's correct. It's simply renamed."*

## Exactly what was and was not read

**Read:** `accountId` from the 16 trade files (the staged identity-only read; campaign taken
from the filename). `account` and `email` from User Data campaigns 67–77, the loader having
stopped at 78.

**Briefly in memory, never used:** for the `.xlsx` User Data files read before the failure,
the *entire sheet* was materialised by `pd.read_excel(path, dtype=str)` before the two
wanted columns were selected — so IP-address and similar metadata columns did enter process
memory. They were not printed, retained, written to disk, used as features, or used
analytically, and the process exited. This is disclosed rather than described as
"never loaded", which is what the code's own docstring incorrectly claimed at the time.
The read path was corrected immediately afterwards so that only the account and email
column *values* are ever materialised, in both formats.

**Not read at any point:** any price, P&L, `amount`, timestamp, lot size, stop, target,
label, or any other User Trades outcome field, from any campaign. No feature frame was
built, no model scored, no metric computed, no fade test run, no compliance count taken.

## Therefore

The **Campaign 67–82 analytical outcome seal is INTACT**, and the one-look test remains
unspent. The failure depended on a column *name*, not on any value in the data, so a
corrected re-attempt is still a genuine first look at the outcomes.

## Why `onelook_run/` was cleared

This directory holds the byte-identical preserved copy, hash recorded above and in the
worklog. The original `onelook/onelook_run/ONELOOK_FAILURE.txt` was removed, and that is
not tidying — it is a safety fix.

`_publish` refuses to overwrite an existing result, but it refuses at the END, after the
seal is open and every number computed; the failure handler then destroys the staging
directory and writes `ONELOOK_FAILURE.txt`. A single leftover file in the destination would
therefore have spent the one-look test on housekeeping and reported it as a failed run.

Two things now prevent that. The destination is clear, and preflight gained a gate that
refuses a non-empty output directory **before any sealed byte is read**, turning a
catastrophic late failure into a cheap refusal. A test asserts both this file's hash and
that `onelook_run/` is empty.

## Rules for this directory

Do not edit `ONELOOK_FAILURE.txt`. Do not move it. Do not cite anything here as a result.
A future run writes to `onelook/onelook_run/` and must never write here.
