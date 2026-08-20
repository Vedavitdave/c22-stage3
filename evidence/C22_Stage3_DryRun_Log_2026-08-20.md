# Stage 3 Validation — Training-Only Dry-Run Log

**Date:** 20 August 2026
**Artefact under test:** `C22_Stage3_Validation.ipynb` (build v2)
**Governing spec:** `C22_Stage3_Validation_Spec_LOCKED_v1.8.md`
**Purpose:** shake out runtime faults and verify the leakage guards on real data **before** the
holdout is opened. **This is not the validation.**

---

## 1. Scope and containment

| Item | Value |
|---|---|
| Campaigns staged / loaded | **33–52 only** (20 files: 19 `.csv` + Campaign 41 `.xlsx`) |
| Campaigns 53–66 | **Never staged, never loaded, never read, never scored** |
| Containment method | Holdout files were not copied into the execution sandbox at all — enforced at the filesystem level, not only by code |
| `§10c run_validation` | **Skipped — not executed.** `RUN` remained `False` |
| Assertion at end of load | `max(campaign) = 52` ✓ |
| Effects / bootstraps / p-values computed | **None**, on any campaign, train or eval |
| Panel loaded | 25,165 rows · 502 accounts |

Locked definitions, thresholds and tests were **not** altered on dry-run evidence.

## 2. Runtime faults found and fixed

| # | Location | Fault | Fix |
|---|---|---|---|
| 1 | §10a | `ValueError: columns overlap but no suffix specified: ['reverseProfit']` — `train.join(raw[["reverseProfit"]])` where `train` is already a slice of `raw` | Removed the redundant join |
| 2 | §10c | Same duplicate-column join on `ev` (`ev` already carries `reverseProfit`) | Removed; the first use of eval outcomes is now explicit and below the preflight |
| 3 | §10a | Default path loaded the **whole** panel then filtered — insufficient on the full local dataset | Replaced with `load_campaigns_upto()`: resolves the campaign→file map, **discards files above the cutoff before reading any**, prints the campaigns not read, asserts `max(campaign) <= 52` |

No other exceptions. **All permitted pre-holdout cells execute** — §10c was intentionally skipped and was not executed.

## 3. Leakage guard outcomes — both PASS

