# Stage 3 Validation Results

**Route: REPORT THE NEGATIVE RESULT.**

None of the pre-declared candidate signals was successfully validated. The primary leakage-safe X1 reconstruction failed to reproduce the original headline effect.

The C2 confidence interval still permits some smaller positive effects, so this evidence does not prove the permanent absence of any possible edge.

## Confirmatory family (Holm-Bonferroni, alpha = 0.05, family size 4)

| Test | n | effect/lot | 95% CI | raw p | Holm p | signs | verdict |
|---|---|---|---|---|---|---|---|
| C2_X1both (primary) | 488 | -3.54 | [-66.84, +58.20] | 0.9110 | 1.0000 | 7/14 | **FAIL** |
| C1_X1all | 1,572 | +10.65 | [-23.31, +44.81] | 0.5312 | 1.0000 | 8/14 | no verdict |
| C3_X5 | 1,183 | +21.69 | [-19.60, +67.00] | 0.3348 | 1.0000 | 10/14 | directionally positive but unsupported |
| C4_X7 | 0 | undefined | undefined | undefined | NaN (slot retained) | n/a | **NON-ESTIMABLE**; X7 unsupported, not refuted |
| P1 (outside family) | 686 | +44.43 | [-16.83, +103.15] | n/a | n/a | n/a | training-only descriptive, NOT validated |

## Baselines and the deployed policy

| Strategy | n | effect/lot | 95% CI |
|---|---|---|---|
| Do nothing | 0 | 0.00 | [0.00, 0.00] |
| Fade everything (53-66) | 21,355 | -3.90 | [-14.21, +6.22] |
| **Frozen policy (NO_ACTION)** | **0** | **0.00** | **[0.00, 0.00]** |

### Does the policy beat the baselines?

- **Do-nothing:** the no-action policy **equals** the do-nothing baseline by construction. It **cannot** be claimed to beat it.
- **Fade-everything:** fade-everything returns -3.90/lot on 53-66, which is negative, so abstaining is arithmetically better than fading everything. That is a statement about how poor the naive baseline is, **not** evidence of a validated edge.
- The policy therefore **does not beat both baselines**. That is an accepted and openly reported consequence of the negative-result route, not a hidden failure.

## Coverage, power and the in-sample / out-of-sample gap

| Selector | train n | train eff | eval n | eval % | accounts | eval eff | gap | MDE@80% |
|---|---|---|---|---|---|---|---|---|
| C2_X1both | 541 | +2.23 | 488 | 2.29% | 105 | -3.54 | -5.77 | 229.11 |
| C1_X1all | 2,306 | -10.75 | 1,572 | 7.36% | 185 | +10.65 | +21.40 | 110.71 |
| C3_X5 | 1,491 | -24.40 | 1,183 | 5.54% | 238 | +21.69 | +46.09 | 192.95 |
| C4_X7 | 0 | undefined | 0 | 0.00% | 0 | undefined | undefined | undefined |

The primary test's minimum detectable effect was about **$229.11/lot at 80% power**, so the study could only have detected a very large edge. A null here is an underpowered null, and is reported as such.

## Method and integrity

- Common split: fit and freeze on campaigns <= 52; evaluate 53-66, opened once.
- Estimand: equal-weighted mean of per-trade `reverseProfit / amount`. The $7/lot is already inside `reverseProfit` and is never subtracted again; the hurdle is zero.
- Uncertainty: percentile bootstrap clustered by ACCOUNT, B = 2,000, seed = 42.
- Two history clocks: geometry / C4 state / P1 `prior_loss` use `prior.closeDateTime < current.openDateTime`; P1 `prior_lot_mean` uses same-campaign `prior.openDateTime < current.openDateTime`. Equal timestamps are excluded from close-clock history; there is no trade-ID tie-break.
- Leakage guards: runtime current-column allowlist assertion, current-row mutation test, future-row truncation test.

## Compliance disclosures

- **Spec 5:** the frozen confirmatory artefact emitted `geometry_source` but not `n_prior_stops_campaign`, `n_prior_stops_account` or the shrinkage weights. The gap was diagnosed post-hoc, not retro-fixed. **The shipped model emits all of them.**
- **Spec 6:** the frozen confirmatory artefact implemented only the truncation guard; the runtime column-allowlist assertion was declared but never executed. This is a compliance / test-enforcement gap and is **not** evidence that C2 leaked. **The shipped model implements the assertion** and it is covered by tests.
- The truncation guard truncates by the close clock, so it does not validly exercise P1's open clock; 10 training targets are affected and 2 of them are P1-selected. Reported as a test-coverage limitation; P1 and its result are unchanged.
