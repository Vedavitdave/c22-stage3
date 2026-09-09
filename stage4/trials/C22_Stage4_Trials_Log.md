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
