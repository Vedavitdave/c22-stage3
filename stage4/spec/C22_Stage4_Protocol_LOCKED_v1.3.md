# C22 veNTUre Stage 4 — Validation Protocol

**Status: LOCKED. Approved by Vedavit Amit Dave, 11 September 2026.**
**Campaigns 67–82 outcome seal at the moment of locking: INTACT.**
**Version:** 1.3 — 11 September 2026. Supersedes v1.2, v1.1 and v1.0, all preserved unchanged.
**Owner:** Vedavit Amit Dave (Solo 7)
**Inherits from:** `spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md`, frozen and unedited.

> **This document is locked.** Nothing in it may change after the seal opens. v1.3 makes
> implementation and compliance corrections only; **the strategy, threshold, loss-state
> definition, estimand, hurdle, features, weights, tier boundaries, statistical method and
> hypotheses are all unchanged from v1.2.**

---

## 0. The locked scientific design, in one place

Approved by Vedavit and unchanged by v1.3:

| element | locked value |
|---|---|
| selection | the previous **eligible same-campaign** trade lost, **and** the current size ratio is **> 1.3** |
| `prior_loss` | most recent same-campaign trade with `closeDateTime < t.openDateTime` had `netProfit < 0` |
| `prior_lot_mean` | mean `amount` over same-campaign trades with `openDateTime < t.openDateTime` |
| primary estimand | **`sum(reverseProfit) / sum(amount)`** over the selected trades |
| hurdle | **exactly zero** — the $7/lot is already inside `reverseProfit` |
| uncertainty | account-clustered bootstrap, **B = 2,000, seed = 42**, accounts resampled whole |
| primary test | **two-sided, α = 0.05** |
| campaign consistency | **≥ 11 of 16** campaigns 67–82 positive |
| minimum coverage | **5%** of holdout trades, below which no verdict is issued |
| supporting test | **one** pre-registered one-sided positive escalation slope |
| tiers, after-win | **descriptive only**, no verdict |
| risk evaluation | **operational**; cannot rescue or change the fade verdict |

---

## 1. What v1.3 changes — implementation and compliance only

| # | gap | fix |
|---|---|---|
| 1 | `evaluate()` could derive the consistency requirement from only the campaigns with an estimable effect, so a zero-selection campaign would silently shrink the denominator from 16 to 15 and the requirement from 11 to 10 | the denominator is **fixed at 16** and the requirement **fixed at 11**, both taken from configuration; a zero-selection campaign counts as **not positive** and still appears in the report; `campaigns_with_estimate` is reported separately |
| 2 | `run_holdout.py` evaluated the rejected development candidates `P4_SCORE` and `P4_COMBO` on the sealed outcomes | **removed.** Browsing rejected strategies on the holdout is exactly what a one-look protocol exists to prevent |
| 3 | `B` was settable from the command line | the runner uses **B = 2,000, seed 42** unconditionally and **fails loudly** if any other `B` is supplied |
| 4 | the pre-registered risk evaluation was development-only, while the pre-registration promised a 67–82 evaluation | added to the same sealed one-look workflow, loading **frozen constants** — `fit_constants()` is never called on that path |
| 5 | documentation inconsistencies | corrected: the manifest's "no sealed row was read" claim, the 11.81% vs 12.145% coverage labels, the §7 subsection numbering, and the artifact's provenance |

**The consistency-denominator bug is the one that mattered.** It would have made the criterion
*easier* to satisfy precisely when the rule was performing worst — firing on nothing in a
campaign would have removed that campaign from the test rather than counting against it. It
was caught before the seal opened, and a constructed test now proves the requirement stays
11 of 16 with campaigns that select zero trades.

### 1.1 The model artifact is unchanged, and that is deliberate

The frozen artifact `stage4/model/stage4_model_artifact.json` (sha256 `c2db51e1…`) is **the
v1.1 scientific artifact**. v1.2 and v1.3 reconcile *evidence and execution* — which numbers
are quoted, how the runner behaves, what the documents say — and change **none of its
scientific fields**: threshold, estimand, hurdle, standardisation, cuts, tier boundaries,
verdict parameters and seeds are all byte-identical to v1.1. If the artifact hash had moved,
the scientific design would have moved with it, and this would not be a compliance pass.

### 1.2 One canonical figure set

Governing values live in `stage4/evidence/Stage4_Canonical_Figures.md`, regenerated from
saved evidence by `stage4/code/make_canonical_figures.py`. **B = 2,000, seed 42.**
Reduced-bootstrap (B = 800) values exist only inside the development notebook, labelled there
as a faster QA pass, and are quoted nowhere.

---

## 2. C22's decisions, recorded verbatim

