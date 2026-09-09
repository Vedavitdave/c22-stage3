# Research Bible v1 — C22 × NTU veNTUre

**Status:** Governing design document for the remainder of Stage 2 and input to Stage 3
**Version:** 1.1 — 4 August 2026 (Amendment 1 added 5 August 2026)
**Author:** Vedavit Amit Dave (Solo 7)
**Supersedes:** ad-hoc framework discussion during Stage 2 week 1

> Every feature, experiment and modelling decision from this point forward must trace
> back to a numbered section of this document. Changes require a versioned amendment
> with the evidence that motivated them.

---

## 0. Evidence base

Everything in this document rests on the following measured facts. They are recorded
here so that future readers can audit the reasoning rather than accept it.

### From Stage 1

| Finding | Value |

|---|---|

| Panel | 46,520 trades, 502 accounts, campaigns 33–66 (24 Feb – 3 Jul 2026), XAUUSD |

| Participant net loss | −$311,074 — **96.2% commission**, 3.8% directional |

| Fade-everyone | **−$48,012** (revised from −$47,918 after 41/66 re-export) |

| Hindsight ceiling | **+$180,791** (247/502 traders) |

| Persistence of trader fade-value | Spearman **−0.05**, 95% CI [−0.13, +0.04] |

| Behavioural persistence (no-SL rate, trades/campaign) | all CIs span zero |

| Within-campaign reliability of behaviour | **0.71–0.72** |

| Cross-campaign trait share (ICC) | **≈ 0.09–0.10** |

| Trades with no stop-loss | 52.9% |

### From the Stage 1 robustness fixes

| Check | Result |

|---|---|

| Cost model verification | `−profit − amount×7` reproduces C22's column on **45,313/46,520** rows |

| Breakeven cost per lot | **$1.384** — fade-everyone conclusion holds with ~5× margin below the confirmed $7 |

| Winsorized persistence (5/95, 1/99, 0.5/99.5) | ρ stable at ≈ −0.05, all CIs span zero |

| Outlier concentration | top 1% of trades = only **6.6%** of total \|reverseProfit\| |

**Correction carried forward:** the Stage 1 memo attributes fade-value's near-zero
reliability to "a few large trades." That is wrong. The distribution is not
outlier-dominated; the metric is irreducibly noisy across many trades.

### From Stage 2 week 1

| Finding | Value | Consequence |

|---|---|---|

| Concurrent open positions | **2 / 46,520 (0.004%)** | equity at any decision point carries no floating P&L |

| Trader-challenges | **8,165**; median **4** trades, mean 5.7 | conditioning depth is severely limited |

| Cold start | 17.6% of trades have no history; 42.3% have <3 priors | missingness is structural, not incidental |

| Lot-size variance | trader-challenge **75.6%**, within-challenge 24.4%, **between-account 8.2%** | replicates ICC≈0.10 on an independent metric |

| Sizing consistency | **36.1%** of challenges have identical lots (CV=0) | a within-campaign baseline genuinely exists |

| Leakage test | 18 features × 150 samples, **0 mismatches** | pre-trade discipline is mechanically proven |

| Rulebook threshold vs fitted | **+$6,539 vs −$881** | exogenous thresholds generalise; fitted ones overfit |

| **Rule B enforcement** | 2,652 violations; **25.3%** were the last trade (= base rate); median **2** further trades | **hard breaches are not terminating accounts in this data — UNRESOLVED** |

### The decisive experiment

