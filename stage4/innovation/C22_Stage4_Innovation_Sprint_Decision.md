# Innovation sprint — decision

**Branch:** `stage4-innovation-sprint`, from the locked v1.3 commit `0251f76`.
**Scope:** campaigns 33–66 only. **Campaigns 67–82: sealed, not opened, not counted.**
**Search:** 12 configurations permitted, **11 run**, 1 contingency slot unused.

---

## The recommendation, first

> **Keep locked v1.3 as the fade rule and spend the one fresh-data test on it.**
> **Replace the hand-built breach score with the trained risk model (SPR-A3), and lead the
> submission with the risk product.**

Nothing in three model families beat the locked fade rule. One thing clearly beat the
incumbent risk score. Those are two different answers and they should not be blended into
one.

---

## The five questions

### 1. Did anything genuinely beat locked v1.3?

**No.** The best fade candidate, SPR-C1, fails **four of the twelve** pre-registered
promotion criteria.

| | locked v1.3 | SPR-C1, best candidate |
|---|---:|---:|
| lot-weighted result | $2.86/lot | **$9.49/lot** |
| 95% CI | [−10.48, +16.40] | [−4.00, +23.01] |
| coverage | 12.36% | 17.01% |
| campaigns positive | 12/24 | 15/24 *(16 required)* |
| remove the top 3 campaigns | −$5.38 | **−$1.09** |
| top two campaigns' share of the result | 196% | **85%** |
| MDE at 80% power | $19.67 | **$19.43**, against a claimed $9.49 |
| paired difference vs v1.3 | — | +6.63, CI [−9.72, +23.17] |

Read the point estimate alone and SPR-C1 looks like a $6.63/lot improvement. Read the rest
and it is a rule whose entire result comes from two campaigns, which turns negative when the
three best are removed, which is positive in fifteen campaigns out of twenty-four, and whose
claimed effect is less than half of what this design could reliably detect. **That is what a
lucky backtest looks like**, and it is exactly the shape the twelve criteria were written to
catch — before these numbers existed.

The honest summary is that on campaigns 43–66 *neither* rule is convincingly positive. v1.3's
own walk-forward result over this window is $2.86/lot with 12 of 24 campaigns positive. That
is not a verdict on v1.3 — its verdict comes from campaigns 67–82, once — but it is a useful
calibration of how noisy this era is, and a reason not to read a $6 point-estimate gap as a
discovery.

### 2. Is the trained risk model better than the hand score?

**Yes, clearly, and on the criteria fixed in advance.**

| | hand score | SPR-A3 |
|---|---:|---:|
| PR-AUC | 0.5144 | **0.5890** |
| ROC-AUC | 0.6093 | **0.6838** |
| Brier | 0.2356 | **0.2239** |
| top-band lift | 1.399 | **1.674** |
| worst campaign PR-AUC | 0.388 | **0.462** |
| risk bands monotone | yes | yes |

The rule was: improve **both** PR-AUC and Brier, keep useful alert coverage, order the bands
sensibly, stay explainable. SPR-A3 does all four, is ahead in **all 29** walk-forward campaigns — though in one
(campaign 63) the margin is 0.0014, which is a dead heat, not a win, and is the *sparsest* of the four candidates — the L1 penalty zeroes
the features that carry nothing, which is what makes it desk-explainable.

**Where the lift comes from, because this changes what you should claim.** Permutation
importance gives `drawdown_used_frac` a PR-AUC drop of **0.076** and every other feature
**0.015 or less**. The trained model beats the hand score mainly by treating *how much of the
4% allowance is already spent* as a continuous quantity instead of the hand score's two coarse
steps (in drawdown: 15 points, past halfway: 25 points). That is a real and useful
improvement. It is **not** the discovery of rich hidden behavioural structure, and the
submission should not imply that it is.

One caveat travels with it: the model's probabilities **run high in the middle deciles** —
predicted 0.53, observed 0.42 — because `class_weight="balanced"` was declared up front. Its
*ordering* is what a risk desk uses, and the ordering is better. If C22 wants numbers that read
as probabilities, add a calibration step fitted on training campaigns only.

And the label is a **proxy** — realised equity below $4,800 after the trade opens — not the
platform's breach event. Every number here inherits that.

### 3. Do trader archetypes add actionable information?

