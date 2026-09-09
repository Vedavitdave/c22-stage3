# C22 veNTUre Stage 4 — Validation Protocol

**Status: READY FOR LOCK. Not yet locked. Campaigns 67–82 outcome seal: INTACT.**
**Version:** 1.0 — 9 September 2026
**Owner:** Vedavit Amit Dave (Solo 7)
**Supersedes for Stage 4:** nothing. Inherits from `spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md`, which remains frozen and unedited.
**Stage 4 window:** 7–18 September 2026. This is the final stage; Stage 5 was removed.

> **Nothing in this document may change after Vedavit locks it and authorises the run.**
> If something must change, it is changed *before* the seal opens, the change is recorded
> in `stage4/trials/C22_Stage4_Trials_Log.csv`, and the version number moves.

---

## 0. What this protocol is for, in one paragraph

C22 B-books its clients' XAUUSD trades. We want to know whether information available at
the moment a trade is opened can identify trades worth fading. Stage 3 tested a
reconstruction of the Stage 2 "adverse risk:reward" signal, found nothing, and reported the
negative result. C22's feedback was that the *protocol* was right and the *target* was
wrong: the cleanest leakage-safe signal in the cohort is the loss-state sizing behaviour,
and Stage 3's test was too narrow to detect an effect of the size expected. Stage 4 keeps
the protocol and changes the target, exactly as directed.

---

## 1. What C22 asked for, and where each item is honoured

| C22's Stage 3 feedback | Where it is honoured |
|---|---|
| The locked, one-look protocol was exemplary — keep it | §5–§8; estimand, bootstrap, seed, zero-coverage contract all carried over unchanged |
| The cleanest leakage-safe signal was loss-state sizing (≈ +$36/lot after a loss, ≈ −$52/lot after a win) | §3, the sole primary rule |
| Stage 3's 2.3% coverage and $229/lot MDE could not detect a modest edge | §4 (12.15% coverage), §6 (MDE computed and reported before the seal opens) |
| Re-scope to a loss-state size gate at roughly 10–15% coverage | §4; calibrated to 12.15%, inside the band, by coverage alone |
| Compute MDE before accessing fresh outcomes | §6; done, published, and treated as a redesign condition |
| Turn the reconstructed SL/TP habits into a risk-desk breach score | §10 and `stage4/prototype/` |
| Actually execute the current-field runtime allow-list assertion | §9; executed on every call to the feature builder, 11 parametrised tests, and inline in the notebook |

---

## 2. Data, eras and disclosure

| Era | Campaigns | Status |
|---|---|---|
| Stage 3 training | 33–52 | Opened. Used for Stage 3 fitting. |
| Stage 3 holdout | 53–66 | **Opened once in Stage 3. No longer an untouched holdout.** |
| Stage 4 development | **33–66** | All of the above, used together as development data. |
| Stage 4 evidence | **67–82** | **SEALED.** Never read. Opened exactly once, after authorisation. |

**This disclosure travels with every Stage 4 number.** Campaigns 53–66 were opened during
Stage 3. Calling them a holdout would be false. Every development figure in this project
is labelled development, including the favourable ones.

**Market data.** `M1 XAUUSD C33 to C82.csv` — 202,145 one-minute bars, 2026-02-09 16:28 to
2026-09-03 16:59 UTC, no nulls, no duplicate timestamps, 156 gaps longer than a minute
(weekend and session closures). Prices only: no account, size, outcome, SL/TP or campaign
field. Inspecting it does not touch the seal, and it cannot validate the strategy alone.

**User Data (Traders) folder.** **Out of scope for Stage 4 modelling.** No documented
modelling need arose, and it carries direct identifiers. It has been inventoried by
filename, size and hash only; its contents were not read. Email, IP address and any other
direct identifier are barred as predictors regardless.

