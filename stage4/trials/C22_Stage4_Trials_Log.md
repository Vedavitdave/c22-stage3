# C22 Stage 4 trials log

Every configuration considered in Stage 4, including the ones that were rejected and the
ones that were never built. The machine-readable version is
[`C22_Stage4_Trials_Log.csv`](C22_Stage4_Trials_Log.csv) — 38 rows.

**Why this file exists.** Stage 2's headline came from reporting the winner of a search
that was never written down. The defence is not "we searched less"; it is "here is
everything we looked at, in the order we looked at it, and here is the rule that picked the
winner before the results existed."

**Campaigns 67–82 outcome seal: INTACT.** Nothing in this log was computed from them.

---

## The order of work, which is itself the control

1. **Candidate set closed** at three interpretable rules, written into
   `stage4/code/strategy.py`, with `P4_GATE` named primary — before any candidate outcome
   was computed.
2. **Threshold grid fixed** at twelve values, before any coverage number existed.
3. **Threshold chosen from coverage alone.** No outcome column was readable by the
   calibration function; a test proves it.
4. **Artifact frozen and hashed.** The threshold can no longer move.
5. **Power computed.** Uses outcome *variance*, never effect. Runs only after step 4, so it
   cannot feed back into the threshold.
6. **Development effects computed and reported in full**, including the values that make the
   locked choice look worse than an alternative.

Steps 5 and 6 could not have changed step 3, because step 3 was already frozen in a hashed
artifact when they ran.

---

## S4-CAL — threshold calibration (12 rows, coverage only)

| τ | n selected | coverage, all trades | coverage, history-eligible | in C22's 10–15% band | outcome |
|---|---|---|---|---|---|
| 1.00 | 9,780 | 21.023% | 25.499% | no | rejected |
| 1.10 | 7,801 | 16.769% | 20.339% | no | rejected |
| 1.20 | 6,599 | 14.185% | 17.205% | yes | rejected — further from 12.5% |
| 1.25 | 5,990 | 12.876% | 15.617% | yes | rejected — 0.376pp from target |
| **1.30** | **5,650** | **12.145%** | **14.731%** | **yes** | **SELECTED — 0.355pp from target** |
| 1.40 | 4,845 | 10.415% | 12.632% | yes | rejected — further from 12.5% |
| 1.50 | 3,988 | 8.573% | 10.398% | no | rejected |
| 1.60 | 3,551 | 7.633% | 9.258% | no | rejected |
| 1.75 | 2,958 | 6.359% | 7.712% | no | rejected |
| 2.00 | 1,963 | 4.220% | 5.118% | no | rejected |
| 2.50 | 1,290 | 2.773% | 3.363% | no | rejected |
| 3.00 | 929 | 1.997% | 2.422% | no | rejected |

τ = 1.3 wins the primary criterion and would also win both declared tie-breaks (fewer
decimal places, larger threshold), so the choice does not depend on the order of the rules.
**Non-outcome reason for the final choice:** it is the grid value whose *coverage* sits
closest to the 12.5% midpoint of the band C22 directed.

---

## S4-PWR — pre-holdout power (6 rows)

| τ | expected trades | expected accounts | MDE (Stage 3 method) | MDE (inference-matched) | power at $35.83 |
|---|---|---|---|---|---|
| 1.20 | ~2,933 | ~470 | $66.68 | $39.84 | 71% |
| 1.25 | ~2,638 | ~462 | $68.05 | $42.18 | 66% |
| **1.30** | **~2,471** | **~461** | **$69.19** | **$41.47** | **68%** |
| 1.40 | ~2,104 | ~451 | $75.26 | $47.35 | 56% |
| 1.50 | ~1,732 | ~432 | $84.61 | $52.44 | 48% |
| 2.50 | ~589 | ~304 | $106.04 | $86.15 | 21% |

Stage 3's C2 was **$229.11/lot** on 105 accounts. The gain is a 4.4× increase in the
clustering unit that actually drives power. Across C22's whole band the account count moves
only 451 → 470, so **power here is account-limited, not trade-limited**, and widening
coverage further would be motion rather than improvement.

---

## S4-DEV — development readout (7 rows) — NOT a validation