> 10–15% coverage was a target, not a strict requirement. Its purpose was to avoid Stage 3's
> extremely high MDE at 1–2% coverage.
>
> Primary strategy: retain the broad 1.3× loss-state size gate.
>
> Primary business estimand: lot-weighted per-lot reverse profit:
> `sum(reverseProfit for selected trades) / sum(amount for selected trades)`
>
> Break-even is exactly zero. The existing $7/lot cost is already included in
> `reverseProfit`. Remove the proposed additional $7 materiality floor everywhere. Do not
> subtract or require another $7.
>
> Secondary test, pre-registered as exactly one test: within the 1.3× gate, test whether
> per-lot reverse profit increases as the escalation ratio increases. Use log size ratio,
> account/person-clustered bootstrap uncertainty, and the one-sided positive-direction
> hypothesis.
>
> Report descriptive tiers with confidence intervals: 1.3×–2×, 2×–2.5×, above 2.5×. The tier
> table receives no independent PASS/FAIL verdict and cannot replace the primary result.
>
> Keep the Campaigns 33–66 historical walk-forward as supporting evidence. The rule form is
> fixed now. For each historical campaign, calibrate the size threshold using only campaigns
> available before that campaign and using coverage only — never profit. Re-derive the final
> 1.3× threshold using all Campaigns 33–66 for the future Campaign 67+ rule.
>
> Register size escalation after a prior win as a do-not-fade result. Report its historical
> result and evaluate it descriptively in the eventual Stage 4 run, but do not add another
> confirmatory profit test unless required by C22.
>
> Use exactly one loss-state definition: `prior_loss` = the most recent same-campaign trade
> with `closeDateTime < current.openDateTime` had `netProfit < 0`. Keep the audited
> open-clock definition for prior average size. Equal timestamps remain excluded with no
> trade-ID tie-break.

---

## 3. Data, eras and disclosure

| Era | Campaigns | Status |
|---|---|---|
| Stage 3 training | 33–52 | Opened. Used for Stage 3 fitting. |
| Stage 3 holdout | 53–66 | **Opened once in Stage 3. No longer an untouched holdout.** |
| Stage 4 development | **33–66** | All of the above, used together as development data. |
| Stage 4 evidence | **67–82** | **SEALED.** Opened exactly once, after authorisation. |

This disclosure travels with every Stage 4 number. Every development figure in this project
is labelled development, including the favourable ones.

**Market data.** `M1 XAUUSD C33 to C82.csv` — 202,145 one-minute bars, 2026-02-09 16:28 to
2026-09-03 16:59 UTC, no nulls, no duplicate timestamps, 156 gaps longer than a minute
(weekend and session closures). Prices only. Every market feature is attached from the newest
bar that closed **strictly before** the trade opened (median bar age 0.48 min, max 1.17).

**User Data (Traders) folder.** Out of scope for Stage 4 modelling. Inventoried by filename,
size and hash only; contents not read. Email, IP and any other direct identifier are barred
as predictors regardless.

**Sealed inventory.** All sixteen Campaign 67–82 User Trades files are `.csv`, headers
byte-identical to campaign 33's 25-column schema. Filenames, sizes, SHA-256 and headers in
`stage4/evidence/Stage4_Sealed_Data_Inventory.md`.

---

## 4. The primary rule — unchanged since v1.0

> **Fade a trade when, within the same campaign, the trader's most recent already-closed
> trade lost money AND this ticket is more than 1.3× the average size of their earlier
> tickets in that campaign.**

`P4_GATE` fires for trade *t* iff both hold:

