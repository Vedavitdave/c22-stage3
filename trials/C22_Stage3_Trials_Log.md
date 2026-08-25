# C22 Stage 3 — Trials Log

Reconstructed **only from existing artefacts**. Nothing is invented: every row cites the file it
came from. Where an exact date is not recoverable from an artefact, the field says so rather than
guessing.

## 1. Headline counts

| Category | Count |
|---|---|
| Total logged trials | **47** |
| Stage 1 exploratory analyses | 5 |
| Stage 2 pre-registered confirmatory cells | **28** (Wave 1: 8 · Wave 2: 8 · Wave 3: 8 · Wave 4: 4) |
| Stage 2 robustness checks | 2 |
| Admissibility invalidation events | 1 |
| **Stage 3 confirmatory family** | **4 — exactly four, Holm-corrected** |
| Stage 3 descriptive (outside family) | 1 |
| Stage 3 non-confirmatory diagnostics | 6 |

### Documented lower bound

**47 is a documented LOWER BOUND on the number of distinct analyses, not an exact count of
every computation ever run.** It is exact for everything that left an artefact: the 28 Stage 2 grid
cells are enumerated in `primary_grid.csv`, `wave2_grid.csv`, `wave3_grid.csv` and `wave4_grid.csv`,
and the 4 Stage 3 confirmatory tests are in the definitive holdout output. It is a lower bound
because exploratory work during Stage 1 and Stage 2 feature engineering that did not write a grid
row is not individually recoverable. Rather than invent those rows, they are declared absent.

**Not counted as trials:** wording and formatting edits; specification revisions that changed only
reporting or documentation. Spec revisions v1.0 → v1.9 were reviewed individually and **two**
materially changed a tested quantity — **v1.2** (corrected the C1/C2 comparison to the log scale and
made C2 the primary test) and **v1.5** (equal-timestamp eligibility rule). Those changes were made
**before** the holdout was opened and are recorded in the spec changelog. The remaining revisions
were reporting, governance or documentation only.

## 2. Multiple-testing correction

- **Stage 2:** each of the four waves carried its own Holm–Bonferroni correction within that wave.
- **Stage 3:** the confirmatory family is **exactly four** — C2, C1, C3, C4 — with Holm–Bonferroni at
  α = 0.05. **C4's undefined p-value is retained as `NaN` and keeps its slot; the family size remains
  four and no correction budget is freed.**
- **Excluded from Holm by declaration:** the D3 per-campaign sign tests, the k ∈ {1,10} sensitivity
  runs and the ≤49 / 50–66 historical cross-check. These are non-confirmatory diagnostics.

## 3. Failed, rejected and inadmissible trials — retained in full

Of the 28 Stage 2 pre-registered cells, **9 passed Holm within their wave**: P1, P5, W4, X1, X2, X3, X5, X6, X7.

The 14 August admissibility audit then established that `slPrice` and `tpPrice` are **close-time**
fields (43.5% of stopped trades closed *at* the stop). Every selector built on that geometry became
inadmissible. **8 of the 9 Holm-passing cells were invalidated on those grounds**
(P5, W4, X1, X2, X3, X5, X6, X7), leaving **P1** — which uses only the
entry-time `amount` — as the sole admissible survivor.

These invalidated results are **kept in this log rather than deleted**. Removing them would hide the
single most important methodological event in the project.

## 4. Full log

See `C22_Stage3_Trials_Log.csv` for all 47 rows with the complete column set
(trial_id, stage, date/order, feature set, model/rule family, thresholds, training campaigns,
evaluation campaigns, target/estimand, result, status, reason retained/rejected, correction family,
adjusted result, leakage/admissibility status, source artefact).

### Stage 3 confirmatory family — the four that matter

| Trial | Selector | n | Effect/lot | 95% CI | Raw p | Holm p | Signs | Outcome |
|---|---|---|---|---|---|---|---|---|
| S3-C2 | C2_X1both **(primary)** | 488 | −3.54 | [−66.84, +58.20] | 0.9110 | 1.0000 | 7/14 | **FAIL** |
| S3-C1 | C1_X1all | 1,572 | +10.65 | [−23.31, +44.81] | 0.5312 | 1.0000 | 8/14 | no verdict |
| S3-C3 | C3_X5 | 1,183 | +21.69 | [−19.60, +67.00] | 0.3348 | 1.0000 | 10/14 | directionally positive but unsupported |
| S3-C4 | C4_X7 | 0 | undefined | undefined | undefined | NaN (slot retained) | n/a | **NON-ESTIMABLE**; X7 unsupported, not refuted |
| S3-P1 | P1 (outside family) | 686 | +44.43 | [−16.83, +103.15] | n/a | n/a | n/a | training-only descriptive, **NOT validated** |

## 5. Leakage and admissibility status

Every Stage 3 confirmatory trial used entry-time inputs only, under two declared history clocks, and
passed both leakage guards (truncation 200/200, self-row mutation 200/200). The Stage 2 cells marked
`INADMISSIBLE` in the CSV are retained for the record and were **not** used in any Stage 3 claim.
