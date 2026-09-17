---
title: "C22 Sentinel"
subtitle: "Behavioural Risk Early Warning and Campaign Intelligence"
author: "Vedavit Amit Dave · Solo entry 7 · NTU veNTUre 2026"
date: "Stage 4 final submission · 17 September 2026"
---



# A. Executive summary

C22's platform already detects a max-drawdown breach **when it happens**, automatically and
instantly. What it does not have is a ranked, explained view of **which accounts are heading
there while the campaign is still running** — even though the information needed to work that
out is already in the trade feed.

**C22 Sentinel** is that layer. It ranks accounts by breach risk during a campaign, shows what
is driving each score, and after the campaign closes reports honestly whether those warnings
actually warned. It runs on C22's own machine, changes nothing about any account, and never
decides whether a breach occurred.

### What validated

One authorised evaluation on the sealed campaigns 67–82, under a protocol locked before the
data was opened, on 26,751 scored trades from 31,498:

| | |
|---|---|
| Sentinel PR-AUC | **0.6039** |
| Corrected hand-built baseline | 0.5250 |
| Difference | **+0.0790**, 95% person-clustered CI **[+0.0591, +0.0984]** — excludes zero |
| An uninformative ranking would score | ≈0.431, the base rate |
| Breach-proxy rate, Green → Critical | 26.5% → 42.8% → 53.6% → **69.3%** (≈2.6×, monotone) |
| Warning before the event, Red-or-above | **62.4%** of breaching accounts, median ≈23 minutes |
| Returning vs first-appearance PR-AUC | 0.6170 vs 0.5628 — the ordering was **predicted before the seal opened** |

### What failed, stated plainly

- The **locked fade gate** failed its single confirmatory test: **−$5.84 per lot**, 95% CI
  [−15.46, +4.30], positive in 6 of 16 campaigns against 11 required. **No fade strategy is
  proposed for use.**
- A follow-up **direction-aware fade sprint** pre-registered two candidates and **rejected
  both** on development data.
- **Personalisation** was tested in four configurations and rejected every time.

None of these is proof that no behavioural edge exists. Each is a failure to validate at that
design's power, and the report says so wherever the result appears.

### The honest limitation

Roughly **30–38% of Red/Critical alerts arrived too late to act on**, and the median Critical
warning was about **six minutes**. Any intervention has to fit inside that constraint, or
target the earlier Red band instead.

### What C22 could use it for

Review prioritisation, warning timing, and behavioural and campaign intelligence. **No
financial saving, retained customer or prevented breach is claimed** — nothing has been
intervened on, so no such effect has been measured.

### Recommended next step

A **two-week shadow pilot**: Sentinel scores live campaigns alongside enforcement and changes
nothing. Afterwards, compare its warnings against **C22's official automatic breach record** —
the one input this research has never had, since validation used a realised-equity proxy. Only
if that comparison holds should any intervention be discussed, under separate governance.



# B. The business problem

## What C22 has today

C22 B-books client XAUUSD trades under a $5,000 starting balance with a 4% max-drawdown rule.
Enforcement is **automatic**: when an account breaches, the platform acts. After the campaign,
the desk can review what happened.

That system is correct, and Sentinel does not touch it. But it has a structural property worth
naming: **it is a detector, not a forecaster.** It tells C22 that an account has breached, at
the moment the account breaches. Between a participant's first oversized revenge trade and the
breach itself, the platform is silent, even though every trade in that sequence has already
been recorded.

## What Sentinel adds

Two things, and only two.

**A ranked, explained early-warning queue while the campaign runs.** One row per account,
Critical first, with the arithmetic that produced each score and a plain-language description
of what the trader is doing. Alerts fire on the upward crossing into Red or Critical, so an
account sitting in Critical for forty trades produces one alert, not forty.

**Structured post-campaign learning.** Once the campaign closes, the same engine replays it and
asks whether the warnings warned — measured in accounts, against the outcome — and describes
what the high-risk accounts were doing when their risk turned.

