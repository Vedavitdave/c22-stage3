# Stage 3 — Leakage-Safe Validation Specification (LOCKED)

**Status:** LOCKED FOR REVIEW. No code, no modelling, no optimisation until Vedavit signs off.
**Version:** 1.0 — 19 August 2026. Supersedes `C22_Stage3_Predictor_Methodology_v0.1.md`.
**Scope:** Leakage-safe *validation* of the two Stage 2 signal classes that touch stop/target
geometry, plus a leakage-safe re-check of the surviving admissible sizing signal (P1). This
document does **not** cover Stage 3 model building, feature combination, or backtest optimisation
(Phases 3–4 of the project plan). That is deliberately out of scope here (Constraint 8).

**Governing principle (unchanged from v0.1 §7):** for any trade *t*, every input used to
construct a feature or fit a parameter must be information that existed **strictly before *t*
opened**. All parameters are fitted on training campaigns only; the holdout is opened once.

---

## 0. What changed since v0.1 — the blocking question is resolved

v0.1 §0 was blocked on one question: is `amount` a close-time field (mutated by partial closes)?
If it were, P1 — our only Holm-surviving admissible signal — would be inadmissible and the clean
baseline would be empty.

**C22 has now confirmed, in writing:** `amount` is the **final / full position size at trade
entry** and does **not** reflect partial closes.

**Consequence:** `amount` is admissible as an order-time field. **P1 (size-escalation) stays in
the clean feature set** (Constraint 1). §0 is closed.

**One residual from the same v0.1 table is NOT closed** — see §7, item R1 (`openPrice`).

---

## 1. Field ledger — admissible vs banned, with reasons (Constraint 9)

This is the single source of truth for the code's column allowlist (§6, enforcement). If a field
is not on the ADMISSIBLE list, the feature-construction function must not receive it.

### 1a. ADMISSIBLE — resolved strictly before *t* opens

| Field / derived quantity | Source of admissibility | Used by |
|---|---|---|
| `amount` (current trade) | **C22-confirmed entry-time full size; no partial-close mutation** | P1, per-lot denominator, sizing features |
| `side`, `openDateTime`, `campaign`, hour-of-day (current) | On the ticket at submission | State & routing |
| `openPrice` (current) | Order-time **subject to residual R1** (average-fill doubt not yet cleared) | Distance normalisation `log(d/openPrice)`, market-state |
| Prior-trade plan geometry: shrunken median `log(d_sl/openPrice)`, `log(d_tp/openPrice)`, prior stop-usage rate, prior target-usage rate, IQR of prior log-distances, prior counts | Computed only over the trader's **strictly earlier closed** trades (concurrency 0.004%) | X1′, X5′, X7′ |
| Prior sizing: `prior_lot_mean`, `size_ratio`, dispersion of prior lots | Prior trades only; `amount` now confirmed entry-time | P1 |
| Prior outcomes: `prior_netProfit`, `prior_loss`, `prior_loss_streak`, prior win rate | Outcomes of **earlier** trades, fully resolved at *t*'s open (the Stage 2 standing exception) | P1, X7′ state term |
| Challenge state at open: `equity_at_open`, `pnl_pct`, `dist_to_breach_pct`, `dist_to_target_pct`, `in_drawdown`, `trade_number`, `mins_since_first_entry` | Derived from the $5,000 constant + cumulative `netProfit` of **prior closed** trades | X7′ state term, robustness strata |
| Market state at open: `mkt_ret_5m/15m/30m`, `mkt_vol_15m`, `against_trend` | Built from the pooled price path of fills occurring **before** *t*; available live | X7′ state term |
| Cohort prior (stop-usage rate, median distance) from **strictly earlier campaigns only** | Cold-start fallback only; computed on earlier campaigns because usage rate trends 0.66→0.43 over the window | Cold-start (§5) |

### 1b. BANNED — never permitted, in any form (presence, distance, ratio, transform)

| Banned field / class | Why |
|---|---|
| `slPrice`, `tpPrice` (current trade) | **Close-time fields.** 43.5% of stopped trades closed *at* the stop, so these encode the exit. This is the contamination Stage 3 exists to remove. |
| `closePrice`, `closeDateTime`, `durationSec` | Realised at/after close |
| `profit`, `netProfit`, `commission`, `swap` (current trade) | Realised at close |
| `reverseProfit`, `pl_per_lot` (current trade) | **This is the target.** Never an input. |
| Any exit-mechanism indicator (hit-stop / hit-target flag) | Realised at close |
| Equity *after* this trade | Post-*t* |
| Any later trade / later campaign / later equity, any account | Future information |
| Any modification made after entry | Post-*t* by definition |
| **Full-panel statistics** — any percentile, median, winsor bound, standardisation constant, shrinkage weight, or cohort prior fitted on all campaigns | Silently spans the train/test split; **must be fitted on training campaigns only** (Constraint 6) |
| The current row's own label in its own predictor input | Within-row leak; leave-one-out required for any within-account aggregate. **This is exactly how `slPrice` escaped the truncation test.** |