- **`prior_loss(t) == 1`** — the most recent same-campaign trade with
  `prior.closeDateTime < t.openDateTime` had `netProfit < 0`. **This is the one and only
  loss-state definition used anywhere in Stage 4** (C22's ruling).
- **`size_ratio(t) > 1.3`** — `size_ratio = amount / prior_lot_mean`, `prior_lot_mean` the
  mean `amount` over same-campaign trades with `prior.openDateTime < t.openDateTime`
  (the audited open-clock definition, retained).

**The two clocks.** `prior_lot_mean` uses the **open** clock, because `amount` is fixed when
a ticket is submitted, so an earlier ticket's size is known even if it has not closed.
`prior_loss` uses the **close** clock, because a loss is an outcome that does not exist until
the earlier trade closes.

**Equal timestamps are not earlier and are excluded, and counted. No trade-ID tie-break** —
ids are not proven chronological, and an equal-or-later id could smuggle a non-earlier trade
into history. Rows with undefined `size_ratio` or `prior_loss` are never selected, never
imputed, and are counted in the coverage audit. "We do not know" is not "no".

**Provenance.** `stage4/code/tests/test_matches_stage3.py` proves, on all 46,520 development
rows, that Stage 4's `prior_lot_mean`, `size_ratio`, `prior_loss` and `trade_number` agree
with the audited `code/model.py::_predict_point`, and that Stage 3's published golden P1
count of **686** reproduces exactly.

---

## 5. Threshold — re-derived, and the band is a target

**Selection rule (v1.1):** over the grid fixed before any coverage was computed —
`{1.0, 1.1, 1.2, 1.25, 1.3, 1.4, 1.5, 1.6, 1.75, 2.0, 2.5, 3.0}` — pick the value minimising
`|coverage − 12.5%|`; tie-break A fewer decimal places, tie-break B larger threshold.

C22 clarified the 10–15% band was a target, so it **no longer filters the grid**. Removing
the filter does not change the answer: **τ = 1.3** wins on distance to target with or without
it (0.355pp, versus 0.376pp for 1.25). A rule change adopted after the fact is only safe when
it demonstrably moves nothing, and this one does not.

**Re-derived on all campaigns 33–66 for the Campaign 67+ rule: τ = 1.3.** Confirmed.

**Coverage, both denominators:**

- **Primary denominator, ALL trades in the era (pooled over 33–66):** 5,650 of 46,520 = **12.145%**
- **Median 16-campaign development window (the multiplier used for projection):** **11.81%**
- **Conditional, history-eligible trades:** 5,650 of 38,355 = **14.731%**
- 8,165 trades (17.55%) are cold-start and can never be selected at any threshold.

Coverage on 67–82 will differ and is **not** a success criterion.

---

## 6. Estimand and hurdle — unchanged since v1.1

**PRIMARY (C22's ruling):**

    theta = sum(reverseProfit over selected) / sum(amount over selected)

The dollars per lot C22's book actually earns. **The hurdle is EXACTLY ZERO.**
`reverseProfit` is already net of the master spread, C22's execution spread and C22's
commission, so break-even *is* zero. The $7/lot is inside the number: it is never subtracted
again, and **the additional $7/lot materiality floor proposed in v1.0 is removed everywhere.**

**Why this matters more than it looks.** v1.0's equal-trade-weighted mean gave a 0.02-lot
ticket exactly as much say as a 0.63-lot ticket, while the small ticket's per-lot figure is
roughly thirty times noisier — measured on development data, per-lot SD falls monotonically
from 1,148 in the smallest size quintile to 288 in the largest. That is the right estimand
for asking *does this behaviour carry signal* and the wrong one for asking *what does the
book earn*. C22 asked the second question.

**SECONDARY, comparability only:** the Stage 3 equal-trade-weighted mean per-lot, reported
beside every primary figure so Stage 4 can be read against Stage 3's published numbers.
It carries no verdict.

**Uncertainty:** percentile bootstrap **clustered by account/person**, accounts resampled
whole, **B = 2,000, seed = 42**.

**p-value (primary):** two-sided, null-centred,
`p = (1 + #{|θ*_b − θ̂| ≥ |θ̂|}) / (B + 1)`. Two-sided is retained from Stage 3 and is the
conservative choice; only the secondary slope is one-sided, because only there did C22
pre-declare the direction.

**Multiplicity:** the confirmatory family is **one primary test plus one pre-registered
secondary test**. They test different quantities (a level and a slope) and each is reported
against its own declared α = 0.05, with the secondary explicitly unable to rescue or
override the primary. No other comparison in this protocol is confirmatory.

---

## 7. Power — projected on C22's supplied sealed counts

**MDE** is the smallest true edge detectable at least 80% of the time at two-sided α = 0.05.
Because uncertainty is clustered by account, the effective sample size is the number of
**accounts**, not trades.

### 7.1 The counts C22 supplied

C22 confirmed on 10 September that the new data was uploaded, and Vedavit authorised one
narrowly limited counting operation. A separate fail-closed script —
`stage4/code/count_sealed_metadata.py`, which imports no loader, feature builder, strategy or
seal-authorisation path — read **the `accountId` column and nothing else**, taking the
campaign from the filename. Identifiers were hashed on read, so cardinality survived and no
identifier was retained, displayed or written.

| | |
|---|---|
| **total trade rows, campaigns 67–82** | **31,498** |
| **unique accounts across 67–82** | **500** |
| per campaign | 1,591–2,504 rows; 193–354 accounts |

Full per-campaign table: `stage4/evidence/Stage4_Sealed_Metadata_Counts.md`.

**No outcome, price, size, timestamp, SL/TP or P&L field was read, and no gate, coverage,
selection or effect was computed.** The Stage 4 holdout loader remains sealed and was not
used.

### 7.2 What the counts change, and what they do not

Only the **scale**. The selection rates and the outcome variance still come from campaigns
33–66 exactly as before:

```
projected selected trades   = median development trade coverage      × 31,498
projected selected accounts = median development selected-account rate × 500
SE                          = median development-window SE
                              × sqrt(dev selected accounts / projected selected accounts)
```

| τ | dev coverage † | projected trades | projected accounts | **MDE @80%** | power at $35.83 |
|---|---|---|---|---|---|
| 1.20 | 13.79% | 4,342 | 471 | $26.43 | 96.7% |
| 1.25 | 12.51% | 3,940 | 463 | $27.08 | 96.0% |
| **1.30 (locked)** | **11.81%** † | **3,721** | **462** | **$27.93** | **94.9%** |
| 1.40 | 10.07% | 3,172 | 452 | $31.13 | 89.7% |
| 1.50 | 8.30% | 2,614 | 433 | $34.70 | 82.5% |
| 2.00 | 4.24% | 1,334 | 357 | $47.90 | 55.4% |
| 2.50 | 2.76% | 868 | 305 | $62.39 | 36.3% |

### 7.3 The counts confirmed the projection rather than changing it

The superseded 16-campaign window projection gave **$27.96/lot at ~461 accounts**. The real
counts give **$27.93/lot at 462 accounts** — a difference of **three cents per lot**.

That is worth a sentence, because it is the clearest possible demonstration of the point this
protocol has made since v1.1: **power here is account-limited, not trade-limited.** The
holdout turned out to carry **31,498 trades against a development window's ~21,900 — about
50% more** — and the projected selected-trade count rose from 2,471 to 3,721. The MDE moved
by almost nothing, because the account count barely moved: 500 sealed accounts against 502 in
development.

The standard error is rescaled by the **account count alone**. The holdout also carries more
trades per account than a development window does, which would shrink the SE a little
further. That benefit is deliberately left on the table, so the projection errs pessimistic
rather than flattering.

### 7.4 Is a plausible Stage 2-sized edge detectable? Yes, at 12% coverage. No, at 3–4%.

- At the locked **τ = 1.3**: MDE **$27.93/lot**, power **94.9%** at the Stage 2 loss-state
  cell (+$35.83/lot). Against Stage 3's **$229.11** this is **8.2× better**.
- At **4.24%** coverage (τ = 2.0): MDE **$47.90**, power **55.4%** — **not adequate**.
- At **2.76%** (τ = 2.5): MDE **$62.39**, power **36.3%** — **not adequate**.

This is the quantitative justification for C22's ruling to retain the broad gate. The
high-escalation tiers are where development data suggests the effect is largest, and they are
exactly where the test could not reliably find it. They are reported descriptively (§9.3),
never made primary.

The equal-weighted MDE at the locked threshold — the protocol v1.0 basis, before C22's
lot-weighting ruling — was **$41.79/lot**. The lot-weighted estimand improves it by
**$13.86/lot** at identical coverage and identical accounts.

---

## 8. The testing hierarchy — what controls the verdict, and what cannot

Stated here once, unambiguously, because everything else in this protocol depends on it.

| # | element | status | can it change the official PASS/FAIL? |
|---|---|---|---|
| 1 | **1.3× loss-state gate, lot-weighted per-lot reverse profit** | **PRIMARY CONFIRMATORY** | **YES — it is the only thing that does** |
| 2 | one-sided escalation slope within the gate | pre-registered **supporting** test | **No** |
| 3 | descriptive escalation tiers (1.3–2×, 2–2.5×, >2.5×) | descriptive | **No — no verdict of any kind** |
| 4 | after-a-win escalation | pre-registered **descriptive do-not-fade safety result** | **No — evaluated on 67–82 without receiving an independent confirmatory verdict** |
| 5 | risk-prototype evaluation (tiers, ordering check) | pre-registered operational evaluation | **No** |
| 6 | the three development candidates, the historical walk-forward | development / supporting evidence | **No** |

**Only row 1 generates a PASS/FAIL.** It is the sole verdict-generating test in Stage 4.

**Row 2 is supporting evidence and cannot replace the primary verdict.** A supported slope
alongside a failed primary is *not* a pass; it is a failed primary next to a suggestive
gradient, and must be written that way. A failed slope alongside a passed primary does not
weaken the primary either. The slope answers a different question — whether fade value
*rises* with escalation — and it was retained by the pre-registered concentration check
(§9.3), not by anything observed after the fact.

**Row 4 is a safety rule, not a competing strategy.** C22 registered escalation after a prior
win as a do-not-fade result: report it, evaluate it descriptively on 67–82, and add **no**
confirmatory profit test unless C22 requires one. No verdict attaches to it however it comes
out. It is the strongest thing in the development data and it still gets no verdict — that
restraint is the point.

**Row 5 cannot touch the fade verdict.** The risk tier is barred in code from altering fade
eligibility (§16.3), and the engine emits no profit statistic at all.

**No further profit test or model is added in v1.2, and none may be added before the run.**

---

## 9. The secondary test, the tiers, and the check that gated them

### 9.1 The ONE pre-registered secondary confirmatory test

Within the locked gate:

- `x = log(size_ratio)`, `y = reverseProfit / amount`, weights `w = amount`
- **statistic:** weighted least-squares slope of *y* on *x*
  `β̂ = Σ w(x − x̄_w)(y − ȳ_w) / Σ w(x − x̄_w)²`, with `x̄_w = Σwx/Σw`, `ȳ_w = Σwy/Σw`
- note that with `w = amount`, `ȳ_w = Σ rP / Σ amount` — **the weighted mean of y is exactly
  the primary estimand**, so the slope decomposes the same business quantity rather than
  measuring a different one
- **units:** dollars per lot per unit of `log(size_ratio)`
- **uncertainty:** bootstrap clustered by account/person, accounts resampled whole,
  B = 2,000, seed = 42
- **p-value:** ONE-SIDED, positive direction, null-centred:
  `p = (1 + #{β*_b − β̂ ≥ β̂}) / (B + 1)` — the one-sided analogue of the primary's
  construction. One-sided is legitimate here **only because C22 declared the direction before
  the data was seen**
- **α = 0.05.** Also reported: the percentile 95% interval and the one-sided 95% lower bound.

**Development value (not a validation):** slope **+10.28/lot per log-unit**, 95% CI
**[−12.52, +33.04]**, one-sided p = **0.1754** — **not supported on development data**.

### 9.2 Descriptive escalation tiers — no verdict

| tier | n | accounts | **lot-weighted $/lot** | 95% CI | equal-weighted (v1.0 view) |
|---|---|---|---|---|---|
| 1.3×–2.0× | 3,687 | 490 | **−0.59** | [−16.02, +15.23] | −4.68 |
| 2.0×–2.5× | 673 | 326 | **+17.25** | [−13.28, +48.75] | +15.66 |
| >2.5× | 1,290 | 435 | **+17.99** | [−8.36, +44.90] | +38.35 |

**No PASS/FAIL attaches to any tier and this table cannot replace the primary result.**

Note the top row of the last column. Under equal trade weighting the >2.5× cell reads
**+38.35**; lot-weighted it is **+17.99**. The large tickets in that tier did worse than the
small ones, so more than half of that cell's apparent strength in protocol v1.0 was an
artefact of the estimand, not a property of the trades. This is the clearest single
illustration of why C22's ruling was right.

### 9.3 The pre-registered concentration check — result

Defined and committed **before its numbers existed**, in its own commit:
`stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md`
(sha256 `3df2eccec02bd9a94f4b89fb420352e7fae31f08765c22e56b09cb7e766ab7a0`).

Population: campaigns 33–66, `prior_loss == 1` and `size_ratio > 2.0` — n = 1,963 across
459 accounts.

| quantity | value |
|---|---|
| pooled lot-weighted | **+17.74/lot**, 95% CI [−3.06, +38.80] |
| campaigns positive | 21 of 34 (sign-test p = 0.230) — *reported, deliberately not a trigger* |
| top-3 contributing campaigns | 60, 37, 35 |
| **after removing the top 3** | **+8.81/lot**, 95% CI [−12.53, +30.42] |
| top-2 share of the pooled result | **0.395** |
| trigger (a) disappearance — drop-3 ≤ 0 | **False** |
| trigger (b) concentration — top-2 share ≥ 0.50 | **False** |

**DECISION: RETAIN the confirmatory secondary slope test.** Removing the three largest
contributors halves the result but does not extinguish it, and no two campaigns dominate.
The retention is recorded in the frozen model artifact so the holdout run cannot silently
proceed with a test that failed its gate.

Per-campaign detail: `stage4/evidence/Stage4_Concentration_Check.csv`.

---

## 10. The Campaigns 33–66 historical walk-forward — supporting evidence

**Mechanics.** The rule *form* is fixed. For each campaign *c*, the threshold is calibrated
from campaigns **strictly before c**, from **coverage alone, never profit**, using the §4
rule. Campaign *c* is then scored with that threshold. Campaigns 33–35 have too little
calibration history and are **excluded and counted**, not scored with a guessed threshold.

**Threshold stability — a genuinely useful finding.** The expanding-window calibration
selects **1.25 in 30 of the 31 scoreable campaigns** and 1.3 in one. The full-sample
re-derivation picks 1.3 by a 0.02pp margin over 1.25. The two are, for practical purposes,
the same rule, and a desk running this live from campaign 36 onward would have been running
essentially the locked rule the whole time. That is a stability result about the calibration
procedure, and it is worth more than the 0.02pp that separates the two values.

**Results (development; supporting evidence, not a validation):**

| | n | accounts | coverage | lot-weighted $/lot | 95% CI | p |
|---|---|---|---|---|---|---|
| **loss-state gate (fade)** | 5,644 | 495 | 12.89% | **+2.62** | [−9.62, +14.81] | 0.672 |
| **after-a-win escalation (do-not-fade)** | 5,373 | 495 | 12.27% | **−17.56** | [−31.40, −3.47] | 0.014 |

Gap: **+20.18/lot**. Static-threshold comparison for the gate: +6.58/lot. The walk-forward
figure is the weaker of the two and is the more honest one, because it is the only version
in which the threshold was never allowed to see the campaign it was applied to.

---

## 11. The after-a-win result — registered do-not-fade

C22 registered escalation after a prior **win** as a **do-not-fade** result: report its
historical value, evaluate it descriptively in the Stage 4 run, and **do not add another
confirmatory profit test**. That is exactly what happens. No verdict attaches to it and it
consumes no confirmatory budget.

It is nonetheless worth stating plainly what the development data shows, because it is the
strongest and cleanest thing in it: **fading escalation after a win lost $17.56 per lot**,
with an interval that excludes zero, on the same walk-forward machinery and the same
definitions as the fade side. The descriptive p-value of 0.014 is **not**
multiplicity-controlled and this is development data that includes campaigns opened during
Stage 3 — it is not a validated finding and must never be reported as one.

Its direction reproduces the Stage 2 reversal that motivated this whole stage (+$36 after a
loss, −$52 after a win). Under the leakage-safe two-clock definitions and lot weighting the
gap survives at +$20.18/lot, smaller but the same sign.

**If C22 later wants this as a confirmatory test, that is their call to make before the seal
opens — not ours to make after seeing the number.**

---

## 12. Verdict — pre-declared, and with no materiality floor

Three axes on the pooled selected set across campaigns 67–82:

- **S — significant:** two-sided bootstrap p < 0.05.
- **E — above the hurdle:** θ̂ > **0**. The hurdle is exactly zero; there is no floor.
- **C — campaign-consistent:** positive in **≥ 11 of 16** campaigns 67–82 — Stage 3's
  *proportion* (9/14) carried over and rounded up: `ceil(9/14 × 16) = 11`.

  **The denominator is 16, always.** A campaign in which the rule selects zero trades counts
  as **not positive** and stays in the denominator; it is never dropped. "We could not
  measure it there" must never be scored as "it passed there". `campaigns_with_estimate` is
  reported alongside, because how many campaigns the rule actually fired in is worth knowing
  — it simply is not the denominator. Both the 16 and the 11 are read from configuration by
  `verdict(official=True)`, which raises rather than adapts if either disagrees.

| S | E | C | Verdict | Meaning |
|---|---|---|---|---|
| ✓ | ✓ | ✓ | **PASS** | significant, positive, consistent |
| ✓ | ✓ | ✗ | **INCONSISTENT** | significant and positive, not campaign-robust |
| ✓ | ✗ | ✓/✗ | **SIGNIFICANT-NEGATIVE** | significantly negative: fading loses money. An actionable finding — do not fade |
| ✗ | ✓ | ✓ | **PARTIAL** | positive and consistent, not significant |
| ✗ | ✓ | ✗ | **INDETERMINATE** | positive point, neither significant nor consistent |
| ✗ | ✗ | ✓/✗ | **FAIL** | no positive effect at this design's power |

`SIGNIFICANT-BUT-IMMATERIAL` from v1.0 **no longer exists**: it was an artefact of the $7
floor C22 removed. `SIGNIFICANT-NEGATIVE` replaces it and is a genuinely useful outcome —
given the after-a-win result, a negative answer on the fade side is a live possibility and
the protocol should be able to say so cleanly.

**Special states, carried from Stage 3 v1.9.**

- **NON-ESTIMABLE.** Zero selected trades → effect, CI and p are **UNDEFINED**, printed as
  `undefined`, never zero, never null, never PASS or FAIL. The rule is then **unsupported,
  not refuted**. Returned before the S/E/C axes are evaluated, so zero coverage cannot
  collapse into a spurious FAIL.
- **UNDERPOWERED-BY-COVERAGE.** Realised coverage below **5%** → no verdict issued.
- **Missing history.** Never selected, never imputed, counted and reported.

**Language, pre-committed.** A FAIL is reported as *"failure to validate at this design's
power"*, never as *"there is no edge"*. NON-ESTIMABLE is never written as a null.

---

## 13. The seal, stated accurately

**The correct statement, and the one used everywhere from now on:**

> **No Campaign 67–82 outcome, summary, effect, statistic, label, subgroup or coverage figure
> has been viewed, retained, or used in any design decision.**

**It is not accurate to say the files were never loaded**, and v1.0's §12 came too close to
implying it. What actually happened, disclosed in full:

> On 9 September, running the **frozen Stage 3 test suite** with `C22_TRADES_DIR` pointed at
> the shared `User Trades` folder read all fifty campaign files into memory, because
> `code/loader.py::load_panel` has no cutoff by default and C22 delivered the new campaigns
> into the same directory as the old ones. The rows entered a process's memory. **Nothing was
> printed, aggregated, summarised, inspected or returned from them; no outcome, effect,
> coverage, label, correlation or subgroup was computed from them; no design decision was
> informed by them; the process exited and nothing was persisted.**

This is a **technical containment incident with no analytical exposure**. Both halves of that
sentence matter: the containment genuinely failed, and the analytical seal genuinely held.
Describing it as a near miss would overstate the containment; describing it as contamination
would overstate the exposure.

**Remedies, all in place:**

1. A development-only view (campaigns 33–66 alone) outside the repository, used for every
   Stage 4 and Stage 3 run since.
2. The Stage 4 loader is sealed at **path level, before any file is opened**, with a second
   check on the rows actually loaded.
3. A regression test proves the Stage 4 loader refuses precisely what the Stage 3 loader
   accepted.
4. Three independent seal layers — source flag, environment phrase, file- and campaign-scope
   assertions — none of which alone can open it.

---

## 14. Leakage and safety — executed, not declared

Proven by the automated suite (`stage4/code/tests/`, **217 tests** — 216 pass and 1 skips on the development view), the preflight notebook,
and the saved evidence:

1. The allow-list assertion **executes on every call** to the feature builder and is strict
   on *presence*, not use.
2. **All 11 banned current-trade fields** trip it — one parametrised test each.
3. Mutating a banned field on the scored row cannot change its own prediction or its
   selection — one row corrupted at a time, nine fields.
4. Inventing a new outcome-derived column is inert.
5. Truncating all future history changes nothing, **on both clocks**, including the
   open-clock case Stage 3 disclosed it had never validly exercised.
6. Deleting every later campaign changes **0 of 46,520** feature values.
7. Equal timestamps excluded on both clocks; no id tie-break.
8. Row order changes no decision **once the loader's canonical sort is applied**, which it
   always is. See the disclosure immediately below.
9. The historical walk-forward's per-campaign calibration is provably a function of
   **prior campaigns only** and provably **cannot see `reverseProfit`**.
10. **Scrambling `reverseProfit` — the target itself — changes 0 of 46,520 selections**, and
    so does scrambling every outcome field that is an input to nothing (`closePrice`,
    `durationSec`, `profit`, `commission`, `swap`). Scrambling the **declared history
    inputs** (`netProfit`, `closeDateTime`, `slPrice`, `tpPrice`) changes 5,477 of 46,520,
    and must: the rule fades after a prior *closed loss*, so the `netProfit` of
    already-closed trades is the rule's own basis. A pipeline unmoved by it would not be
    implementing the rule. An earlier draft of the sweep claimed 0 for *every* banned
    field; that claim was too broad and is corrected here and in the trials log
    (`S4-V13-LEAKCLAIM`). Reproduce with `stage4/code/prelock_verification.py`.
11. The concentration check's decision rule is unit-tested against constructed cases that
    trigger (a), trigger (b), and neither.
11. The loader fails loudly on a missing directory, a sequence gap, a duplicate campaign
    file, a campaign 41/66 `.csv` where the `.xlsx` is required, a missing schema column,
    `amount ≤ 0`, and **mangled account identifiers**.
12. Everything is deterministic from a clean process: fixed seed, hashed artifact,
    byte-identical repeat runs.

**Disclosed numerical limitation: the threshold is a strict `>` and 13 development rows sit
exactly on it.** `prior_lot_mean` is a mean, and floating-point summation is order-dependent
in the last bit. On campaigns 33–66, **13 rows have `size_ratio` exactly 1.3** and 24 sit
within 1e-12 of it. Permuting the input panel *without* re-applying the loader's canonical
sort moves **2 of 46,520 rows (0.004%)** across the threshold by one unit in the last place.

The pipeline is nonetheless **deterministic**: the loader always sorts by
`(accountId, campaign, openDateTime, closeDateTime)` with a stable mergesort, repeated runs
are byte-identical, and a shuffle followed by that canonical sort produces **zero**
differences. This is disclosed rather than fixed, because every available fix — rounding, a
tolerance band, a different accumulator — would change which trades the locked rule selects,
and the rule is locked. It was found by the pre-lock sweep, characterised exactly, and left
alone deliberately.

**Account-ID integrity on campaigns 67–82 still cannot be checked in advance.** The 41/66
`.csv` exports collapsed identifiers to scientific notation; 67–82 ship **only as `.csv`**,
and their values may not be inspected before authorisation. Mangled ids would silently merge
or split trader histories and corrupt both the features and the account clustering. The
mitigation is a fail-closed runtime guard that refuses the load and names the remedy. This is
pre-declared so that hitting it during the run is a handled condition, not an improvisation.

---

## 15. The one-look walk-forward run

1. Campaigns scored in ascending order 67 → 82.
2. Scoring campaign *c* uses a history pool of campaigns ≤ *c*, with eligibility decided per
   trade by the two strict clocks.
3. A historical outcome becomes usable only after that trade's close time. No later trade or
   campaign can influence an earlier prediction.
4. **No global refit.** Threshold, feature list, standardisation constants, market volatility
   cut, estimand, uncertainty method, secondary-test definition and success criteria are
   frozen in `stage4/model/stage4_model_artifact.json` and hashed before the first holdout
   row is read.
5. **What updates: each trader's own history**, causally, as their trades close. That is not
   refitting — it is the model seeing what had already happened.
6. The run happens **once**. If it errors, the error is fixed and recorded in the worklog; it
   is not quietly re-run with a different setting.

The primary rule reads only same-campaign history, so restricting the pool to campaigns ≤ *c*
is belt-and-braces for it — kept because the breach-score prototype uses cross-campaign
account history, and because a guard that only works when you remember to need it is not a
guard. `test_walkforward.py` proves the walk-forward selection is identical to a single
full-panel pass.

---

## 16. The unified product — C22 Behavioural Risk and Fade Decision Engine

**Stage 5 has been removed, so Stage 4 is the final competition submission.** The risk
prototype is therefore not something to integrate after Stage 4; it ships now, as half of the
deliverable, inside one decision engine. Handing C22 a statistical fade test and a monitoring
score as two disconnected models would leave the integration work to them.

### 16.1 One row per trade

| field | what it carries |
|---|---|
| `fade_eligible` | does the locked 1.3× loss-state gate fire? |
| `escalation_ratio`, `escalation_band` | how far above their own norm this ticket is: BELOW_GATE / 1.3×–2.0× / 2.0×–2.5× / >2.5× |
| `fade_strength` | `log(size_ratio)` inside the gate — the secondary test's own x |
| `risk_score`, `risk_tier` | declared-weight breach-risk points and band |
| `confidence`, `supporting_history_*` | history sufficiency behind the score |
| `reason_codes` | fade reasons and risk reasons, pipe-joined, on the face of the alert |
| `recommended_action` | from the fixed matrix in §16.2 |
| `abstain` | no resolved history — the engine declines to automate |

### 16.2 The fixed operational action matrix

| fade signal | risk tier | action |
|---|---|---|
| none | NORMAL / ELEVATED | **NO_ACTION** |
| none | HIGH / CRITICAL | **MONITOR_ACCOUNT** |
| fade candidate | NORMAL / ELEVATED | **STANDARD_FADE_CANDIDATE** |
| fade candidate | HIGH / CRITICAL | **PRIORITY_FADE_CANDIDATE** — prioritise, human exposure review |
| extreme escalation (>2.5×) | HIGH / CRITICAL | **STRONGEST_ALERT** |
| insufficient history | any | **ABSTAIN_FROM_AUTOMATION** |

Abstention takes precedence over every other cell, because *"we cannot score this account"* is
a different statement from *"this account is fine"*, and collapsing the two is what turns a
monitoring tool from unhelpful into dangerous. The matrix is total over every reachable
combination and is unit-tested cell by cell.

### 16.3 The two constraints C22 set, enforced in code

1. **The risk tier cannot change the primary statistical fade verdict.** The engine is handed
   the same `strategy.gate_mask` the confirmatory test reads and can only report it. Tests
   raise every trade to CRITICAL and drop every trade to NORMAL and assert the fade set does
   not move by a single row.
2. **No second confirmatory profit test.** The engine emits no profit, effect, p-value, CI or
   verdict field — asserted by a test that scans its output columns. This is an operational
   integration, not a claim that the combination makes more money.

### 16.4 How it populated on development data

| action | trades | share |
|---|---|---|
| NO_ACTION | 26,165 | 56.24% |
| ABSTAIN_FROM_AUTOMATION | 8,165 | 17.55% |
| MONITOR_ACCOUNT | 6,540 | 14.06% |
| PRIORITY_FADE_CANDIDATE | 4,068 | 8.74% |
| STRONGEST_ALERT | 1,290 | 2.77% |
| STANDARD_FADE_CANDIDATE | 292 | 0.63% |

**An honest observation about this table.** STANDARD_FADE_CANDIDATE is rare (0.63%) and
PRIORITY is common (8.74%) because the risk score and the fade gate **share inputs** — both key
on size escalation and loss state. So on the fade side the matrix adds little independent
information, and C22 should not read "priority" as a second, corroborating signal. Where it
does add something genuinely new is the **MONITOR_ACCOUNT** row: 6,540 trades with *no* fade
signal on accounts behaving like ones that breach. That row is the part of this engine that
tells a desk something the fade test cannot.

### 16.5 Pre-registered evaluation on Campaigns 67–82

**Wired into the sealed one-look workflow in v1.3.** The holdout risk path **loads** the
frozen constants from `stage4/prototype/breach_score_constants.json` and never calls
`fit_constants()`; habit geometry comes from the audited Stage 3 reconstruction with the
cohort basis fitted on campaigns ≤ 52; the market cut, point weights, tier boundaries and
action matrix are the frozen ones; and the engine's fade eligibility is asserted **row for
row** against the primary gate before anything is reported. Only the six pre-registered items
are computed. No combined fade-plus-risk profit figure is produced, and only identifier-free
aggregates are written.

Fixed before the seal opens, in its own file:
`stage4/spec/C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md`
(sha256 `3fd3ca38dd66f1de12621e894eec0f591a105b1a1bd0003a23e85e42bcd9d558`).

The final run will report: tier distribution; abstention rate; confidence / history coverage;
the approximate breach-proxy rate by tier; the action-matrix distribution; and an **ordering
check** — REPRODUCES if the proxy breach rate is non-decreasing NORMAL → ELEVATED → HIGH →
CRITICAL, PARTIALLY REPRODUCES if only the endpoints order, DOES NOT REPRODUCE otherwise.

**No parameter, weight, cut or tier boundary moves on the basis of that result.** If the
ordering does not reproduce, that is reported plainly as a failure of the risk prototype on
fresh data — no retuning, no subgroup in which it does work.

Development dry run: NORMAL 31.4% → ELEVATED 39.1% → HIGH 51.3% → CRITICAL 58.1%,
**REPRODUCES**; ABSTAIN 43.7%, above NORMAL by design; abstention rate 17.55%; confidence
HIGH 24,955 / MEDIUM 10,765 / LOW 2,635 / NONE 8,165.

**It remains a tier, never a probability.** Only a realised-equity proxy label exists in this
data, and its three limitations (no intraday equity, truncation once accounts stop trading,
forward-looking by construction) travel with every number computed from it.

## 17. Reproducing this

```bash
DEV=$HOME/c22_devdata/trades      # campaigns 33-66 only
M1="<.../M1 XAUUSD C33 to C82.csv>"

python stage4/code/run_calibration.py --trades-dir "$DEV" --market-file "$M1" \
       --out-dir stage4/evidence
python stage4/code/run_development.py  --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir stage4/evidence
python stage4/prototype/run_prototype.py --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir stage4/evidence

python stage4/prototype/run_engine.py --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir stage4/evidence

# the canonical figure set every document quotes
python stage4/code/make_canonical_figures.py --evidence-dir stage4/evidence \
       --out stage4/evidence/Stage4_Canonical_Figures.md

C22_TRADES_DIR="$DEV" python -m pytest stage4/code/tests -q     # 217 tests

# development rehearsal of the complete one-look workflow (campaigns 51-66, seal closed)
python stage4/code/run_holdout.py --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir /tmp/rehearsal \
       --rehearse-dev
python stage4/code/verify_manifest.py --check
```

`stage4/code/run_holdout.py` exits with status 2 and reads nothing until **both** seal layers
are opened.

---

## 18. What must not happen

- Do not change any definition here after the seal opens.
- Do not run the holdout more than once.
- Do not promote the secondary slope, a tier, or the after-a-win result to the headline.
- Do not add a confirmatory test for the after-a-win result without C22's instruction.
- Do not describe a null as proof that no edge exists.
- Do not describe NON-ESTIMABLE as a null.
- Do not describe the Stage 2 loss-state pattern, the development dose-response, or the
  after-a-win result as validated.
- Do not subtract or require another $7.
- Do not use any current-trade close-time field as a predictor.
- Do not say Campaigns 67–82 were never loaded. Say no outcome from them was viewed or used.
- Do not re-run the metadata counter for anything beyond row and account counts, and never
  point it at the User Data folder. Its authorisation covered one column, once.
- Do not quote a reduced-bootstrap figure as governing. Quote
  `stage4/evidence/Stage4_Canonical_Figures.md`.
- Do not let the secondary slope, a tier, the after-win result or the risk evaluation stand
  in for the primary verdict. Only the 1.3× lot-weighted primary generates a PASS/FAIL.
- Do not modify frozen Stage 3 artefacts.
- Do not let a risk tier change the fade verdict, or present the engine as evidence that
  combining the two earns more.
- Do not retune a risk weight because the tier ordering did not reproduce.
- Do not commit campaigns 67–82, User Data, or any account-keyed output.