![How Sentinel fits alongside C22's existing enforcement.](assets/fig4_workflow.png)

## Where the value plausibly is

Three channels, stated as hypotheses the pilot would test, not as measured effects.

**Review prioritisation.** A desk that can only look at a handful of accounts per campaign
currently has no principled ordering. Sentinel supplies one whose top band hit the breach proxy
at 69.3% against 26.5% in the bottom band — a 2.6× separation on unseen data.

**Warning timing.** For 62.4% of breaching account-campaigns, a Red-or-above warning existed
before the proxy event, with a median of about three trades' notice. Whether three trades is
enough time to do anything useful is an operational question C22 is better placed to answer
than I am.

**Behavioural and campaign intelligence.** The failure-pathway view describes which behaviour
combinations were present when risk turned. That is input to rule design — position-size
limits, cooling-off structures, education — which is explicitly part of the challenge brief.

## What is deliberately not claimed

No financial saving. No retained customers. No prevented breaches. No causal explanation of why
a participant fails. Sentinel has never been allowed to act on anything, so no outcome has been
changed and none is claimed. The pilot document supplies a value *framework* C22 can populate
with its own exposure, review-cost and retention figures; the structure is mine, the numbers
must be C22's.



# C. The research journey, and the models explored

The corrections in this project were more valuable than the headline results, so they are
reported in order rather than tidied away.

## Stage 1 — description

The client cohort loses money. Roughly **96% of the loss was commission** and roughly **4% was
directional**. Descriptive only, and not a predictive claim — but it set the frame: the
exploitable quantity, if any, is behavioural rather than a price-direction edge.

## Stage 2 — nine signals, and the audit that removed eight

Nine candidate fade signals were engineered. A later audit found that **eight of the nine were
inflated by close-time leakage**: `slPrice` and `tpPrice` had been used as though known at
order time, when the supplied fields reflect information available only once the trade closes.
**43.5% of stopped trades closed *at* the stop**, which is what made the leak so productive.

The headline was withdrawn. One admissible pattern survived — conditional sizing behaviour:

| condition | effect | n |
|---|---|---|
| ≥2.5× size escalation after a **loss** | ≈ **+$35.83/lot** to the fade side | 1,403 |
| the same escalation after a **win** | ≈ −$52.15/lot | 1,249 |
| difference | ≈ $87.98/lot; reversal in 24 of 34 campaigns, sign-test p = 0.024 | |

The after-loss cell's own interval was **[−$4.04, +$73.90]** — so the positive cell was never
independently conclusive, and was treated as motivation for a fresh test rather than a result.

## Stage 3 — pre-registration, and an underpowered failure

Stage 3 rebuilt the SL/TP habits using only trades that had closed strictly before the current
trade opened, locked the specification, trained on campaigns 33–52 and opened 53–66 once.

The primary test **failed**: 488 of 21,355 trades selected (2.29% coverage), **−$3.54/lot**,
95% account-clustered CI [−66.84, +58.20], Holm-adjusted p = 1.0000, positive in 7 of 14
campaigns against 9 required. The shipped Stage 3 policy was `NO_ACTION` for every trade.

The reason matters more than the verdict: the primary MDE was **≈$229/lot at 80% power**
against an expected effect an order of magnitude smaller. **The design could not have detected
the effect it was looking for.** C22's feedback agreed, and added the suggestion this whole
submission grew out of: re-scope to a loss-state size gate at 10–15% coverage, and turn the
habit reconstruction into a **risk-desk breach score** rather than forcing it to serve as a
binary fade signal.

## Stage 4 — what was built, and what was rejected

**The loss-state fade gate (P4).** Re-scoped as C22 suggested: `prior_loss == 1 AND
size_ratio > 1.3`, calibrated on 33–66 to ~12.4% coverage, with the MDE computed **before** any
outcome was opened. Section E reports its confirmatory result.

**Sentinel.** The habit reconstruction rebuilt as a breach-risk ranking. Four variants were
walk-forward evaluated on campaigns 33–66; SPR-A3 was selected on development PR-AUC 0.5890
against a hand-score baseline of 0.5164, with monotone bands in every variant.

**Personalisation — rejected.** Four configurations adding person-level history were tested on
development data. ΔPR-AUC came out −0.0092, −0.0096, **+0.0002** and −0.0087; all four failed
the pre-registered promotion criteria, and all four got worse after dropping the best three
campaigns. The frozen model is therefore **campaign-local**: it needs no person history and has
no cold-start penalty beyond abstention.

**The direction-aware fade sprint — both candidates rejected.** After the one-look run, one
strictly bounded exploratory sprint tested whether adding market-direction features could
rescue a fade rule, on development campaigns 33–66 only:

| candidate | n | coverage | $/lot | 95% CI | Holm p | MDE(80%) | criteria failed |
|---|---:|---:|---:|---|---:|---:|---:|
| F1 directional linear | 4,476 | 13.1% | **+0.13** | [−16.55, +16.94] | 0.9860 | 24.02 | 5 of 11 |
| F2 nonlinear + Sentinel | 2,671 | 7.8% | **−12.91** | [−41.59, +14.23] | 0.7170 | 39.92 | 6 of 11 |

Neither beat the already-failed P4 gate on a paired comparison. One detail is worth keeping:
F1's largest standardised coefficient was on the side-aligned 15-minute return — the model did
find the quantity the sprint was built to test most informative, and it still produced no
economic edge.

## Why these were stopped, and what that does not mean

Each rejected line was stopped because it **failed a test declared in advance**, not because it
looked unpromising. That is the point of pre-registration: the rule for stopping was fixed
before the answer was known.

What none of it establishes is that no exploitable behavioural edge exists in this cohort. The
fade MDEs were **$18–$40 per lot** depending on the design; a real $5/lot edge would have been
invisible to every one of them. The honest summary is: *these specific rules, at these
coverages, at these powers, did not validate.*



# D. The model, and how it was validated

## What the frozen model is

A **regularised logistic regression with balanced class weights**, 18 features, trained on
development campaigns 33–66 and evaluated **once** on campaigns 67–82 under the locked
protocol.

It is used **directly, with no calibration layer**. That is deliberate: balanced class weights
inflate the predicted values, so rather than dress them up as probabilities, the output is
treated as a **ranking** and the bands are defined by development quantiles. (The frozen Platt
mapping that appears in the Stage 4 evidence belongs to the **corrected hand-score baseline** —
it was scaled on training campaigns only so the hand score, which emits points rather than
probabilities, could be compared with Sentinel on a like-for-like probability and Brier
footing. It is not part of Sentinel.)

## What it predicts, and what it does not

The target is a **realised-equity breach proxy**: account-campaign realised equity falling
below $4,800 at some point **after** the trade opens. That is what can be reconstructed from
trade data.

**It is not C22's official platform breach event.** Only realised close-to-close P&L is
observable, so a float-through-and-recover is invisible to it, and breached accounts stop
trading, which truncates the panel precisely at the moment of interest. Replacing the proxy
with C22's official record is the single most valuable thing the pilot would do.

## The features, and the timing rules that keep them admissible

The 18 features cover position sizing relative to the account's own history, prior-loss state
and streaks, equity and drawdown consumed, the trader's stop-loss and take-profit geometry
reconstructed from resolved trades, and market volatility. The dominant driver is **drawdown
consumed**, followed by equity at open and the trader's stop-loss habits — the model is largely
reading *how much room is left, and how the account is behaving with it*.

Three timing rules make that admissible:

1. **Historical outcomes only when the historical trade closed strictly before the current
   trade opened.** Equal timestamps are not earlier and are excluded; trade IDs are never a
   tie-break.
2. **Two deliberately different clocks.** Prior lot mean runs on the *open* clock — what was
   visible when the trade opened. Prior-loss state and the stop counters run on the *close*
   clock — only resolved history.
3. **Market bars are anchored to the newest strictly-earlier bar** — `t_bar < t` — which is
   *not* the same as a completed-candle rule. This is disclosed as a known live-time timing
   limitation below.

### A known live-time market-bar timing limitation

The third rule above is weaker than I originally described it, and the report now says so
plainly. The frozen `market.attach` joins the newest bar whose timestamp is **strictly earlier**
than the trade. It does **not** enforce `t_bar + 1 min ≤ t_trade`. A bar stamped 10:31 covers
10:31:00–10:31:59 and only closes at 10:32:00, so a trade opening at 10:31:20 is joined to the
10:31 bar — the candle that contains it.

* **What this means.** The frozen evaluation and the product may attach the **final OHLC values
  of the candle containing the trade**, whenever the trade occurs after that candle's timestamp
  but before the minute closes.
* **What it affects.** Two of the eighteen frozen features: **`mkt_vol_30m`** and
  **`mkt_bar_age_min`**.
* **How large it is.** Unknown. Their frozen coefficients are small — +0.0034 and −0.0026,
  against +0.5030 for the dominant `drawdown_used_frac` — but **the effect on the validated
  PR-AUC has not been quantified**. Quantifying it would require rescoring the holdout, and the
  seal is spent. I am not going to claim it is immaterial on the strength of two small
  coefficients.
* **What it does not mean.** It does not invalidate the saved one-look result. That result was
  produced under the pre-registered protocol with this feature construction, and it stands as
  recorded.
* **What has to happen first.** Before operational shadow use, C22 should either provide only
  **fully closed candles** at each scoring instant, or the integration should enforce a
  **completed-candle cutoff** — followed by appropriate revalidation.

The frozen feature construction has not been altered and the one-look result has not been
recomputed. The frozen module docstring in `stage4/code/market.py` describes the stricter rule
and is inaccurate about the code's actual behaviour; it is left unmodified because the module is
frozen, and a regression test now pins the real behaviour so the two can never drift apart
silently again.

The directional-fade sprint, by contrast, deliberately built its *own* stricter anchor
(`t_bar + 1 min ≤ t_trade`, observed median anchor age 1.46 min) rather than reuse
`market.attach`, precisely because admitting the containing candle is fatal for a directional
model. That stricter rule was never back-ported into the Sentinel feature path, and I did not
notice the inconsistency until this final review.

## The scoring-boundary guard, executed rather than declared

C22's Stage 3 feedback noted that the frozen confirmatory notebook *declared* a current-field
allow-list assertion without running it. In this product the guard **executes on every scoring
run** and fails closed on the **presence** of a banned column, not its use:

> every current-trade outcome field (`profit`, `netProfit`, `reverseProfit`, `closePrice`,
> `closeDateTime`, `durationSec`, `slPrice`, `tpPrice`, `commission`, `swap`), every identity
> field, and every compliance field.

A frame carrying any of them raises before the scorer sees it. Four SHA-256 hashes — the model
block, the artefact's self-hash, the artefact file and the scorer source — are verified before
every run; a mismatch raises before a single score exists.

## Identity: used for clustering, never as a predictor

C22 confirmed that **account IDs are randomly reassigned each campaign**, so an account ID
cannot carry identity across one. Email links individuals; 31,483 of 31,498 trade rows (99.95%)
were matched to a person, across 2,041 distinct persons and 4,746 campaign-accounts. That
matching was computed **before any outcome column was opened**.

Identity is used for exactly two things: **person-clustered confidence intervals**, and the
returning-versus-first-appearance cohort split. It is **never a model input**, and a test
asserts that scores, bands, drivers and transitions are bit-identical with and without every
identity file.

## Abstention

`n_prior_closed_campaign == 0` produces **ABSTAIN** — the account has no resolved history yet,
so the model declines to rank it. On the holdout this was **15.07%** of rows (development:
17.55%).

**ABSTAIN is not Green.** Abstained rows hit the breach proxy at **42.24%** against a 43.08%
base rate — statistically indistinguishable from the population. An abstention is an absence of
information, never a clean record.



# E. Results, and the limits that qualify them

Every figure in this section comes from the single authorised evaluation of campaigns 67–82.
The seal is spent; these numbers are fixed and are not recomputed by the product.

## The primary comparison

![Sentinel against the corrected hand-built baseline. PR-AUC is a ranking measure: an uninformative ranking scores at the base rate (0.431), a perfect one scores 1.0.](assets/fig2_comparison.png)

Sentinel **0.6039** against the corrected hand score **0.5250**, a difference of **+0.0790**
with a person-clustered 95% CI of **[+0.0591, +0.0984]** over 1,776 person clusters. An
account-clustered sensitivity check over 3,967 clusters gives [+0.0581, +0.0980]. Both exclude
zero. The pre-registered criterion — PR-AUC ≥ 0.55 **and** strictly above the corrected hand
score — was met on both limbs.

**Read this as a moderate, real improvement in ranking quality**, not as a large one. Against
the uninformative benchmark it is an **absolute PR-AUC improvement of 0.173 above the 0.431
base rate**. The comparator is not a straw man: the corrected hand score is the Stage 3 habit
reconstruction rebuilt without the leakage, i.e. the best thing available before Sentinel
existed.

Development PR-AUC was 0.5890; the holdout came out slightly **above** development, at 0.6039.
That is reported as it happened rather than smoothed over.

## Band separation

![Observed breach-proxy rate by frozen band.](assets/fig1_bands.png)

Monotone across all four bands, with the Green and Critical intervals well separated. Critical
carries 16.7% of scored trades at a 69.3% proxy rate; Green carries 37.8% at 26.5%.

**This is trade-level discrimination.** It says the ranking sorts trades by eventual outcome.
It does not, by itself, say anything about whether a *desk* gets a useful warning — that is the
next question, with a different denominator.

## Warning usefulness — a different population, and the real limit

![Warning usefulness, counted in account-campaigns.](assets/fig3_warning.png)

Of the **2,005 breaching account-campaigns**, 62.4% had a Red-or-above warning before the proxy
event, with a median of 3 trades' notice (≈23 minutes). Critical is sharper and later: 40.4%
recall, median 2 trades (≈6 minutes).

And the limitation, stated beside the finding rather than in an appendix: **30.0% of Red alerts
and 38.1% of Critical alerts fired *after* the proxy event.** Those alerts are real but
retrospective. A product that reported only the 62.4% would be telling half the story.

## Cohorts — supporting evidence, not a personalisation result

| cohort | n (scored rows) | PR-AUC | development expectation |
|---|---:|---:|---:|
| returning person | 20,465 | **0.6170** | 0.6141 |
| first appearance | 6,274 | **0.5628** | 0.5493 |

The development expectation was written into the pre-run template **before the seal opened**,
with the explicit instruction that *"if returning does not score highest here, that is a finding
to report, not a number to explain away."* It did score highest, and close to the predicted
value.

**What this supports:** the model is reading something stable across populations rather than
fitting noise. **What it does not support:** any causal claim, and any claim that
personalisation works — personalisation was tested separately and rejected in all four
configurations.

## The fade gate — a confirmatory failure

| | |
|---|---|
| rule | `prior_loss == 1 AND size_ratio > 1.3` |
| selected | 3,915 trades (12.43% coverage), 481 accounts, 1,228.54 lots |
| lot-weighted effect | **−$5.84/lot** |
| 95% CI | **[−15.46, +4.30]** |
| p | 0.2554 |
| campaigns positive | **6 of 16**, required 11 |
| verdict | **FAIL** |

The hurdle was exactly zero, because `reverseProfit` is already net of the master spread, C22's
execution spread and C22's commission — the $7/lot is inside the number and is never subtracted
twice. The projected MDE at 80% power was **$27.93/lot**; the observed point estimate is
−$5.84 with an interval spanning roughly ±$10.

**This is a null at this design's power, not proof that no edge exists.** No fade decision is
active anywhere in the product, and the shipped policy takes no trading action.

## Identity review — a descriptive finding, carrying no verdict

Because identity was reconstructed for clustering, one further observation fell out of the
same matching, and is reported here because C22 would want to know:

| | |
|---|---|
| people associated with more than one account within a single campaign | **16** |
| person-campaign blocks | 21 |
| campaign-accounts flagged | 48 (24 of which actually traded) |
| maximum accounts associated with one person in a campaign | 5 |
| campaigns in which this appears | 11 of 16 |

**These are review flags pending C22 policy interpretation. They are not proven compliance
breaches, and they are not proof of simultaneous account use.** Retries, replacements and
administrative duplicates are indistinguishable from prohibited parallel accounts in this
data, and only C22 can say which rule applies. The product surfaces the flag with that exact
wording, never a stronger one, and the flag **cannot change any score, band or validation
metric** — a test asserts it.

No email address appears in any output. The flag carries an opaque `REVIEW-nnnn` reference
and nothing else.

## What the limitations add up to

| finding | the limit that qualifies it |
|---|---|
| PR-AUC 0.6039, CI excludes zero | a ranking measure against a 0.431 base rate; a moderate improvement, on one evaluation |
| Bands separate 2.6× | trade-level discrimination, not warning usefulness |
| 62.4% Red recall before the event | 30–38% of alerts still fired too late; median Critical warning ≈6 minutes |
| Cohort ordering replicated | supporting evidence only; personalisation was rejected |
| 15.07% abstention | those rows breach at the base rate — unknown, never safe |
| Target is the realised-equity proxy | **not** C22's official breach event; closing that gap is the pilot's main job |
| Market features are causal in intent | the frozen join takes the newest *strictly earlier* bar, so it can attach the candle containing the trade; unquantified, and to be closed before shadow use |
| Alert volume | no validated desk workload exists; the saved band counts are trade rows, and unique alert volume must be measured in the pilot |



# F. The runnable product

All screenshots below are **the real dashboard on synthetic data** — invented campaign 99,
`SYNTH-` account identifiers, RFC 2606 documentation email domains. No real trading record
appears in any of them. Nothing is mocked: every image was captured from the shipped package
running in a clean environment built from its own pinned requirements.

## Two modes, three interfaces, one frozen model

| mode | when | question |
|---|---|---|
| **Live shadow** | campaign running, with an `as_of` cutoff | which accounts are at risk now, and why? |
| **Post-campaign evaluation** | campaign closed | did the warnings actually warn? |

The same engine sits behind a **Python API**, a **command-line runner** and a **local Streamlit
dashboard**. No interface computes a model number of its own.

**Live mode is a contract, not a filter.** Setting a cutoff drops trades opened after it *and*
blanks the profit, close price, close time and duration of every trade that had not closed by
it — so nothing on screen can have been computed from something that had not happened yet.
Outcome-dependent results are then reported as *NOT AVAILABLE UNTIL CAMPAIGN CLOSE*: **withheld,
never zeroed.**

## 1 · Live shadow queue

![One row per account, Critical first. The caveat bar is permanent, not dismissible.](assets/post_1_live_crop.png)

Six accounts, two Critical, one abstaining. Alerts fire on the upward crossing only. The score
column is *named* "ranking score (not a probability)" because a column header is where that
mistake actually gets made.

**Model drivers and context flags are kept apart.** The drivers are the arithmetic —
standardised feature value × frozen coefficient, reconciling to the model's logit within a
tolerance recorded on every run. The context flags describe the trader: *came off a loss, sized
up 2.5× vs own average, 282% of allowance used, rarely sets a stop*. A flag can be true while
contributing almost nothing to that row's score, and merging the two is how a desk ends up
defending a number with a reason that did not produce it.

## 2 · Account risk journey

![Every trade scored as it would have been scored at its own opening time.](assets/post_2_account_crop.png)

Dotted lines are the frozen band thresholds; open circles are alerts; the dashed vertical line
is the breach proxy. **The gap between the first circle and that line is the warning time the
product exists to create.**

## 3 · Campaign evaluation — and what live mode refuses to show

![Live shadow mode. The evaluation tab is deliberately empty.](assets/live_3_campaign_crop.png)

In post-campaign mode this tab reports warning coverage, late alerts, false alerts per proxy
caught and median lead time, counted in accounts, with every account placed in exactly one
bucket. In live mode it is blank on purpose, and the account review beneath it drops its
outcome columns rather than filling them in. The distinction between *not yet known* and *did
not happen* is enforced in the data structures, not just the copy: `breach_proxy_hit` is null,
never `False`.

## 4 · Failure pathways

![Declared behavioural conditions at each account's first high-risk trade.](assets/post_4_failure_crop.png)

Five declared conditions and their pairs, evaluated at the moment risk first turned. Descriptive
and not causal — they describe what the population did, which is what rule design needs.

## 5 · Cohort comparison, and the completeness rule

![The validated cohort, shown only when the complete observable history is supplied.](assets/post_5b_cohort_crop.png)

The validated returning/first-appearance split is defined against C22's **complete** observable
history — every campaign from 33 through C−1. Absence from a partial window does not establish
a first appearance: if a participant traded in a campaign that was not supplied, that label
would simply be wrong.

So the product emits the validated labels **only** when the full window is present, as above.
With a partial history it emits weaker labels — *observed previously in supplied history* and
*history incomplete — prior appearance unknown* — names the missing campaigns on screen, and
withholds the validated cohort evidence entirely rather than printing it beside labels it does
not describe.

## 6 · Model health and evidence

![Hash verification, guard outcomes and band-mix drift.](assets/post_6_model_crop.png)

Four hashes, four guards, the observed band mix against the development design, and feature
missingness. A drifted mix is reported as **a finding about the population, not a reason to move
a threshold** — the bands are frozen.

## 7 · Fail-closed behaviour

![A file with a missing column is refused, with no partial scores.](assets/post_8_refusal_crop.png)

Schema errors, unparseable timestamps, unrecognised `side` values and campaign ambiguity all
refuse. A file the product does not understand is scored **not at all**, rather than scored
wrongly.

## How it was verified

| check | result |
|---|---|
| product test suite | **182 passed, 0 failed** |
| fresh-environment proof (API, CLI, demo, dashboard, all seven tabs both modes, breach-proxy marker, fail-closed refusal, undeclared-import scan, score digest) | **12 of 12 passed** |
| shipped-package smoke test, from a clean extraction outside the repository | **17 of 17 passed** |
| the documented `./run_dashboard.sh`, launched from that clean extraction | started, served, terminated cleanly |
| archive byte-reproducibility — two consecutive builds | identical SHA-256 |
| canonical synthetic score digest, unchanged since the pre-correction commit | `a8a2741a…` |

Runtime pinned to **Python 3.10.12** with exact package versions — the interpreter the frozen
model was validated on, per the immutable one-look record.



# G. Business rollout

## The pilot

**Two weeks of shadow scoring. Nothing about account treatment changes.**

Sentinel was validated against a realised-equity proxy because that is the only outcome
reconstructible from trade data. C22 holds the real event. **The pilot's central act is to
replace the proxy with C22's official automatic breach record and recompute the same numbers.**

### What C22 supplies

1. Campaign User Trades files, as already produced.
2. The M1 XAUUSD market file covering those campaigns.
3. **The official automatic breach record and timestamp** per account-campaign — the one input
   the research has never had.
4. Optionally, User Data for the current campaign and earlier ones, for the cohort split.

### Integration effort and ownership

Sentinel is a **stateless batch scorer**. A scheduled run per campaign, or every fifteen minutes
during a live one, is the whole integration — no service to host, no database, no network
access. It runs on a single machine with Python 3.10.12 and seven pinned packages.

| | |
|---|---|
| engineering effort | a scheduled job and a file path; no platform change |
| who runs it | whoever already reviews campaigns; the dashboard needs no code |
| who owns the model | frozen and hash-verified — nobody can retune it without the check failing loudly |
| review workload | **not established.** The queue deduplicates to one current row per account, which is a property of the software; the unique alert volume a desk would actually work was not preserved as a locked aggregate metric and has to be measured in the shadow pilot |
| data leaving C22 | none — no network call exists in the application, and a test asserts it |

Alert volume is the most likely practical obstacle, and I cannot size it from what was saved.
The one-look run preserved `band_table["Critical"]["alerts"] = 4,457`, which is a count of
**Critical trade rows**, not of deduplicated alert transitions, unique Critical accounts or
review cases. Dividing it by sixteen gives 278.6 Critical trade-row assignments per campaign —
a descriptive band ratio, and not a desk workload. The queue's deduplication to one current row
per account is real and is tested, but no locked aggregate metric records how many *unique*
transition alerts a campaign produced, so that number is not available at any confidence and
the one-look seal is spent. **The actual unique transition-alert volume per campaign was not
preserved as a locked aggregate metric and must be measured during the shadow pilot** — it is
not something this report can answer.

## Pilot measures

| KPI | why it matters | validation reference (proxy) |
|---|---|---|
| official breach recall before the event | does the warning arrive at all? | Red 62.4%, Critical 40.4% |
| median lead time | is there time to act? | Red ≈23 min, Critical ≈6 min |
| late-alert rate | the honest failure mode | 30.0% / 38.1% |
| false alerts per breach caught | what a warning costs | **not established** — to be measured on unique alerts against C22's official label |
| unique transition alerts per campaign | how much work the queue actually creates | **not preserved as a locked metric** — the pilot's first measurement |
| unique Red/Critical accounts per campaign | is the volume workable? | counted in accounts; no validation figure was preserved |
| scoring coverage and abstention | how much of the book can be ranked? | 15.07% abstained |
| band separation on the official label | does the ordering hold? | 2.6× Critical vs Green |
| returning vs first-appearance | does the cohort ordering hold? | 0.6170 vs 0.5628 |
| schema and processing failure rate | is the pipeline stable? | a mid-programme column rename already caused one refusal |

## Success criteria, declared in advance

The pilot **succeeds** if, on C22's official breach label: band ordering stays monotone; recall
before the event for Red-or-above is materially above the base rate; the number of unique
Red/Critical accounts per campaign is small enough for a desk to review; and the median lead
time is long enough that some response is physically possible.

It **fails** if the ordering does not hold on the official label, or the late-alert rate is so
high that warnings are mostly retrospective, or alert volume is unworkable.

**A failed pilot is a real outcome and should be reported as one.** It would not invalidate the
Campaigns 67–82 result; it would mean the proxy and the official event differ more than
expected — which is itself worth knowing.

## Rollout, in this order

1. Shadow-score during campaigns, changing nothing about account treatment.
2. Compare the warnings with C22's official automatic breach records afterwards.
3. Measure operational usefulness — coverage, lead time, late and false alerts.
4. **Only then** test a single intervention, under separate governance.

Six intervention options are documented for step 4 — automated warning, cooling-off prompt,
position-size safeguard, trader education, retention outreach, internal monitoring only — each
labelled an unproven pilot option, and **none implemented**. Automatic termination, automatic
B-booking, trading against the customer, leverage changes and sanctions are explicitly out of
scope and absent from the code.

**No financial ROI is claimed.** The value expression is:

> value per campaign = (breaches warned in time) × (share where an intervention would have
> changed the outcome) × (C22's net exposure per breached account) − (alerts reviewed) ×
> (C22's review cost) + (retained participants) × (C22's retention value)

Only the first term is measurable from a shadow pilot. The second is unknown until a controlled
intervention test runs, and it is the term that decides the sign of the whole expression. Any
figure quoted before that test would be invented.



# H. Conclusion

**A validated risk-ranking prototype is ready for shadow evaluation.** Sentinel ranks accounts
by breach risk during a campaign, explains every score, and reports honestly on its own warning
quality afterwards. On one authorised evaluation of sixteen sealed campaigns it ranked
materially better than the best hand-built alternative, with an interval excluding zero,
monotone band separation of about 2.6×, and a cohort ordering that had been predicted before
the data was opened.

**No fade strategy is approved for deployment.** The locked gate failed its confirmatory test,
and two further pre-registered candidates were rejected. Those are failures to validate at
these designs' power — not proof that no behavioural edge exists — and the distinction is
maintained everywhere in this submission.

**Two questions remain genuinely open**, and neither can be closed from the data available to
me:

1. **Does Sentinel's ranking hold against C22's official breach event**, rather than the
   realised-equity proxy it was validated on?
2. **Does acting on a warning change anything?** Nothing has been intervened on, so no effect
   has been measured, and no financial return is claimed.

Both are answerable — the first by two weeks of shadow scoring plus C22's own breach record,
the second by a controlled test that should only follow if the first succeeds.

What I would say to a desk on Monday morning: *this ranks your accounts better than anything
you have now, it tells you why, it will sometimes tell you too late, and it has never been
allowed to touch anything. Run it in shadow for two weeks and find out whether the warnings are
worth having.*

\newpage

# Appendix — evidence, provenance and reproduction

## Source of every headline number

| claim | value | saved source |
|---|---|---|
| Sentinel PR-AUC | 0.6039320 | `ONELOOK_RESULT.json` → `sentinel.arm_A_sentinel.pr_auc` |
| corrected hand score | 0.5249581 | `sentinel.arm_B_hand_score_corrected.pr_auc` |
| difference and CI | +0.0789739, [+0.0590901, +0.0984137] | `sentinel.uncertainty.primary_person_clustered` |
| band proxy rates | 26.47 / 42.81 / 53.61 / 69.26% | `sentinel.band_table` |
| band rate CIs | per-band, person-clustered | `sentinel.uncertainty.band_rates_person_clustered` |
| cohorts | 0.6170452 / 0.5628323 | `sentinel.cohorts` |
| development expectation | 0.6141 / 0.5493 | `sentinel.cohorts._expectation`, written pre-run |
| lead time and late alerts | 62.44% / 40.45%, 29.95% / 38.10% | `sentinel.lead_time` |
| abstention | 15.07% holdout, 17.55% development | `sentinel.scope`; model artefact |
| ABSTAIN proxy rate | 42.24% | `fade/Stage4_Holdout_Risk_TierDistribution.csv` |
| fade gate | −5.8412/lot, [−15.4593, +4.3038], p 0.2554 | `fade/Stage4_Holdout_Result.json` |
| fade sprint | F1 +0.13, F2 −12.91 | `directional_fade_sprint/evidence/DF_TwoModelComparison.csv` |
| personalisation | ΔPR-AUC −0.0092 … +0.0002 | `innovation/evidence/ModelP_Results.json` |
| identity coverage | 99.95%, 2,041 persons | `identity_coverage_pre_outcome` |

## Frozen artefact integrity

| what | SHA-256 |
|---|---|
| model block | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` |
| artefact self-hash | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |
| artefact file | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| scorer file | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` |
| one-look result | `55d67573b67bbc6b70c6ae24672ffacb45aa28e59c75912642422463318f2432` |
| one-look log | `e9196f2baf2f171765e889cada9c1ddb88e7a333034b32a91c9f9e72ab4ab11b` |

Recorded before and after every task in this stage, and unchanged throughout.

## Protocol integrity, campaigns 67–82

The holdout was opened **once**, under a protocol locked and committed before any result
existed, on branch `stage4-innovation-sprint` at a commit named in the authorisation. Twelve
preflight checks ran before the seal opened and the same twelve re-ran afterwards; the
authorisation flag was restored to `False` and verified. A first attempt failed 2.76 seconds in
on a schema change C22 had made mid-programme (`account` renamed to `account_id`) — that
failure is preserved byte-for-byte and hashed, the adapter was written and proved to change
nothing, and only then was the retry authorised.

**No campaign 67–82 file was opened, read, hashed or counted during the fade sprint, the
product build, the packaging, or the writing of this report.** Every product test uses synthetic
data.

## Reproducing this

The prototype package contains `START_HERE.md`, the complete runtime closure, exact pinned
requirements, the synthetic demonstration, and `PACKAGE_MANIFEST.md` listing every file with its
SHA-256. From a clean extraction:

```
python3.10 -m venv .venv && . .venv/bin/activate
pip install -r stage4/sentinel_product/requirements.txt
python stage4/sentinel_product/demo/run_demo.py
```

---

*Vedavit Amit Dave · Solo entry 7 · C22 veNTUre 2026 · Stage 4 final submission.*
*Status: validated prototype ready for C22 shadow-mode evaluation. Not production, not
deployed, and no fade strategy is approved for use.*
