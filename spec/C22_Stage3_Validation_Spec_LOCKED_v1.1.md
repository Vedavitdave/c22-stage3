# Stage 3 — Leakage-Safe Validation Specification (LOCKED)

**Status:** LOCKED FOR REVIEW. No code, no modelling, no optimisation, **no validation run**
until (a) C22 answers Q1 (`openPrice`) and (b) Vedavit confirms D1–D4 (§10).
**Version:** 1.1 — 19 August 2026. Supersedes v1.0; v1.0 supersedes
`C22_Stage3_Predictor_Methodology_v0.1.md`.
**Scope:** leakage-safe *validation* of the Stage 2 geometry signals (reconstructed) plus a
descriptive re-estimation of the surviving admissible sizing signal (P1). **Out of scope here:**
Stage 3 model building, feature combination, backtest optimisation, and any "beat-the-baseline"
decision rule (those belong to Phases 3–4). This is validation only (Constraint 8).

**Governing principle:** for any trade *t*, every input used to construct a feature or fit a
per-trade quantity must be information that existed **strictly before *t* opened**. All *global*
parameters are frozen on training campaigns; the holdout is opened once.

> **v1.1 changelog (review response).** Applied all 12 required changes + 2 minors from the
> 19 Aug review: (1) `openPrice` moved out of admissible into *blocked-pending-Q1*; (2) train/test
> refit contradiction resolved (global params frozen ≤52 vs per-trade timestamp-eligible history);
> (3) eligibility defined by `closeDateTime`, not campaign number; (4) C4/X7′ fully specified;
> (5) Holm wired to the decision rule via null-centred account-clustered bootstrap p-values;
> (6) P1 reduced to descriptive re-estimation, no holdout-confirmation claim; (7) P1 formula
> locked to the exact Stage 2 code; (8) C2 (X1′-both) made the primary X1-validation test;
> (9) verdict table made exhaustive, overclaim removed; (10) baselines made descriptive;
> (11) 33–49/50–66 robustness now refits on ≤49, non-confirmatory; (12) estimand + MDE locked.

---

## 0. Blocking-question status

| Field | Status | Consequence |
|---|---|---|
| `amount` | **RESOLVED** — C22 confirms full entry size, no partial-close mutation | Admissible; **P1 stays in the clean set** (Constraint 1) |
| `openPrice` | **NOT RESOLVED — Q1 open** | **Blocked** pending C22 confirmation that it is an immutable entry-time price, not a post-entry average fill. See §1c and §7 R1 |

**No implementation or validation run begins until Q1 is answered.** The primary confirmatory test
(C2) depends on `openPrice` integrity (§1c), so the headline verdict cannot be produced without it.

---

## 1. Field ledger — the single source of truth for the code's column allowlist (Constraint 9)

If a field is not in §1a it must not reach the feature-construction function (§6 enforcement).

**Eligibility rule (applies to every "prior"/"history"/"cohort" quantity below) — Change #3.**
A historical record is eligible for trade *t* **iff `record.closeDateTime < t.openDateTime`**; ties
are broken by a fixed, immutable trade-ID ordering. **Campaign numbers are reporting strata only and
are never used to define "earlier."** (P1 additionally restricts to same-campaign records to match
its Stage 2 definition — §2c.)

### 1a. ADMISSIBLE — resolved strictly before *t* opens