Same behaviour (position size ≥2.5× the trader's prior average), split by the outcome
of the immediately preceding trade:

| Cell | n | Per-lot reverseProfit | 95% CI |

|---|---|---|---|

| All trades | 38,355 | −$10.11 | [−18.47, −1.85] |

| Prior loss, size <2.5× (condition only) | 16,924 | −$4.65 | [−16.75, +8.13] |

| **Prior win, size ≥2.5× (behaviour only)** | 1,249 | **−$52.15** | [−99.57, −6.67] |

| **Prior loss, size ≥2.5× (both)** | 1,403 | **+$35.83** | [−4.04, +73.90] |

Neither main effect is positive. The behaviour alone is *significantly harmful* to fade.
Only the interaction is valuable.

**Consistency:** 24 of 34 campaigns show the reversal (sign test p = **0.024**); mean
per-campaign gap **$89.31, 95% CI [$36.19, $144.00] — excludes zero.**

**Generality — the same state reverses four unrelated behaviours:**

| Behaviour | After a loss | After a win | Gap |

|---|---|---|---|

| Size escalation ≥2.5× | +$35.83 | −$52.15 | $87.98 |

| No stop-loss | +$25.56 | −$8.32 | $33.88 |

| Fast re-entry (<60s) | +$1.15 | −$24.11 | $25.26 |

| Large absolute lot (top decile) | +$5.91 | −$4.60 | $10.52 |

---

## 1. Research thesis

### Statement

> **No trading behaviour is inherently worth fading. The same action carries opposite
> information depending on the situation the trader is in when they take it.
> Fade-value is therefore a property of *behaviour-in-state* — not of a behaviour,
> and not of a trader.**

### In business language

A trader doubling their position size is not, by itself, a signal. If they double up
after a winning trade, they are pressing an advantage and C22 loses money betting
against them. If they double up after a losing trade, they are chasing, and betting
against them pays. **The action is identical; only the circumstance differs.** C22's
edge lies in recognising the circumstance, not the action.

### Why this is falsifiable

The thesis makes a specific, directional, testable prediction:

> For a behaviour *B* and a state *S*, the per-lot reverseProfit of *B* observed in *S*
> differs **in sign** from *B* observed outside *S*, and this reversal replicates on
> campaigns not used to identify it.

It fails if: (a) sign reversals do not replicate out-of-sample; (b) reversals appear
for only one behaviour (i.e. it is a Rule B artifact, not a principle); (c) the
reversals are explained away by a non-behavioural confound (see §8.1).

Note this is a stronger and more falsifiable claim than "context matters," which is
close to a truism. The claim is **sign reversal**, not merely effect modification.

### Connection to Stage 1 — the thesis explains the Stage 1 null

Stage 1 found that a trader's historical fade-value does not predict their future
fade-value (ρ = −0.05). This was reported as a negative result. Under the present
thesis it is a **prediction**, not a contradiction:

If a behaviour's fade-value is +$35/lot in one state and −$52/lot in another, then any
metric that **aggregates a trader across states** averages opposing cells toward zero.
A trader-level lifetime sum does exactly that. The Stage 1 null and the Stage 2
interaction are **the same phenomenon observed at two resolutions** — one that destroys
the signal by aggregation, one that preserves it by conditioning.

This gives the project a single continuous argument across stages rather than a pivot
away from a failure.

---

## 2. Research architecture

Four layers. They are not competing frameworks; each answers a different question, and
confusion between them was the main source of earlier disagreement.

```
LAYER 1 — THESIS  (what we claim about the world)
  Fade-value is a property of behaviour-in-state.
  Falsifiable via sign reversal. Answers: "what is true?"
        │
LAYER 2 — MECHANISMS  (how we organise and communicate behaviour)
  Four behaviour families + three state families.
  Answers: "what are we measuring, and what do we call it?"
        │
LAYER 3 — FEATURE-ENGINEERING PATTERN  (how a feature is constructed)
  Every feature is a (reference, state, departure) triple.
  References exogenous wherever possible. Answers: "how do we build it?"
        │
LAYER 4 — TRANSFORM  (how a quantity is scaled)
  Departures scaled against the trader's own within-campaign baseline.
  Answers: "in what units?"
```

**Layer 3 is a constraint, not a claim.** Its justification is empirical and narrow: it
supplies thresholds from outside the data. We have direct evidence this matters
(+$6,539 exogenous vs −$881 fitted). It exists to stop Layer 1 from degenerating into
interaction-mining, which is the principal statistical threat to this project (§8.3).

**Layer 4 is a scaling decision, not an organising principle.** Deviation from baseline
as a *standalone* selector returned −$11.18/lot against a −$10.11 baseline — no signal.
It earns its place only inside a conditioned feature.

---

## 3. Behavioural mechanisms — reviewed and restructured

The six proposed mechanisms were **Pressure, Loss Response, Risk Discipline, Position
Management, Decision Tempo, Experience.**

### The structural problem

These six are not the same kind of object. They mix three distinct categories:

- **Pressure** and **Loss Response** describe the *situation* a trader is in — they are
  **states**, not behaviours. A trader does not "do a Pressure."
- **Risk Discipline, Position Management, Decision Tempo** describe *actions* — genuine
  behaviours.
- **Experience** describes a *stable trader attribute* — a trait.

Under the thesis, states and behaviours occupy **different axes of the same grid**.
Listing them as parallel mechanisms makes the grid impossible to express and invites
double-counting. This is corrected below.

### Rejected: Experience as a mechanism

**Demoted to a control variable.** Three independent lines of evidence:

- Cross-campaign trait share ICC ≈ 0.09–0.10 (Stage 1)
- Between-account share of lot-size variance = **8.2%** (Stage 2, independent metric)
- Trader-level persistence null, robust to winsorization

Devoting a mechanism to the smallest measured variance component would misallocate
scarce implementation time. Experience (campaigns entered, cumulative trades) is
**retained as a covariate** so we can test whether effects differ for novices vs repeat
entrants — but it is not a source of primary hypotheses.

### Reassigned: Pressure and Loss Response become states

**Pressure** → *Pressure State* (drawdown depth, distance to breach, distance to target).
**Loss Response** → decomposed: the *loss* is an **Outcome State**; the *response* is
whichever behaviour is measured under it. "Loss response" is not a mechanism — it is a
**row of the grid**, and in fact the row that produced our decisive result.

### Added: Trade Concentration

Not in the original six, but required. C22's Rule C (no single trade idea >30% of
realised profit), the minimum of 5 unique ideas, and the 3-minute idea-grouping rule all
concern **how a trader distributes conviction across ideas**. The Kickoff brief names
"betting too much on one idea" as a target behaviour. This is not covered by sizing
(magnitude) or tempo (rate) and needs its own family.