**Sealed inventory.** All sixteen Campaign 67–82 User Trades files are `.csv`, each with a
header byte-identical to campaign 33's 25-column schema. Filenames, sizes, SHA-256 hashes
and headers are recorded in `stage4/evidence/Stage4_Sealed_Data_Inventory.md`. No row was
read.

---

## 3. The primary rule — the sole confirmatory test

> **Fade a trade when, within the same campaign, the trader's most recent already-closed
> trade lost money AND this ticket is more than 1.3× the average size of their earlier
> tickets in that campaign.**

Formally, `P4_GATE` fires for trade *t* iff both hold:

- `prior_loss(t) == 1` — the most recent same-campaign trade with
  `prior.closeDateTime < t.openDateTime` had `netProfit < 0`;
- `size_ratio(t) > 1.3` — where `size_ratio = amount / prior_lot_mean` and
  `prior_lot_mean` is the mean `amount` over same-campaign trades with
  `prior.openDateTime < t.openDateTime`.

**The two clocks are different and both are load-bearing.**

| Quantity | Clock | Why |
|---|---|---|
| `prior_lot_mean` | `prior.openDateTime < t.openDateTime` | `amount` is fixed when a ticket is submitted, so an earlier ticket's **size** is known even if it has not closed |
| `prior_loss` | `prior.closeDateTime < t.openDateTime` | a loss is an **outcome** and does not exist until the earlier trade closes |

**Equal timestamps are not earlier and are excluded, and counted.** There is **no
trade-ID tie-break**: ids are not proven chronological, and an equal-or-later id could
smuggle a non-earlier trade into history — the exact leakage the strict inequality exists
to prevent. A trade whose history is concurrent or unavailable has `size_ratio` or
`prior_loss` **undefined**; such rows are **never selected**, never imputed, and are
counted in the coverage audit. "We do not know" is not "no".

**Provenance.** These are the audited Stage 3 P1 definitions, not a reinterpretation.
`stage4/code/tests/test_matches_stage3.py` proves, on the real development panel, that
Stage 4's `prior_lot_mean`, `size_ratio`, `prior_loss` and `trade_number` agree with
`code/model.py::_predict_point` on **every one of the 46,520 rows**, and that Stage 3's
published golden P1 count of **686** reproduces exactly.

---

## 4. How the threshold was chosen — coverage only

The candidate grid was fixed before any coverage number was computed:

`τ ∈ {1.0, 1.1, 1.2, 1.25, 1.3, 1.4, 1.5, 1.6, 1.75, 2.0, 2.5, 3.0}`

The selection rule was written down before it was evaluated:

1. keep values whose all-trade coverage on campaigns 33–66 falls inside C22's directed band **[10%, 15%]**;
2. among those, minimise `|coverage − 12.5%|`;
3. tie-break A: fewer decimal places (a threshold a desk can remember);
4. tie-break B: the larger threshold (more escalation required to fire).

**Result: τ = 1.3.** It wins on criterion 2 (0.355pp from target, versus 0.376pp for 1.25)
and would also win on both tie-breaks, so the choice does not depend on the order of the
rules. Every considered value, including the rejected ones, is in
`stage4/evidence/Stage4_Threshold_Calibration.csv` and in the trials log.

**No profit, `reverseProfit`, effect size or backtest number entered this choice.**
`test_determinism_and_verdict.py::test_calibration_is_a_function_of_coverage_only` proves
the calibration function cannot see an outcome column.

**Coverage, both denominators, stated precisely.**

- **Primary (headline) denominator: ALL trades in the era.** 5,650 of 46,520 = **12.145%**.
- **Conditional denominator: history-eligible trades** (at least one prior same-campaign
  open *and* at least one prior same-campaign close): 5,650 of 38,355 = **14.731%**.
- 8,165 trades (17.55%) are cold-start and can never be selected by any threshold.

Coverage on campaigns 67–82 will differ from 12.145% and is **not** a success criterion.
The expected value and its range are in §6; the realised value will be reported.

---

## 5. Estimand, costs and uncertainty — inherited unchanged from Stage 3

