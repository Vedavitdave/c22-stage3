# Stage 4 canonical figures

Generated 2026-09-11T06:55:43.419647+00:00 by `stage4/code/make_canonical_figures.py` from the saved evidence.

**These are the governing values. Every Stage 4 document quotes these and nothing else.** Any figure elsewhere that disagrees is wrong, not an alternative.

| | |
|---|---|
| bootstrap | **B = 2,000, seed 42**, accounts resampled whole |
| model artifact | `c2db51e173aa01b5…` |
| run | 2026-09-09T20:09:39.506798+00:00 |
| environment | python 3.10.12, pandas 2.3.3, numpy 2.2.6 |
| campaigns read | 33–66 only |

Reduced-bootstrap values (B = 800) appear only inside the development notebook, labelled there as a faster QA pass. They are not governing and must not be quoted.

---

## 1. Power — the projected MDE

**Projection basis: C22's supplied Campaign 67–82 counts** — 31,498 trade rows across 500 unique accounts (metadata only; no outcome was read). Selection rates and outcome variance still come from campaigns 33–66.

| τ | dev coverage | projected selected trades | projected selected accounts | **MDE @80%** | power at $35.83 |
|---|---|---|---|---|---|
| 1.2 | 13.79% | 4,342 | 471 | **$26.43** | 96.7% |
| 1.25 | 12.51% | 3,940 | 463 | **$27.08** | 96.0% |
| 1.3 **(locked)** | 11.81% | 3,721 | 462 | **$27.93** | 94.9% |
| 1.4 | 10.07% | 3,172 | 452 | **$31.13** | 89.7% |
| 1.5 | 8.30% | 2,614 | 433 | **$34.70** | 82.5% |
| 2.0 | 4.24% | 1,334 | 357 | **$47.90** | 55.4% |
| 2.5 | 2.76% | 868 | 305 | **$62.39** | 36.3% |

**At the locked τ = 1.3: MDE $27.93/lot, power 94.9%** at the Stage 2-sized +$35.83/lot. Against Stage 3's $229.11 that is **8.2× better**.

The standard error is rescaled by the ACCOUNT count alone. The holdout carries more trades per account than a development window does, which would shrink it a little further; that benefit is deliberately left on the table, so this errs pessimistic rather than flattering.

### Pre-supply 16-campaign window projection (superseded, kept for audit)

| τ | dev coverage | proj trades | proj accounts | MDE @80% | power at $35.83 |
|---|---|---|---|---|---|
| 1.2 | 14.19% | 2,933 | 470 | $26.46 | 96.7% |
| 1.25 | 12.88% | 2,638 | 462 | $27.11 | 95.9% |
| 1.3 (locked) | 12.15% | 2,471 | 461 | $27.96 | 94.9% |
| 1.4 | 10.41% | 2,104 | 451 | $31.17 | 89.6% |
| 1.5 | 8.57% | 1,732 | 432 | $34.74 | 82.4% |
| 2.0 | 4.22% | 891 | 356 | $47.96 | 55.3% |
| 2.5 | 2.77% | 589 | 304 | $62.49 | 36.2% |