### Final structure

**Four behaviour families (the "what"):**

| Mechanism | Research question | Behavioural theory | Business rationale |

|---|---|---|---|

| **M1 · Position Management** | Does how a trader sizes a trade relative to their own recent sizing carry fade-value, conditional on state? | Under loss, prospect theory predicts risk-seeking in the domain of losses: traders increase exposure to recover, rather than to express conviction. Under gain, increased size reflects confidence in a working read. | Rules A and B exist specifically to police sizing; C22 already treats sizing anomalies as pathological. Our strongest measured effect ($87.98/lot reversal). |

| **M2 · Risk Discipline** | Does the presence, absence, or placement of a stop-loss carry fade-value, conditional on state? | Stop-losses are pre-commitment devices. Abandoning pre-commitment under stress is a classic marker of impaired self-control; it also signals unwillingness to realise a loss. | 52.9% of trades carry no stop. Measured reversal of $33.88/lot. Order-time observable, so leakage-free by construction. |

| **M3 · Decision Tempo** | Does the speed and rhythm of decisions carry fade-value, conditional on state? | Short inter-trade intervals indicate reactive rather than deliberative decisions. Rapid re-entry after a loss is the canonical revenge-trading signature. | Overtrading is the single largest driver of participant loss (96.2% commission). Measured reversal of $25.26/lot. |

| **M4 · Trade Concentration** | Does the distribution of exposure across distinct trade ideas carry fade-value, conditional on state? | Narrowing onto a single idea under pressure reflects escalation of commitment — doubling down on a losing thesis rather than diversifying. | Rule C, the 5-idea minimum and the grid rule all target this. Named explicitly in the Kickoff as "betting too much on one idea." Untested — highest novelty value. |

**Three state families (the "when"):**

| State family | Components | Rationale |

|---|---|---|

| **S1 · Outcome State** | previous trade result; consecutive-loss streak | The only state so far shown to reverse behavioural valence. Primary. |

| **S2 · Pressure State** | drawdown depth; distance to 4% breach; distance to 8% target | The rules create hard walls; proximity to a wall plausibly changes decision-making. Directly derivable now that starting balance is confirmed. |

| **S3 · Temporal State** | elapsed time within the challenge; trade ordinal | A 1-day format with a fixed deadline creates end-of-window urgency. |

**One control:** **C1 · Experience** — campaigns previously entered, cumulative prior
trades. Used to test heterogeneity, never as a primary hypothesis.

---

## 4. State × Behaviour grid — pre-registration

### Purpose

With four behaviour families and three state families, the space of testable
interactions is large enough that undirected search would produce false positives by
construction. This grid is **fixed before implementation**. Cells added later must be
declared as post-hoc and reported separately.

### A constraint that shapes the grid

Only a limited set of quantities is observable **at the moment a trade opens**:
`amount`, `side`, `openPrice`, `slPrice`, `tpPrice`, `openDateTime`. Everything else
about the current trade is an outcome.

Therefore behaviours divide into two types:

- **Current-trade behaviours** — directly observed at open: position size, stop-loss
  placement, entry timing, direction.
- **History-derived behaviours** — measurable only from prior *closed* trades: holding
  duration, trade frequency, idea concentration, realised sizing dispersion.