| τ | n | effect $/lot | 95% CI | p | campaigns positive |
|---|---|---|---|---|---|
| 1.20 | 6,599 | +0.46 | [−18.31, +18.72] | 0.970 | 17/34 |
| 1.25 | 5,990 | +4.84 | [−13.69, +23.17] | 0.609 | 20/34 |
| **1.30 (locked)** | **5,650** | **+7.57** | **[−10.34, +27.42]** | **0.431** | **19/34** |
| 1.40 | 4,845 | +8.97 | [−10.33, +30.81] | 0.383 | 17/34 |
| 1.50 | 3,988 | +4.26 | [−20.29, +27.49] | 0.744 | 17/34 |
| 2.00 | 1,963 | +30.57 | [+0.54, +58.55] | 0.045 | 24/34 |
| 2.50 | 1,290 | +38.35 | [+0.11, +75.60] | 0.050 | 20/34 |

**Read this carefully.** At the locked threshold the development interval spans zero: there
is **no edge on development data**. The apparently significant rows are at 2.0 and 2.5,
where Stage 2 originally found the signal — and their nominal p-values survive no correction
for the seven thresholds inspected here (a crude Bonferroni puts 0.045 at 0.315), on data of
which campaigns 53–66 were already opened in Stage 3.

**The threshold was not moved to 2.5.** Doing so after seeing this table would be
outcome-driven selection, and it would put coverage back at 2.8% with an MDE near $106/lot —
Stage 3's exact mistake. The shape is pre-registered as secondary readout **S4-SEC-03**
instead, so the holdout answers it.

---

## S4-CAND — the bounded candidate set (4 rows, one never built)

| id | candidate | development result | status |
|---|---|---|---|
| S4-CAND-A | **P4_GATE** — `prior_loss==1 AND size_ratio>1.3` | +7.57/lot, p = 0.436, 19/34 | **PRIMARY, fixed in advance** |
| S4-CAND-B | P4_SCORE — `z(log size_ratio) + z(loss streak)` | −1.29/lot, p = 0.881, 13/34 | exploratory, rejected |
| S4-CAND-C | P4_COMBO — 5-point scorecard, ≥3 points | +5.81/lot, p = 0.496, 18/34 | exploratory, rejected |
| S4-CAND-ML | fitted ML classifier | **not run** | rejected before implementation |

The ML candidate was excluded on prior evidence, not on taste: Stage 2's own robustness
trial `S2-RB01` found that a walk-forward **fitted** threshold returned **−$881** on this
data against **+$6,539** for the exogenous rule. A fitted model would also be much harder for
a C22 risk desk to defend. A complicated in-sample winner is not progress.

Note that the primary candidate is not the one that would have been chosen by looking at
this table — it is the one that was chosen before the table existed. That is the point.

---

## S4-SEC — pre-declared secondary readouts (3 rows)

| id | readout | development value | why it is secondary |
|---|---|---|---|
| S4-SEC-01 | aggregate `Σ rP / Σ amount` | +6.58/lot, SE 6.47, ~95% power | more business-relevant and better powered, but the primary estimand is inherited from Stage 3 and must stay comparable |
| S4-SEC-02 | winsorised at frozen dev 1/99 cuts | +10.00/lot, SE 8.70 | robustness only: is the headline decided by a few extreme tickets? |
| S4-SEC-03 | dose-response by escalation band | −9.11 / −4.68 / +15.66 / +38.35 | the most important pre-registration here; see S4-DEV above |

None can change the primary verdict. Promoting whichever looks best after the holdout is
the exact error that produced the Stage 2 headline.

---

## S4-PROTO — risk-desk prototype (2 rows, one never built)

| id | item | outcome |
|---|---|---|
| S4-PROTO-01 | declared-weight breach-risk tier | tiers monotone in the proxy breach rate: 31.4% → 39.1% → 51.3% → 58.1% |
| S4-PROTO-02 | calibrated breach **probability** | **not built** — no valid breach label exists, only a realised-equity proxy |

---

## S4-GOV — governance decisions (4 rows)

| id | decision | value | basis |
|---|---|---|---|
| S4-GOV-01 | economic materiality floor | **$7.00/lot** | a **declared safety margin**, not a measurement. `reverseProfit` is already net of spreads and commission so break-even is exactly zero, and the materials contain no incremental operating cost per faded lot. Stage 3's $26 was deliberately **not** reused. |
| S4-GOV-02 | campaign consistency | **≥11 of 16** | Stage 3's *proportion* (9/14) carried over and rounded up: `ceil(9/14 × 16) = 11` |
| S4-GOV-03 | minimum coverage for a verdict | **5%** | below it the approved design did not materialise; zero coverage is NON-ESTIMABLE, never FAIL |
| S4-GOV-04 | User Data (Traders) folder | **excluded** | no documented modelling need; carries direct identifiers; inventoried by hash only |

