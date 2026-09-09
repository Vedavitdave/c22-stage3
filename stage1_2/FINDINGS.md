# Stage 1 / Stage 2 — significant findings

The distilled results, with the leakage verdict attached to each. Full grids are in
`stage2_submission/Supporting/Raw_CSV/`; the narrative is in the Research Bible and briefs.

**The one thing to carry forward:** of the 28 pre-registered Stage 2 cells, **9 passed Holm**
within their wave — P1, P5, W4, X1, X2, X3, X5, X6, X7. The Stage 3 audit found **8 of those 9
were inflated by close-time leakage**, leaving **P1**. Source: `trials/C22_Stage3_Trials_Log.md`.

---

## Stage 1 — descriptive

The client cohort loses money, and **~96.2% of the loss is commission, ~3.8% directional**
(-$48,012 total across campaigns 33-66). Not a predictive claim; it is the reason the whole
programme targets *behaviour*, not direction. See `C22_Stage1_Memo.docx`.

## The governing thesis

> No trading behaviour is inherently worth fading. The same action carries opposite
> information depending on the state the trader is in when they take it.

A trader doubling size after a *win* is pressing an advantage — fading them loses money.
After a *loss* they are chasing — fading them pays. Identical action, opposite value.

## Wave 1 — state-conditional behaviour (`primary_grid.csv`)

Per-lot `reverseProfit`, in-state vs out-of-state, account-clustered.

| Cell | Behaviour x State | n in/out | in-state | out-state | gap | 95% CI | Holm | Leakage verdict |
|---|---|---|---|---|---|---|---|---|
| **P1** | sizing >=2.5x x **prior loss** | 1,403 / 1,249 | **+35.83** | **-52.15** | **+87.98** | [24.93, 146.49] | **PASS** | **SURVIVES — uses only entry-time `amount` + prior outcome** |
| P2 | sizing >=2.5x x loss streak >=2 | 539 / 2,113 | +22.23 | -12.70 | +34.93 | [-24.58, 92.83] | fail | — |
| P3 | sizing >=2.5x x in drawdown | 1,317 / 1,335 | +25.15 | -35.95 | +61.10 | [1.33, 121.84] | fail | — |
| P4 | sizing >=2.5x x near breach | 78 / 2,574 | -38.38 | -4.61 | -33.77 | [-134.54, 42.82] | fail | — |
| **P5** | no stop-loss x prior loss | 8,752 / 11,591 | +25.56 | -8.32 | +33.88 | [12.01, 56.42] | **PASS** | **LEAKED — "no stop-loss" reads `slPrice`, a close-time field** |
| P6 | no stop-loss x near breach | 1,021 / 19,322 | +40.40 | +4.45 | +35.94 | [6.51, 64.52] | fail | leaked |
| P7 | fast re-entry <60s x prior loss | 8,614 / 5,937 | +0.75 | -28.13 | +28.89 | [4.80, 53.20] | fail | — |
| P8 | repeat entry x near breach | 533 / 10,847 | -10.95 | -9.65 | -1.29 | [-44.74, 37.13] | fail | — |

**The loss state is binary.** Magnitude (W1), kind (W2) and streak (P2) are all null — only the
bare fact of a preceding loss carries the reversal.

## Wave 2 — state-axis extensions (`wave2_grid.csv`)

One pass: **W4, no take-profit x prior loss**, +54.38/lot gap, CI [34.64, 75.55], 27/34 campaigns,
p_boot 0.000. **LEAKED** — "no take-profit" reads `tpPrice`, a close-time field.

Everything else null, including W5 (adverse R:R x prior loss), which returned a null *interaction*
with both cells strongly positive (+122.65 after a loss, +81.33 after a win) — a main effect of
the behaviour, not a state interaction.

## Wave 3 — plan-quality markers, unconditional (`wave3_grid.csv`)

**This entire wave is built on SL/TP geometry and is leakage-contaminated.** It is the source of
the Stage 2 headline and the reason Stage 3 exists.