History-derived behaviours describe the trader's *recent conduct*, not the current
action, and are therefore weaker tests of the thesis (they measure the state of the
trader's behaviour rather than the behaviour under evaluation). They are marked
**secondary** throughout.

### The grid

Six states × six behaviours = 36 cells. Behaviours marked **[C]** are current-trade
observable; **[H]** are history-derived.

| | S1a Prior outcome | S1b Loss streak | S2a Drawdown depth | S2b Dist. to breach | S2c Dist. to target | S3 Time elapsed |

|---|---|---|---|---|---|---|

| **B1 Position sizing [C]** | **P1** ✅ tested | **P2** | **P3** | **P4** | S | S |

| **B2 Stop-loss use [C]** | **P5** ✅ tested | S | S | **P6** | S | S |

| **B3 Entry timing / gap [C]** | **P7** ✅ tested | S | S | S | S | S |

| **B4 Holding duration [H]** | S | S | S | S | S | S |

| **B5 Trade concentration [H]** | S | S | S | **P8** | S | S |

| **B6 Trade frequency [H]** | S | S | S | S | S | S |

- **P1–P8 = PRIMARY** (8 cells). Pre-specified, family-wise error controlled by
  Holm–Bonferroni at α = 0.05. These carry the thesis.
- **S = SECONDARY** (28 cells). Reported with Benjamini–Hochberg FDR control at q = 0.10
  and labelled exploratory. A secondary result never becomes a headline claim in
  Stage 2; it may become a pre-registered primary in Stage 3.

**Primary cell rationale:**

| Cell | Behaviour × State | Why primary |

|---|---|---|

| P1 | Sizing × prior outcome | Decisive experiment; already measured ($87.98 reversal) |

| P2 | Sizing × loss streak | Direct dose-extension of P1: does escalation intensify with consecutive losses? |

| P3 | Sizing × drawdown depth | Separates *outcome* effect from *equity level* effect — critical confound test (§8.2) |

| P4 | Sizing × distance to breach | Tests whether the rule wall, not the loss, drives the effect |

| P5 | Stop-loss × prior outcome | Independent replication of the reversal on a different behaviour ($33.88) |

| P6 | Stop-loss × distance to breach | Abandoning protection while close to elimination — strongest theoretical prior |

| P7 | Entry timing × prior outcome | Third independent replication ($25.26); canonical revenge signature |

| P8 | Concentration × distance to breach | Escalation of commitment under threat; untested, highest novelty |

Three of the eight primaries (P1, P5, P7) are replications of the same claim across
**different behaviours**, which is what distinguishes a principle from an artifact.

### Pre-registered null hypotheses

For each cell: **H₀ — the per-lot reverseProfit of the behaviour is equal in the
conditioning state and outside it** (no sign reversal, no magnitude difference).

The **primary test statistic is the interaction** (the difference between cells), not
the level of either cell. This is a deliberate choice: our measured interaction is
statistically significant (CI [$36.19, $144.00]) while the level is not
(CI [−$4.04, $73.90]). Reporting the level as the headline would overstate what the
data supports.

---

## 5. Candidate feature inventory

No formulas. Descriptions only. Priority: **P0** = required for the Stage 2 deliverable;
**P1** = build if time permits; **P2** = Stage 3.

### M1 · Position Management

| # | Feature | Hypothesis | State | Behaviour | Description | Business motivation | Leakage | Cold start | Pri |

|---|---|---|---|---|---|---|---|---|---|

| F1 | Size ratio vs own prior mean | Sizing relative to a trader's own established scale is the meaningful unit, not absolute lots | — | B1 | Current lot size expressed as a multiple of the mean lot of prior closed trades in the same challenge | Rules A and B are both expressed as multiples of a trader's own sizing | Prior lots only; own lot known at order time | NaN with `n_prior` published | **P0** ✅ built |

| F2 | Escalation after loss | Size increase following a loss reflects recovery-chasing, not conviction | S1a | B1 | F1 evaluated only where the previous closed trade lost | The decisive result; $87.98/lot reversal | Prior outcome resolved before open | NaN if no history | **P0** ✅ built |

| F3 | Escalation after win | Size increase following a win reflects legitimate conviction and should be *avoided* as a fade | S1a | B1 | F1 where the previous trade won | −$52.15/lot: identifies trades C22 should **not** fade. Actionable in its own right | As F2 | As F2 | **P0** |

| F4 | Escalation under loss streak | Escalation intensifies with consecutive losses (dose-response) | S1b | B1 | F1 conditioned on run-length of immediately preceding losses | Distinguishes a single bad trade from a spiral | Streak from closed trades only | NaN until ≥1 prior | **P0** |

| F5 | Escalation × drawdown depth | Escalation is driven by equity position, not by the last outcome | S2a | B1 | F1 conditioned on equity below start | **Confound test** — the single most important discriminating experiment (§8.2) | Equity from closed trades only | Defined from trade 1 | **P0** |

| F6 | Escalation × distance to breach | Escalation intensifies as elimination approaches | S2b | B1 | F1 conditioned on room remaining before the 4% wall | Tests whether the *rule* creates the behaviour — direct input to challenge redesign | State-only, no outcome | Defined from trade 1 | **P1** |

| F7 | Rule A band position | Sizing outside C22's own consistency band marks abnormal conduct | — | B1 | Where the current lot sits within the ATLSR band (avg×2 to avg÷4) | Exogenous threshold from the rulebook; no fitting | Prior lots only | NaN until ≥2 priors | **P1** |

### M2 · Risk Discipline

| # | Feature | Hypothesis | State | Behaviour | Description | Business motivation | Leakage | Cold start | Pri |

|---|---|---|---|---|---|---|---|---|---|

| F8 | Stop-loss present | Trading without pre-commitment is a discipline marker | — | B2 | Whether a stop price was set on the order | 52.9% of trades; mentor-confirmed leakage-free | Order-time field | None — always defined | **P0** ✅ built |

| F9 | Stop abandonment after loss | Dropping protection after a loss marks impaired self-control | S1a | B2 | F8 conditioned on the previous trade having lost | $33.88/lot reversal; independent replication of the thesis on a second behaviour | Prior outcome resolved | NaN if no history | **P0** |

| F10 | Stop abandonment near breach | Removing protection while close to elimination is the sharpest discipline failure | S2b | B2 | F8 conditioned on low remaining drawdown room | Strongest theoretical prior; direct rule-design relevance | State-only | Defined from trade 1 | **P0** |

| F11 | Stop distance vs own norm | Widening the stop relative to one's own habit is a softer form of abandonment | — | B2 | Distance from entry to stop, relative to the trader's prior median | Captures degradation short of outright removal | Prior stops only | NaN until ≥2 priors with stops | **P1** |

| F12 | Departure from own stop habit | Deviation from personal norm matters more than the absolute rate | S1a | B2 | Current stop use vs the trader's prior no-stop rate in this challenge | Layer-4 transform applied to M2 | Prior trades only | NaN until ≥2 priors | **P2** |

### M3 · Decision Tempo

| # | Feature | Hypothesis | State | Behaviour | Description | Business motivation | Leakage | Cold start | Pri |

|---|---|---|---|---|---|---|---|---|---|

| F13 | Re-entry gap | Time between closing one trade and opening the next measures deliberation | — | B3 | Seconds from the previous close to this open | Overtrading drives 96.2% of participant loss | Prior close is resolved | NaN if no history | **P0** ✅ partial |

| F14 | Fast re-entry after loss | Immediate re-entry after a loss is the canonical revenge signature | S1a | B3 | F13 conditioned on the previous trade having lost | $25.26/lot reversal; third independent replication | Prior outcome resolved | NaN if no history | **P0** |

| F15 | Tempo acceleration | Tempo relative to the trader's own recent rhythm, not an absolute cut-off | — | B3/B6 | Current gap vs the trader's prior median gap in this challenge | Layer-4 transform; avoids an arbitrary 60s threshold | Prior gaps only | NaN until ≥3 priors | **P1** |

| F16 | Prior holding duration | Shortening holds indicates reactive management | — | B4 [H] | Mean/median duration of prior closed trades | Behavioural context; weaker test (history-derived) | Prior trades only — current duration is forbidden | NaN if no history | **P2** |

### M4 · Trade Concentration

| # | Feature | Hypothesis | State | Behaviour | Description | Business motivation | Leakage | Cold start | Pri |

|---|---|---|---|---|---|---|---|---|---|

| F17 | Trade-idea index | Entries within 3 minutes on the same side are one idea, per C22's definition | — | B5 [H] | Sequential idea number within the challenge using C22's grouping rule | Required to operationalise Rule C and the 5-idea minimum | Grouping uses open times only | Defined from trade 1 | **P0** |

| F18 | Within-idea repetition | Repeated entries into the same idea reflect escalation of commitment | — | B5 [H] | Count of prior entries already belonging to the current idea | Kickoff names "betting too much on one idea" | Prior entries only | Defined from trade 1 | **P1** |

| F19 | Concentration under threat | Narrowing onto one idea intensifies as elimination approaches | S2b | B5 [H] | F18 conditioned on low remaining drawdown room | Untested; highest novelty; direct Rule C link | State + prior entries | Defined from trade 1 | **P1** |

| F20 | Grid / averaging-down proximity | Same-direction re-entry at a worse price is the rulebook's own soft-breach marker | — | B5 [H] | Whether prior entries in this idea were same-direction at progressively worse prices | Exogenous rulebook reference; soft breach | Prior prices only | NaN until ≥2 priors | **P1** |

### Controls and state primitives (built, not hypothesis-bearing)

Equity at open, P&L %, distance to breach, distance to target, in-drawdown flag, minutes
since first entry, hour of day, trade ordinal, `n_prior`, `has_history`, prior net
profit, loss streak, experience (prior campaigns entered).

**Minimum viable Stage 2 deliverable:** F1, F2, F3, F4, F5, F8, F9, F10, F13, F14, F17 —
eleven features spanning three mechanisms and satisfying the brief's 5–8 requirement with
margin, including the confound test.

---

## 6. Engineering principles

Binding on every feature. A feature that violates any of these is not merged.

**E1 · Pre-trade only.** Every feature is computed as of `openDateTime` of its own row.
Permitted: that row's order-time fields (`amount`, `side`, `openPrice`, `slPrice`,
`tpPrice`, timestamp) and fully resolved outcomes of strictly earlier trades. Forbidden:
the row's own `profit`, `netProfit`, `reverseProfit`, `closePrice`, `closeDateTime`,
`durationSec`, and anything from a later row.