Equal-weighted MDE at the locked threshold (the protocol v1.0 basis, before C22's lot-weighting ruling): **$41.79/lot**. Stage 3's own method: $69.19/lot — the standard error of a different estimator, quoted only for continuity.

---

## 2. Primary test — development values (NOT a validation)

| | |
|---|---|
| n selected | 5,650 (12.15% of all trades) |
| accounts / lots | 496 / 1,378.05 |
| **lot-weighted per-lot** | **+6.58** |
| 95% CI | [-5.96, +19.66] |
| two-sided p | 0.3083 |
| equal-weighted (comparability) | +7.57 |
| campaigns positive | 18/34 |
| verdict | INDETERMINATE |

### Threshold sweep (development, lot-weighted)

| τ | n | coverage | lot-weighted | 95% CI | p | equal-weighted |
|---|---|---|---|---|---|---|
| 1.2 | 6,599 | 14.19% | +1.78 | [-9.50, +13.73] | 0.7651 | +0.46 |
| 1.25 | 5,990 | 12.88% | +5.58 | [-6.28, +17.82] | 0.3548 | +4.84 |
| 1.3 **(locked)** | 5,650 | 12.15% | +6.58 | [-5.96, +19.66] | 0.3083 | +7.57 |
| 1.4 | 4,845 | 10.41% | +4.59 | [-7.78, +17.27] | 0.4878 | +8.97 |
| 1.5 | 3,988 | 8.57% | +2.41 | [-11.93, +17.16] | 0.7431 | +4.26 |
| 2.0 | 1,963 | 4.22% | +17.74 | [-3.06, +38.80] | 0.0955 | +30.57 |
| 2.5 | 1,290 | 2.77% | +17.99 | [-8.36, +44.90] | 0.1764 | +38.35 |

---

## 3. Secondary slope test — pre-registered supporting evidence

| | |
|---|---|
| statistic | weighted least-squares slope of reverseProfit/amount on log(size_ratio), lot weights |
| **slope** | **+10.28 $/lot per unit of log(size_ratio)** |
| 95% CI | [-12.52, +33.04] |
| one-sided 95% lower bound | -9.16 |
| **one-sided p** | **0.1754** (α = 0.05) |
| n / accounts | 5,650 / 496 |
| supported on development | False |
| retained for the holdout | True |

---

## 4. Concentration check — the gate that retained the slope test

| | |
|---|---|
| population | 2× step-up, n = 1,963, 459 accounts |
| pooled lot-weighted | +17.74, 95% CI [-3.06, +38.80] |
| campaigns positive | 21/34 (sign p = 0.2295) — reported, not a trigger |
| top-3 contributors | campaigns [60, 37, 35] |
| **after removing top 3** | **+8.81**, 95% CI [-12.53, +30.42] |
| **top-2 share of pooled** | **0.3955** |
| trigger (a) disappearance | False |
| trigger (b) concentration | False |
| **decision** | **RETAIN the confirmatory secondary slope** |

---

## 5. Descriptive escalation tiers — no verdict

| tier | n | accounts | lot-weighted | 95% CI | equal-weighted |
|---|---|---|---|---|---|
| 1.3x-2.0x | 3,687 | 490 | -0.59 | [-16.02, +15.23] | -4.68 |
| 2.0x-2.5x | 673 | 326 | +17.25 | [-13.28, +48.75] | +15.66 |
| >2.5x | 1,290 | 435 | +17.99 | [-8.36, +44.90] | +38.35 |

---

## 6. Historical walk-forward 33–66 — supporting evidence

| | n | accounts | coverage | lot-weighted | 95% CI | p | campaigns + |
|---|---|---|---|---|---|---|---|
| loss-state gate (fade) | 5,644 | 495 | 12.89% | +2.62 | [-9.62, +14.81] | 0.6717 | 14/31 |
| after-a-win (do-not-fade, descriptive) | 5,373 | 495 | 12.27% | -17.56 | [-31.40, -3.47] | 0.0135 | 12/31 |

Gap (loss-state minus after-win): **+20.18/lot**. Campaigns [33, 34, 35] excluded for want of calibration history; 43,799 scoreable trades.

---

## 7. Unified engine — development

Risk-tier ordering: **REPRODUCES** — NORMAL 31.38% → ELEVATED 39.13% → HIGH 51.33% → CRITICAL 58.08%.

Abstention rate **17.55%**. Confidence: HIGH 24,955, MEDIUM 10,765, NONE 8,165, LOW 2,635.

---

**Campaigns 67–82 outcome seal: INTACT.** No outcome, summary, effect or statistic from those campaigns has been viewed, retained, or used in any design decision. The only Campaign 67–82 information anywhere in this project is the row and account COUNT metadata in §1, read under C22's explicit authorisation from the `accountId` column alone.