| Guard | Samples | Failures | Result |
|---|---|---|---|
| Stage 3 truncation (drop every row with `closeDateTime >= t.openDateTime`, recompute, require identical predictions) | 200 | **0** | **PASS** |
| Stage 3 self-row mutation (corrupt the trade's own `has_sl` / `has_tp` / `ell_sl` / `ell_tp` / `d_sl` / `d_tp`, require its own prediction unchanged) | 200 | **0** | **PASS** |

Both cover predicted geometry, the C4 state multiplier, `prior_loss`, `size_ratio` and `trade_number`.

## 4. Eligibility exclusion counters (spec §1/§5 — "excluded **and** counted")

| Counter | Value |
|---|---|
| `equal_timestamp_excluded` (prior close == this open exactly; excluded, never ID-tie-broken) | **8** |
| `prior_still_open_at_t` (an earlier-opened trade had not closed when *t* opened) | **2** |
| Rows with no eligible prior → `prior_loss` / `size_ratio` NaN (cold start) | 4,487 (17.83%) |

The 2 still-open rows match the loader's independently known 2 / 46,520 concurrency count.
Separately, **7** rows are zero-duration (a trade's *own* close equals its *own* open); these are not
an eligibility question and are not excluded by the tie rule. An earlier ad-hoc count of "15 ties"
was inflated by counting those self-matches — the counter's **8** is correct.

## 5. Coverage and provenance (training era only)

`geometry_source`: `account` 8,992 · `same_campaign` 8,295 · `blended` 5,466 · `cohort` 2,412 ·
**`unavailable` 0** — every row received a geometry estimate.

Frozen ≤52 cohort prior: `p_sl` 0.4554 · `p_tp` 0.5530 · `ell_sl` −6.8871 · `ell_tp` −6.2213.

| Selector | Train rows selected | % of 25,165 |
|---|---|---|
| C2 `X1'-both` (primary) | 541 | 2.15% |
| C1 `X1'-all` | 2,306 | 9.16% |
| C3 `X5'` | 1,491 | 5.92% |
| **C4 `X7'`** | **0** | **0.00%** |
| P1 (descriptive) | 686 | 2.73% |

## 6. C4 / X7′ — zero coverage on the frozen ≤52 selector

All 12 state cells met the ≥50 support requirement and were fitted, but every cell value lies in
**m̂ ∈ [0.7910, 0.9642]** (global 0.9156). The locked threshold `m̂ ≥ 1.5` therefore selects
**0 of 25,165** training trades.

| Cell (prior_result, in_drawdown, trade_bucket) | m̂ |
|---|---|
| loss, 0, 1-3 | 0.7910 |
| loss, 0, 4-10 | 0.9592 |
| loss, 0, 11+ | 0.9461 |
| loss, 1, 1-3 | 0.8533 |
| loss, 1, 4-10 | 0.8673 |
| loss, 1, 11+ | 0.9395 |
| nonloss, 0, 1-3 | 0.9642 |
| nonloss, 0, 4-10 | 0.9150 |
| nonloss, 0, 11+ | 0.9513 |
| nonloss, 1, 1-3 | 0.8587 |
| nonloss, 1, 4-10 | 0.8548 |
| nonloss, 1, 11+ | 0.8277 |

**Cause (structural, not a defect in the code):** `m̂(cell)` is the *median* of
`ρ = d_sl / (that account's prior median d_sl)`. A median of ρ sits near 1 by construction; the
dispersion lives in the tail. Training ρ quantiles (n = 9,298): p10 0.136 · p25 0.462 · **p50 0.916**
· p75 1.482 · p90 2.675 · p99 12.219.

**Disposition (Vedavit, 20 Aug):** C4 stays **exactly** locked at `m̂ ≥ 1.5`; statistic not
redesigned; **Holm family size stays at four**. Standing rule now recorded in spec §2a/§9: *if
evaluation coverage is also zero, C4 is reported as **non-estimable** — effect, CI and p-value
undefined — and the original X7 remains **unsupported** (not refuted).*

## 7. Performance

`predict_all` over 25,165 rows ≈ 7–8 s; both leakage guards at n = 200 ≈ 2 s. The explicit
per-account loop is fast enough as written — no vectorisation required, so the auditable
implementation stands.

## 7b. Reporting-only patch applied after the dry run (20 Aug, re-verified)

No selector, threshold, statistic, correction or other locked definition was altered. Reporting
behaviour only:

- A selector with zero evaluation coverage is given `status = NON-ESTIMABLE` and printed as
  `n=0 · effect=undefined · CI=undefined · p=undefined`.
- It is **never** described as null, zero-effect, PASS or FAIL.
- Its p-value is **retained as `NaN` in the Holm input**, and the declared family size remains
  **four** — verified: with p = [0.01, 0.20, 0.50, NaN], the smallest Holm-adjusted value is
  0.04 = 4 × 0.01, i.e. the NaN member still occupies its slot and frees no correction budget.
- When C4 is non-estimable the report prints: *"Original X7 remains unsupported, not refuted."*

The training-only dry run was re-run after this patch: both leakage guards still pass 200/200,
§10c still unexecuted, campaigns 53–66 still never loaded.

## 8. State after this dry-run

Notebook runs clean end-to-end on campaigns ≤52 with both leakage guards passing. `RUN` remains
`False`; the holdout is untouched. Outstanding non-blocking items unchanged: **Q2** (X6 / size-
selection executability, also caveats P1) and **Q3** (immutable monotonic sequence field, which would
recover the 8 excluded equal-timestamp rows).