**E2 · Ordering by open time.** Sequential features order by `openDateTime`, never
`closeDateTime`. Close-time ordering simultaneously excludes positions the trader
already held and admits trades not yet placed.

**E3 · Same-campaign history is primary.** Justification: 75.6% of behavioural variance
sits at the trader-challenge level versus 8.2% at the trader level. Cross-campaign
descriptors are permitted as a **secondary tier, tested in parallel**, never as the
foundation. The empirical comparison between tiers is itself a reportable result.

**E4 · Already-closed trades only.** Verified safe: concurrency is 0.004%. The two
exceptions are flagged and excluded rather than silently absorbed.

**E5 · Honest missingness.** Features are NaN where undefined. Never fill with a neutral
value, which invents unobserved behaviour and biases toward the fill. Always publish
`n_prior` and `has_history` so a model can learn when behavioural evidence becomes
informative rather than an analyst imposing a minimum.

**E6 · Mechanical leakage testing.** Every feature must pass the truncation test:
delete all rows opening at or after the target trade, recompute, and require an
identical value. Currently 18/18 features, 150 samples, zero mismatches. This runs on
every addition.

**E7 · Walk-forward validation only.** Thresholds fit on strictly earlier campaigns,
tested on later ones, expanding window. Random splits are prohibited.

