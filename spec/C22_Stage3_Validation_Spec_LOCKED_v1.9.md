# Stage 3 — Leakage-Safe Validation Specification (LOCKED)

**Status:** LOCKED — APPROVED FOR IMPLEMENTATION. **Q1 (`openPrice`) RESOLVED** and **D1–D4 APPROVED
as written** (Vedavit, 20 Aug). The validation notebook may be *built*; **the validation itself is
NOT to be run until Vedavit gives an explicit run instruction.** No modelling/combine/optimise
(Phases 3–4) in scope.
**Version:** 1.9 — 20 August 2026. Supersedes v1.8 → v1.7 → v1.6 → v1.5 → v1.4 → v1.3 → v1.2 → v1.1 → v1.0 → `…Predictor_Methodology_v0.1.md`.
**Scope:** leakage-safe *validation* of the Stage 2 geometry signals (reconstructed) plus a
descriptive re-estimation of the surviving admissible sizing signal (P1). **Out of scope:** Stage 3
model building, feature combination, backtest optimisation, and any "beat-the-baseline" decision
rule (Phases 3–4). Validation only (Constraint 8).

**Governing principle:** for any trade *t*, every input used to construct a feature or fit a
per-trade quantity must be information that existed **strictly before *t* opened**. All *global*
parameters are frozen on training campaigns; the holdout is opened once.

