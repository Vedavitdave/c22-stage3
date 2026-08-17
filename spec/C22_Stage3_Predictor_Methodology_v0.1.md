# Methodology Specification — Pre-Trade Stop/Target Geometry Predictor

**Status:** DRAFT FOR REVIEW. No implementation until approved.
**Version:** 0.1 — 15 August 2026
**Purpose:** Rebuild X1, X5, X7 on admissible (pre-trade) inputs after `slPrice` / `tpPrice`
were identified as close-time fields.
**Governing principle:** for trade *t*, every input must be information that existed strictly
before *t* opened. Predictor fitted on campaigns ≤52 only; evaluated on 53–66, looked at once.

---

## 0. Prior question that must be resolved before this spec is executed

`slPrice` was assumed to be an order-time field for two stages, and was explicitly cleared by
C22's Stage 1 review ("your stop-loss use is order-time and descriptive"). It was not. The
same assumption is currently unverified for **every other mutable field**, and one of them
carries our only surviving result:

| Field | Why it might be close-time | What depends on it |
|---|---|---|
| **`amount`** | A partial close would reduce recorded lots after entry | **P1 — our only Holm-surviving admissible signal** — plus every sizing feature and the per-lot denominator itself |
| `openPrice` | Recorded as an *average fill price*; scaling into a position would update it | Every distance and ratio feature |
| `tpPrice` | C22 already flags the same doubt | X1', X5' |

**Recommendation: put this to C22 in writing before Phase 2 begins.** If `amount` is
post-trade mutable, P1 is inadmissible and the admissible baseline in Phase 1 is empty — which
changes the entire Stage 3 strategy. This is a five-minute question with a project-scale answer,
and we have already paid once for not asking it.

---

## 1. Target

Four separate targets, deliberately decomposed rather than modelled as one quantity.

| # | Target | Definition | Support |
|---|---|---|---|
| T1 | `p_sl` | Probability the trade has a recorded stop | all trades |
| T2 | `d_sl` | Stop distance **conditional on a stop existing** | 47.1% of trades |
| T3 | `p_tp` | Probability the trade has a recorded target | all trades |
| T4 | `d_tp` | Target distance **conditional on a target existing** | 55.0% of trades |

**Why presence and distance are separated.** A distance is undefined when no stop exists.
Modelling them jointly forces an imputed distance onto trades that never had one, which invents
behaviour — the same error our Stage 2 cold-start policy explicitly refused. A two-part
(hurdle) structure keeps the two questions distinct and lets each carry its own uncertainty.

**Why distances are expressed as `log(distance / openPrice)`.** Two reasons. Scale: gold ranged
roughly 4,149–5,229 across campaigns 33–66, so a fixed price distance is not comparable across
time; dividing by entry price makes it dimensionless. Shape: distances are strictly positive and
right-skewed, so a log transform makes a median/mean estimate well behaved. The R:R ratio is
unaffected by the normalisation because it cancels.

**A necessary interpretive caveat on the labels.** T1–T4 are measured at close, and 43.5% of
trades carrying a stop closed *at* that stop. The labels are therefore contaminated: `p_sl`
blends "this trader habitually uses stops" with "this trade was stopped out."

This does **not** make the *prediction* inadmissible. Because the predictor sees only pre-trade
inputs, it cannot recover the trade-specific component; it can only recover the habit component.
The prediction is a clean estimate of habitual geometry.

Two consequences that must be stated in the brief:

1. We are predicting *"the geometry this trader typically ends up with,"* not *"the geometry they
   set at open."* The latter is unobservable in this dataset.
2. **Predictive accuracy against the observed label is not the success criterion.** Fitting the
   contaminated label well would mean fitting the contamination. Model quality is judged only by
   whether the reconstructed features carry fade signal out-of-sample (§8).

---

## 2. Allowed inputs

Every input below is resolved strictly before *t* opens. Admissibility argument given for each.

### A · Trader's own prior plan geometry (the core signal)

Computed over the trader's strictly earlier trades:

- shrunken median of `log(d_sl / openPrice)` over prior trades with a stop
- shrunken median of `log(d_tp / openPrice)` over prior trades with a target
- prior stop-usage rate; prior target-usage rate
- dispersion (IQR) of prior log distances — a consistency measure
- counts: prior trades, prior trades with a stop, prior trades with a target

**Admissible:** every value comes from trades that closed before *t* opened. Concurrency is
0.004%, so "prior trade" and "prior *closed* trade" are the same set in practice.

