# Personalised Sentinel extension — development protocol

**Status: LOCKED before any personalised configuration was fitted or evaluated.**
**Scope: campaigns 33–66 only. Campaigns 67–82 sealed — not opened, loaded, inspected,
hashed or copied.** Branch `stage4-innovation-sprint`. This is development work; **no holdout
test is run.**

---

## The business question

> Does comparing a trader's current behaviour with **that same trader's strictly prior-campaign
> behaviour** improve breach-risk ranking beyond SPR-A3's campaign-local model?

Now answerable, because C22 has confirmed that a normalized email identifies the same person
across campaigns while an account id does not.

## The bar this has to clear, stated before it is measured

Phase 3 already showed SPR-A3 scores **PR-AUC 0.6296 / ROC 0.7030** on returning people
against **0.5154 / 0.6478** on first appearances. So the eligible population is the one the
incumbent already handles *best*. Personalisation has to beat a strong incumbent on its strong
cohort, on a population that is a minority of rows. That is the honest framing, and it is
written down here so that a small win cannot later be presented as a large one.

## 1. Eligible population

A trade is **personalisation-eligible** at campaign *c* if all hold:

1. its account matched a confirmed `person_id` (not a campaign-scoped singleton);
2. that person appears in **at least one campaign strictly earlier than *c***;
3. that earlier appearance contains **at least 3 closed trades** in total, so a "personal
   norm" is computed from something rather than from one ticket;
4. the trade is not abstained (it has at least one closed same-campaign prior trade).

Every other trade is **cold-start** and is scored by SPR-A3 unchanged. Eligibility is decided
per trade, from campaigns strictly earlier than *c* only.

## 2. Feature definitions — a compact, defensible set chosen before performance is seen

Five person-history features. Each is computed from the person's trades in campaigns
**strictly earlier than *c***, and each is paired with the current campaign-local quantity it
is meant to contextualise, because a personal norm is only useful as a *deviation*.

| feature | definition |
|---|---|
| `ph_n_prior_campaigns` | count of strictly earlier campaigns this person appears in |
| `ph_breach_rate` | share of that person's strictly earlier (person, campaign) blocks in which the realised-equity breach proxy ever fired |
| `ph_max_drawdown_used` | maximum `drawdown_used_frac` that person reached in any strictly earlier campaign |
| `ph_lot_dev` | `log(current prior_lot_mean / person's median lot size in strictly earlier campaigns)` — how far above or below personal norm this campaign's sizing runs |
| `ph_escalation_dev` | current campaign's post-loss escalation rate **minus** that person's post-loss escalation rate in strictly earlier campaigns |

Deliberately excluded despite being available: stop/target habit deviation (already carried
campaign-locally by `p_sl` / `ell_hat_sl`, and adding a second version invites the model to
split one signal across two columns) and risk-trajectory speed (needs a within-campaign
derivative whose definition is not obvious, and an unobvious definition chosen now is a
free parameter later).

**Email, `person_id`, `accountId` and `account_key` are never features.** The runtime guard
`identity.assert_no_email_derived_column` refuses them and anything containing "email" on
presence, not use.

## 3. Temporal eligibility

- Evaluating campaign *c*: **train only on campaigns < *c***.
- Person-history features for campaign *c*: **campaigns < *c* only**.
- Within a campaign, a feature requiring closed-trade information may use only trades that
  **closed strictly before** the current trade opened. Still-open trades are invisible to it.
- No same-row outcome and no future-row outcome, ever.
- Nothing from a later campaign may impute, scale, select features, set a threshold, or build
  a person's baseline.
- Minimum training window: **5 campaigns**, as in the rest of the sprint.

## 4. Cold-start treatment

A trade that is not personalisation-eligible receives the **SPR-A3 score unchanged**. The
personalised model is an *extension*, never a replacement: no trader is scored worse for being
new, and operational coverage cannot fall. Where a person-history feature is missing for an
eligible trade, it is imputed with the training-window median and an explicit
`ph_available` indicator is supplied, so the model can learn to discount an imputed value
rather than silently treat it as typical.

## 5. Candidate models — the entire search, four configurations

| id | form | inputs |
|---|---|---|
| **SPR-P1** | regularised logistic (L1, C = 0.1 — SPR-A3's winning form) | SPR-A3 core **+** the five `ph_*` features |
| **SPR-P2** | same | SPR-A3 core **+** `ph_breach_rate`, `ph_max_drawdown_used` only (history of *risk*) |
| **SPR-P3** | same | SPR-A3 core **+** `ph_lot_dev`, `ph_escalation_dev` only (deviation from *personal norm*) |
| **SPR-P4** | blend: `w · SPR-P1 + (1 − w) · SPR-A3`, `w` fitted on training campaigns only | — |

Four fits. No fifth. No grid over `C`, no feature re-selection after seeing a result, no
alternate target. Every configuration is written into the trials log when it runs, including
failures.

## 6. Primary comparison

On **personalisation-eligible rows only**, scored out-of-sample:

1. current **SPR-A3**
2. the personalised candidate
3. the **identity-corrected hand score** (`hand_local`)

Primary metric: **PR-AUC**. Secondary and reported always: ROC-AUC, Brier, calibration by
decile and by band, top-band lift, alert coverage, abstention, per-campaign results, and
performance on the cold-start population to prove it is unharmed.

Uncertainty on the headline difference: **person-clustered bootstrap**, B = 2000, seed 42,
persons resampled whole, with the `(campaign, accountId)`-clustered figure as a sensitivity.

## 7. Promotion criteria — all six, or SPR-A3 is retained

1. **PR-AUC on eligible rows improves by ≥ 0.010**, and the person-clustered 95% interval on
   the paired difference **excludes zero**.
2. **Brier does not worsen by more than 0.002** on eligible rows — ranking gains bought with
   calibration damage are not gains.
3. Improvement is **repeated, not carried**: the personalised model is ahead in **≥ 70% of
   scoreable campaigns**, and the result stays positive after **removing the three campaigns
   that contribute most** to it.
4. **Cold-start rows are not harmed**: their PR-AUC is unchanged (identical by construction,
   asserted mechanically).
5. **Operational coverage does not fall** — the same trades are scored, with the same
   abstention rate.
6. The model stays **explainable**: coefficients on a linear model, reason codes derivable
   from observable drivers.

> A tiny aggregate improvement carried by a handful of campaigns is **not sufficient**, and is
> named as a failure rather than reported as a trend.

**If the criteria are not met, SPR-A3 is retained** and the documented conclusion is that
personal history added no dependable incremental value. That is a legitimate result and,
given the population arithmetic in §0, a likely one.

## 8. Search budget

Four personalised configurations, total. No unlogged threshold hunting, no post-result feature
invention, no additional archetype search, no notebook experiment absent from the trials log.
Unused budget is not reallocated.

## 9. Failure and non-estimable handling

- A configuration that will not fit is logged as a failure with its error and its slot is spent.
- A campaign with too few eligible rows or one class only is **excluded from per-campaign
  scoring and counted**, never silently dropped.
- If the eligible population is too small for a stable estimate, that is reported as the
  answer rather than patched by widening eligibility after the fact.

## 10. The rule that outranks the rest

No campaign 67–82 information enters in any form. No holdout test is run. The locked v1.3
artefacts and the locked Stage 3 artefacts are not altered, and tests assert their bytes.