---

## 2. The four confirmatory tests — LOCKED (Constraints 2, 3, 7)

The confirmatory family is **fixed at exactly four tests** and closed as of this document. All four
are **reconstructed** geometry features: they use only pre-*t* history to *predict* a trader's
habitual stop/target geometry, and then test whether that prediction carries fade signal. **No
observed close-time SL/TP geometry appears in any of them** (Constraint 2).

Predicted quantities: `p̂_sl`, `d̂_sl`, `p̂_tp`, `d̂_tp` — each a shrunken empirical estimate over the
trader's strictly-earlier trades (construction in §4–5). Thresholds below are declared **now**,
before the holdout is opened (Constraint 4).

| # | Test | Definition (feature fires when…) | Population | Notes |
|---|---|---|---|---|
| **C1** | **X1′-all** | `r̂ = d̂_tp / d̂_sl < 1` (predicted adverse risk:reward; normalisation cancels) | Every trade with a geometry estimate | **Primary test** — drives the headline verdict (§8) |
| **C2** | **X1′-both** | `r̂ < 1` **AND** `p̂_sl > 0.5` **AND** `p̂_tp > 0.5` | Trades predicted to carry both legs — closest analogue to the original X1 population | Secondary |
| **C3** | **X5′** | `p̂_sl > 0.5` **AND** `p̂_tp < 0.5` (predicted protection without a target) | Every trade with a geometry estimate | Secondary; 0.5 is the natural decision boundary, declared not searched |
| **C4** | **X7′** | `m̂(state) ≥ 1.5`, where `m̂(state)` = predicted ratio of stop distance to the trader's own prior median, conditional on pre-trade state (prior outcome, drawdown, trade number), estimated on training campaigns | Every trade with a state estimate | **Weaker hypothesis than original X7** — see §2a |

**Inputs to all four:** only the ADMISSIBLE fields in §1a. **Banned from all four:** everything in
§1b, and in particular any observed `slPrice`/`tpPrice`-derived quantity (Constraint 2).

### 2a. Standing caveat on C4 (X7′) — locked, not to be re-litigated after results

Original X7 compared a trade's **actual** stop distance to the trader's prior median. Our predicted
distance *is* a shrunken version of that prior median, so a naive reconstruction gives a ratio ≈ 1
**by construction** and is mathematically degenerate. The original X7 signal necessarily came from
the **deviation** of the actual stop from the norm — the component that is unobservable at open.
Therefore: **original X7 cannot be validated.** C4 tests only the strictly weaker claim *"states in
which traders systematically widen stops are fadeable."* If C4 is null, the conclusion is *"X7 is
unsupported"*, **not** *"the state hypothesis was refuted"* — power is expected to be low.

### 2b. P1 is NOT one of the four — it is the admissible baseline (decision point D1)

P1 (size escalation: current `amount` ≥ 2.5× a reference **and** the prior trade was a loss) was
already Holm-confirmed in Stage 2 on clean fields, and both its inputs are admissible (current
`amount` = confirmed entry-time; prior loss = resolved before open). It therefore stays in the
**clean feature set** (Constraint 1) but sits **outside** the four-test confirmatory family so the
family stays fixed at four and the pre-declared correction is unchanged (Constraint 7).

However — its Stage 2 confirmation used a **trade-level** bootstrap. This spec mandates an
**account-clustered** bootstrap (§8), which widens intervals materially; P1 may no longer exclude
zero. So P1 is **re-reported** under the account-clustered bootstrap as a baseline robustness
check. This is a re-estimation of an already-confirmed result under a stricter variance estimator,
**not a new hypothesis** — it consumes no correction budget and adds no test to the family. Its
result is reported with its account-clustered CI and flagged if it widens to include zero.

> **Decision D1 for Vedavit:** confirm P1 sits outside the four-test family (baseline re-check),
> not as a fifth confirmatory test. Adding it as a fifth would change the correction.

---

## 3. Targets (unchanged from v0.1 §1, restated for the lock)

Four decomposed targets, two-part (hurdle) structure so an undefined distance is never imputed onto
a trade that had no stop:

| # | Target | Definition | Support |
|---|---|---|---|
| T1 | `p_sl` | P(trade has a recorded stop) | all trades |
| T2 | `d_sl` | Stop distance, **conditional on a stop existing** | 47.1% |
| T3 | `p_tp` | P(trade has a recorded target) | all trades |
| T4 | `d_tp` | Target distance, **conditional on a target existing** | 55.0% |

