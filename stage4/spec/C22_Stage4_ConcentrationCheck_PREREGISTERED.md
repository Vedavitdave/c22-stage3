# Pre-registration: the 2× step-up concentration check

**Written and hashed BEFORE any of its numbers were computed.** Its whole purpose is to
fix the decision rule while the answer is still unknown, so this file exists as a separate
artefact with its own hash rather than as a paragraph inside a document that was edited
after the result came in. The computed values appear only in
`stage4/evidence/Stage4_Concentration_Check.csv` and in protocol v1.1, both produced later.

**Date:** 9 September 2026. **Campaigns 67–82 outcome seal: INTACT** — this check runs on
development campaigns 33–66 only.

---

## 1. Why this check exists

C22 pre-registered exactly one secondary confirmatory test: whether per-lot reverse profit
*increases* as the escalation ratio increases, inside the 1.3× loss-state gate. Any positive
slope will be driven by the high-escalation tail — the 2× and 2.5× step-ups. Development
data already showed the tail carrying essentially all of the apparent signal.

A slope that exists only because two or three campaigns happened to go well is not a
behavioural regularity; it is a small number of lucky weeks wearing a trend's clothing.
C22's instruction is to look before committing, and to drop the confirmatory secondary if
the result is that fragile. This file says exactly what "that fragile" means, before
looking.

## 2. Population

Trades in campaigns **33–66** with:

- `prior_loss == 1` — the most recent same-campaign trade with
  `closeDateTime < current.openDateTime` had `netProfit < 0`; and
- `size_ratio > 2.0`, where `size_ratio = amount / prior_lot_mean` and `prior_lot_mean` is
  the mean `amount` over same-campaign trades with
  `prior.openDateTime < current.openDateTime`.

Equal timestamps are excluded on both clocks. No trade-ID tie-break. Rows with undefined
`size_ratio` or `prior_loss` are not in the population and are never imputed.

## 3. Statistics

Let *S* be that population and *S_c* its members from campaign *c*.

- **Pooled statistic** (the primary business estimand):
  `P = Σ_{i∈S} reverseProfit_i / Σ_{i∈S} amount_i`
- **Per-campaign effect:** `e_c = Σ_{i∈S_c} reverseProfit_i / Σ_{i∈S_c} amount_i`
- **Per-campaign contribution:**
  `k_c = Σ_{i∈S_c} reverseProfit_i / Σ_{i∈S} amount_i`
  These are in dollars per lot and **sum exactly to `P`**, which is what makes "how much of
  the answer came from this campaign" a well-posed question rather than a rhetorical one.
- **Positive-campaign count:** the number of campaigns with `e_c > 0`, out of the campaigns
  with at least one selected trade.
- **Drop-3 statistic:** rank campaigns by `k_c` descending, remove the top three, and
  recompute the pooled statistic on what remains:
  `P₋₃ = Σ_{i∈S, c(i)∉top3} reverseProfit_i / Σ_{i∈S, c(i)∉top3} amount_i`
- **Top-2 share:** `s₂ = (k_(1) + k_(2)) / P`, the fraction of the pooled result contributed
  by the two largest contributors. Defined only when `P > 0`.

Uncertainty on `P` and `P₋₃`: percentile bootstrap **clustered by account**, B = 2,000,
seed = 42, accounts resampled whole.

## 4. The decision rule — fixed now

**Drop the confirmatory secondary slope test if EITHER:**

- **(a) Disappearance.** `P₋₃ ≤ 0` — removing the three largest contributing campaigns
  extinguishes the result.
- **(b) Concentration.** `P > 0` and `s₂ ≥ 0.50` — the top two campaigns alone account for
  half or more of the pooled result.

**Otherwise retain it**, exactly as C22 defined it: weighted least-squares slope of
`y = reverseProfit/amount` on `x = log(size_ratio)` with lot weights, account-clustered
bootstrap, one-sided positive-direction hypothesis.

If the test is dropped, the escalation tiers are still reported descriptively with
confidence intervals, and the reason for dropping is recorded in the trials log and in
protocol v1.1. Dropping is a finding, not a gap.

## 5. What this rule is not

It is **not** a test of whether the slope is real. It is a fragility screen applied before
the confirmatory test is committed to, so that a test which cannot survive its own
development data does not get promoted to the holdout and consume the one look.

The positive-campaign count is **reported** but is deliberately **not** a drop trigger. A
genuine tail effect can leave a majority of campaigns slightly negative, so making it a gate
would discard real signal for the wrong reason. C22 asked for it as a reported diagnostic
and that is exactly what it is.

## 6. Integrity

Nothing in section 3 or 4 may change after the numbers exist. If the rule turns out to be
badly specified, the honest move is to record that in the trials log alongside the result it
produced — not to edit this file.