- **Estimand.** For the selected set *S*, `θ = mean over i∈S of (reverseProfit_i / amount_i)`
  — the equal-weighted mean of per-trade per-lot fade value. **Not** `Σ reverseProfit / Σ amount`.
- **Hurdle: exactly zero.** C22's glossary defines `reverseProfit` as the reverse-side P&L
  net of the master spread, C22's execution spread and C22's commission. **The $7/lot is
  already inside the number and is never subtracted again.**
- **Uncertainty: percentile bootstrap clustered by ACCOUNT**, B = 2,000, **seed = 42**.
  Accounts are resampled whole. One trader generates many correlated trades, so resampling
  individual trades would understate uncertainty.
- **p-value:** two-sided, null-centred, account-clustered bootstrap,
  `p = (1 + #{|θ*_b − θ̂| ≥ |θ̂|}) / (B + 1)`. The `+1` in both places keeps p strictly
  positive: with 2,000 resamples you cannot honestly report p = 0.
- **Multiplicity.** The confirmatory family is **exactly one test**. Holm–Bonferroni at
  family size 1 is identical to an uncorrected α = 0.05, and is stated that way rather than
  dressed up. Everything else in this protocol is secondary or exploratory and is labelled
  as such in the output itself.

---

## 6. Power — computed before the seal opens

**MDE (minimum detectable effect)** is the smallest true edge this design would detect at
least 80% of the time at a two-sided α = 0.05. Stage 3's primary test had an MDE of
**$229.11/lot** while looking for an effect near **$36/lot**. It could not have succeeded,
and that was discovered afterwards. C22 asked for the number in advance. Here it is.

Because uncertainty is clustered by account, the effective sample size is the number of
**accounts**, not trades. Scale and variance are projected from **16-campaign windows**
inside the development era, because the holdout is exactly 16 consecutive campaigns; a
pooled 34-campaign estimate would understate the spread. **No holdout outcome enters any
of this.**

| τ | dev coverage | expected trades | expected accounts | MDE (Stage 3 method) | MDE (inference-matched) | power at $35.83 |
|---|---|---|---|---|---|---|
| 1.20 | 14.19% | ~2,933 | ~470 | $66.68 | $39.96 | 71% |
| 1.25 | 12.88% | ~2,638 | ~462 | $68.05 | $40.63 | 70% |
| **1.30 (locked)** | **12.15%** | **~2,471** (2,363–2,987) | **~461** (433–469) | **$69.19** | **$41.79** | **67%** |
| 1.40 | 10.42% | ~2,104 | ~451 | $75.26 | $47.23 | 57% |
| 1.50 | 8.57% | ~1,732 | ~432 | $84.61 | $53.31 | 47% |

*Figures from the canonical B = 2,000 run in `stage4/evidence/runs/Stage4_Calibration_OUTPUT.txt`.
Method B carries its own bootstrap sampling noise of roughly ±$0.5/lot between runs at
different B; the notebook's B = 800 pass reads $41.47 for the locked row.*

*Method A is Stage 3's (`SD` of account means ÷ √accounts) and is quoted so the figures are
comparable with $229.11. Method B is the standard error of the account-clustered bootstrap
that will actually produce the p-value; it is the one to believe, because Method A is the
standard error of a different (account-equal-weighted) estimator.*

**In plain language.**

- The test will select roughly **2,500 trades across roughly 460 accounts**.
- It will reliably detect a true edge of about **$42/lot or larger** (**$69/lot** on Stage 3's
  more conservative approximation).
- Against Stage 3's $229/lot that is a **5.5× improvement** (3.3× on Stage 3's own method).
- At the effect C22 nominated (**+$35.83/lot**) the test has roughly **67% power** — good,
  but short of the conventional 80%.

**Is that adequate? Yes, and this protocol proceeds — with the limitation stated up front.**
Three reasons:

1. Stage 3's actual failure was coverage: 488 trades across **105** accounts. That is fixed —
   461 accounts is a 4.4× increase in the clustering unit that actually drives power.
2. **No threshold inside C22's 10–15% band materially improves it.** Going from 12.15% to
   14.19% coverage adds nine accounts and moves power by four points. Power here is
   *account-limited*, not trade-limited, and the residual constraint is per-trade outcome
   variance, which no threshold removes. Widening coverage further would be motion, not
   improvement.
3. Fixing the rest would mean changing the locked estimand, which costs more in credibility
   than 68% power costs in evidence.

**Consequence, pre-declared:** a null result at this design is a null **at 67% power for a
$36/lot effect**. It must be reported as a failure to validate at a stated power, never as
proof that no edge exists. This is the same discipline Stage 3 applied to its own null.

**Variance-reduction, pre-declared as secondary, not primary.** The secondary aggregate
estimand (§7) reaches roughly **95% power** for the same effect, because it stops giving a
0.02-lot ticket the same weight as a 0.63-lot ticket when the former's per-lot figure is
about thirty times noisier. It is reported alongside, and it does not carry the verdict.

---

## 7. Pre-declared secondary readouts — reported, never decisive

All three are frozen here, before the seal opens. None can change the primary verdict.
Swapping in whichever one looks best after seeing the holdout is precisely the error that
produced the original Stage 2 headline.

1. **Aggregate per-lot: `Σ reverseProfit / Σ amount`.** What the desk's P&L would actually
   look like on the selected book. Better powered, and the more business-relevant number;
   it is secondary only because the primary estimand is inherited and must stay comparable.
2. **Winsorised primary.** The primary estimand with per-lot values clipped at the **frozen
   development 1st/99th percentiles** (`−2762.77`, `+1929.67`, stored in the model
   artifact). Answers one question: is the headline being decided by a handful of extreme
   tickets?
3. **Dose-response across the pre-declared escalation bands** `(1.0, 1.3]`, `(1.3, 2.0]`,
   `(2.0, 2.5]`, `> 2.5`, inside the loss state. Band edges come from the declared threshold
   grid, so no new cut-point is invented after the fact.

**Why (3) matters, stated before the run.** On development data the fade value rises
monotonically with escalation and is **negative** in the band the locked rule mostly fires
in: −$9.11 in (1.0, 1.3], −$4.68 in (1.3, 2.0], +$15.66 in (2.0, 2.5], +$38.35 above 2.5.
Stage 2's original cell was at 2.5×. **This is a hypothesis, not evidence** — seven
thresholds were inspected on this data, a nominal p near 0.05 survives no correction for
that, and campaigns 53–66 were already opened in Stage 3. It is written down here so the
holdout can answer it properly instead of it being "discovered" afterwards.

---

## 8. The one-look walk-forward run

**Mechanics, exactly.**

1. Campaigns are scored in ascending order: 67, then 68, … through 82.
2. When scoring campaign *c*, the history pool is **campaigns ≤ c only**, and within that
   pool eligibility is decided per trade by the two strict clocks in §3.
3. A historical outcome becomes usable only after that trade's close time. No later trade
   and no later campaign can influence an earlier prediction.
4. **No global refit at any point.** The threshold, feature list, score standardisation,
   market volatility cut, winsorisation cuts, estimand, uncertainty method and success
   criteria are frozen in `stage4/model/stage4_model_artifact.json` and hashed before the
   first holdout row is read.
5. **What does update: each trader's own history**, causally, as their trades close. That is
   not refitting — it is the model seeing what had already happened, which is what it would
   see in production.
6. The run happens **once**. If it errors, the error is fixed and recorded in the worklog;
   it is not quietly re-run with a different setting.