Distances are expressed as `log(distance / openPrice)`: dividing by entry price makes them
dimensionless (gold ranged ~4,149–5,229 across campaigns 33–66), and the log tames right-skew. The
R:R ratio is invariant to this normalisation.

**Locked interpretive stance (do not weaken in the brief):** the labels T1–T4 are measured at close
and are contaminated (43.5% of stopped trades closed at the stop). The **predictor** sees only
pre-*t* inputs, so it recovers only the *habit* component, not the trade-specific one. Consequently
**predictive accuracy against the observed label is explicitly NOT the success criterion** — fitting
the contaminated label well would mean fitting the contamination. Success is judged **only** by
whether the reconstructed features carry fade signal out-of-sample (§8).

---

## 4. History window and estimator — LOCKED

**Window: hybrid with explicit shrinkage (v0.1 §4 option C).** Same-campaign estimate where
sufficient, shrunk toward the account estimate, shrunk toward the earlier-campaign cohort prior.
Coverage 94.8% (≥1 prior stopped trade). Justified specifically for this construct: split-half
reliability of a trader's median stop distance is **0.559** (~5× more trait-like than any other
behaviour in the panel), so cross-campaign evidence is appropriate here and is documented as an
evidence-based exception to the Stage 2 same-campaign-primary hierarchy.

Cross-campaign history for a test trade may include earlier campaigns inside the eval window (e.g.
campaign 60 using 53–59). This is **not leakage** — those trades occurred earlier in time and would
be available live — but it does make test rows non-independent, which is exactly why uncertainty is
clustered by account (§8), never by trade.

**Estimator: shrunken empirical estimates only. No fitted ML model (Constraint 8).**
- Presence (T1, T3): the trader's historical usage rate, shrunk.
- Distance (T2, T4): shrunken median of `log(distance / openPrice)`.
- C4 only: one multiplicative state term `m̂(state)`, estimated on training campaigns.

Rationale (locked): the trials log is scored, and a shrunken mean has no hyperparameter search;
Stage 4 freezes and re-runs this unattended, so deterministic arithmetic reproduces exactly; we have
direct evidence simple beat fitted on this data (+$6,539 exogenous 2.5× threshold vs −$881
walk-forward-fitted); explainability is a Stage 5 defence criterion. Any fitted model, if ever added,
is a separate pre-registered increment with its own correction — never a substitute.

---

## 5. Shrinkage constant and cold start — LOCKED at k = 3 (Constraint 5)

Shrinkage: `estimate = w · own + (1 − w) · fallback`, with `w = n / (n + k)`.
**`k` is fixed at 3 by declaration.** It is not tuned. Sensitivity to `k ∈ {1, 3, 10}` is reported
as robustness only, never as selection. No documented methodological reason to depart from k = 3
exists at this time (Constraint 5).

No trade is dropped and no value silently imputed; every trade gets an estimate **and** a
`geometry_source` provenance label:

| Situation | Estimate | `geometry_source` |
|---|---|---|
| ≥3 prior stopped trades, same campaign | same-campaign, shrunk toward account | `same_campaign` |
| 1–2 prior stopped trades, same campaign | same-campaign ⊕ account blend | `blended` |
| 0 in campaign, ≥1 for account | account estimate, shrunk toward cohort | `account` |
| 0 ever for account | earlier-campaign cohort prior | `cohort` |
| No earlier campaign exists (campaign 33) | excluded, reported as coverage cost | `unavailable` |

Published with every prediction: `n_prior_stops_campaign`, `n_prior_stops_account`,
`geometry_source`, per-trade weight `w`. **Required diagnostic:** results broken down by
`geometry_source`; if signal lives only in the `cohort` tier it is a cohort artefact, not a
trader-level behaviour, and reported as such.

---

## 6. Leakage enforcement in code — LOCKED (belongs in the eventual implementation, not run now)

Two independent checks, both must pass:
1. **Truncation test** (carried from Stage 2): delete all rows at/after *t*, recompute *t*'s
   features, require identical values. Catches temporal leaks.
2. **Column-allowlist assertion** (NEW — this is what would have caught `slPrice`): the
   feature-construction function receives only the explicitly permitted §1a columns; referencing any
   other column raises. Catches within-row leaks that the truncation test cannot.

Neither is sufficient alone. Both are required.

---

## 7. Train / test boundary — LOCKED (Constraint 6)

**Fit on campaigns ≤ 52.** Every parameter — shrinkage weights, cohort priors, the `m̂(state)`
multiplier, all normalisation constants — estimated on training campaigns only. No test-campaign
information may influence feature construction.

**Evaluate on campaigns 53–66** (14 campaigns, 21,355 trades, 499 accounts), **opened once**. No
threshold, cut, or definition changes after the holdout is opened (Constraint 4). Our original
33–49 / 50–66 split is reported alongside the common split as robustness.