> **v1.2 changelog (second review response).** (1) C4/X7′ **is also blocked by Q1** — computing any
> raw stop distance needs `openPrice`, and it does not cancel across trades. (2) C1/C2 algebra
> corrected: distance estimates renamed `ℓ̂_sl, ℓ̂_tp` on the `log(distance/openPrice)` scale, with
> `X1′ = 1 iff ℓ̂_tp − ℓ̂_sl < 0` (equivalently `r̂ = exp(ℓ̂_tp − ℓ̂_sl) < 1`); shrinkage is on the log
> scale, before the comparison. (3) P1 `prior_loss` defined by `closeDateTime < openDateTime`, not by
> sequence order; concurrent-but-open earlier trades are excluded and counted (no equivalence
> claim). (4) The `$26` verdict table applies to **C2 only**; C1/C3/C4 are reported on their own
> construct terms. (+2) `closeDateTime` is permitted solely to establish eligibility, never as a
> predictor value; the FAIL headline is a **C2** FAIL, with non-primary results reported
> independently.
> *v1.1 had folded in the prior 12 changes + 2 minors.*
>
> **v1.3 changelog (third review — consistency).** (1) §0 reworded: Q1 blocks the four-test
> *validation run*, not each test individually (C3 is capable of running alone, but is forbidden to).
> (2) §1a split: distance geometry (`ℓ̂_sl, ℓ̂_tp`, log-distance IQR) is the only `openPrice`-dependent
> row (C1/C2); presence/usage rates (`p̂_sl, p̂_tp`) are a separate admissible-now row (C2/C3).
> (3) §2c states P1's two distinct history clocks explicitly: `prior_lot_mean` uses `openDateTime <
> t.openDateTime`; `prior_loss` uses `closeDateTime < t.openDateTime`. (4) §2 tightened to
> "*current-trade* observed close-time SL/TP geometry," since historical closed-trade SL/TP values
> are necessarily the habit labels.
>
> **v1.4 changelog (Q1 resolved).** C22 confirmed (20 Aug): *"only one fixed position may be open at a
> time; traders cannot scale in or modify the position — they must close it and open a new trade;
> treat `openPrice` as an immutable entry-time field."* Therefore: `openPrice` moved from
> blocked (§1c) to **admissible** (§1a); the Q1 run-gate is **removed** from §0/§2/§2a/§7/§10; C1,
> C2, C4 are unblocked. The one-position rule also (i) reconfirms `amount` immutability — you cannot
> partial-close a position you must fully close — and (ii) means an earlier trade is necessarily
> closed before the next opens, so the `closeDateTime` eligibility rule and sequence order now
> coincide by construction (§2c). **D1–D4 remain the only blocker.**
>
> **v1.5 changelog (final leakage tightening).** The `closeDateTime < t.openDateTime` eligibility rule
> previously said ties were broken by trade-ID order — which contradicts the strict inequality and,
> absent proof that IDs are chronologically monotonic, could admit an equal-or-later trade as
> history. Replaced with a single conservative rule in §1, **applied uniformly to P1, the geometry
> estimates, and C4 training:** `closeDateTime >= t.openDateTime` is ineligible; **equal timestamps
> are excluded and counted** unless C22 confirms an immutable platform sequence field. Added Q3
> (§10) — a non-blocking ask for such a field, which would only recover the tiny equal-timestamp
> tail.
>
> **v1.6 changelog (doc consistency).** §1's universal-rule sentence was corrected: it had wrongly
> swept P1's *sizing* feature under the `closeDateTime` clock. The strict `closeDateTime` rule governs
> geometry, C4, and outcome-derived history (incl. P1 `prior_loss`); the **sole exception is P1
> `prior_lot_mean`**, which uses the `openDateTime` clock because `amount` is known at ticket entry
> (already correct in §2c). No design change.
>
> **v1.9 changelog (reporting/governance only — no locked quantity changed).** Generalised the
> zero-coverage rule from C4 to **any** selector in the family (§9). Added an explicit guard so that
> **`c2_verdict()` is not called when C2 coverage is zero** — the primary verdict prints
> `NON-ESTIMABLE`, never `FAIL` (§9). Removed the stale §0 sentence stating that D1–D4 remain a
> blocker; they were approved on 20 Aug. **No selector, threshold, statistic, Holm logic or economic
> floor was touched.**
>
> **v1.8 changelog (dry-run record — no locked quantity changed).** Training-only dry-run on
> campaigns 33–52 (20 Aug). **C4/X7′ threshold stays exactly `m̂ ≥ 1.5`; its statistic is unchanged;
> the Holm family stays at four.** Recorded in §2a: the frozen ≤52 selector has **zero coverage**
> (all 12 state cells fall in m̂ ∈ [0.7910, 0.9642]). Added the reporting rule for the
> non-estimable case (§2a, §9). Added the required equal-timestamp / still-open counters (§1).
> Added the file-level ≤52 load requirement (§7).
>
> **v1.7 changelog (approval stamp).** D1–D4 approved as written (Vedavit, 20 Aug); status changed to
> APPROVED FOR IMPLEMENTATION. Notebook build authorised; validation run still gated on an explicit
> instruction. No spec-content change.

---

## 0. Blocking-question status

| Field | Status | Consequence |
|---|---|---|
| `amount` | **RESOLVED** — full entry size, no partial-close mutation (reconfirmed by the one-position rule below) | Admissible; **P1 stays in the clean set** (Constraint 1) |
| `openPrice` | **RESOLVED (20 Aug)** — immutable entry-time price | Admissible (§1a); the Q1 run-gate is lifted |

**C22's exact confirmation (20 Aug), recorded verbatim:** *"Only one fixed position may be open at a
time. Traders cannot scale in or modify the position; they must close it and open a new trade. Treat
`openPrice` as an immutable entry-time field."*

**Consequences.** (1) `openPrice` is admissible — C1, C2, and C4 are unblocked. (2) `amount`
immutability is reconfirmed: a position that must be fully closed to change cannot be partially
closed. (3) With only one open position at a time, an earlier trade is necessarily closed before the
next opens, so the `closeDateTime` eligibility rule and sequence order **coincide by construction**
(§2c). **No data-dependency gate remains, and D1–D4 were approved as written on 20 Aug (§10). The
notebook has since passed a training-only real-data dry run on campaigns 33–52 with both leakage
guards passing; the sole remaining step is the explicit instruction to open the holdout.**

---

## 1. Field ledger — single source of truth for the code's column allowlist (Constraint 9)

If a field is not in §1a it must not reach the feature-construction function (§6 enforcement).

**Eligibility rule (Change #3, prior round; tie-break tightened in v1.5).** A historical record is
eligible for trade *t* **iff `record.closeDateTime < t.openDateTime`**. **Rows with
`closeDateTime >= t.openDateTime` are ineligible. Equal timestamps are excluded and counted, unless
C22 confirms an immutable platform sequence field that proves close-before-open ordering.** (A
trade-ID tie-break is *not* used unless C22 confirms trade IDs are chronologically monotonic; absent
that, an equal-or-later ID could smuggle a non-earlier trade into history — the exact leakage the
strict inequality exists to prevent.) **The strict `closeDateTime < t.openDateTime` rule governs
geometry, C4, and outcome-derived history, including P1 `prior_loss`. The sole exception is P1
`prior_lot_mean`, which may use `openDateTime < t.openDateTime` because `amount` is known at ticket
entry** (§2c). **Campaign numbers are reporting strata only and are never used to define "earlier."**
**`closeDateTime` of prior rows is permitted *solely* to establish eligibility; it is never itself a
predictor value.** P1 additionally restricts to same-campaign records to match its Stage 2 definition
(§2c).

**Required counters (implemented).** The exclusions must be *counted and reported*, not merely
applied: `equal_timestamp_excluded` (prior close == this open exactly) and `prior_still_open_at_t`
(an earlier-opened trade had not closed when *t* opened). Training-era observed values (33–52):
**8** and **2** respectively, over 25,165 rows / 502 accounts. (Separately, 7 rows are zero-duration,
i.e. a trade's *own* close equals its *own* open; these are not an eligibility question.)

### 1a. ADMISSIBLE — resolved strictly before *t* opens

| Field / derived quantity | Source of admissibility | Used by |
|---|---|---|
| `amount` (current) | C22-confirmed entry-time full size | P1, per-lot denominator |
| `side`, `openDateTime`, `openPrice`, hour-of-day (current) | On the ticket at submission; **`openPrice` C22-confirmed immutable entry-time price (20 Aug)** | distance normalisation, state, routing |
| Prior **distance** geometry: `ℓ̂_sl` = shrunken median of `log(d_sl/openPrice)`, `ℓ̂_tp` = shrunken median of `log(d_tp/openPrice)`, IQR of prior log-distances | Aggregated over the account's `closeDateTime`-eligible trades; `openPrice` now admissible | C1, C2 |
| Prior **presence/usage** rates → `p̂_sl`, `p̂_tp` (prior stop-usage rate, prior target-usage rate), prior counts | Aggregated over the account's `closeDateTime`-eligible trades; **presence, not distance — no `openPrice`** | C2, C3 — admissible now |
| Prior sizing: `prior_lot_mean` (same-campaign), `size_ratio` | Eligible earlier trades; `amount` entry-time | P1 |
| Prior outcomes: `prior_netProfit`, `prior_loss`, `prior_loss_streak`, prior win rate | Outcomes of **`closeDateTime`-eligible** earlier trades | P1, C4 state term |
| Challenge state at open: `equity_at_open`, `pnl_pct`, `dist_to_breach_pct`, `dist_to_target_pct`, `in_drawdown`, `trade_number`, `mins_since_first_entry` | $5,000 constant + cumulative `netProfit` of eligible earlier trades | C4 state term, strata |
| Market state at open: `mkt_ret_5m/15m/30m`, `mkt_vol_15m`, `against_trend` | Fills **before** *t*; available live | C4 state term |
| Cohort prior (stop-usage rate, median distance) **frozen on ≤52** | Cold-start fallback (§5); frozen global param (§7) | cold-start |

### 1b. BANNED — never permitted, in any form

`slPrice`, `tpPrice` (current) — close-time. `closePrice`, `closeDateTime` (current), `durationSec`.
`profit`, `netProfit`, `commission`, `swap` (current). `reverseProfit`, `pl_per_lot` (current) — the
target. Any exit-mechanism (hit-stop/hit-target) flag. Equity *after* this trade. Any later trade /
later equity / later modification, any account. **Any full-panel statistic** computed across the
split (all fitted on training only, Constraint 6). **The current row's own label in its own
predictor input** (leave-one-out for any within-account aggregate — how `slPrice` escaped the
truncation test).

### 1c. `openPrice` — RESOLVED (was blocked pending Q1)

**C22 confirmed (20 Aug) that `openPrice` is an immutable entry-time price** (only one position open
at a time; no scale-in or modification). The prior concern — that `openPrice` might be a post-entry
average fill — does not arise. `openPrice` is therefore in §1a, and the distance quantities that
depend on it (`d_sl = |slPrice − openPrice|`, `d_tp = |tpPrice − openPrice|`, and the estimates
`ℓ̂_sl, ℓ̂_tp`) are admissible. C1, C2, and C4 are unblocked.

*(Recorded for provenance: this was the field whose close-time ambiguity, had it gone the other way,
would have invalidated the distance-based tests — the same failure mode as `slPrice`. It was
confirmed before any code ran, not after.)*

---

## 2. The four confirmatory tests — LOCKED (Constraints 2, 3, 7)

Family fixed at **exactly four** reconstructed tests, closed as of this document. All four use only
pre-*t* history to *predict* habitual geometry, then test whether the prediction carries fade
signal. **No current-trade observed close-time SL/TP geometry enters any test** (Constraint 2) —
historical *closed-trade* SL/TP values are necessarily used as the habit labels that fit the
predictor on training data, which is admissible; only the current trade's close-time geometry is
banned. Thresholds are declared now, before the holdout is opened (Constraint 4). **All four are
unblocked** — `openPrice` is confirmed admissible (§1c).

Distance estimates `ℓ̂_sl, ℓ̂_tp` are **shrunken medians on the `log(distance/openPrice)` scale**
(§4–5); shrinkage happens on the log scale, before any comparison below (Change #2).

| # | Test | Fires when… | Population | Role |
|---|---|---|---|---|
| **C2** | **X1′-both** | `ℓ̂_tp − ℓ̂_sl < 0` **AND** `p̂_sl > 0.5` **AND** `p̂_tp > 0.5` | trades predicted to carry both legs | **PRIMARY — the sole test carrying the $26 verdict table (§9)**; closest reconstruction of original X1 (both observed legs) |
| **C1** | **X1′-all** | `ℓ̂_tp − ℓ̂_sl < 0` | every trade with a geometry estimate | Secondary — broader habit-geometry proxy; reported on its own terms |
| **C3** | **X5′** | `p̂_sl > 0.5` **AND** `p̂_tp < 0.5` | every trade with a geometry estimate | Independent; reported on its own terms |
| **C4** | **X7′** | `m̂(state) ≥ 1.5` | every trade with a state estimate | Independent; strictly weaker than original X7 (§2a) |

`ℓ̂_tp − ℓ̂_sl < 0` is equivalent to `r̂ = exp(ℓ̂_tp − ℓ̂_sl) < 1` (a genuine R:R ratio once
back-transformed). Inputs: only §1a (`openPrice` now included). Banned: all §1b.

### 2a. C4 / X7′ — full specification (Change #4, prior round; unblocked in v1.4)

Original X7 compared a trade's *actual* stop distance to the trader's prior median; our predicted
distance *is* that prior median, so the naive ratio is ≈1 by construction — degenerate. X7 in its
original form **cannot be validated.** C4 tests the strictly weaker, admissible claim: *"states in
which traders systematically widen stops are fadeable."*

**`m̂(state)` — locked, estimated on ≤52 only, then frozen.** The ratio below uses raw stop distances
(and hence `openPrice`), which is now confirmed admissible (§1c):

- **Level:** population-pooled across all training accounts (per-account cells too sparse).
- **Per training trade *i* eligible iff** it has a recorded stop **and** the account has ≥1 stop with
  `closeDateTime < i.openDateTime` (the §1 strict rule: equal timestamps excluded and counted). Ratio
  `ρ_i = d_sl_i / M_i`, `M_i` = median of `d_sl` over the account's eligible prior stops.
  `d_sl = |slPrice − openPrice|`; `openPrice` is admissible (§1c).
- **State cells (12) = prior_result × in_drawdown × trade_bucket:** `prior_result ∈ {loss,
  non-loss}` from the most recent `closeDateTime`-eligible closed trade; `in_drawdown ∈ {yes
  (equity_at_open < 5000), no}`; `trade_bucket ∈ {1–3, 4–10, 11+}`.
- **Cell statistic:** `m̂(cell) = median(ρ_i)`. **Minimum support:** 50 eligible training trades/cell.
- **Fallback (descend until ≥50 support):** 12-cell → collapse trade_bucket (4) → collapse
  in_drawdown (2, prior_result only) → global pooled `median(ρ_i)`.
- **Application:** look up the frozen ≤52 `m̂` by the test trade's state; **X7′ = 1 if `m̂ ≥ 1.5`.**

If C4 is null, the conclusion is *"X7 is unsupported,"* not *"the state hypothesis is refuted."*

**Recorded 20 Aug (training-only dry-run, campaigns 33–52) — the frozen selector has ZERO coverage.**
All 12 state cells cleared the ≥50 support requirement and were fitted, but every cell value lies in
**m̂ ∈ [0.7910, 0.9642]** (global 0.9156), so `m̂ ≥ 1.5` selects **0 of 25,165** training trades.
This is structural: `m̂(cell)` is a *median* of `ρ = d_sl / (account's prior median d_sl)`, and a
median of ρ sits near 1 by construction — the dispersion is in the tail (train ρ: p50 0.916,
p75 1.482, p90 2.675, p99 12.219), not the centre.

**The threshold and statistic remain locked at `m̂ ≥ 1.5` (Vedavit, 20 Aug). No redesign.** Standing
reporting rule, declared now, before the holdout is opened:

> **If C4's evaluation coverage is also zero, C4 is reported as NON-ESTIMABLE — effect, CI and
> p-value undefined (not zero, not null-with-a-number). The original X7 remains UNSUPPORTED, exactly
> as §2a already declares; it is not refuted.** C4 continues to occupy its slot in the confirmatory
> family: **the Holm family size stays at four.**

### 2b. P1 is a descriptive re-estimation, NOT a fifth test (Changes #6, prior round)

P1 stays in the clean set (Constraint 1) but sits **outside** the four-test family (family stays at
four; Holm unchanged, Constraint 7). P1 is reported **only as a descriptive historical robustness
re-estimation on previously-analysed data (campaigns ≤52), under the account-clustered bootstrap.**
**No new holdout (53–66) confirmation claim, no correction budget, no test added.** Its
account-clustered CI is descriptive (flagged if it now includes zero, since Stage 2 used a
trade-level bootstrap).

### 2c. P1 formula — locked to the Stage 2 code, with the concurrency leak closed (Change #3, this round)

From `features.py` (`escalation_after_loss`) and `config.py` (`RULE_B_MULTIPLE = 2.5`):

**P1 uses two distinct history clocks, both admissible — state them separately:**
- `prior_lot_mean` keys on **`openDateTime`** — it aggregates a *ticket-time* field (`amount`), which
  is known the moment an earlier trade opens.
- `prior_loss` keys on **`closeDateTime`** — it needs a *resolved outcome* (`netProfit`), which does
  not exist until that earlier trade closes.

- **Reference:** `prior_lot_mean` = mean `amount` over same-campaign tickets with **`openDateTime <
  t.openDateTime`**. (`amount` is entry-time, so an earlier *opened* trade's size is known even if it
  has not yet closed.)
- **`size_ratio` = `amount / prior_lot_mean`.**
- **`prior_loss` = 1** iff the **most recent same-campaign ticket with `closeDateTime < t.openDateTime`**
  had `netProfit < 0`. **Defined by `closeDateTime`, not by sequence order.** C22's one-position rule
  (20 Aug) means an earlier trade is necessarily closed before the next opens, so `closeDateTime`
  eligibility and sequence order **coincide by construction** — the earlier worry that the
  sequence-previous trade could still be open at *t* does not arise structurally. We nonetheless keep
  the `closeDateTime` rule as the operative definition and apply the **§1 strict rule uniformly**:
  any row with `closeDateTime >= t.openDateTime` (including equal timestamps / rounding artefacts,
  ~0.004%) is **excluded from the P1 selection and counted**, unless C22 confirms an immutable
  platform sequence field. (No equivalence is *assumed* from the data; it follows from C22's rule,
  and the rare equal-timestamp cases are excluded rather than tie-broken by ID.)
- **P1 fires iff `size_ratio > 2.5` AND `prior_loss == 1`.** (Strict `>`.)
- **Cold start:** if no eligible prior trade exists or the eligible previous trade did not lose, the
  feature is **NaN = "does not apply,"** never 0. Such rows are excluded and counted.

---

## 3. Targets (restated)

Four decomposed, two-part (hurdle) targets: T1 `p_sl`, T2 `d_sl` (|stop, 47.1%), T3 `p_tp`, T4
`d_tp` (|target, 55.0%). Distances enter estimation on the **`log(distance/openPrice)` scale**
(`openPrice` admissible, §1c), producing `ℓ̂_sl, ℓ̂_tp` (§2).

**Locked interpretive stance:** labels T1–T4 are measured at close and contaminated (43.5% of
stopped trades closed at the stop). The predictor sees only pre-*t* inputs, recovering only the
*habit* component. **Predictive accuracy against the observed label is explicitly NOT the success
criterion**; success = out-of-sample fade signal (§8).

---

## 4. History window and estimator — LOCKED

**Window: hybrid with explicit shrinkage.** Same-campaign estimate where sufficient, shrunk toward
the account estimate, shrunk toward the frozen-≤52 cohort prior. Coverage 94.8%. Justified for this
construct (split-half reliability of a trader's median stop distance = **0.559**, ~5× more
trait-like than any other behaviour); documented as an evidence-based exception.

**Train/test reconciliation (Change #2, prior round).** **Global parameters** (cohort priors,
shrinkage design, `m̂(state)`, normalisation references) are **frozen on ≤52** and never refit on test
data. **Per-trade own-history aggregates** for a test trade use only records with
`closeDateTime < t.openDateTime` (which may include earlier trades from campaigns 53–59 for a
campaign-60 test trade — not leakage; those precede *t* in time). Non-independence of test rows is
why uncertainty is clustered by account (§8), never by trade. **No test-period aggregate is refit.**

**Estimator: shrunken empirical estimates only; no fitted ML (Constraint 8).** Presence (T1,T3) =
shrunken historical usage rate; distance (T2,T4) = shrunken median of `log(distance/openPrice)`,
**shrinkage on the log scale** → `ℓ̂_sl, ℓ̂_tp`; C4 = the one frozen `m̂(state)` term. Rationale
unchanged (scored trials log; unattended Stage 4 re-run; simple beat fitted +$6,539 vs −$881;
Stage 5 explainability).

---

## 5. Shrinkage constant and cold start — LOCKED at k = 3 (Constraint 5)

`estimate = w · own + (1 − w) · fallback`, `w = n/(n+k)`, **k = 3 fixed**, not tuned; `k ∈ {1,3,10}`
reported as robustness only.

| Situation (eligibility per §1) | Estimate | `geometry_source` |
|---|---|---|
| ≥3 eligible prior stops, same campaign | same-campaign, shrunk toward account | `same_campaign` |
| 1–2 eligible prior stops, same campaign | same-campaign ⊕ account blend | `blended` |
| 0 in campaign, ≥1 for account | account estimate, shrunk toward cohort | `account` |
| 0 ever for account | frozen ≤52 cohort prior | `cohort` |
| No eligible prior record exists | excluded and counted | `unavailable` |

Published per prediction: `n_prior_stops_campaign`, `n_prior_stops_account`, `geometry_source`, `w`.
**No eligible trade is silently dropped; unavailable rows are explicitly excluded and counted.**
Required diagnostic: breakdown by `geometry_source`; signal confined to `cohort` is a cohort
artefact, reported as such.

---

## 6. Leakage enforcement in code (built in; not run now)

Both required, neither sufficient: (1) **truncation test** (delete rows at/after *t*, recompute,
require identical); (2) **column-allowlist assertion** (feature function receives only §1a columns;
`closeDateTime` passes through the allowlist strictly as an eligibility key, never as a predictor —
consistency fix). Deterministic, `RANDOM_SEED = 42`, pinned deps.

---

## 7. Train / test boundary — LOCKED (Constraint 6)

**Freeze all global parameters on campaigns ≤ 52.** **Evaluate on 53–66** (14 campaigns, 21,355
trades, 499 accounts), **opened once**; no threshold/cut/definition changes after opening.

**Train-load requirement (added v1.8).** The default (non-gated) path must select campaign **files**
at or below the cutoff and discard the rest **before reading any of them**. Loading the full panel and
filtering afterwards is insufficient — it reads holdout rows into memory. Implemented as
`load_campaigns_upto()`, which prints the campaigns it did *not* read and asserts
`max(campaign) <= 52`.

**R1 — `openPrice` (RESOLVED, 20 Aug).** C22 confirmed it is an immutable entry-time price (§1c);
the blocking gate is lifted and all four tests may be constructed.

**Historical cross-check, non-confirmatory (Change #11, prior round).** If the original 33–49 /
50–66 split is reported, **all parameters are refit using only campaigns ≤ 49** before evaluating
50–66; the result is **labelled historical/non-confirmatory and cannot affect the locked verdict.**

---

## 8. Validation protocol — LOCKED

**Estimand (locked to `validation.py`).** For a selected set S, `θ = mean over i∈S of
(reverseProfit_i / amount_i)` — the **equal-weighted mean of per-trade per-lot fade value**
(size-neutral), **not** `Σ reverseProfit / Σ amount`. **Hurdle is exactly zero.**

**Uncertainty — account-clustered.** Percentile bootstrap, **2,000 resamples, `seed = 42`, clustered
by ACCOUNT** (resample accounts with replacement, pool their selected trades, recompute `θ`). Wider
than Stage 2's trade-level bootstrap; **Stage 2 numbers restated on this basis.**

**Confirmatory decision rule — Holm wired in.** For each of the four tests compute a **two-sided,
null-centred, account-clustered bootstrap p-value**
`p = (1 + #{|θ*_b − θ̂| ≥ |θ̂|}) / (B+1)`, B = 2,000. Order the four and apply **Holm–Bonferroni at
α = 0.05**. **A confirmatory PASS requires Holm-adjusted p < .05** (plus §9 conditions). Percentile
CIs are descriptive only. P1 is outside the family (§2b).

**Baselines are descriptive context only.** Do-nothing (0) and fade-everything are reported alongside
(per-lot mean, edge vs fade-all); **no baseline-beating rule is part of this validation** and no
baseline-comparison test joins the family. "Beat both baselines" belongs to the Stage 3 backtest
(out of scope).

**Robustness, pre-declared:** per-campaign breakdown + sign test; breakdown by `geometry_source`;
coverage beside every edge; in-sample vs out-of-sample gap; `k ∈ {1,3,10}`; the ≤49-refit historical
cross-check (§7).

**Power / MDE.** Before opening the holdout, compute the minimum detectable per-lot effect at 80%
power using only **(a) campaigns-≤52 account-level variance of `θ`** and **(b) each feature's holdout
coverage as a pre-outcome count** (trade/lot counts on 53–66, known without reading any
`reverseProfit`). **No test-period outcome enters the MDE.**

---

## 9. Verdict — LOCKED; the $26 table applies to C2 ONLY (Changes #8/#9 prior, #4 this round)

Evaluated on 53–66; thresholds fixed now. Reference: original contaminated X1 was **+$104.17/lot**;
the 25% attenuation floor is **$26/lot**. **$26 is defined as 25% of the original *X1* effect, so it
is an economic anchor for C2 (the X1 reconstruction) only.**

**C2 (PRIMARY) — the $26 verdict table.** Axes: **H** = Holm-adjusted p < .05? · **M** = point
estimate ≥ $26/lot? · **S** = ≥ 9 of 14 test campaigns positive?

| H | M | S | Verdict | Meaning |
|---|---|---|---|---|
| ✓ | ✓ | ✓ | **PASS** | survives admissible reconstruction |
| ✓ | ✓ | ✗ | **INCONSISTENT** | significant & sizeable but not campaign-robust |
| ✓ | ✗ | ✓/✗ | **SIGNIFICANT-BUT-NEGLIGIBLE** | detectable but below the $26 floor |
| ✗ | ✓ | ✓ | **PARTIAL** | suggestive & consistent but underpowered |
| ✗ | ✓ | ✗ | **INDETERMINATE** | sizeable point, neither significant nor consistent |
| ✗ | ✗ | ✓/✗ | **FAIL** | null and below the economic floor |

**Zero-coverage rule — applies to ANY selector (generalised in v1.9).** If **any** selector in the
confirmatory family selects zero evaluation trades, it is reported as **NON-ESTIMABLE**: `n = 0`,
with **effect, CI and p-value explicitly `undefined`**. It is never described as null, zero-effect,
PASS or FAIL. Its p-value is **retained as `NaN` in the Holm input**, it keeps its slot, and the
declared **family size remains four** — an undefined p frees no correction budget for the others.

**C2 guard (v1.9).** Because C2 is the only test carrying the verdict table, a zero-coverage C2 would
otherwise collapse the H×M×S axes to (False, False, S) and misreport a **FAIL**. Therefore:

> **If C2's evaluation coverage is zero, `c2_verdict()` is NOT called.** The primary line prints
> **`PRIMARY C2 verdict: NON-ESTIMABLE`** — zero coverage, effect/CI/p undefined — and explicitly
> **not** a FAIL. The $26/lot floor and the ≥9/14 campaign-sign condition are not evaluated, because
> there is nothing to compare them against.

**C4 case (recorded v1.8).** If C4 selects zero eval trades it is reported under the rule above, its
zero coverage stated, and the original X7 recorded as **unsupported, not refuted**.

**C1, C3, C4 — no $26 verdict.** Each has no declared economic anchor at the X1 scale (C1 is a
broader population than X1; C3/C4 test different constructs). For each, report: **Holm-adjusted p,
point effect (per-lot), the 14-campaign sign pattern, coverage, and a construct-specific
interpretation** — *not* a PASS/PARTIAL/FAIL against $26. (If C22 or Vedavit later supplies a
pre-declared economic floor for X5′ or X7′, a matching table can be added — but only pre-declared.)

**Headline wording (consistency fix).** **A C2 FAIL is the headline** (reported with the power/MDE
analysis — the sanctioned negative-result route); **non-primary results (C1, C3, C4) are reported
independently**, never folded into a claim about one another. C4's caveat already states X7 is
*unsupported*, not *refuted*. No verdict retroactively invalidates P1, P3, or P7.

---

## 10. Open items — must be resolved before any run

**C22 clarifications (Constraint 10):**
- **Q1 — `openPrice` — RESOLVED (20 Aug).** C22: *"only one fixed position may be open at a time;
  traders cannot scale in or modify the position; they must close it and open a new trade; treat
  `openPrice` as an immutable entry-time field."* No longer a blocker.
- **Q2 — executability / size selection (open, non-blocking).** Whether `reverseProfit` is achievable
  at size on the largest-risk trades. **X6 is out of scope here, not proven inadmissible**; its
  executability audit is separately scoped. The **same size-selection caveat applies to P1** (fires on
  `size_ratio > 2.5`, selecting unusually large trades).
- **Q3 — immutable sequence field (open, non-blocking; nice-to-have).** Does the platform expose a
  monotonic trade-sequence field that proves close-before-open ordering? If yes, equal-timestamp
  history rows (currently excluded and counted, §1) could be recovered, marginally improving
  coverage. If no, the conservative exclusion stands — it is safe, just slightly lossy. **This does
  not gate the validation.**

**Vedavit sign-offs — ALL APPROVED as written (20 Aug):**
- **D1 ✅** — P1 is a descriptive re-estimation outside the four-test family, no holdout claim (§2b).
- **D2 ✅** — the four-test family {C2, C1, C3, C4} is complete; no fifth added after results are seen.
- **D3 ✅** — `k = 3` confirmed.
- **D4 ✅** — the $26/lot (25%) floor governs **C2 only**; C1/C3/C4 have no economic floor unless one
  is pre-declared (§9).

**Q1 resolved; D1–D4 approved (20 Aug). The notebook is built and has passed a training-only
real-data dry run (campaigns 33–52; both leakage guards 200/200; §10c unexecuted). The validation is
NOT executed until Vedavit gives an explicit run instruction.** (Q2 is a separate executability audit that does not gate
this validation, but caveats P1's size selection.)