**E8 · Exogenous thresholds preferred.** Where the rulebook supplies a threshold
(2.5×, the ATLSR band, 30%, 30 seconds, 3 minutes), use it unmodified. Evidence:
the rulebook threshold returned +$6,539 while a walk-forward-fitted threshold returned
−$881 on the same feature. Fitting is permitted only where no external reference exists,
must be walk-forward, and must be reported alongside the unfitted alternative.

**E9 · Configuration centralisation.** Every business constant lives in one module. No
constant is written inline.

**E10 · Data integrity.** Campaigns 41 and 66 must be read from the re-issued `.xlsx`;
the corrupt `.csv` files remain on disk and will load without error. All ID columns are
read as strings.

---

## 7. Validation plan

Every feature family passes through the identical pipeline. The harness is frozen: a
harness that is edited per-feature is a harness that can be tuned to flatter results.

### Business metric

**reverseProfit per lot**, which is already net of the $7/lot cost. Size-neutral by
construction; total dollars would reward trade size rather than signal. Reported
alongside total dollars and the number of trades selected, so that a large per-lot
figure on a trivial subset is visible as such.

### Statistical metrics

- **Primary:** the interaction — difference in per-lot value between the conditioning
  state and its complement. Percentile bootstrap CI (2,000 resamples), justified by
  heavy tails rather than assumed normality.
- **Secondary:** per-campaign sign test on the direction of the interaction. Guards
  against an effect driven by a handful of campaigns; our Rule B result gives 24/34,
  p = 0.024.
- **Level:** per-lot value of the selected cell with its own CI, reported but **not**
  treated as the headline where the interaction is the pre-registered test.

### Multiple-comparison control

Holm–Bonferroni across the 8 primary cells at α = 0.05. Benjamini–Hochberg at q = 0.10
across the 28 secondary cells, reported as exploratory. Both corrections declared before
testing.

### Robustness checks (mandatory for any claimed result)

1. **Winsorization** at 1/99 — a result that vanishes under capping is outlier-driven.
2. **Per-campaign consistency** — sign test plus the distribution of per-campaign effects.
3. **Cost sensitivity** — recompute at $4, $7, $10, $14/lot. The $14 figure is C22's own
   standard-broker cost and is the natural stress case.
4. **Subset stability** — split by experience (novice vs repeat) and by campaign half.
5. **Cold-start sensitivity** — recompute restricted to trades with `n_prior ≥ 3`, to
   confirm results are not driven by thin-history rows.

### Reporting philosophy

- **Every pre-registered cell is reported, including nulls.** The grid is published in
  full. Stage 1's credibility came from reporting a null without qualification; that
  standard is retained.
- **Interactions are reported as interactions.** No claiming a level is significant when
  only the difference is.
- **Failed features are kept in the deliverable.** The Stage 2 brief explicitly requires
  this and C22 has stated it values careful work over a long list.
- **Post-hoc analyses are labelled post-hoc**, always, without exception.

---

## 8. Critical self-review

### 8.1 The most serious threat: the interaction may not be behavioural

**A prior loss is not only a psychological event — it is information about the market.**
If gold was trending, a trader positioned against the trend loses, and their next trade
(same direction, larger size) loses again. That produces exactly our observed pattern —
escalation after a loss being profitable to fade — through **market autocorrelation, not
psychology.**

This is not a minor caveat. It is a complete alternative explanation for the project's
central finding, and it would change the conclusion from "C22 can exploit behavioural
error" to "C22 can exploit traders fighting a trend," which is a materially different
and far less novel claim.

**Required before further feature work — Gate 0:** construct a market-state proxy per
campaign from the cross-sectional trade flow (all 502 accounts trade the same instrument
in the same window, so aggregate open/close prices give a usable price path), and re-test
P1 controlling for market direction and volatility at the time of entry. If the
interaction survives, the behavioural interpretation is defensible. If it does not, the
thesis must be restated as a market-conditional finding.

