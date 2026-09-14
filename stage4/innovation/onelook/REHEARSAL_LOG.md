# Rehearsal log — combined one-look runner

**Campaigns 51–66. Both authorisation gates CLOSED throughout. Campaigns 67–82 not opened.**
Reproduce: see `EXECUTION_COMMAND.md` §rehearsal, or `run_final_onelook.py --rehearse-dev`.

The rehearsal runs the **same code path, the same frozen artefacts and the same hashes** as
the real run. It cannot select a model or change a definition: every constant is loaded from
a hashed file and nothing is fitted. Its numbers are development data and carry **no verdict
weight whatsoever**.

Two provenance checks — clean tree and local-equals-remote — are skipped in rehearsal mode
via `--rehearsal-allow-dirty`, because they cannot hold while the package is still being
built. That flag is **refused outright for the real run**, it is printed loudly in the log,
and the strict path is exercised by the test suite instead.

---

## Outcome: the runner completed end to end

| stage | result |
|---|---|
| preflight | **12 checks, all passed** |
| load | campaigns 51–66, 23,507 trades, once |
| identity | **99.74%** of rows matched, 1,930 persons, reported **before** any metric |
| Sentinel | computed |
| fade | locked `run_holdout.main()` returned 0 |
| compliance | computed separately |
| release | Sentinel → fade → compliance, in that order, after everything finished |
| post-run | all hashes re-verified unchanged |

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

## What the rehearsal was actually for

Not the numbers. These four things:

1. **Ordering** — identity coverage is printed before any outcome-derived number, and the
   release order is Sentinel, fade, compliance. Asserted by tests against the log.
2. **Buffering** — nothing reaches a human until all three computations finish. A test
   injects a failure midway and asserts that **only** `ONELOOK_FAILURE.txt` appears: no log,
   no result JSON, no manifest.
3. **Isolation** — fade eligibility does not enter any Sentinel number, and the compliance
   flag enters neither predictive metric. Asserted against the emitted JSON.
4. **Determinism** — the whole runner was executed twice and every headline section compared
   value for value: primary, both arms, band table, lead time and uncertainty all identical.

## One thing the rehearsal changed

The compliance summary originally reported the roster-wide counts (51 people) beside a
per-campaign breakdown that summed to 26. Both were correct and together they were
misleading. The summary is now scoped to the evaluation campaigns and an assertion requires
the breakdown to sum to the headline. The rehearsal is what surfaced it.

## Files

`rehearsal/REHEARSAL_LOG.txt` · `rehearsal/REHEARSAL_RESULT.json` ·
`rehearsal/RESULT_MANIFEST.md` · `rehearsal/fade/` (including `FADE_STDOUT.txt`, which holds
the superseded risk prototype's section 9 — captured, filed, never a headline).

**Campaigns 67–82 outcome seal: INTACT.**
