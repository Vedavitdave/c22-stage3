# C22 veNTUre Stage 4 — final submission scaffold

> ## ⚠️ SUPERSEDED — historical planning document
>
> **The finished report exists.** It is
> `stage4/submission_final/C22_Stage4_Final_Report_Vedavit_Dave.pdf`, with its editable source
> in `stage4/submission_final/report_source/`.
>
> This scaffold is preserved as the record of how the report was planned before the one-look
> run. Its `[AFTER RUN]` placeholders were filled from the actual results; its PART 2 describes
> the earlier "Behavioural Risk and Fade Decision Engine" framing, which the submission
> replaced with **C22 Sentinel — Behavioural Risk Early Warning and Campaign Intelligence**
> after the fade gate failed. Do not write from this file.

**Stage 5 has been removed. Stage 4 is the final competition submission, followed directly by
judging.** There is no later stage in which to integrate anything, so both graded deliverables
must stand on their own now.

**This is a scaffold, not the report.** Sections marked `[AFTER RUN]` cannot be written until
Vedavit authorises the one-look walk-forward on campaigns 67–82. **Do not put placeholder
numbers in them** — an invented figure that later gets forgotten is how a submission stops
being trustworthy.

## The two graded deliverables

1. **A final written report** — the full Stage 1→4 journey, the models explored, the final
   validation, the limitations, and what C22 should do.
2. **A runnable strategy/risk prototype** — the **C22 Behavioural Risk and Fade Decision
   Engine**: the unified decision output, the fixed action matrix, and reason-coded results.
   `stage4/prototype/run_engine.py` is that deliverable; it runs end to end today.

These are one system, not two models. The report explains the engine; the engine is what the
report concludes with. Judging weights: technical quality 30%, business value 30%, practical
implementation 30%, innovation 10% — each section below names which it serves, so nothing is
written that serves none of them.

---

## PART 1 — THE WRITTEN REPORT

### 1. Executive summary — one page *(business value)*

- What C22 asked, what was tested, what came back, what C22 should do on Monday.
- The verdict in the first three lines, **including if it is FAIL, SIGNIFICANT-NEGATIVE or
  NON-ESTIMABLE**. `[AFTER RUN]`
- The power figure in the same breath as the result: this design detects **$27.93/lot** at 80%
  power and has **94.9% power** against the effect C22 nominated. A null here means something.
- One line on the engine: what a desk would do with it tomorrow morning.

### 2. The problem and the business framing *(business value)*

- C22 B-books client XAUUSD trades; the question is which trades are worth fading, decided at
  order time from information that exists at order time.
- Why `reverseProfit` is the target and **why the hurdle is exactly zero** — it is already net
  of both spreads and C22's commission. No second $7.
- Why the estimand is **lot-weighted**: a 0.02-lot ticket and a 0.63-lot ticket are not equally
  informative about a book's P&L, and the small one's per-lot figure is ~30× noisier.
- Why coverage is a business quantity, not a statistical nicety: a rule firing on 2% of tickets
  cannot move a desk's P&L even when it is real.

### 3. The journey, Stage 1 → Stage 4 *(technical quality + innovation)*

This is the spine of the report. Tell it as what was believed, what broke it, and what
survived — the corrections are the most valuable thing this project produced.

- **Stage 1 — description.** The cohort loses; ~96% of the loss is commission, ~4%
  directional. Descriptive, not predictive.
- **Stage 2 — nine candidate signals**, headline on adverse risk:reward (+$104.17/lot).
- **The audit that broke it.** `slPrice`/`tpPrice` are **close-time** fields; 43.5% of stopped
  trades closed *at* the stop. **Eight of the nine Holm-passing cells became inadmissible.**
  Only the loss-state sizing signal survived. State plainly that the headline was withdrawn.
- **Stage 3 — pre-registration and one look.** Locked spec, holdout opened once. Primary C2:
  −$3.54/lot, CI [−66.84, +58.20], Holm p = 1.000, 7/14 campaigns → **FAIL**, reported as a
  negative result. MDE **$229.11/lot**: an underpowered null, not proof of no edge.