### B · Prior sizing behaviour

`prior_lot_mean`, `size_ratio`, dispersion of prior lots. **Admissible** — prior trades only.
*Conditional on §0 resolving `amount` as order-time.*

### C · Prior outcomes

`prior_netProfit`, `prior_loss`, `prior_loss_streak`, prior win rate. **Admissible** — these are
outcomes of *earlier* trades, fully resolved at *t*'s open. This is the same standing exception
we established in Stage 2: prior outcomes are known; the current outcome is not.

### D · Current trade's order-time fields

`amount`, `side`, `openPrice`, `openDateTime`, `campaign`, hour-of-day. **Admissible** — present
on the ticket at submission. *Subject to §0.*

### E · Challenge state at open

`equity_at_open`, `pnl_pct`, `dist_to_breach_pct`, `dist_to_target_pct`, `in_drawdown`,
`trade_number`, `mins_since_first_entry`. **Admissible** — derived from the $5,000 constant plus
cumulative `netProfit` of prior closed trades. Concurrency ≈ 0 means no floating P&L is missing.

### F · Market state as of open

`mkt_ret_5m/15m/30m`, `mkt_vol_15m`, `against_trend`, built from the pooled price path of fills
occurring **before** *t*. **Admissible** — and available live, since C22 has its own feed.

### G · Cohort prior from earlier campaigns only

Cohort-average stop-usage rate and median distance, computed over campaigns strictly earlier
than *t*'s campaign. **Admissible** — used only as the final cold-start fallback (§5). Note the
cohort stop-usage rate trends over the window (0.66 → 0.43), so it must be computed from earlier
campaigns rather than pooled across all of them.

---

## 3. Banned inputs — never permitted

**Current trade, after entry:**

- `slPrice`, `tpPrice` — in any form: presence, distance, ratio, or any transform
- `closePrice`, `closeDateTime`, `durationSec`
- `profit`, `netProfit`, `commission`, `swap`
- `reverseProfit`, `pl_per_lot` — the target; never an input
- whether the trade hit its stop or target; any exit-mechanism indicator
- equity *after* this trade

**Anything from the future:**

- any later trade, by this account or any other
- any later campaign
- account equity at any later time
- any modification made after entry

**Statistics that silently span the split — the subtle category:**

- any percentile, median, winsorisation bound, standardisation constant, shrinkage weight or
  cohort prior computed on the **full** panel. All must be fitted on campaigns **≤52 only**.
- the current row's own label when computing its own predictor input (leave-one-out required for
  any within-account aggregate)

**Enforcement.** The existing truncation test (delete later rows, recompute, require identical
values) cannot catch a within-row leak — that is exactly how `slPrice` escaped. Phase 4 must
therefore add a **column-allowlist assertion**: the feature-construction function receives only
an explicitly permitted set of columns, and referencing anything else raises. Both checks run;
neither is sufficient alone.

---

## 4. History window

| | Coverage (≥1 prior stopped trade) | Leakage risk | Live availability | Stage 2 hierarchy |
|---|---|---|---|---|
| **A · Same-campaign only** | **55.1%** (41.3% at ≥2, 32.7% at ≥3) | Lowest | Yes | Consistent — this was our declared primary tier |
| **B · Cross-campaign** | **94.8%** (83.9% at ≥5, 71.6% at ≥10) | Zero if restricted to strictly earlier trades | Yes — 499/502 accounts are repeat entrants | Departure — cross-campaign was our secondary tier |
| **C · Hybrid with shrinkage** | 94.8% | Zero, same restriction | Yes | Respects the hierarchy by *preferring* same-campaign evidence |

**On a possible objection to B.** For a test trade in campaign 60, cross-campaign history includes
campaigns 53–59, which sit inside the evaluation window. This is **not** leakage: those trades
occurred earlier in time than *t* and would genuinely be available at live decision time. It does
mean test observations are not mutually independent — which is precisely why uncertainty is
clustered by account (§8), not by trade.

**On the departure from our Stage 2 hierarchy.** Stage 2 made same-campaign primary because trait
variance was only ~8–10% for the behaviours we measured. That reasoning does not transfer here:
the split-half reliability of a trader's median stop distance is **0.559** — roughly five times
more trait-like than anything else in the panel. The construct being predicted is unusually
stable, so cross-campaign evidence is appropriate **for this construct specifically**. This is an
evidence-based exception, documented as such, not a convenience.

