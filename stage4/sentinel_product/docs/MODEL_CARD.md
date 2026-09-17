# Model card — C22 Sentinel risk model

| | |
|---|---|
| **Model version** | `sentinel-risk-model-1.0.0` |
| **Product version** | `sentinel-risk-product-1.1.0` |
| **Artefact** | `stage4/innovation/sentinel/sentinel_model_v1_1.json` |
| **model_sha256** | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` |
| **artifact_sha256** | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |
| **artefact file sha256** | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| **scorer file sha256** | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` |
| **Type** | regularised logistic regression, `class_weight=balanced`, used directly — **no calibration layer** |
| **Features** | 18 |
| **Trained on** | Campaigns 33–66 (development) |
| **Validated on** | Campaigns 67–82, **one** authorised evaluation, seal now spent |
| **Status** | **Validated prototype ready for C22 shadow-mode evaluation** |
| **Runtime** | Python 3.10.12; pandas 2.3.3, numpy 2.2.6, scikit-learn 1.7.2, scipy 1.15.3, openpyxl 3.1.5, streamlit 1.64.0, plotly 7.1.0 — all exact |

The model has not been refitted, retuned or re-thresholded since the freeze. Four hashes are
verified before every scoring run.

---

## Environment, and why it is 3.10.12

The product pins **Python 3.10.12** and exact versions of every package.

That is not the repository root's `python-version.txt`, which says 3.11.15 — that file records
the Stage 3 runtime. `stage4/python-version.txt` says 3.10.12, and more importantly the
**immutable one-look record says 3.10.12** in both its log and its result file
(`python 3.10.12  pandas 2.3.3  numpy 2.2.6`). The frozen model's single authorised validation
was produced on that interpreter.

Pinning the product to a Python the model was never validated on would weaken the very claim
the pin exists to support, so the product follows the evidence rather than the older file. The
deviation is deliberate and is recorded here rather than left as a silent inconsistency.

Every version is exact. An earlier requirements file said "pinned" above `streamlit>=1.40` and
`plotly>=5.20`; a resolver landing on Plotly 5.x crashed the post-campaign Account Risk Journey
tab, and the tests never caught it because they only ever ran under a newer Plotly. A range is
not a pin. `evidence/FRESH_ENV_PROOF.md` records the product exercised end to end in an
environment built from these files alone.

---

## What it predicts

**Target.** `realised_equity_breach_proxy` — account-campaign realised equity falls below
$4,800 (4% below the $5,000 start balance) at some point **after** this trade opens.

**This is a proxy and not C22's platform breach event.** Only realised close-to-close P&L is
observable from trade data, so a float-through-and-recover is invisible; and breached accounts
stop trading, so the panel truncates precisely at the moment of interest.

**The output is a RANKING, not a probability.** `class_weight=balanced` inflates predicted
values. That is exactly why the bands are quantile-defined rather than probability-defined,
and why no output in this product is ever labelled a percentage chance of breach.

**Sentinel is not calibrated, and that is deliberate.** The frozen logistic model is used
directly; no Platt or isotonic layer sits between it and the band assignment. The frozen
Platt mapping recorded in the Stage 4 evidence belongs to the **corrected hand-score
comparison baseline**: it was fitted on training campaigns only, so that the hand score —
which emits points rather than probabilities — could be compared with Sentinel on a
like-for-like probability and Brier footing. Attributing it to Sentinel would misdescribe the
model. This is a wording correction only: it changes no score, no ranking, no band and no
validated result.

---

## Features (18, frozen order and coefficients)

| feature | coefficient |
|---|---|
| `size_ratio` | +0.0004 |
| `log_size_ratio` | +0.0441 |
| `prior_loss` | +0.0110 |
| `prior_loss_streak` | +0.0000 |
| `trade_number` | +0.0000 |
| `n_prior_open_campaign` | +0.0000 |
| `n_prior_closed_campaign` | −0.0039 |
| `equity_at_open` | −0.1820 |
| `in_drawdown` | −0.0081 |
| `drawdown_used_frac` | **+0.5030** |
| `history_eligible` | +0.0144 |
| `p_sl` | −0.1731 |
| `p_tp` | −0.1022 |
| `ell_hat_sl` | −0.0831 |
| `ell_hat_tp` | −0.1623 |
| `n_prior_stops_campaign` | +0.1225 |
| `mkt_vol_30m` | +0.0034 |
| `mkt_bar_age_min` | −0.0026 |

Intercept −0.04941. Contributions are standardised value × coefficient and reconcile to the
logit; the maximum reconciliation error of each run is recorded in the audit record.

The dominant driver is **drawdown consumed**, followed by equity at open and the trader's
stop-loss geometry. The model is mostly reading *how much room is left and how the account is
behaving with it*.

### Two history clocks, on purpose

* `prior_lot_mean` runs on the **open** clock — what was visible when the trade opened.
* `prior_loss` and the stop counters run on the **close** clock — only *resolved* history.

Trades with equal timestamps are excluded from each other's history rather than included.

### Market features — a known live-time timing limitation

The frozen `market.attach` joins the **newest bar whose timestamp is strictly earlier than the
trade's opening time**. It does **not** enforce `t_bar + 1min <= t_trade`. A bar stamped 10:31
covers 10:31:00–10:31:59 and only closes at 10:32:00, so a trade opening at 10:31:20 is joined
to the 10:31 bar — the candle that contains it.

Consequently the frozen evaluation and this product **may attach the final OHLC values of the
candle containing the trade**, whenever the trade occurs after that candle's timestamp but
before the minute closes. The affected frozen features are **`mkt_vol_30m`** and
**`mkt_bar_age_min`**.