- **C22's Stage 3 feedback** and what it changed: right protocol, wrong target, far too little
  coverage.
- **Stage 4 v1.0 → v1.1.** C22's rulings of 9 September: lot-weighted estimand, no materiality
  floor, coverage band as target not requirement, one pre-registered secondary test,
  descriptive tiers, historical walk-forward, after-a-win registered as do-not-fade. Show the
  MDE moving **$229.11 → $41.79 → $27.93** and say which decision bought which part.

### 4. Method *(technical quality — the heaviest section)*

4.1 The two clocks, and why confusing them is the whole game.
4.2 The rule; the threshold chosen from **coverage alone**; the full grid with rejected values;
    the coverage band as a target, and the fact that removing the filter changed nothing.
4.3 The lot-weighted estimand, the zero hurdle, account-clustered bootstrap, family size.
4.4 **Power before the run** — the table at 11.8%, 4.2% and 2.8% coverage, projected on
    C22's supplied sealed counts (31,498 rows, 500 accounts), and the finding that the
    low-coverage tiers where the effect looks largest are exactly where it could not be
    detected reliably. Say that the counts moved the MDE by three cents — the projection was
    already sound, and power is account-limited, not trade-limited.
4.4a **The testing hierarchy**, stated before any result is shown: the 1.3× lot-weighted
    primary is the only PASS/FAIL; the slope is supporting evidence; tiers carry no verdict;
    after-win is a descriptive do-not-fade safety rule; the risk evaluation cannot touch the
    fade verdict.
4.5 The one pre-registered secondary slope test: statistic, lot weights, one-sided p
    construction, and why one-sided is legitimate here (C22 declared the direction first).
4.6 The pre-registered concentration check, its decision rule, and its result — including that
    it was committed in its own commit before its numbers existed.
4.7 The verdict table, including NON-ESTIMABLE, UNDERPOWERED-BY-COVERAGE and
    SIGNIFICANT-NEGATIVE.
4.8 Walk-forward mechanics: what is frozen, what updates causally, and why nothing refits.

### 5. Models explored *(technical quality + innovation)*

- The three pre-declared candidates — **all three reported, including the two that lost**.
- The **historical walk-forward on 33–66**, with the threshold recalibrated each campaign from
  prior campaigns and coverage only. Report the stability finding: the expanding window picks
  1.25 in 30 of 31 campaigns while the full sample picks 1.3, so the live rule and the locked
  rule are effectively the same.
- **Why no fitted ML model was built:** Stage 2's own walk-forward trial found a *fitted*
  threshold returned −$881 against +$6,539 for the exogenous rule, and a fitted model is far
  harder for a risk desk to defend.
- The escalation tiers, and **the estimand artefact they expose**: the >2.5× cell reads +38.35
  equal-weighted and +17.99 lot-weighted, because its large tickets did worse than its small
  ones. More than half of that cell's apparent strength in v1.0 was the estimand, not the
  trades. This is the clearest single illustration of why C22's ruling was right.
- The **after-a-win do-not-fade** result: −$17.56/lot, CI [−31.40, −3.47] on development. State
  that it is descriptive, not multiplicity-controlled, on partly-seen data, and **not
  validated** — and that its direction reproduces the Stage 2 reversal.

### 6. Final validation results `[AFTER RUN]` *(technical quality)*

- Coverage against both denominators, realised versus projected.
- **Primary:** n, accounts, lots, lot-weighted effect, 95% CI, p, campaigns positive, verdict.
- Per-campaign table and the sign test.
- **Secondary slope:** slope, CI, one-sided p, supported or not.
- Descriptive tiers with CIs — **labelled as carrying no verdict**.
- After-a-win, descriptive.
- Stage 3 equal-weighted comparability figure.
- The two exploratory candidates, labelled exploratory.
- If null: *"failure to validate at this design's power"*, and note the design had 94.9% power
  against a $36/lot effect — which makes a null here informative rather than empty. Never
  *"there is no edge"*. If NON-ESTIMABLE: undefined, never zero.

### 7. Limitations *(technical quality — do not soften these)*

