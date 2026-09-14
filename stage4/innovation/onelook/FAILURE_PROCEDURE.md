# Failure and error capture procedure

The one-look test can be spent exactly once. Most of the ways to waste it are ways of
reacting badly to a failure, so the reaction is written down in advance.

---

## The governing rule

> **Stop. Preserve everything. Change nothing. Do not rerun.**

A failed one-look run is recoverable. A one-look run that was quietly retried after a tweak
is not, because nobody can afterwards say which attempt produced the number.

## Two kinds of failure, deliberately different

### 1. Refusal — exit code 2

Preflight rejected the run. **No sealed file was opened, no file was written, and the
output directory was not even created.** The refusal names the failing check.

This is not damage. The seal is intact and the test is unspent. Fix the named condition —
push the commit, revert the stray edit, restore the file that changed — and start again from
`EXECUTION_COMMAND.md`. A refusal costs nothing but time.

**Never** work around a refusal by editing `preflight.py`, weakening a check, or passing
`--rehearsal-allow-dirty` (which is refused outright for the real run). A check that fires is
doing the job it was written for.

### 2. Failure after loading — exit code 3

The run began and did not finish. The output directory ends up containing exactly one file:

```
<out-dir>/ONELOOK_FAILURE.txt
```

containing the start time, the failure time, and the **complete traceback**. There is **no
log, no result JSON, no manifest, no CSV and no fade artefact** — deliberately. A partial
one-look run is not a result, and a file showing one arm but not another invites exactly the
decision the pre-registration exists to prevent.

**This is structural, not a matter of the runner remembering to clean up.** Every
computation — including the locked fade runner, which writes files of its own as it goes —
happens inside a private staging directory created beside the output directory. Results are
published by a **single atomic directory rename**, and only after Sentinel, fade, compliance
*and* post-run re-verification have all succeeded. A failure at any point destroys the
staging directory before anything else happens, so there is no window in which a fade result
exists on disk without a Sentinel result beside it. Injected-failure tests cover each of the
five points: after Sentinel, after the fade files are created, during compliance, during
post-run verification, and during publication itself.

**Do, in this order:**

1. Do **not** rerun.
2. Do **not** edit any file — not the runner, not a model, not a threshold, not a protocol.
3. Copy `ONELOOK_FAILURE.txt` somewhere safe.
4. Record `git rev-parse HEAD`, `git status --porcelain`, and whether the seal edit was in
   place.
5. Take all of it to Vedavit and stop.

**The question that must be answered before any retry:** *could the failure have depended on
what was in the data?* A missing file or a type error could not. An error inside a metric,
after outcomes were read, might have — and if it might have, a retry is no longer a clean
one-look run, and Vedavit decides what the test is still worth rather than an operator
deciding on the spot.

## If the results look wrong

Report them. An unfavourable, surprising or disappointing result is reported exactly as it
came out, in the same sentence it would have had if it were favourable. "The number looked
wrong" is not a reason to rerun, re-scope, or re-examine a threshold; it is a reason to check
the *preflight* record, which is already in the output, and then to report the number.

## If the seal edit was left in place

Revert it immediately:

```bash
git checkout -- stage4/code/seal.py
```

and confirm `STAGE4_HOLDOUT_AUTHORIZED = False`. An authorisation flag left set is a loaded
gun: the next person to run any script on this branch opens the seal without meaning to.

## What is never an acceptable response

- editing a protocol, model, threshold or metric after seeing any part of a result;
- rerunning "to check";
- reporting one arm because the other failed;
- deleting or overwriting `ONELOOK_FAILURE.txt`;
- describing the compliance count as a prediction, or the Sentinel score as a probability, to
  make a write-up read better.