**R1 — residual admissibility flag on `openPrice`:** v0.1 §0 flagged that `openPrice` may be an
*average fill price* that a scale-in would update after entry. C22's confirmation covered `amount`,
not `openPrice`. It is *plausibly* cleared as a side-effect (if `amount` is fixed at entry with no
scale-in, `openPrice` is a single-fill order-time price), but that is an **inference, not a
confirmation**, and `openPrice` is the denominator of every distance/ratio feature. **This needs a
one-line C22 confirmation before code is written** (§9, item Q1).

---

## 8. Validation protocol — LOCKED

**Metric:** `reverseProfit / amount` (per-lot fade edge). **Hurdle is exactly zero — the $7/lot
commission is already inside the `reverseProfit` target and is never subtracted again.**

**Baselines, both of which the signal must beat:** do nothing (0) and fade everything.

**Uncertainty:** percentile bootstrap, **2,000 resamples, clustered by ACCOUNT** (accounts resampled
whole; all trades from one account move together). This is materially wider than the Stage 2
trade-level bootstrap; **Stage 2 numbers are restated on this basis for comparability.**

**Multiple-testing correction — LOCKED:** the confirmatory family is **{C1 X1′-all, C2 X1′-both,
C3 X5′, C4 X7′} — four tests, closed.** **Holm–Bonferroni at α = 0.05 across these four.** Anything
beyond these four is exploratory and labelled as such. P1's baseline re-check (§2b) is outside the
family and consumes no correction budget.

**Robustness, all pre-declared:** per-campaign breakdown across the 14 test campaigns + sign test;
breakdown by `geometry_source`; coverage (trade count + panel share) reported beside every edge;
explicit in-sample (≤52) vs out-of-sample (53–66) gap; shrinkage sensitivity `k ∈ {1,3,10}`;
original 33–49 / 50–66 split.

**Power:** before opening the holdout, compute the minimum detectable per-lot effect at 80% power
given the account-clustered variance and each feature's coverage. C22 explicitly asks what size of
edge we *would* have found; a null with a stated detection floor is a result, a null without one is
not.

---

## 9. Failure condition — LOCKED, anchored on C1 (X1′-all)

Evaluated on campaigns 53–66. **Thresholds fixed now; not revised after seeing results**
(Constraint 4). Reference point: the original contaminated X1 was **+$104.17/lot**; the 25%
attenuation floor is **$26/lot**. The headline verdict is decided on **C1 (X1′-all)**, the primary
test; C2/C3/C4 are reported under Holm but do not drive the headline.

| Verdict | Criteria (C1, account-clustered) | Conclusion |
|---|---|---|
| **PASS** | CI excludes zero **and** ≥ 9 of 14 test campaigns positive | Behaviour is real and survives admissible reconstruction |
| **PARTIAL** | CI includes zero, point estimate **≥ $26/lot**, **and** ≥ 9 of 14 campaigns positive | Suggestive but underpowered; reported as such, not as a finding |
| **FAIL** | CI includes zero **and** point estimate **< $26/lot** | The original X1/X5/X7 results were primarily close-time contamination and do not survive admissible reconstruction |

Standing declarations:
- **C4/X7 is already declared non-reconstructible** (§2a). A null C4 means X7's Stage 2 result is
  unsupported and cannot be rehabilitated by this data.
- A **FAIL is reported as the headline**, with the power analysis showing what we could have
  detected — the sanctioned "report the negative result" route.
- A FAIL does **not** retroactively invalidate P1, P3, or P7, which never used `slPrice`/`tpPrice`.

---

## 10. Open items — must be decided before any code is written

**C22 clarifications still needed (Constraint 10):**
- **Q1 — `openPrice`:** confirm it is the order-time entry price, not a post-entry average fill
  updated by scale-ins. Cleared by inference from the `amount` answer, not by statement. It is the
  denominator of every distance feature. *(one-line question, project-scale consequence — §7 R1)*
- **Q2 — X6 executability:** whether `reverseProfit` is achievable at size on the largest-risk
  trades. X6 is inadmissible under this reconstruction anyway, but the same question applies to any
  surviving signal that selects unusually large trades (relevant to P1, which selects on size).

**Vedavit sign-offs needed before implementation:**
- **D1** — P1 sits outside the four-test family as a baseline re-check (§2b).
- **D2** — the four-test confirmatory family {X1′-all, X1′-both, X5′, X7′} is complete; no fifth test
  will be added after results are seen.
- **D3** — `k = 3` confirmed as the declared shrinkage constant.
- **D4** — the $26/lot (25%) attenuation floor in §9 is an acceptable FAIL threshold.

**Nothing in this document is executed until Q1 is answered and D1–D4 are confirmed.**