**They are real, they are stable, and they did not help.**

K = 4 passes the stability rule fixed before the numbers existed: ARI **0.923** between
consecutive training windows, population shares 0.53 / 0.19 / 0.17 / 0.12. K = 5 fails it —
one cluster holds 0.7% of the median campaign against a 5% floor — and was rejected by the
rule rather than by taste.

Descriptively the split looked *striking*. Splitting the locked rule's own selections by
archetype: **+$21.6** and **+$23.1** per lot for two of them against **−$9.5** and **−$12.5**
for the other two. That is the kind of table that gets put on a slide.

Used predictively and out-of-sample, **SPR-C3 is the worst of the four fade candidates**:
$0.96/lot, 9 of 24 campaigns positive, 664% of the result from two campaigns. The descriptive
split did not survive being asked to make a decision in advance. This is the single most
useful negative result in the sprint, and it is precisely the failure mode the pre-registration
existed to expose: had the archetype split been found *after* looking, it would have been very
easy to write it up as a finding.

Two further caveats, both structural. First, the audit forced a redesign: an `accountId` is a
reused slot, not a person, across campaigns, so these are **trader states within a campaign**,
not persistent trader types. Second, the largest archetype holds 43% of rows and **34% of it
has no closed history at all** — a large part of the primary cluster is "we do not know this
trader yet" rather than a behaviour type.

### 4. Does combining risk with the fade signal improve economics, or only rearrange alerts?

**Only rearranges alerts.** Adding the out-of-sample breach risk to the fade model
(C1 → C2) changes the economics by **26 cents per lot**: $9.49 → $9.23, with 14 campaigns
positive instead of 15. Adding everything at once (C4) is worse than C1 alone.

This is a clean answer to a question worth asking. The two products solve different problems:
the risk model answers *which accounts should a human look at today*, the fade rule answers
*should C22 take the other side of this ticket*. Knowing an account is likely to blow its
drawdown allowance does not tell you that fading its next ticket is profitable. They should
stay separate, which is how locked v1.3 already packages them.

### 5. Retain v1.3, create a replacement protocol, or lead with the risk model?

**Retain v1.3 for the fade test. Lead the submission with the risk model. Do not write a
replacement protocol.**

- **Do not replace the fade rule.** Nothing cleared the bar, and swapping in a rule that fails
  four pre-registered criteria would spend the one confirmatory test on something weaker than
  what we have, while destroying the pre-registration that makes the test worth anything.
- **Do promote the risk model** inside the existing decision-engine product, as a drop-in for
  the declared-weights score. It passes its own promotion bar on evidence fixed in advance.
  It does not touch the fade verdict and cannot: the engine's fade eligibility is asserted
  row-for-row against the primary gate.
- **Do not open the seal differently.** The locked protocol, the runner, the manifest and the
  one-look procedure are all unchanged and byte-identical, and 13 tests assert it.

---

## What the sprint actually bought

Three things, none of which is a better fade rule.

1. **A materially better risk product** — +0.075 PR-AUC and a better Brier over the incumbent,
   on 29 out-of-sample campaigns, with the source of the lift identified honestly.
2. **A finding C22 should hear about the data itself**: an `accountId` is a reused slot rather
   than a person across campaigns — 488 of 501 accounts carry a different email in every
   campaign they appear in. Locked v1.3 is same-campaign on both clocks and is unaffected, but
   this bears on how *any* cross-campaign trader analysis should be done, and it should be
   confirmed with C22 before anyone relies on it.
3. **Evidence that the obvious next ideas do not work** — archetypes, risk-weighted fading,
   everything-at-once — obtained inside a 12-fit budget with the criteria fixed first. A
   negative result that cost eleven fits and cannot be re-litigated is worth more than a
   positive result that could have been found by searching.

## What would change this answer

Not more searching on campaigns 33–66; the budget is spent and the era is noisy. What would
change it is **power**. The MDE here is roughly $19/lot against candidate effects around
$9/lot, so this window cannot distinguish a real $9 edge from noise. More campaigns, or more
distinct accounts per campaign, would. That is a request to C22, not a modelling problem.

---

## Stop condition, observed

Campaigns 67–82 not opened. Locked v1.3 not modified or superseded. The final submission has
not been built. Committed for Codex review.

**Campaigns 67–82 outcome seal: INTACT.**
