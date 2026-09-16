# Report section — the runnable deliverable: C22 Sentinel

*Drop-in replacement for PART 2 of the report scaffold. Written after the authorised
Campaigns 67–82 one-look evaluation, with real numbers throughout. Serves practical
implementation (30%), business value (30%) and innovation (10%).*

---

## 9. C22 Sentinel — Pre-Breach Early Warning and Campaign Intelligence

### 9.1 The proposition, in three sentences

C22's existing system detects a breach **when it occurs** — max-drawdown enforcement is
automatic, and it remains the official source of truth. The information Sentinel needs to rank
an account's breach risk is available **during** the campaign, at the moment each trade opens.
Sentinel therefore ranks accounts by breach risk *before* a breach occurs, explains what is
driving that risk, and — after the campaign closes — reports honestly whether those warnings
actually warned.

That is the entire product claim. It changes no account treatment: it terminates nothing,
alters no leverage, changes no routing, and never determines that a breach occurred.

### 9.2 What was built

A single frozen scoring engine (`stage4/sentinel_product/sentinel_desk/engine.py`) behind
three interfaces — a Python API, a CLI (`score_campaign.py`) and a local Streamlit dashboard
(`dashboard.py`). No interface computes a model number of its own; a test scans the dashboard
source and asserts it.

The engine runs in **two modes over one frozen model**:

| mode | input | question answered |
|---|---|---|
| **Live shadow** | campaign in progress, `as_of` cutoff | which accounts are at risk right now, and why? |
| **Post-campaign evaluation** | closed campaign, full file | did the warnings actually warn? |

The mode changes what is visible and how it is presented. It never changes a model number: a
test asserts that a trade present in both views scores identically to 1e-12 and lands in the
same band, and the evidence file `VISUAL_VERIFICATION.md` records that check on the synthetic
campaign (36 trades full replay, 25 visible under a mid-campaign cutoff, every shared trade
identical).

The dashboard has seven tabs: **Live Shadow Queue**, **Account Risk Journey**, **Campaign
Evaluation**, **Failure Pathways**, **Cohort Comparison**, **Model Health & Evidence**, and
**Pilot & Intervention Framework**.

### 9.3 Why the queue is built the way it is

Three design decisions do most of the work, and each exists because the obvious alternative
produces something a desk cannot use.

**Alerts fire on the upward crossing only.** An account that sits in Critical for forty trades
produces **one** alert, not forty. In the synthetic demonstration, 7 high-risk trade-level rows
collapse to 4 alerts across 2 unique accounts. Everything on the evaluation tab is counted in
**accounts** for the same reason: a product measured in alert rows flatters itself.