---
---

# v1.1 — C22's rulings of 9 September 2026

> **The figures in this section are the v1.1-era values and several are superseded.** They
> are left exactly as written, because a trials log that edits its own history is not a
> trials log. For the governing numbers see
> [`../evidence/Stage4_Canonical_Figures.md`](../evidence/Stage4_Canonical_Figures.md);
> the v1.2 section below lists every quantity that moved and by how much.

The v1.0 history above is **preserved unchanged**. Nothing in it was deleted or rewritten:
where a v1.0 decision was superseded, the superseding row says so and the original stays put.
That is the whole point of a trials log.

52 rows in the CSV at v1.1 — 38 from v1.0, 14 added there. 56 after v1.2 (see below).

## The order of work in this revision, which is again the control

1. **The concentration check was written and committed in its own commit** (`d16b166`) with
   its own sha256, **before any of its numbers existed**.
2. The estimand was switched to lot-weighted and the $7 floor removed — governance changes,
   no data read.
3. The concentration check ran. It **passed**, so the secondary slope test was retained.
4. The slope test, tiers, historical walk-forward and MDE were computed.
5. The risk-prototype evaluation plan was written and hashed **before** its dry run.

Steps 3–5 could not have changed steps 1–2, because steps 1–2 were committed before them.

## S4-V11-* — the fourteen new rows

| id | decision | outcome |
|---|---|---|
| `S4-V11-EST` | primary estimand → **lot-weighted** `Σ rP / Σ amount` | MDE $41.79 → **$27.81**; power 67% → **95%** |
| `S4-V11-EQW` | equal-weighted mean | superseded as primary; **retained** as comparability, no verdict |
| `S4-V11-FLOOR` | $7.00/lot materiality floor | **removed everywhere**; hurdle exactly zero; `SIGNIFICANT-BUT-IMMATERIAL` deleted, `SIGNIFICANT-NEGATIVE` added |
| `S4-V11-BAND` | 10–15% coverage band | demoted to a reported target; **τ = 1.3 unchanged either way** |
| `S4-V11-SLOPE` | the one pre-registered secondary test | **retained**; dev slope +10.28, one-sided p = 0.180, not supported on development |
| `S4-V11-CONC` | pre-registered concentration check | **PASSED** — drop-3 +8.81/lot, top-2 share 0.395, neither trigger fired |
| `S4-V11-TIERS` | descriptive tiers | no verdict; **exposed the estimand artefact** in the >2.5× cell |
| `S4-V11-HWF` | 33–66 historical walk-forward | +2.62/lot; τ = 1.25 in 30 of 31 campaigns — a stability finding |
| `S4-V11-TAU` | final Campaign 67+ threshold | **τ = 1.3 confirmed** on all of 33–66 |
| `S4-V11-WIN` | after-a-win escalation | **registered do-not-fade**: −$17.56/lot, CI [−31.40, −3.47], descriptive only |
| `S4-V11-ENGINE` | unified decision engine | **adopted** as the runnable deliverable |
| `S4-V11-RISKEVAL` | risk-prototype evaluation plan | **pre-registered**, hashed, no parameter may move on its result |
| `S4-V11-SEAL` | seal language | **corrected** — containment incident disclosed, analytical seal held |
| `S4-V11-MDE` | power recomputation | 12.15% → $27.81 (95% power); 4.22% → $47.97 (55%); 2.77% → $62.87 (36%) |

## Three things in this revision worth reading twice

**1. The estimand ruling did more for power than any threshold could.** At identical coverage
and identical accounts, changing how the trades are weighted took the MDE from $41.79 to
$27.81. No value in C22's coverage band came close to buying that.

**2. The >2.5× tier was never as strong as v1.0 made it look.** +38.35/lot equal-weighted,
+17.99/lot lot-weighted. Its large tickets did worse than its small ones, so over half of that
cell's apparent strength was the estimand rather than the trades. Protocol v1.0 leaned on that
cell in its dose-response argument; v1.1 does not, and says why.

**3. The strongest signal in the development data is on the side we are not testing.** Fading
escalation after a **win** lost $17.56/lot with an interval excluding zero. C22 registered it
as a do-not-fade result and directed no confirmatory test, so it gets none. It is reported,
labelled descriptive, and left alone — which is the correct handling and also the frustrating
one.

## What was NOT done, and why