| Field / derived quantity | Source of admissibility | Used by |
|---|---|---|
| `amount` (current) | C22-confirmed entry-time full size; no partial-close mutation | P1, per-lot denominator |
| `side`, `openDateTime`, hour-of-day (current) | On the ticket at submission | state, routing |
| Prior plan geometry: shrunken median `log(d_sl/openPrice)`, `log(d_tp/openPrice)`, prior stop-usage rate, prior target-usage rate, IQR of prior log-distances, prior counts | Aggregated over the account's **`closeDateTime`-eligible** trades | C1, C2, C3 **(see §1c: these require `openPrice`, so blocked until Q1)** |
| Prior sizing: `prior_lot_mean` (same-campaign), `size_ratio` | Eligible prior trades only; `amount` confirmed entry-time | P1 |
| Prior outcomes: `prior_netProfit`, `prior_loss`, `prior_loss_streak`, prior win rate | Outcomes of **eligible earlier** trades, resolved at *t*'s open (Stage 2 standing exception) | P1, C4 state term |
| Challenge state at open: `equity_at_open`, `pnl_pct`, `dist_to_breach_pct`, `dist_to_target_pct`, `in_drawdown`, `trade_number`, `mins_since_first_entry` | Derived from the $5,000 constant + cumulative `netProfit` of **eligible earlier** trades (0.004% concurrency) | C4 state term, strata |
| Market state at open: `mkt_ret_5m/15m/30m`, `mkt_vol_15m`, `against_trend` | Built from fills **before** *t*; available live | C4 state term |
| Cohort prior (stop-usage rate, median distance) **frozen on campaigns ≤52** | Cold-start fallback only (§5); frozen global param (§7) | cold-start |

### 1b. BANNED — never permitted, in any form

`slPrice`, `tpPrice` (current) — close-time; 43.5% of stopped trades closed *at* the stop.
`closePrice`, `closeDateTime` (current), `durationSec`. `profit`, `netProfit`, `commission`,
`swap` (current). `reverseProfit`, `pl_per_lot` (current) — the target, never an input. Any
exit-mechanism (hit-stop/hit-target) flag. Equity *after* this trade. Any later trade / later
equity / later modification, any account. **Any full-panel statistic** (percentile, median, winsor
bound, standardisation constant, shrinkage weight, cohort prior) computed across the split — all
must be fitted on training campaigns only (Constraint 6). **The current row's own label in its own
predictor input** (leave-one-out required for any within-account aggregate — this is how `slPrice`
escaped the truncation test).

### 1c. BLOCKED PENDING Q1 — `openPrice` (Change #1)

**`openPrice` is NOT admissible until C22 confirms it is an immutable entry-time price** (not a
post-entry average fill updated by scale-ins). It is used to normalise distances,
`log(distance / openPrice)`, so that trades at different gold price levels (~4,149–5,229 across the
window) are comparable during aggregation. Because `d̂_sl` and `d̂_tp` are aggregated over
**different** trade populations (trades-with-stop vs trades-with-target), `openPrice` does **not**
fully cancel in `r̂ = d̂_tp / d̂_sl`; the ratio depends on `openPrice` integrity.

Consequently, **C1 and C2 (the X1′ family) cannot be constructed until Q1 resolves.** (C3 uses only
presence probabilities and C4 uses same-trade raw-price ratios, so neither depends on `openPrice`;
but since C2 anchors the headline verdict, the whole run is gated on Q1.) `openPrice` is re-added to
§1a only after C22 confirms it is entry-time immutable.

---

## 2. The four confirmatory tests — LOCKED (Constraints 2, 3, 7)

Family fixed at **exactly four** reconstructed tests, closed as of this document. All four use only
pre-*t* history to *predict* habitual geometry, then test whether the prediction carries fade
signal. **No observed close-time SL/TP geometry enters any test** (Constraint 2). Thresholds are
declared now, before the holdout is opened (Constraint 4).

Predicted quantities `p̂_sl, d̂_sl, p̂_tp, d̂_tp` are shrunken empirical estimates over eligible
history (§4–5).