**A note on redundancy.** The primary rule reads only *same-campaign* history, so a
campaign-67 prediction could not have used campaign 82 even if the runner were careless.
Restricting the pool to campaigns ≤ *c* is therefore belt-and-braces for the primary rule,
and is kept because the breach-score prototype does use cross-campaign account history, and
because a guard that only works when you remember to need it is not a guard.
`test_walkforward.py` proves the walk-forward selection is identical to a single full-panel
pass, and that deleting every later campaign changes nothing.

---

## 9. Verdict — pre-declared

Three axes, evaluated on the pooled selected set across campaigns 67–82:

- **S — significant:** bootstrap p < 0.05.
- **M — material:** θ̂ ≥ **$7.00/lot**.
- **C — campaign-consistent:** positive in **≥ 11 of 16** campaigns.

**On the materiality floor, honestly.** `reverseProfit` is already net of both spreads and
C22's commission, so the true economic break-even is **exactly zero**. The supplied
materials contain **no incremental operating cost per faded lot**, so **no cost-derived
positive floor can be honestly computed, and none is invented here.** Stage 3's $26/lot
anchor is *not* reused: it was defined as 25% of the original contaminated X1 effect and
belongs to a construct Stage 4 is not testing. What is used instead is a **declared safety
margin of $7.00/lot** — one further unit of the execution cost C22 already charges —
covering slippage, capacity and monitoring that `reverseProfit` does not represent. It is
pre-declared, round, and independent of any Stage 4 outcome. **It is a declared margin, not
a measurement, and it is labelled that way wherever it appears.** *(This is the one number
in the protocol most open to Vedavit's revision before lock; §12.)*

**On the campaign-consistency count.** Stage 3 required ≥ 9 of 14. Stage 4 carries over the
same *proportion* rather than a same-looking count: `ceil(9/14 × 16) = 11`, rounded up so
the requirement is never silently loosened.

| S | M | C | Verdict | Meaning |
|---|---|---|---|---|
| ✓ | ✓ | ✓ | **PASS** | significant, materially sized, consistent across campaigns |
| ✓ | ✓ | ✗ | **INCONSISTENT** | significant and material, not campaign-robust |
| ✓ | ✗ | ✓/✗ | **SIGNIFICANT-BUT-IMMATERIAL** | detectable but below the declared floor |
| ✗ | ✓ | ✓ | **PARTIAL** | sizeable and consistent, not significant — underpowered |
| ✗ | ✓ | ✗ | **INDETERMINATE** | sizeable point, neither significant nor consistent |
| ✗ | ✗ | ✓/✗ | **FAIL** | null and below the floor |

**Special states, carried over verbatim from Stage 3 spec v1.9.**

- **NON-ESTIMABLE.** If the rule selects **zero** holdout trades, the effect, CI and p-value
  are **UNDEFINED** — printed as `undefined`, never as zero, never as null, never as PASS or
  FAIL. The rule is then **unsupported, not refuted**. The verdict function returns this
  before the S/M/C axes are evaluated, so a zero-coverage run cannot collapse to a spurious
  FAIL. (This exact failure mode is why Stage 3 added its C2 guard, and it is tested here.)
- **UNDERPOWERED-BY-COVERAGE.** If realised coverage falls below **5%** of all holdout
  trades, no verdict is issued. Coverage that low means the design C22 approved did not
  materialise on the new data, and grading it against criteria written for 12% coverage
  would be grading a different test.
- **Missing history.** Rows with undefined `size_ratio` or `prior_loss` are never selected,
  never imputed, and are counted and reported in the coverage audit.

**Language, pre-committed.** A FAIL or an underpowered null will be reported as *"failure to
validate at this design's power"*. It will never be written as *"there is no edge"*, and
NON-ESTIMABLE will never be written as a null.

---

## 10. The risk-desk breach-risk prototype (separate deliverable)

Scored, reported and judged **separately** from the fade test. Mixing them would let a
monitoring tool quietly become a second headline, which is the multiple-comparisons habit
this whole protocol exists to avoid. It cannot change the primary verdict.

**Inputs**, all entry-time or resolved-prior history: size escalation (two levels),
loss state, loss streak, historical stop-usage propensity, habitual stop distance,
challenge drawdown state and proximity to breach, and pre-entry 30-minute market
volatility. **Current-trade `slPrice` and `tpPrice` remain banned** — they are close-time
fields. Historical SL/TP values are used only from trades that closed **strictly before**
the current trade opened.

**Weights are declared, never fitted** — the same discipline Stage 3 applied to `k = 3`.
Fitting them would invite overfitting on 34 campaigns and would destroy the property that
makes the tool usable: a risk manager can read the reason codes and see exactly why an
account is flagged.

**Output per trade:** a 0–100 point score; a tier in {ABSTAIN, NORMAL, ELEVATED, HIGH,
CRITICAL}; reason codes; supporting-history counts; a confidence indicator; and a
recommended operational action. **ABSTAIN** fires when there is no resolved history:
an unknown account reads as UNKNOWN, never as safe.

**It is not a probability.** The supplied data contains only realised close-to-close equity,
so the only breach label constructible from it is a **proxy** — it cannot see an intraday
dip that recovered, and accounts that breach stop trading, truncating the panel. The proxy
is used for one purpose, checking that the declared tiers come out in the right order, and
it fitted no weight. On development data they do:

| tier | trades | proxy breach rate | mean points |
|---|---|---|---|
| ABSTAIN | 8,165 | 43.7% | 13.9 |
| NORMAL | 11,567 | 31.4% | 10.2 |
| ELEVATED | 14,890 | 39.1% | 33.2 |
| HIGH | 8,408 | 51.3% | 56.1 |
| CRITICAL | 3,490 | 58.1% | 81.0 |

ABSTAIN sitting above NORMAL is the design working, not a defect: an account with no
resolved history is not a safe account.

---

## 11. Leakage and safety — executed, not declared

C22's Stage 3 feedback was that the confirmatory notebook *declared* the current-field
allow-list assertion and never ran it. In Stage 4 it runs on **every call** to the feature
builder, and the following are proven by the automated suite
(`stage4/code/tests/`, **116 tests**), by the preflight notebook, and by the saved evidence:

1. **The allow-list assertion executes at the scoring boundary** and is strict on
   *presence*, not on use — a banned column that merely reaches the builder is a failure.
2. **Every one of the 11 banned current-trade fields trips it** (parametrised, one test each):
   `slPrice`, `tpPrice`, `closePrice`, `closeDateTime`, `durationSec`, `profit`, `netProfit`,
   `commission`, `swap`, `reverseProfit`, `pl_per_lot`.
3. **Mutating a banned field on the scored row cannot change its own prediction** — one row
   corrupted at a time, nine fields, checked on every state feature and on the selection.
4. **Inventing a new outcome-derived column** (`hit_stop_flag`, `pl_per_lot`) changes nothing.
5. **Truncating all future history changes nothing**, on both clocks — including the
   open-clock case Stage 3 disclosed it had never validly exercised.
6. **Deleting every later campaign changes no campaign-*c* prediction** (0 of 46,520 values).
7. **Equal timestamps are excluded** on both clocks, with no id tie-break.
8. **Row order does not change any decision** — order-dependence would mean row position is
   being used as a clock.
9. **The seal cannot be opened by one mistake.** Three independent layers: a source flag
   (`STAGE4_HOLDOUT_AUTHORIZED = False`), an environment phrase, and file- *and*
   campaign-scope assertions that run even when the first two are open. All 16 sealed
   campaigns are individually tested as refused.
10. **The loader fails loudly** on a missing directory, a gap in the campaign sequence, a
    duplicate campaign file, a campaign 41/66 `.csv` where the `.xlsx` is required, a
    missing schema column, `amount ≤ 0`, and mangled account identifiers.
11. **Everything is deterministic** from a clean process: fixed seed, hashed artifact,
    byte-identical repeat runs.

**Two disclosed items, both real.**

- **Account-ID integrity on campaigns 67–82 cannot be checked in advance.** The 41/66 `.csv`
  exports collapsed identifiers to scientific notation, which is why those two campaigns had
  to be re-issued as `.xlsx`. Campaigns 67–82 ship **only as `.csv`**, and their values may
  not be inspected before authorisation. Mangled identifiers would silently merge or split
  trader histories and corrupt both the features and the account clustering. The mitigation
  is a **fail-closed runtime guard**: the loader validates every identifier against the
  `D#<digits>` form and **refuses to load** otherwise, naming the remedy (ask C22 to
  re-issue as `.xlsx`). This is pre-declared here so that hitting it during the run is a
  handled condition, not an improvisation.
- **The frozen Stage 3 code is no longer safe against the shared data directory.** C22
  delivered campaigns 67–82 into the same `User Trades` folder as 33–66, and
  `code/loader.py::load_panel` has no cutoff by default — so pointing the Stage 3 test suite
  or `reproduce_stage3.py` at that folder reads the sealed campaigns straight into memory.
  **This happened once during this build** (see the worklog entry and §13). Stage 4 work
  therefore runs against a development-only view containing campaigns 33–66 alone, and
  `test_seal_and_scope.py` carries a regression test proving the Stage 4 loader refuses what
  the Stage 3 loader accepts.

---

## 12. Decisions that are Vedavit's, before lock

Everything below has a conservative default already implemented. Each can be changed before
the seal opens, and only before.

1. **The primary threshold stays τ = 1.3 even though development data favours ≥ 2.0.**
   The coverage rule chose 1.3 before any effect was computed, and it is not being revisited
   — moving it now would be outcome-driven selection, and τ = 2.5 would put coverage back at
   2.8% with an MDE near $106/lot, which is Stage 3's mistake repeated. The dose-response is
   pre-registered as a secondary readout instead. **Confirm, or direct otherwise.**
2. **The materiality floor of $7.00/lot** is a declared safety margin, not a measurement.
   Zero is equally defensible. **Confirm $7, or set it to 0, or set another figure.**
3. **67% power at the hypothesised $36/lot** is accepted, with the limitation stated up
   front. **Confirm, or direct a redesign.**
4. **The User Data (Traders) folder stays out of scope.** **Confirm.**
5. **`STAGE4_HOLDOUT_AUTHORIZED` stays `False` until you say otherwise.** The run is
   §8, executed once.

---

## 13. Reproducing this

```bash
# development-only view: campaigns 33-66 alone (the shared folder now contains 67-82)
DEV=$HOME/c22_devdata/trades

python stage4/code/run_calibration.py --trades-dir "$DEV" \
    --market-file "<M1 XAUUSD C33 to C82.csv>" --out-dir stage4/evidence
python stage4/code/run_development.py  --trades-dir "$DEV" \
    --market-file "<M1 ...>" --artifact stage4/model/stage4_model_artifact.json \
    --out-dir stage4/evidence
python stage4/prototype/run_prototype.py --trades-dir "$DEV" \
    --market-file "<M1 ...>" --artifact stage4/model/stage4_model_artifact.json \
    --out-dir stage4/evidence

C22_TRADES_DIR="$DEV" python -m pytest stage4/code/tests -q     # 116 tests
```

The holdout run is `stage4/code/run_holdout.py`. It exits with status 2 and reads nothing
until both seal layers are opened.

---

## 14. What must not happen

- Do not change any definition in this document after the seal opens.
- Do not run the holdout more than once.
- Do not promote a secondary or exploratory readout to the headline after seeing the result.
- Do not describe a null as proof that no edge exists.
- Do not describe NON-ESTIMABLE as a null.
- Do not describe the Stage 2 loss-state pattern, or the development dose-response, as validated.
- Do not use any current-trade close-time field as a predictor.
- Do not modify frozen Stage 3 artefacts.
- Do not commit campaigns 67–82, User Data, or any account-keyed output to the repository.