| not done | why |
|---|---|
| moving τ to 2.0 or 2.5 where development looks better | outcome-driven selection, and MDE there is $48–63/lot with 36–55% power — Stage 3's mistake repeated |
| a confirmatory test for the after-a-win result | C22 directed descriptive treatment only; adding one after seeing −$17.56/lot would be exactly the error this protocol exists to prevent |
| any further risk/fade combination search | C22 directed none in this revision |
| retuning a risk weight | the weights are declared, not fitted, and stay that way even if the holdout ordering fails |
| a calibrated breach probability | no valid breach label exists — only a realised-equity proxy |


---
---

# v1.2 — the consistency pass, and C22's sealed counts

v1.0 and v1.1 history above is **preserved unchanged**. **No model, threshold, subgroup or
profit test was added, removed or altered in v1.2.** The scientific design approved in v1.1
stands exactly; this version reconciles numbers and states the hierarchy.

**56 rows total in the CSV.**

| id | decision | outcome |
|---|---|---|
| `S4-V12-COUNTS` | one authorised metadata read of Campaigns 67–82 | **31,498 rows, 500 unique accounts**; `accountId` only, campaign from filename, all 24 other columns refused |
| `S4-V12-MDE` | MDE reprojected on those counts | **$27.93/lot, 94.9% power** at τ = 1.3 — three cents from the provisional figure |
| `S4-V12-CANON` | canonical figure set | seven quantities reconciled; fixed structurally, not editorially |
| `S4-V12-HIER` | testing hierarchy | only the 1.3× lot-weighted primary generates PASS/FAIL |

## The one thing worth reading twice in v1.2

**C22's counts confirmed the projection instead of changing it.** The provisional 16-campaign
window projection said $27.96/lot at ~461 accounts. The real data says **$27.93/lot at 462
accounts**.

That three-cent gap is the most useful number in this pass. The holdout turned out to carry
**31,498 trades against a development window's ~21,900 — about 50% more** — and the projected
selected-trade count rose from 2,471 to 3,721. The MDE did not move, because the account count
did not move: **500 sealed accounts against 502 in development**.

Everything this protocol has claimed since v1.1 about power being *account*-limited rather
than *trade*-limited was a projection from development windows. It is now a measured fact
about the actual evaluation set, obtained without reading a single outcome.

## What the metadata read did and did not touch

| | |
|---|---|
| read | `accountId`, one column, streamed; campaign from the **filename** |
| refused | all 24 other columns — `amount`, timestamps, prices, `slPrice`, `tpPrice`, `profit`, `netProfit`, `reverseProfit`, `commission`, `swap`, `durationSec`, … |
| identifiers | hashed on read; none retained, displayed or written |
| code reachable | none of the loader, feature builder, strategy, validator or seal-authorisation path |
| computed | row counts and distinct-account counts. Nothing else. No gate, coverage, selection, effect or p-value |

27 tests enforce this, including a tokenised source check that no strategy quantity appears as
executable code in the counter, and an import check that the modelling code is unreachable
from it.

## What was NOT done in v1.2

| not done | why |
|---|---|
| any new model, threshold, subgroup or profit test | C22 approved the v1.1 design in principle; a consistency pass that quietly adds a test is not a consistency pass |
| promoting the slope, a tier, the after-win result or the risk evaluation to verdict status | only the primary controls PASS/FAIL, now stated in one place |
| deleting the superseded v1.0 dose-response evidence | renamed `SUPERSEDED_v1.0_…` instead — it is a record of what was run |
| labelling v1.2 LOCKED | the last *input* is closed, but Vedavit's approval is not a formality to self-award |

---

# v1.3 — the pre-lock corrections

Six entries, `S4-V13-*`. Five are corrections found by auditing the locked path against the
protocol rather than against itself; one is an addition required by the unified-product
instruction. None of them used campaigns 67–82.

## The one that mattered most: the campaign-consistency denominator

The consistency criterion reads "positive in at least 11 of the 16 holdout campaigns". The
per-campaign table was built from the *selected* trades, so a campaign in which the gate
selected nothing produced no row at all — and the denominator shrank with it.

The failure mode is the dangerous direction. Suppose the rule selects nothing in seven
campaigns and is positive in eight of the remaining nine. The criterion as coded would have
computed 8 of 9 and called that consistent. The criterion as written is 8 of 16, which
fails. **The bug relaxed the standard exactly when the rule performed worst.**