| Cell | Selector | n | per-lot | vs baseline | Holm | Verdict |
|---|---|---|---|---|---|---|
| **X1** | adverse R:R (reward < risk) | 2,970 | +104.17 | +117.03 | PASS | **LEAKED — the headline that Stage 3 failed to reproduce** |
| X2 | extreme R:R (reward < half risk) | 826 | +146.37 | +154.50 | PASS | leaked |
| X3 | no plan (no SL, no TP) | 17,747 | +10.27 | +25.31 | PASS | leaked |
| X4 | target but no protection | 6,864 | +4.63 | +11.75 | fail | leaked |
| X5 | protection but no target | 3,191 | +34.08 | +42.37 | PASS | leaked |
| X6 | risk >= 1% of equity | 10,654 | +55.97 | +79.58 | PASS | leaked |
| **X7** | stop widened >=1.5x own norm | 3,983 | +73.76 | +86.56 | PASS | leaked — **became C4 in Stage 3, then had ZERO coverage: non-estimable, unsupported not refuted** |
| X8 | round-number target | 1,844 | -19.35 | -14.54 | fail | leaked |

## Wave 4 — orthogonality (`wave4_grid.csv`)

Y1-Y4 all null. The two classes (state-conditional behaviour, plan quality) are orthogonal —
no interaction survives.

## Temporal holdout, 33-49 vs 50-66 (`holdout_out_of_sample.csv`)

**The most decision-relevant table here, because P1 is the Stage 4 candidate.**

| Cell | Half | in-state | out-state | gap | 95% CI | campaigns + |
|---|---|---|---|---|---|---|
| **P1** sizing>=2.5x \| prior loss | EARLY 33-49 | +48.50 | -66.30 | **+114.80** | [14.20, 224.39] | 12/17 |
| **P1** sizing>=2.5x \| prior loss | LATE 50-66 | +25.57 | -39.84 | **+65.41** | **[-0.40, 130.22]** | 12/17 |
| P5 no stop-loss \| prior loss | EARLY | +34.03 | -2.06 | +36.09 | [-1.23, 72.91] | 13/17 |
| P5 no stop-loss \| prior loss | LATE | +18.04 | -14.60 | +32.64 | [7.15, 58.96] | 13/17 |
| P7 re-entry<60s \| prior loss | EARLY | -2.32 | -36.82 | +34.51 | [-6.40, 77.87] | 11/17 |
| P7 re-entry<60s \| prior loss | LATE | +3.50 | -19.87 | +23.36 | [-3.26, 51.79] | 12/17 |

**Read this carefully before Stage 4.** P1's gap **decays** across halves — +114.80 early,
+65.41 late — and the late interval **crosses zero** at [-0.40, 130.22]. The sign holds in both
halves (12/17 campaigns each), but the effect is weakening in the more recent data. Stage 3's
leakage-safe training-only re-estimation gave **+44.43/lot, CI [-16.83, +103.15]**, continuing
the same downward drift.

**Implication for the Stage 4 power calculation:** do not size the design off the +87.98 Wave 1
gap. The honest planning estimate is the **late-half or Stage 3 figure (+44 to +65/lot)**, and the
MDE must be computed against that before any holdout is opened. This is exactly the mistake that
made Stage 3 unpowered.

## What Stage 2 got wrong, and why it matters

Stage 2 shipped `test_leakage.py` (in `stage2_submission/Code/`) and it passed. It tested for
*row-level* leakage — the current row's own outcome fields entering its features — and did not
test whether a field was **knowable at order time**. `slPrice` and `tpPrice` are populated at
close in this dataset, so every plan-quality selector was reading the future while passing a
leakage test.

Stage 3's guards test the actual property: a **column allowlist at the scoring boundary**,
a **current-row mutation test**, and a **future-row truncation test**. That is the difference,
and it is why the Stage 3 protocol is the thing to keep.
