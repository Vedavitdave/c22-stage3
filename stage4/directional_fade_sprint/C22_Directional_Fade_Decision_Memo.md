# Decision memo — direction-aware selective fade sprint

**No direction-aware fade candidate met the predeclared robustness bar. Sentinel remains the
sole validated Stage 4 model.**

Development-only, campaigns 33–66. Exploratory. This sprint could not and did not produce a
confirmed Stage 4 finding.

## What was tested

One question: can strictly pre-entry trader behaviour and strictly pre-entry gold-market
context identify individual trades whose **direction** is wrong by enough that fading them
pays after the $7/lot cost already inside `reverseProfit`?

The locked P4 rule — prior loss plus size escalation — failed its one-look test and contained
no information about *which way* the trader was pointing. Sentinel predicts account-level
breach risk, not whether this particular long or short will lose. This sprint aimed at that
gap with a closed family of exactly two models over 27 frozen features: 13 market-direction
(side-aligned returns over 5/15/30 minutes, realised volatility, a direction-normalised
extension, hour-of-day) and 14 behavioural (reused audited definitions).

Expanding campaign walk-forward, scoring campaigns 43–66. Every preprocessing quantity and
both models fitted on campaigns strictly earlier than the scored one. Threshold = the 90th
percentile of inner walk-forward predictions within the training era, plus a requirement that
the prediction exceed zero — never chosen from observed economics.

## What passed and what failed

| candidate | selected | coverage | $/lot | 95% CI | Holm p | + campaigns |
|---|---:|---:|---:|---|---:|---:|
| **F1** directional linear | 4,476 | 13.12% | **+0.13** | [−16.55, +16.94] | 0.9860 | 13/24 |
| **F2** nonlinear + Sentinel | 2,671 | 7.83% | **−12.91** | [−41.59, +14.23] | 0.7170 | 11/24 |
| fade everything | 34,126 | 100% | −3.36 | [−9.12, +2.85] | — | 10/24 |
| locked P4 gate | 4,217 | 12.36% | +2.86 | [−10.27, +16.03] | — | 12/24 |
| fade nothing | 0 | 0% | 0.00 | — | — | — |

**F1 fails 5 of 11 criteria.** Its effect is +$0.13/lot — indistinguishable from zero, and
against an 80% MDE of $24.02/lot. The CI spans ±$17. It is positive in 13 of 24 campaigns
against a required 16. Removing its three best campaigns turns it **negative**, −$12.59/lot.

**F2 fails 6 of 11.** It is negative outright at −$12.91/lot, and −$29.21/lot after removing
its three best campaigns.

Neither beats the locked P4 gate: F1 is −$2.73/lot against it (p = 0.75), F2 −$15.78/lot
(p = 0.25). Both are within noise of a rule that already failed.

Coverage behaved as designed — 13.12% and 7.83%, both inside the declared 5–15% band — so
this is not a case of the selector misfiring. It selected roughly what it was meant to
select, and what it selected was not profitable.

## What this does and does not mean

Every one of these intervals comfortably contains zero, and the MDEs ($24 and $40 per lot)
are far larger than any effect observed. **This is a failure to detect an edge at this
design's power, not proof that no directional edge exists.** A genuine effect of $5/lot would
have been invisible here.

What can be said is narrower and still useful: across 34,126 development trades, with the
direction of the trade and the market state immediately before entry made available to two
different model classes, **nothing emerged that is worth acting on.** The most interesting
negative detail is that F1's largest standardised coefficient is on `side_ret_15m` — the
model did find the side-aligned return most informative, exactly the quantity the sprint was
built to test — and it still produced no economic edge. The signal is where we thought it
would be, and it is not large enough to matter.

Selection overlap is low: F1 and F2 agree on only 1,566 trades (Jaccard 0.28), and each
overlaps P4 on barely 1,100 and 800 (Jaccard 0.15 and 0.13). Three quite different selectors,
three results indistinguishable from zero.

## How this relates to Sentinel

It does not displace it and was never able to. Sentinel passed its registered validation on
fresh campaigns and remains the sole validated Stage 4 model. This sprint asked a *different*
question — direction of a single trade rather than account-level breach risk — and returned
no answer worth deploying. Sentinel's out-of-sample score was available to F2 as a feature
and carried 8% of its gain importance, below `drawdown_used_frac` and `ell_hat_tp`; even with
risk context supplied, direction did not become predictable.

## What C22 would need to validate next

Nothing from this sprint. There is no candidate to freeze, so there is nothing to put in
front of fresh data.

If C22 wants to revisit the directional question, the binding constraint is **power, not
ideas**. An 80% MDE of $24/lot on 4,476 selected trades means only a very large edge is
detectable. Detecting a plausible $5–10/lot edge would need roughly an order of magnitude
more selected volume, which means either many more campaigns or a much wider selection rule —
and a wider rule dilutes whatever edge exists. That tension is the real finding, and it
applies to any future fade work, not just this one.

The recommendation is to stop fade research at the current data scale and put the effort
behind Sentinel, which has passed.

## Reporting language

Per the locked protocol: **no direction-aware fade candidate met the predeclared robustness
bar. Sentinel remains the sole validated Stage 4 model.** Nothing here is validated, proven
profitable, or confirmed on unseen data, and no campaign 67–82 result informed any part of
it.