### Recommendation: **C — hybrid with explicit shrinkage.**

Same-campaign estimate where sufficient, shrunk toward the account estimate, shrunk toward the
cohort prior. It achieves 94.8% coverage, degrades gracefully rather than cliff-edging, keeps the
Stage 2 preference ordering intact, and is defensible as something C22 could compute live.

---

## 5. Cold start

No trade is dropped and no value is silently imputed. Every trade receives an estimate **and** a
provenance label.

Shrinkage: `estimate = w · own + (1 − w) · fallback`, with `w = n / (n + k)`.
**`k` is fixed at 3 by declaration in this document.** It is not tuned. Sensitivity to
`k ∈ {1, 3, 10}` is reported as robustness, never as selection.

| Situation | Estimate used | `geometry_source` |
|---|---|---|
| ≥3 prior stopped trades in the same campaign | same-campaign, shrunk toward account | `same_campaign` |
| 1–2 prior stopped trades in the same campaign | blend of same-campaign and account | `blended` |
| 0 in campaign, ≥1 for the account | account estimate, shrunk toward cohort | `account` |
| 0 ever for this account | cohort prior from earlier campaigns only | `cohort` |
| No earlier campaign exists (campaign 33) | excluded from the reconstructed analysis, reported as a coverage cost | `unavailable` |

**Published alongside every prediction:** `n_prior_stops_campaign`, `n_prior_stops_account`,
`geometry_source`, and a per-trade shrinkage weight `w`.

**Required diagnostic.** Results must be reported broken down by `geometry_source`. If the signal
lives only in the `cohort` tier, it is a cohort-level artefact rather than a trader-level
behaviour, and must be reported as such.

---

## 6. Model complexity

**Recommendation: shrunken empirical estimates. No fitted machine-learning model.**

- **Presence (T1, T3):** the trader's historical usage rate, shrunk as in §5.
- **Distance (T2, T4):** shrunken median of `log(distance / openPrice)`.
- **Optional single state adjustment:** one multiplicative term on distance conditional on prior
  outcome, estimated on ≤52 — required for X7' (§7) and admissible only if declared now.

Reasons, in order of weight:

1. **The trials log is now a scored deliverable.** Every model family and hyperparameter we try
   enlarges the correction we must apply. A shrunken mean has no hyperparameter search.
2. **Stage 4 freezes and runs this unattended.** Deterministic arithmetic reproduces exactly;
   a fitted model adds version, seed and environment risk for no demonstrated gain.
3. **We have direct evidence that simple beat fitted on this data** — the exogenous 2.5×
   threshold returned +$6,539 where a walk-forward-fitted threshold returned −$881.
4. **Explainability is a Stage 5 defence criterion.** "This trader's last several stops averaged
   X" is defensible live; a gradient-boosted estimate of the same quantity is not more true.

If a fitted model is added later it must be declared as a **separate, pre-registered increment**
with its own correction, and reported alongside the simple version, never instead of it.

---

## 7. Reconstructed features

Predicted quantities are written `p̂_sl`, `d̂_sl`, `p̂_tp`, `d̂_tp`. Thresholds are declared here,
before any holdout evaluation.

### X1′ — predicted adverse risk:reward

`r̂ = d̂_tp / d̂_sl` (normalisation cancels). **X1′ = 1 if r̂ < 1.**

Reported in two pre-declared variants, both stated regardless of outcome:

- **X1′-all** — every trade with a geometry estimate
- **X1′-both** — restricted to `p̂_sl > 0.5 AND p̂_tp > 0.5`, the closest analogue to the original
  X1 population, which was defined only where both legs were observed

### X5′ — predicted protection without a target

**X5′ = 1 if `p̂_sl > 0.5 AND p̂_tp < 0.5`.** The 0.5 cut is the natural decision boundary and is
declared, not searched.

### X7′ — stop widened relative to own norm

**X7 is not reconstructible in its original form, and this must be stated plainly.**

The original compared a trade's *actual* stop distance to the trader's prior median. Our predicted
distance *is* (a shrunken version of) that prior median, so the naive reconstruction gives a ratio
of ≈1 by construction. The feature would be mathematically degenerate.

X7's signal therefore necessarily came from the *deviation* of the actual stop from the norm —
precisely the component that is unobservable at open. **The original X7 result cannot be
validated.**

The only admissible substitute is a *predicted* deviation driven by pre-trade state:

> Estimate on campaigns ≤52 a multiplier `m̂(state)` = expected ratio of stop distance to the
> trader's own prior median, conditional on pre-trade state (prior outcome, drawdown, trade
> number). **X7′ = 1 if `m̂ ≥ 1.5`.**

This tests a strictly weaker hypothesis — *"states in which traders systematically widen stops are
fadeable"* rather than *"trades where the stop was widened are fadeable."* Expected power is much
lower. If it returns null, the correct conclusion is that X7 is unsupported, not that the state
hypothesis was refuted.

---

## 8. Validation

**Fitting.** Every parameter — shrinkage weights, cohort priors, the `m̂(state)` multiplier, all
normalisation constants — estimated on **campaigns ≤52 only**.

**Evaluation.** Campaigns **53–66** (14 campaigns, 21,355 trades, 499 accounts), examined once.
No threshold, cut, or definition changes after the holdout is opened.

**Metric.** `reverseProfit / amount`. **Hurdle is exactly zero — the $7/lot is already inside the
target and is not subtracted again.**

**Baselines, both of which must be beaten.** Do nothing (0) and fade everything.

**Uncertainty.** Percentile bootstrap, **2,000 resamples, clustered by account** — accounts are
resampled whole, so all trades from one account move together. Trades from one account are not
independent observations. This will produce materially wider intervals than our Stage 2
trade-level bootstrap, and Stage 2 numbers must be restated on the same basis for comparability.

**Robustness, all pre-declared:**

- per-campaign breakdown across the 14 test campaigns, plus a sign test
- breakdown by `geometry_source` (§5)
- coverage reported alongside edge — trade count and share of the panel
- in-sample (≤52) versus out-of-sample (53–66) gap reported explicitly
- shrinkage sensitivity `k ∈ {1, 3, 10}`
- our original split (33–49 / 50–66) reported alongside the common split

**Multiple testing.** The confirmatory family is declared now and closed: **X1′-all, X1′-both,
X5′, X7′ — four tests.** Holm–Bonferroni at α = 0.05 across these four. Anything examined beyond
these four is exploratory and labelled as such.

**Power.** Before opening the holdout, compute the minimum detectable per-lot effect at 80% power
given the account-clustered variance and the coverage of each feature. C22 explicitly asks what
size of edge we *would* have found. A null with a stated detection floor is a result; a null
without one is uninformative.

---

## 9. Failure condition — declared in advance

Evaluated on campaigns 53–66. **These thresholds are fixed now and will not be revised after
seeing results.** Reference point: the original contaminated X1 was **+$104.17/lot**.

| Outcome | Criteria (X1′, account-clustered) | Conclusion |
|---|---|---|
| **PASS** | CI excludes zero **and** ≥9 of 14 test campaigns positive | The behaviour is real and survives admissible reconstruction |
| **PARTIAL** | CI includes zero, point estimate **≥ $26/lot** (≥25% of original), and ≥9 of 14 campaigns positive | Suggestive but underpowered; reported as such, not as a finding |
| **FAIL** | CI includes zero **and** point estimate **< $26/lot** | **The original X1/X5/X7 results were primarily caused by close-time contamination and do not survive admissible reconstruction** |

Additional standing declarations:

- **X7 is already declared non-reconstructible** in its original form (§7). If X7′ is null, we
  report that X7's Stage 2 result is unsupported and cannot be rehabilitated by this data.
- A FAIL verdict is reported as the headline finding, not buried. It is the "report the negative
  result" route C22 explicitly sanctions, and it will be accompanied by the power analysis
  showing what we could have detected.
- A FAIL verdict does **not** retroactively invalidate P1, P3 or P7, which never used `slPrice`
  or `tpPrice` — subject to §0.

---

## 10. Open items requiring a decision before implementation

1. **§0 — the `amount` question.** Must go to C22 first. If `amount` is post-trade mutable, the
   Phase 1 admissible baseline is empty and Stage 3 strategy changes entirely.
2. **Confirm the four-test confirmatory family** (§8) is complete. Adding a fifth after results
   are seen invalidates the correction.
3. **Confirm `k = 3`** as the declared shrinkage constant.
4. **Confirm the $26/lot (25%) attenuation floor** in §9 is an acceptable failure threshold.
5. **Separately, and independently of this spec:** the X6 executability question C22 raised —
   whether `reverseProfit` is achievable at size on the largest-risk trades. X6 is inadmissible
   under this reconstruction anyway, but the same question applies to any surviving signal that
   selects unusually large trades.