**This gate takes priority over building features F3–F20.** A pre-registered grid built
on a confounded premise is 36 confounded tests.

### 8.2 Unproven assumptions

| # | Assumption | Status | Test |

|---|---|---|---|

| A1 | The prior-loss effect is distinct from the equity-level effect | **Untested; confounded.** A loss lowers equity, so S1a and S2a are correlated by construction | F5 (P3) explicitly separates them; must run before either is claimed |

| A2 | `reverseProfit` is achievable in practice | **Assumed.** It is C22's modelled quantity; no slippage, liquidity or fill-probability modelling. Fading a large escalation trade may not fill at the modelled price | Ask C22 whether reverseProfit reflects executable fills |

| A3 | The rulebook describes enforced reality | **Contradicted.** 2,652 Rule B violations, 25.3% last-trade (= base rate), median 2 trades after | **Open question for C22.** If our Rule B differs from theirs (e.g. computed per idea, not per trade), our features measure something adjacent to the rule |

| A4 | No survivorship censoring | **Unverified.** If accounts are terminated manually post-hoc, late-challenge behaviour is censored in a way correlated with our states | Check whether challenge lengths are truncated in ways correlated with breaches |

| A5 | Campaigns are exchangeable enough for walk-forward | **Partly contradicted.** Stage 1 found a cohort-level time trend (no-SL rate 0.66 → 0.43, r = −0.55) | Report per-campaign effects; test early vs late halves separately |

| A6 | 3-minute idea grouping matches C22's implementation | **Assumed from a rules graphic.** M4 depends entirely on it | Confirm with C22 before F17–F20 |

### 8.3 Where we are most at risk of overfitting

1. **The effective sample size is 34, not 46,520.** Walk-forward operates on campaigns.
   Trades within a campaign are not independent — shared market path, overlapping
   traders. Any CI computed on pooled trades **overstates precision**; per-campaign
   statistics are the honest unit and should dominate reporting.
2. **Interaction mining.** The generality result (four behaviours reversing) is what
   makes the thesis credible, but it also legitimises searching a 36-cell space.
   Pre-registration and formal correction (§7) are the only defences, and they only work
   if the grid is genuinely frozen before testing. **This document is that freeze.**
3. **Conditioning depth versus data.** Cell (3) has 1,403 trades and its level CI already
   spans zero. Median 4 trades per challenge. Two-way interactions are at the limit;
   **three-way conditioning is prohibited in Stage 2.**
4. **Threshold selection.** Mitigated but not eliminated by E8. The 2.5× threshold is
   exogenous, but the *choice to use Rule B rather than Rule A* was ours.
5. **Cold-start heterogeneity.** 42.3% of trades have <3 priors. If effects concentrate
   in high-history trades, the feature is really a proxy for trade ordinal.

### 8.4 What would make us revise or abandon the thesis

**Abandon** if any of:

- Gate 0 shows the sign reversal disappears after controlling for market state (§8.1).
- The reversal appears for sizing only and fails for stop-loss and tempo on out-of-sample
  campaigns — that would make it a Rule B artifact, not a principle.
- Per-campaign consistency collapses (sign test p > 0.05) once corrected for multiple
  comparisons.
- F5 shows the prior-outcome effect is fully explained by equity level — the thesis would
  survive in weakened form ("state matters") but the *loss-response* interpretation, and
  most of the behavioural narrative, would not.

**Revise** if:

- Effects hold but only above a history threshold — thesis stands, honest-missingness
  policy needs revisiting.
- Effects reverse between early and late campaigns — thesis becomes regime-conditional
  and Stage 3 must model the regime.
- C22 confirms our Rule B differs from theirs — features are re-specified, thesis
  unaffected (it does not depend on any specific threshold).

### 8.5 Honest statement of current evidential strength

The thesis rests on **one campaign-level significant result** (interaction gap $89.31,
CI [$36.19, $144.00]; 24/34 campaigns) **replicated directionally across four behaviours
but not yet corrected for multiple comparisons, not yet controlled for market state, and
not yet validated out-of-sample on campaigns withheld from its discovery.**

That is a promising finding, not an established one. Stage 2 should present it as such.
The correct claim for the Stage 2 brief is: *"we find consistent evidence that
behavioural fade-value reverses sign with trader state, we identify the confounds that
could explain it, and we specify the tests that would settle it."* Claiming more would
repeat the error the Stage 1 review was designed to catch.

---

## 9. Immediate sequencing

| Order | Action | Rationale |

|---|---|---|

| 0 | **Gate 0** — market-state control on P1 | Everything downstream depends on it (§8.1) |

| 1 | Send C22 the Rule B enforcement question and the idea-grouping question | Blocks M4; changes framing of all rule-referenced features |

| 2 | F5 — separate prior-outcome from equity-level effects | Resolves the confound in A1 |