| # | Test | Fires when… | Population | Role |
|---|---|---|---|---|
| **C2** | **X1′-both** | `r̂ = d̂_tp/d̂_sl < 1` **AND** `p̂_sl > 0.5` **AND** `p̂_tp > 0.5` | trades predicted to carry both legs | **PRIMARY — anchors the X1 headline verdict** (Change #8: closest reconstruction of original X1, which required both observed legs) |
| **C1** | **X1′-all** | `r̂ < 1` | every trade with a geometry estimate | Secondary — **broader habit-geometry proxy**, explicitly a wider hypothesis than original X1 |
| **C3** | **X5′** | `p̂_sl > 0.5` **AND** `p̂_tp < 0.5` | every trade with a geometry estimate | Independent test (reported on its own terms; §9) |
| **C4** | **X7′** | `m̂(state) ≥ 1.5` | every trade with a state estimate | Independent test; strictly weaker than original X7 (§2a) |

**Inputs:** only §1a (and, once unblocked, `openPrice` for C1/C2). **Banned:** all of §1b.

### 2a. C4 / X7′ — full specification (Change #4)

Original X7 compared a trade's *actual* stop distance to the trader's prior median. Our predicted
distance *is* that prior median, so the naive ratio is ≈1 by construction — degenerate. X7 in its
original form **cannot be validated.** C4 tests the strictly weaker, admissible claim: *"states in
which traders systematically widen stops are fadeable."*

**`m̂(state)` estimator — fully locked, estimated on campaigns ≤52 only, then frozen:**

- **Level:** population-pooled across all training accounts (per-account cells are too sparse).
- **Per training trade *i* eligible for estimation iff** *i* has a recorded stop **and** the account
  has ≥1 stop with `closeDateTime < i.openDateTime`. Ratio
  `ρ_i = d_sl_i / M_i`, where `M_i` = median of `d_sl` over the account's eligible prior stops
  (raw price distances; `openPrice` cancels, so C4 does **not** depend on Q1).
- **State cells (12) = prior_result × in_drawdown × trade_bucket:**
  - `prior_result ∈ {loss, non-loss}` from the most recent eligible closed trade (`netProfit < 0`)
  - `in_drawdown ∈ {yes (equity_at_open < 5000), no}`
  - `trade_bucket ∈ {1–3, 4–10, 11+}` on `trade_number`
- **Cell statistic:** `m̂(cell) = median(ρ_i)` over eligible training trades in the cell.
- **Minimum support:** 50 eligible training trades per cell.
- **Fallback hierarchy** (descend until a level has ≥50 support): 12-cell →
  collapse trade_bucket (4 cells: prior_result × in_drawdown) → collapse in_drawdown
  (2 cells: prior_result) → global pooled `median(ρ_i)`.
- **Application:** at a test trade, read its state, look up the **frozen ≤52** `m̂`; **X7′ = 1 if
  `m̂ ≥ 1.5`.** No test-period recomputation.

If C4 is null, the conclusion is *"X7 is unsupported,"* not *"the state hypothesis is refuted"* —
expected power is low.

### 2b. P1 is a descriptive re-estimation, NOT a fifth test (Changes #6, #2b→D1)

P1 stays in the clean feature set (Constraint 1) but is **outside** the four-test family, so the
family stays at four and the Holm correction is unchanged (Constraint 7). To avoid P1 being both a
"new holdout inference" and "not a test," P1 is reported **only as a descriptive historical
robustness re-estimation on previously-analysed data (campaigns ≤52), under the account-clustered
bootstrap.** It makes **no new holdout (53–66) confirmation claim**, consumes no correction budget,
and adds no test to the family. Its account-clustered CI is reported descriptively (and flagged if
it now includes zero, since Stage 2 used a trade-level bootstrap).

### 2c. P1 formula — locked to the exact Stage 2 code (Change #7)

From `features.py` (`escalation_after_loss`) and `config.py` (`RULE_B_MULTIPLE = 2.5`):

- **Reference:** `prior_lot_mean` = mean `amount` over strictly-earlier trades **within the same
  `(accountId, campaign)`** (shifted cumulative mean; same-campaign only).
- **`size_ratio` = `amount / prior_lot_mean`.**
- **`prior_loss` = 1** iff the immediately-preceding trade in the same challenge had `netProfit < 0`.
- **P1 fires iff `size_ratio > 2.5` AND `prior_loss == 1`.** (Strict `>`, matching "trade > 2.5×
  average lot of prior trades.")
- **Cold start:** if `n_prior == 0` or the previous trade did not lose, the feature is **NaN =
  "does not apply,"** never 0 (encoding 0 would invent behaviour). Such rows are excluded from the
  P1 selection and counted.
- **Eligibility/ties:** same-campaign, strictly earlier by sequence within the challenge; the
  global `closeDateTime < openDateTime` rule holds (0.004% concurrency makes the two equivalent).

---

## 3. Targets (restated for the lock)

Four decomposed, two-part (hurdle) targets so an undefined distance is never imputed onto a trade
that had no stop: T1 `p_sl` (P(stop), all trades), T2 `d_sl` (stop distance | stop, 47.1%), T3
`p_tp` (P(target), all trades), T4 `d_tp` (target distance | target, 55.0%). Distances expressed as
`log(distance / openPrice)` **(blocked until Q1, §1c)**.

**Locked interpretive stance:** labels T1–T4 are measured at close and are contaminated (43.5% of
stopped trades closed at the stop). The predictor sees only pre-*t* inputs, so it recovers only the
*habit* component. **Predictive accuracy against the observed label is explicitly NOT the success
criterion** — fitting the contaminated label would mean fitting the contamination. Success is judged
only by out-of-sample fade signal (§8).

---

## 4. History window and estimator — LOCKED

**Window: hybrid with explicit shrinkage.** Same-campaign estimate where sufficient, shrunk toward
the account estimate, shrunk toward the (frozen ≤52) cohort prior. Coverage 94.8%. Justified for
this construct: split-half reliability of a trader's median stop distance is **0.559** (~5× more
trait-like than any other behaviour), so cross-account/cross-campaign evidence is appropriate and
documented as an evidence-based exception.

**Reconciliation of the apparent train/test contradiction (Change #2).** Two different objects:
- **Global parameters** — cohort priors, shrinkage design, the `m̂(state)` map, all normalisation
  references — are **frozen on campaigns ≤52** and never refit or recalibrated on test data.
- **Per-trade own-history aggregates** for a test trade use **only records with
  `closeDateTime < t.openDateTime`**, which may include earlier trades from campaigns 53–59 for a
  campaign-60 test trade. This is **not leakage** (those trades genuinely precede *t* in time and
  would be available live); it only makes test rows non-independent, which is exactly why
  uncertainty is clustered by account (§8), never by trade. **No test-period aggregate is refit.**

**Estimator: shrunken empirical estimates only. No fitted ML model (Constraint 8).** Presence
(T1,T3) = shrunken historical usage rate; distance (T2,T4) = shrunken median of
`log(distance/openPrice)`; C4 = the one frozen `m̂(state)` term. Rationale unchanged: the trials log
is scored (a shrunken mean has no hyperparameter search); Stage 4 freezes and re-runs unattended;
simple beat fitted on this data (+$6,539 exogenous 2.5× vs −$881 walk-forward-fitted);
explainability is a Stage 5 criterion.

---

## 5. Shrinkage constant and cold start — LOCKED at k = 3 (Constraint 5)

`estimate = w · own + (1 − w) · fallback`, `w = n / (n + k)`, **k = 3 fixed by declaration**, not
tuned; `k ∈ {1,3,10}` reported as robustness only. No documented reason to depart from k = 3 exists.

| Situation (eligibility per §1) | Estimate | `geometry_source` |
|---|---|---|
| ≥3 eligible prior stops, same campaign | same-campaign, shrunk toward account | `same_campaign` |
| 1–2 eligible prior stops, same campaign | same-campaign ⊕ account blend | `blended` |
| 0 in campaign, ≥1 for account | account estimate, shrunk toward cohort | `account` |
| 0 ever for account | frozen ≤52 cohort prior | `cohort` |
| No eligible prior record exists | excluded and counted | `unavailable` |

Published per prediction: `n_prior_stops_campaign`, `n_prior_stops_account`, `geometry_source`, `w`.
**No eligible trade is silently dropped; unavailable rows are explicitly excluded and counted**
(Minor #1). Required diagnostic: results broken down by `geometry_source`; signal confined to the
`cohort` tier is a cohort artefact, not trader behaviour, and reported as such.

---

## 6. Leakage enforcement in code (built into the eventual implementation; not run now)

Both required, neither sufficient alone: (1) **truncation test** — delete rows at/after *t*,
recompute, require identical values (catches temporal leaks); (2) **column-allowlist assertion** —
the feature function receives only the explicit §1a columns; referencing anything else raises
(catches within-row leaks, which is how `slPrice` escaped). Deterministic, `RANDOM_SEED = 42`,
pinned deps.

---

## 7. Train / test boundary — LOCKED (Constraint 6)

**Fit/freeze all global parameters on campaigns ≤ 52** (shrinkage weights, cohort priors, `m̂(state)`,
normalisation references). **Evaluate on campaigns 53–66** (14 campaigns, 21,355 trades, 499
accounts), **opened once**; no threshold, cut, or definition changes after opening (Constraint 4).

**R1 — `openPrice` (Change #1, blocking).** `openPrice` is treated as blocked (§1c) until C22
confirms it is an immutable entry-time price. No run starts before Q1 is answered.

**Historical cross-check, non-confirmatory (Change #11).** The original 33–49 / 50–66 split cannot
be an ordinary robustness result under fit-through-52, because campaigns 50–52 would sit in both the
old holdout and the new training region. If reported at all, **all parameters are refit using only
campaigns ≤ 49** before evaluating 50–66, and the result is **labelled historical/non-confirmatory
and is forbidden from affecting the locked verdict.**

---

## 8. Validation protocol — LOCKED

**Estimand (Change #12), locked to Stage 2's `validation.py`.** For a selected set S,
`θ = mean over i∈S of (reverseProfit_i / amount_i)` — the **equal-weighted mean of per-trade
per-lot fade value** (size-neutral, matching Stage 2's `bootstrap_mean_ci(per_lot)`), **not** the
lot-weighted `Σ reverseProfit / Σ amount`. **Hurdle is exactly zero** — `reverseProfit/amount`
already nets the $7/lot, never subtracted again.

**Uncertainty — account-clustered (Change #5).** Percentile bootstrap, **2,000 resamples,
`seed = 42`, clustered by ACCOUNT**: resample accounts with replacement, pool their selected trades,
recompute `θ`. Materially wider than the Stage 2 trade-level bootstrap; **Stage 2 numbers restated
on this basis** for comparability.

**Confirmatory decision rule — Holm wired in (Change #5).** For each of the four tests compute a
**two-sided, null-centred, account-clustered bootstrap p-value**:
`p = (1 + #{ |θ*_b − θ̂| ≥ |θ̂| }) / (B + 1)`, B = 2,000. Order the four p-values and apply
**Holm–Bonferroni at α = 0.05**. **A confirmatory PASS requires the Holm-adjusted p < .05** (plus
the magnitude and campaign-sign conditions in §9). Ordinary percentile CIs are reported as
**descriptive only** and do not by themselves establish significance. Anything beyond the four tests
is exploratory and labelled as such. P1 (§2b) is outside the family and consumes no correction.

**Baselines are descriptive context only (Change #10).** Do-nothing (0) and fade-everything are
reported alongside each result (per-lot mean, edge vs fade-all), but **no baseline-beating decision
rule is part of this validation** and no baseline-comparison test is added to the family. The formal
"beat both baselines" requirement belongs to the Stage 3 backtest (out of scope here).

**Robustness, all pre-declared:** per-campaign breakdown across the 14 test campaigns + sign test;
breakdown by `geometry_source`; coverage (count + panel share) beside every edge; explicit
in-sample (≤52) vs out-of-sample (53–66) gap; shrinkage sensitivity `k ∈ {1,3,10}`; the
non-confirmatory ≤49-refit historical cross-check (§7).

**Power / MDE (Change #12).** Before opening the holdout, compute the minimum detectable per-lot
effect at 80% power **using only (a) campaigns-≤52 account-level variance of `θ` and (b) each
feature's holdout coverage as a pre-outcome count** (trade/lot counts on 53–66 are known without
looking at any `reverseProfit`). **No test-period outcome is used in the MDE.** A null with a stated
detection floor is a result; a null without one is not.

---

## 9. Verdict — LOCKED, exhaustive, anchored on the primary test C2 (Changes #8, #9)

Evaluated on 53–66; thresholds fixed now (Constraint 4). Reference: original contaminated X1 was
**+$104.17/lot**; the 25% attenuation floor is **$26/lot**. **The X1 headline verdict is decided on
C2 (X1′-both), the closest reconstruction.** **C1, C3, C4 each receive their own verdict by the same
table; none is folded into a claim about another.**

Three axes per test: **H** = Holm-adjusted p < .05? · **M** = point estimate ≥ $26/lot? ·
**S** = ≥ 9 of 14 test campaigns positive?

| H | M | S | Verdict | Meaning |
|---|---|---|---|---|
| ✓ | ✓ | ✓ | **PASS** | survives admissible reconstruction |
| ✓ | ✓ | ✗ | **INCONSISTENT** | significant & sizeable but not campaign-robust; not confirmatory |
| ✓ | ✗ | ✓/✗ | **SIGNIFICANT-BUT-NEGLIGIBLE** | detectable but below the $26 economic floor; not a finding |
| ✗ | ✓ | ✓ | **PARTIAL** | suggestive & consistent but underpowered; reported as such, not a finding |
| ✗ | ✓ | ✗ | **INDETERMINATE** | sizeable point estimate, neither significant nor consistent |
| ✗ | ✗ | ✓/✗ | **FAIL** | null and below the economic floor |

**FAIL conclusion (overclaim removed, Change #9):** a FAIL on C2 is reported as
*"the primary reconstructed proxy did not validate the original X1 headline"* — **not** as
"X5/X7 were primarily contamination." C3 (X5′) and C4 (X7′) are reported **independently** on their
own verdicts; C4's standing caveat already states X7 is *unsupported*, not *refuted*.

Standing declarations: C4/X7 is already non-reconstructible in original form (§2a). Any FAIL is
reported as the headline with the power/MDE analysis attached (the sanctioned negative-result
route). No verdict here retroactively invalidates P1, P3, or P7 (none used `slPrice`/`tpPrice`).

---

## 10. Open items — must be resolved before any run

**C22 clarifications (Constraint 10):**
- **Q1 — `openPrice` (blocking).** Confirm it is an immutable entry-time price, not a post-entry
  average fill updated by scale-ins. It gates the distance normalisation and therefore the primary
  test C2. *(One-line question; the run does not start until this is answered — §1c, §7 R1.)*
- **Q2 — executability / size selection.** Whether `reverseProfit` is achievable at size on the
  largest-risk trades. **X6 is out of scope here, not proven inadmissible** (Minor #2); its
  executability audit is separately scoped. The **same size-selection caveat applies to P1**, which
  fires on `size_ratio > 2.5` and thus selects unusually large trades.

**Vedavit sign-offs (before implementation):**
- **D1** — P1 is a descriptive re-estimation outside the four-test family, with no holdout claim (§2b).
- **D2** — the four-test family {C2 X1′-both, C1 X1′-all, C3 X5′, C4 X7′} is complete; no fifth test
  added after results are seen.
- **D3** — `k = 3` confirmed.
- **D4** — the $26/lot (25%) attenuation floor is an acceptable economic floor for the verdict table.

**Nothing in this document is executed until Q1 is answered and D1–D4 are confirmed.**