Fixed structurally rather than by inspection: `per_campaign` now spans the campaign list it
is handed, zero-selection campaigns appear with `n = 0` and a `NaN` effect and are counted
as non-positive, and the official verdict raises if the denominator is not exactly 16 or if
`sign_min` is not exactly 11. The sign test is reported separately on the estimable subset
and labelled as such, because a sign test on absent campaigns is not defined.

## Deleting the exploratory arms from the one-look run

`P4_SCORE` and `P4_COMBO` were carried into the holdout runner as descriptive-only. That was
wrong. A number computed on the one-look data is a look, whatever label sits next to it —
once three effect estimates exist a reader can rank them, and the reported primary becomes
the best of three in everything but name. Both arms are deleted from the runner. A tokenised
source check asserts they do not survive as executable code and that `wf.evaluate` is reached
for `P4_GATE` only. They remain fully specified and fully evaluated in the development
record, which is where alternatives belong.

## B is no longer a command-line argument

`--n-boot` defaulted to 2000 but could be overridden. A pre-registered constant that the code
will accept a different value for is not pre-registered; the protocol would have said 2000
and the artefact would have recorded whatever was typed, with a smaller `B` widening the
interval toward INDETERMINATE. The flag now defaults to `None` and the runner exits with
`LOCKED SETTING VIOLATION` unless the value equals 2000. `n_boot` and `seed` are read from
the locked constants.

## The risk evaluation now actually runs on the holdout

The pre-registered evaluation plan promised risk-side numbers on 67–82; the runner had no
section that produced them. Section 9 loads the frozen `breach_score_constants.json`
(hash `f9f0c5f3…`), never calls `fit_constants`, fits the cohort on `campaign <= 52` only,
and asserts **row for row** that decision-engine fade eligibility equals the primary gate.
That assertion is the one that matters: without it the engine could fade a different set of
trades than the set the verdict was computed on, and the "unified product" claim would be
false. On the 51–66 rehearsal the two agreed on 23,507 of 23,507 rows.

## The floating-point boundary, disclosed and left alone

Shuffling input row order changed **2 of 46,520** selections. Cause: 13 development rows have
`size_ratio` exactly 1.3, the gate is a strict `>`, and `prior_lot_mean` is a mean whose
floating-point summation is order-dependent in the last bit. Shuffle followed by the canonical
re-sort changes 0; repeat runs are byte-identical; the loader always imposes that sort.

It would have been easy to add a tolerance and report perfect determinism. That would have
changed the locked selection set after the threshold was fixed — a post-hoc adjustment of
exactly the kind this protocol exists to prevent, made more tempting because it looks like
housekeeping. The finding is disclosed, the determinism guarantee that genuinely holds is
what the test asserts, and a second test asserts the loader imposes the canonical sort.

## What v1.3 still does not do

| not done | why |
|---|---|
| any new model, threshold, subgroup or profit test | unchanged since v1.1; the design was approved in principle and a correction pass that adds a test is not a correction pass |
| widening the gate comparison to hide the boundary effect | see above — it would move the locked selection set |
| promoting the slope, the tiers, the after-win result or the risk evaluation to verdict status | only the 1.3× lot-weighted primary produces PASS or FAIL |

## A seventh entry: the leakage claim was too broad, and is corrected

Saving the sweep as a script (`code/prelock_verification.py`) rather than leaving it as a
heredoc immediately paid for itself. The first run had reported:

> corrupting every banned outcome field changed the selection on **0** of 46,520 trades

Re-run as a script, the same sentence produced **5,477**. The original number was computed
over a narrower set of fields than the sentence described.

The corrected statement is split in two, and is the more useful one:

| scrambled | selections changed |
|---|---|
| `reverseProfit` — the target itself | **0** of 46,520 |
| every outcome field that is not a declared history input — `closePrice`, `durationSec`, `profit`, `commission`, `swap`, `reverseProfit` | **0** of 46,520 |
| the declared history inputs — `netProfit`, `closeDateTime`, `slPrice`, `tpPrice` | 5,477 of 46,520 |

The third row is not a leak; it is the rule working. The rule fades after a prior *closed
loss*, so the `netProfit` of already-closed trades **is** its basis — a pipeline that was
unmoved by scrambling it would not be implementing the rule at all. What must have zero
influence is the target and anything that is an input to nothing, and both are zero.

The looser sentence was the more impressive one. It was also wrong, and it would have been
quoted in the report. This is the argument for making every evidence-producing step a script
a reviewer can re-run.