- Campaigns 53–66 were opened in Stage 3 and are development data here.
- The **containment incident**: campaigns 67–82 were loaded into memory once by the frozen
  Stage 3 loader; no outcome was viewed, retained or used. State it exactly that way.
- Account-ID integrity on 67–82 could not be checked before authorisation; a fail-closed guard
  handles it.
- The breach label is a **realised-equity proxy** — no intraday equity, truncation once
  accounts stop trading.
- `reverseProfit` executability at size is unaudited (Stage 3's open Q2), and this rule selects
  unusually large tickets, so the caveat bites here specifically.
- The risk score and the fade gate **share inputs**, so a PRIORITY classification is not an
  independent second opinion.
- One instrument, one cohort, 50 campaigns.

### 8. Recommendations to C22 *(business value)*

- The decision that follows from the result, whichever way it goes. `[AFTER RUN]`
- The **do-not-fade** finding as an operational recommendation in its own right, with the
  caveat that it is descriptive and would need its own pre-registration to be confirmed.
- What extra data would change the answer: a genuine **entry-time SL/TP field**; **intraday
  equity snapshots** (which would turn the breach proxy into a real label); an **executability
  audit at size**.
- What to pre-register next, and why the after-a-win side is the obvious candidate.

---

## PART 2 — THE RUNNABLE PROTOTYPE

### 9. The C22 Behavioural Risk and Fade Decision Engine *(practical implementation + business value)*

- **What it is:** one decision row per trade — fade eligibility, escalation strength, risk tier,
  confidence, reason codes, recommended action, abstain state.
- **The fixed action matrix**, reproduced in full, with the development alert volumes beside it
  so C22 can see the load a desk would carry: NO_ACTION 56.2%, ABSTAIN 17.6%, MONITOR 14.1%,
  PRIORITY_FADE 8.7%, STRONGEST_ALERT 2.8%, STANDARD_FADE 0.6%.
- **The honest read of that table:** the risk score and the fade gate share inputs, so PRIORITY
  is common and STANDARD is rare, and PRIORITY should not be read as corroboration. The row
  that adds genuinely new information is **MONITOR_ACCOUNT** — 6,540 trades with no fade signal
  on accounts behaving like ones that breach.
- **What it will not do:** the risk tier cannot change the fade verdict, and the engine emits no
  profit statistic. Both are enforced in code and covered by tests.
- **Abstention as a first-class output:** an unknown account reads as UNKNOWN, never as safe —
  which is why ABSTAIN's proxy breach rate (43.7%) sits *above* NORMAL's (31.4%).
- **Risk-prototype evaluation** `[AFTER RUN]`: tier distribution, abstention rate, confidence
  coverage, proxy breach rate by tier, ordering check. Pre-registered; **no parameter moves on
  the result**, and a failure to reproduce is reported as a failure.

### 10. Deployment *(practical implementation)*

- Every input exists at order time; the market feature uses the last closed one-minute bar
  (median age 0.48 min, max 1.17).
- Failure modes and what the system does about each: no eligible history → abstain and count;
  mangled account ids → refuse to load and name the remedy; missing campaign file → refuse;
  zero coverage → NON-ESTIMABLE.
- Determinism, seeds, hashed artifact, **193 tests**, one canonical figure set regenerated
  from evidence, and how to reproduce every number.
- What C22 needs to run it: Python, a handful of modules, **no fitted model to retrain**.
- One command, one CSV of reason-coded decisions.

---

## Appendices

- A. Protocol v1.1, with v1.0 preserved (`stage4/spec/`).
- B. The trials log — every configuration, including rejected and never-built (`stage4/trials/`).
- C. The two pre-registrations, each committed before its numbers existed: the concentration
  check and the risk-prototype evaluation plan (`stage4/spec/`).
- C2. The canonical figure set and the sealed-count metadata record (`stage4/evidence/`).
- D. Leakage-guard and test evidence (`stage4/evidence/`).
- E. Sealed-data inventory: filenames, sizes, hashes, headers (`stage4/evidence/`).
- F. Frozen model artifact and its sha256 (`stage4/model/`).
