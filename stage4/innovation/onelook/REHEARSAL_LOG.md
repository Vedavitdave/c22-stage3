# Rehearsal log — combined one-look runner

**Campaigns 51–66. All three authorisation gates CLOSED throughout. No Campaign 67–82
outcome was viewed, computed, retained or used.**
Reproduce: see `EXECUTION_COMMAND.md` §rehearsal, or `run_final_onelook.py --rehearse-dev`.

The rehearsal runs the **same code path, the same frozen artefacts and the same hashes** as
the real run. It cannot select a model or change a definition: every constant is loaded from
a hashed file and nothing is fitted. Its numbers are development data and carry **no verdict
weight whatsoever**.

Four provenance checks — clean tree, local-equals-remote, the authorised commit and the
implementation freeze — are skipped in rehearsal mode via `--rehearsal-allow-dirty`, because
none of them can hold while the package is still being built. In that mode the hash
comparisons also read the WORKING TREE rather than the commit, for the same reason. That
flag is **refused outright for the real run**, it is printed loudly in the log, and the
strict committed-bytes path is exercised by the test suite instead.

---

## Outcome: the runner completed end to end

| stage | result |
|---|---|
| preflight | **16 checks, all passed** (12 before this patch) |
| seal source | `canonical` — working tree byte-identical to the committed `False` version |
| stage A | identity only: `accountId` + campaign from the filename, `account` + `email` from User Data |
| identity | **99.74%** of rows matched, 1,930 persons, **computed before any outcome column was opened** |
| stage B | full panel loaded; coverage re-measured and **identical** (4,091 pairs, 23,507 rows) |
| Sentinel | computed; nothing fitted — Platt mapping applied algebraically from the hashed constants |
| fade | locked `run_holdout.main()` returned 0, writing into the staging directory |
| compliance | computed separately |
| post-run | 10 integrity checks re-run **by the same function** that ran at preflight |
| publish | 11 files moved into place by one atomic directory rename |
| runtime | 53 seconds |

## What the rehearsal produced (development numbers, no verdict weight)

**Sentinel** — PR-AUC **0.6000** against the corrected hand score's
**0.5098**; ROC 0.6993;
Brier 0.2200; 19,416 scored rows,
base rate 0.4197. Difference person-clustered
**+0.0902** CI [+0.0665, +0.1129] over 1,592
persons; account-clustered sensitivity +0.0902 CI
[+0.0694, +0.1107].

Cohorts: returning **0.6062**
(n 13,565), first appearance
**0.5927** (n 5,799),
unmatched n 52.

Lead time: Red recall before breach **0.566**, median
2 trades / 0.34 h
of warning, too-late rate 0.359; Critical recall
0.334, too-late rate
0.487, over 1,829
breaching account-campaigns.

**Fade** (locked v1.3, campaigns 51–66) — verdict **INDETERMINATE**, n 2,987,
effect +2.05/lot, campaigns positive 8.

**Compliance** — 26 people,
27 person-campaign blocks,
58 campaign-accounts, max
4 accounts,
15 of the flagged accounts traded. No metric attached.

## The calibration freeze changed the mechanism and not one number

The rehearsal was run before and after the Platt mapping was frozen, and the two
`REHEARSAL_RESULT.json` Sentinel trees were compared leaf by leaf at a tolerance of 1e-12.

**Exactly two leaves differ, and neither is a result:** a new descriptive
`frozen_calibration` block, and `settings.baseline_constants_sha256`. PR-AUC, ROC-AUC,
Brier, every calibration decile, every band row, every cohort, lead time and both bootstrap
intervals are **bit-identical**. Separately, the frozen algebraic mapping was checked
against the estimator it replaces across all 46,520 development rows: maximum absolute
difference **0.0**.

That is the claim worth making about a freeze — not that it is safe in principle, but that
it demonstrably moved nothing.

## What the rehearsal was actually for

Not the numbers. These six things:

1. **Ordering** — identity coverage is printed before any outcome-derived number, and the
   release order is Sentinel, fade, compliance. Asserted by tests against the log.
2. **Buffering and atomicity** — nothing reaches a human, and nothing reaches the output
   directory, until all three computations *and* post-run verification finish. Six injected
   failures — after Sentinel, after the fade runner has written its own files, during
   compliance, during post-run verification, during publication, and by `KeyboardInterrupt` —
   each assert that the output directory afterwards contains **exactly**
   `ONELOOK_FAILURE.txt` and nothing else: no log, no result JSON, no manifest, no CSV, no
   `fade/` directory, and no staging directory left behind.
3. **Isolation** — fade eligibility does not enter any Sentinel number, and the compliance
   flag enters neither predictive metric. Asserted against the emitted JSON.
4. **Determinism** — the whole runner was executed twice and every headline section compared
   value for value: primary, both arms, band table, lead time and uncertainty all identical.
5. **Pre-outcome coverage** — an instrumented test wraps the pandas readers themselves and
   independently reconstructs which columns existed when. No outcome column is materialised
   before coverage is computed, and the column ledger written into the result JSON lets
   anyone check the ordering afterwards rather than taking the log's word for it.
6. **Nothing fitted** — a runtime test replaces `sklearn.base.BaseEstimator.fit` with a
   function that raises, then runs the entire rehearsal to completion. A tokenised source
   scan over every module on the run path adds a static check, with strings and comments
   stripped so the guard cannot trip over its own docstrings.

## Two things the rehearsal and its tests changed

**The compliance summary.** It originally reported the roster-wide counts (51 people) beside
a per-campaign breakdown that summed to 26. Both were correct and together they were
misleading. The summary is now scoped to the evaluation campaigns and an assertion requires
the breakdown to sum to the headline.

**Publication was outside the failure contract.** The injected-failure test for the
publication step found that `_publish` was called outside the `try` block, so an error from
the atomic rename escaped uncaught and left a complete, correct, invisible result sitting in
a staging directory that no procedure accounted for. Both failure paths now route through
one `_record_failure` function, so they cannot drift apart. This is the test finding a real
defect rather than confirming an intention, which is the only reason to write it.

## Files

`rehearsal/REHEARSAL_LOG.txt` · `rehearsal/REHEARSAL_RESULT.json` ·
`rehearsal/RESULT_MANIFEST.md` · `rehearsal/fade/` (including `FADE_STDOUT.txt`, which holds
the superseded risk prototype's section 9 — captured, filed, never a headline).

**Campaign 67–82 analytical outcome seal: INTACT.** No outcome, effect, relationship or
model result from those campaigns has been viewed, computed, retained or used in any design
decision. `STAGE4_HOLDOUT_AUTHORIZED` is `False` in source and was `canonical` — unedited —
throughout this rehearsal.
