# C22 veNTUre Stage 4 — final report (SCAFFOLD)

**This is a scaffold, not the report.** Sections marked `[AFTER RUN]` cannot be written
until Vedavit authorises the one-look walk-forward on campaigns 67–82. Every other section
is written from pre-holdout material and can be drafted now.

**Do not put placeholder numbers in the `[AFTER RUN]` sections.** An invented result that
later gets forgotten is how a submission stops being trustworthy.

Graded deliverables (programme document, §3):
1. **one written report** — analysis, models explored, conclusions;
2. **one strategy framework or prototype** — the loss-state gate plus the risk-desk
   breach-risk score.

Judging: technical quality 30%, business value 30%, practical implementation 30%,
innovation 10%. Each section below names which criterion it serves, so nothing is written
that serves none of them.

---

## 1. Executive summary — one page *(business value)*

- What C22 asked, what was tested, what came back, what C22 should do on Monday.
- State the verdict in the first three lines, including if it is FAIL or NON-ESTIMABLE.
- State the power in the same breath as the result. `[AFTER RUN]`

## 2. The problem and the business framing *(business value)*

- C22 B-books client XAUUSD trades; the question is which trades are worth fading, decided
  at order time with information that exists at order time.
- Why `reverseProfit` is the right target and why the hurdle is exactly zero: it is already
  net of the master spread, C22's execution spread and C22's commission.
- Why coverage is a business quantity, not a statistical one: a rule that fires on 2% of
  tickets cannot move a desk's P&L even when it is real.

## 3. What Stages 1–3 established, honestly *(technical quality)*

- Stage 1: the cohort loses, ~96% of it to commission. Descriptive.
- Stage 2: nine candidate signals; **eight were later found to use close-time `slPrice` /
  `tpPrice` as though known at order time**. The one that survived was loss-state sizing.
- Stage 3: locked spec, one-look holdout, primary C2 returned −$3.54/lot, CI
  [−66.84, +58.20], Holm p = 1.000, 7/14 campaigns — **FAIL**, reported as a negative
  result. MDE $229.11/lot: an underpowered null, not proof of no edge.
- The lesson C22 drew, and this stage acts on: right protocol, wrong target, too little
  coverage.

## 4. Method *(technical quality — the heaviest section)*

4.1 The two clocks, and why confusing them is the whole game.
4.2 The rule and how the threshold was chosen from coverage alone; the full grid including
    rejected values.
4.3 Estimand, zero hurdle, account-clustered bootstrap, one-test family.
4.4 **Power before the run**: MDE $41.79/lot inference-matched, $69.19 on Stage 3's method,
    ~67% power at the hypothesised $36/lot, versus Stage 3's $229.11 — and the finding that
    power here is *account-limited*, not trade-limited.
4.5 The pre-declared verdict table, including NON-ESTIMABLE and UNDERPOWERED-BY-COVERAGE.
4.6 Walk-forward mechanics: what is frozen, what updates, and why nothing refits.

## 5. Models explored *(technical quality + innovation)*

- The three pre-declared candidates, all three reported including the two that lost.
- Why no fitted ML model was built: Stage 2's own walk-forward trial found a **fitted**
  threshold returned −$881 against +$6,539 for the exogenous rule, and a fitted model is far
  harder for a risk desk to defend.
- The development dose-response, and the decision **not** to move the threshold to where it
  looked better. Say plainly that this cost apparent performance and why it was still right.

## 6. Results `[AFTER RUN]` *(technical quality)*

- Coverage against both denominators, realised versus expected.
- Primary: n, effect, 95% CI, p, campaigns positive, verdict.
- Per-campaign table and the sign test.
- The three pre-declared secondary readouts, labelled secondary.
- The two exploratory candidates, labelled exploratory.
- If the result is null: write "failure to validate at ~67% power for a $36/lot effect".
  Never "there is no edge". If NON-ESTIMABLE: write undefined, never zero.

## 7. The risk-desk prototype *(business value + practical implementation)*

- What a desk sees: tier, points, reason codes, supporting history, confidence, recommended
  action, and an explicit ABSTAIN.
- Development tier ordering against the realised-equity proxy: 31.4% → 39.1% → 51.3% →
  58.1%, with ABSTAIN above NORMAL by design.
- Why it is a tier and not a probability, stated plainly.
- How it would be deployed: inputs available at order time, one score per ticket, no model
  server required, reason codes in the alert.

## 8. Practical implementation *(practical implementation)*

- Live feasibility: every input exists at order time; the market feature uses the last
  closed one-minute bar (median age 0.48 min, max 1.17).
- Failure modes and what the system does about each: no eligible history → abstain and
  count; mangled account ids → refuse to load and name the remedy; missing campaign file →
  refuse; zero coverage → NON-ESTIMABLE.
- Determinism, seeds, hashed artifact, 116 tests, and how to reproduce every number.
- What C22 would need to run it: Python, four modules, no fitted model to retrain.

## 9. Limitations *(technical quality — do not soften these)*

- Campaigns 53–66 were opened in Stage 3 and are development data here.
- ~67% power at the hypothesised effect: an honest null is a null at that power.
- Account-ID integrity on campaigns 67–82 could not be checked before authorisation.
- The breach label is a realised-equity proxy: no intraday equity, and truncation once
  accounts stop trading.
- `reverseProfit` executability at size is unaudited (Stage 3's open question Q2), and the
  rule selects unusually large tickets — so this caveat bites here specifically.
- One market instrument, one cohort, 50 campaigns.

## 10. What C22 should do next *(business value)*

- The decision that follows from the result, whichever way it goes.
- What extra data would change the answer: an entry-time SL/TP field; intraday equity
  snapshots; an executability audit at size.
- Why the dose-response is the obvious next pre-registered test, if it survives.

---

## Appendices

- A. The locked protocol (`stage4/spec/`).
- B. The 38-row trials log (`stage4/trials/`).
- C. Leakage-guard and test evidence (`stage4/evidence/`).
- D. Sealed-data inventory: filenames, sizes, hashes, headers (`stage4/evidence/`).
- E. Frozen model artifact and its sha256 (`stage4/model/`).