| 3 | F3, F4, F9, F10, F14 — primary cells P2, P5, P6, P7 | Core deliverable |

| 4 | F17 — trade-idea index, then F18–F19 if time | Highest novelty; depends on step 1 |

| 5 | Data dictionary + 1–2 page brief | Due 7 August |

**Deadline reality:** Stage 2 is due 7 August. Steps 0–3 plus the brief constitute a
complete, defensible deliverable. Steps 4 onward are upside. If time is short, cut
features rather than validation — an unvalidated feature is worth less than an honestly
reported null.

---

## Amendment 1 — the two-class framework (5 August 2026)

**Status:** supersedes §1 (Research Thesis) and §3 (Mechanisms). Sections 6 (Engineering
Principles) and 7 (Validation Plan) are unchanged and were followed throughout.

## What happened

Waves 2–4 were run after v1 was frozen, each as an **independent pre-registration** with its
own Holm correction. Appending them to §4's original grid would have reintroduced the
forking paths the pre-registration existed to prevent.

Wave 2's W5 (adverse risk:reward × prior loss) returned a null interaction — but with both
cells strongly positive (+$122.65 after a loss, +$81.33 after a win). That is a **main
effect**, and the v1 thesis says main effects should not exist. Wave 3 was declared to test
it directly and confirmed 6 of 8 cells, 4 surviving jointly.

### The v1 thesis was falsified in its strong form

> v1: *"No behaviour is inherently worth fading."*

This is false. Adverse risk:reward, position risk ≥1% of equity, stop-widening beyond one's
own norm, and protection-without-a-target are all fadeable **unconditionally**, and Wave 4
confirmed 4/4 that their value does not vary with state.

### Revised thesis

> **Behaviours that express a transient state have state-dependent fade-value: their meaning
> reverses when the state changes. Behaviours that express the trader's plan have
> unconditional fade-value: a miscalibrated plan is miscalibrated in every circumstance.**

Falsifiable on both limbs: state-conditional markers must show sign reversal across states
(they do — P1, P5, W4); structural markers must show *no* state dependence (they do — Y1–Y4).
The classes are additive, not entangled (`plan × state` t = 0.84).

**Why the original thesis still matters.** It was not merely wrong — it was right about one
class and generated the experiment that found the other. The v1 explanation of the Stage 1
null stands unchanged: aggregating a state-conditional behaviour across states averages
opposing cells toward zero.

### Revised mechanism structure

**Class A — state-conditional** (require history and conditioning)

- M1 Position Management · M2 Risk Discipline · M3 Decision Tempo · M4 Trade Concentration
- Conditioned on: **S1a prior outcome only.** The state is **binary** — magnitude (W1), kind
  (W2) and streak (P2) are all null. Pressure states (S2) modulate M2 but not M1.

**Class B — structural / plan quality (M5, new)** (no history required)

- Order geometry read from the ticket: risk:reward ratio, position risk as a share of equity,
  stop placement versus own norm, plan completeness.
- **Operationally decisive:** these are defined on the 17.6% of trades with no prior history,
  which every Class A feature must leave as NaN. M5 solves cold-start rather than
  accommodating it.

**Experience** remains demoted to a control (trait share 8–10%).

### Consequences for Stage 3

1. Class B enters as main effects; Class A requires interaction terms; no cross-class terms.
2. Class B is the stronger foundation — larger effects, better campaign consistency, and it
   *strengthens* out-of-sample (X6: 17/17 late-half campaigns) where Class A attenuates
   (P1: −43%).
3. Negative selection dominates: the 53% of trades carrying neither marker are −$44.64/lot.

### Amendment to §8 (self-review)

**§8.1 market autocorrelation — RESOLVED.** Regression coefficient moves 81.80 → 81.97 with
full market controls; positive in 6/6 strata; effect concentrates *with* the trend, opposite
to the confound's prediction.

**§8.2 A1 equity confound — PARTIALLY CLEARED.** Equity interaction null (t = −0.09), but
`esc×loss` falls to t = 1.79 under full controls. Class A is the weaker class; this is why.

**New risk — mechanical component in Class B.** A wider stop mechanically permits a larger
loss, so part of X1/X6/X7 is arithmetic rather than behavioural. The R:R *ratio* separates
independently of stop distance (4/4 strata; adverse t = 8.2 vs sl_dist t = 0.1), but we do
not claim the mechanical component is zero. **This is the most important open question for
Stage 3** and should be resolved before Class B is deployed.

**Marginal value — the grid is now closed.** Wave 1: 2/8. Wave 2: 1/8 (state axis exhausted).
Wave 3: 6/8 (new mechanism). Wave 4: 4/4 confirming null (structure settled). Further M5
variants would be refinements of a confirmed mechanism, not new hypotheses — which is where
feature fishing begins. **Stage 2 hypothesis generation is closed.**