Their frozen coefficients are small (+0.0034 and −0.0026 against a dominant +0.5030 for
`drawdown_used_frac`), but **the effect on the validated PR-AUC has not been quantified**. No
sensitivity analysis was run, and none may be run without reopening the spent holdout.

**Before operational shadow use**, C22 should either supply only fully closed candles at each
scoring instant, or the integration should enforce a completed-candle cutoff — followed by
appropriate revalidation.

This is recorded as a **known live-time timing limitation**. It is not a claim that the saved
one-look result is invalid, and it is not a claim that the effect is immaterial. The frozen
module docstring in `stage4/code/market.py` describes the stricter rule and is inaccurate about
the code's actual behaviour; it is left unmodified because the module is frozen, and this
section is the authoritative description.

---

## Fields that are banned, on presence

Refused at the feature boundary whether or not they are used: `profit`, `netProfit`,
`reverseProfit`, `closePrice`, `closeDateTime`, `durationSec`, `slPrice`, `tpPrice`,
`commission`, `swap` (current trade only — prior trades are fine), `accountId`, `account_key`,
`person_id`, `email`, IP address, `device_id`, `telegram_username`,
`multiple_account_compliance_breach`, `compliance_status`, `linked_account_count`,
`identity_review_flag`.

---

## Bands and abstention

Thresholds are development quantiles over non-abstaining rows and **do not move**:

| band | quantile | threshold |
|---|---|---|
| Green | 0.00 | — |
| Amber | 0.50 | 0.50657 |
| Red | 0.75 | 0.61097 |
| Critical | 0.90 | 0.69973 |

**Abstention.** `n_prior_closed_campaign == 0` → `ABSTAIN`. Development abstention rate 17.55%.
ABSTAIN means **unknown, never safe**: a brand-new account is the one you know least about. It
ranks below Green and is never merged into it.

---

## Validation — Campaigns 67–82, one authorised evaluation

The holdout was opened exactly once, under a pre-registered protocol, with the seal now spent.
These numbers are fixed and are not recomputed by this product.

### Primary criterion — **PASSED**

| | |
|---|---|
| Sentinel PR-AUC | **0.6039** |
| Corrected hand score PR-AUC | 0.5250 |
| Difference | **+0.0790** |
| 95% CI (person-clustered) | **[+0.0591, +0.0984]** — excludes zero |
| Criterion | PR-AUC ≥ 0.55 **and** strictly greater than the corrected hand score |

### Band separation

| band | observed breach-proxy rate |
|---|---|
| Green | 26.5% |
| Amber | 42.8% |
| Red | 53.6% |
| Critical | **69.3%** |

Critical-to-Green separation approximately **2.6×**, monotone across all four bands.

### Lead time

| | Red | Critical |
|---|---|---|
| recall before the proxy | 62.4% | 40.4% |
| median warning | 3 trades / ≈23 min | 2 trades / ≈6 min |

**Approximately 30–38% of Red/Critical alerts arrived too late to act on.**

### Cohorts — the strongest single result

| cohort | development expectation | holdout |
|---|---|---|
| returning participant | 0.6141 | **0.6170** |
| first appearance | 0.5493 | **0.5628** |

The ordering replicated on unseen data. That is the best available indication the model is
reading something real rather than fitting noise.

---

## Known limitations

1. The score is a ranking, not a calibrated probability.
2. The target is a realised-equity proxy, not C22's official breach event.
3. There is no intraday floating-equity label; float-through-and-recover is invisible, and the
   panel truncates at the moment of interest.
4. ~30–38% of Red/Critical alerts were historically too late to act on.
5. Critical warning time is short — a median of about 6 minutes.
6. Decision support, not automatic enforcement.
7. Trained and validated on XAUUSD single-day campaigns only. Nothing here transfers to other
   instruments or campaign structures without new validation.
8. First-appearance accounts are ranked less well than returning ones, and accounts with no
   resolved history are not ranked at all.
9. The returning / first-appearance label requires the **complete** observable history —
   every campaign from 33 through C−1. C22 reassigns account IDs every campaign, so the link
   is the normalised email, and absence from a partial window does not establish a first
   appearance. With an incomplete window the product emits weaker labels and the cohort
   performance figures below do not apply to them; with no history at all the cohort is
   unavailable. In practice this means you often cannot tell which of the two performance
   regimes an account sits in.
10. During a live campaign every outcome-dependent figure is withheld rather than estimated.
    Warning quality can only be measured after the campaign closes.

---

## Intended and unintended use

**Intended.** Shadow-mode ranking and explanation of breach risk during a campaign;
post-campaign review of whether the warnings warned; campaign and rule design informed by
descriptive failure pathways.

**Not intended, and not implemented.** Automatic account termination, automatic B-booking,
trading against the customer, leverage changes, sanctions, or any determination that a breach
occurred. Sentinel is not a compliance system and its identity review is not a compliance
finding.

---

## Related research — an honest negative result

A directional fade strategy was investigated and **rejected**, twice:

* The locked P4 gate **failed** its confirmatory one-look test: −5.84/lot, 95% CI
  [−15.46, +4.30], p = 0.2554; positive in 6 of 16 campaigns against a required 11.
* A subsequent direction-aware sprint pre-registered exactly two candidates. Both were
  **rejected** on development walk-forward data: F1 +0.13/lot (Holm p 0.9860), F2 −12.91/lot
  (Holm p 0.7170). Neither beat the already-failed P4 gate.

Fade is **not** an active strategy in this product. It appears only as a negative result.