**Model drivers and behavioural context are kept apart.** The drivers are the arithmetic —
standardised feature value × frozen coefficient, reconciling to the model logit within a
tolerance recorded in every audit record. The context flags ("came off a loss", "sized up 1.8×
vs own average", "72% of allowance used") describe the *trader*. A flag can be true while
contributing almost nothing to *this row's* score, and presenting one as the other is how a
desk ends up defending a number with a reason that did not produce it.

**ABSTAIN is ranked below Green, never merged into it.** An account with no resolved history in
the campaign is the one you know least about — 17.55% of development rows. Treating an
abstention as a clean bill of health is the most likely misuse of this product, so the product
refuses to make it easy.

### 9.4 What the frozen model is, and what validated it

Regularised logistic regression, `class_weight=balanced`, 18 features, **used directly with
no calibration layer**. Trained on development Campaigns 33–66; validated once on Campaigns
67–82 under a pre-registered protocol, seal now spent. Four SHA-256 hashes — the model block,
the artefact self-hash, the artefact file and the scorer source — are verified **before every
scoring run**, and any mismatch raises before a single score exists.

*A note on the frozen Platt mapping,* which earlier drafts of this section misattributed.
It belongs to the **corrected hand-score baseline**, not to Sentinel. The hand score emits
points rather than probabilities, so it was Platt-scaled on training campaigns only to permit
a like-for-like probability and Brier comparison against Sentinel. Sentinel itself is
uncalibrated by design — which is why its output is a ranking and its bands are
quantile-defined. Correcting the wording changes no score, ranking or validated result.

| result | value |
|---|---|
| Sentinel PR-AUC | **0.6039** |
| corrected hand-score baseline | 0.5250 |
| difference | **+0.0790**, 95% CI (person-clustered) **[+0.0591, +0.0984]** |
| criterion | PR-AUC ≥ 0.55 **and** strictly above the corrected hand score — **PASSED** |
| band separation | Green 26.5% → Amber 42.8% → Red 53.6% → Critical 69.3% (**≈2.6×**, monotone) |
| lead time | Red 62.4% recall before the proxy, median ≈23 min; Critical 40.4%, median ≈6 min |
| cohorts | returning 0.6170 vs first appearance 0.5628 — the development ordering (0.6141 / 0.5493) **replicated** |

The cohort replication is the strongest single indication that the model reads something real
rather than fitting noise, because it was predicted before the holdout opened.

### 9.5 The three sentences that must accompany any score

1. **The score is a RANKING, not a calibrated probability.** `class_weight=balanced` inflates
   predicted values, which is exactly why the bands are quantile-defined.
2. **The target is a realised-equity PROXY** — equity below $4,800 after a trade opens — **not**
   C22's official platform breach event.
3. **ABSTAIN means unknown, not safe.**

And the honest failure mode, stated on the same screen as the result: approximately **30–38% of
Red/Critical alerts arrived too late to act on**, and the median Critical warning was about six
minutes.

### 9.6 Safeguards, and the bugs they caught

The product is built to fail closed. A file whose schema, timestamps, `side` values or campaign
identity it does not understand is scored **not at all**, rather than scored wrongly, and no
partial result is ever produced. Banned fields — every current-trade outcome field, every
identity field, every compliance field — are refused at the feature boundary **on presence, not
on use**. Everything runs locally: there is no network call anywhere in the application and a
test greps for one. Real account-keyed outputs are written outside the repository; every
committed sample uses `SYNTH-` identifiers and RFC 2606 domains.

These are not decorative. During this build the guards caught, among others: a seventh tab that
imported nothing and raised at render; a sidebar whose mode switch silently changed the run
button's widget identity, so a click did nothing; and — earlier in Stage 4 — a porcelain parse
bug that would have made the authorised one-look run impossible, found only by an end-to-end
test. The self-scanning claim test now also carries a test proving *it* would catch a real
overclaim, because a scanner nobody can falsify is a scanner nobody should trust.

### 9.7 Identity review — deliberately not a compliance finding

When User Data is supplied, Sentinel may raise an **Identity review flag — pending C22 policy
interpretation**. It is not a confirmed compliance breach, it makes no claim that accounts were
held at once, it never writes a raw email address (a salted person ID is used), and it cannot
change any score, band or validation metric — a test asserts that. How such a flag should be
interpreted is C22's policy question, not a modelling output.

### 9.8 Fade — the negative result, reported as one

The directional fade line of research was investigated and **rejected, twice**. The locked P4
gate failed its confirmatory one-look test (−5.84/lot, 95% CI [−15.46, +4.30], p = 0.2554;
positive in 6 of 16 campaigns against a required 11). A subsequent direction-aware sprint
pre-registered exactly two candidates and rejected both on development walk-forward data
(F1 +0.13/lot, Holm p 0.9860; F2 −12.91/lot, Holm p 0.7170) — neither beat the already-failed
gate. Fade is not an active strategy in this product and appears only as an honest negative
result. The value of that work is the correction, not the strategy.

---

## 10. What C22 should do — the shadow pilot

**Two weeks of shadow scoring, changing nothing about account treatment.** Sentinel was
validated against a realised-equity proxy because that is the only outcome reconstructible from
trade data; C22 holds the real event. The pilot's central act is to **replace the proxy with
C22's official automatic breach record** and recompute the same numbers.

**Rollout, in this order and not out of it:**

1. Shadow-score during campaigns, changing nothing about account treatment.
2. Compare Sentinel's warnings with C22's official automatic breach records afterwards.
3. Measure operational usefulness — coverage, lead time, late and false alerts.
4. **Only then** test a single intervention, under separate governance.

No intervention is proposed before step 4, and step 4 is contingent on steps 1–3 showing
operational usefulness. Six intervention options are documented for step 4 — automated warning,
cooling-off prompt, position-size safeguard, trader education, retention outreach, internal
monitoring only — each labelled as an unproven pilot option and none implemented. Automatic
termination, automatic B-booking, trading against the customer, leverage changes and sanctions
are explicitly out of scope and absent from the code.

**Success criteria are declared in advance** in `docs/C22_Sentinel_Shadow_Pilot.md`, so the
pilot cannot be read backwards into a success. A failed pilot is a real outcome and should be
reported as one.

**No financial ROI is claimed.** Sentinel has not been shown to change any outcome, because it
has not yet been allowed to act on one. The pilot document supplies the value framework — value
per campaign as warned breaches × the share where intervention would have changed the outcome ×
C22's net exposure, less review cost, plus retention value — and states plainly that only the
first term is measurable from the pilot, that the second is unknown until a controlled test
runs, and that it is the term deciding the sign of the whole expression. The structure is ours;
the numbers must be C22's.

---

## 11. Deployment

```bash
cd stage4/sentinel_product
pip install -r requirements.txt
python demo/run_demo.py        # synthetic end-to-end, no real data
./run_dashboard.sh             # the local dashboard
python score_campaign.py --trades … --market … --as-of … --output-dir …
```

Stateless batch scoring — a cron entry per campaign, or every fifteen minutes during a live
one, is the whole integration. Exit code 2 means refused, with the reason printed and no
partial scores. Runs entirely on C22's own machine.

**Test coverage: 89 product tests** (59 engine and safeguard, 28 dashboard tabs across both
modes, plus the scanner self-test), inside a repository total of **643 passing tests**.
Documentation comprises the architecture, input data contract, output data dictionary, model
card, business user guide, technical integration guide, shadow pilot plan, limitations and
responsible use, changelog and a SHA-256 submission manifest.

**Status: validated prototype ready for C22 shadow-mode evaluation.** Not more than that, and
the product says so on its own front page.
