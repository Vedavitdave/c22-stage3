# C22 Stage 4 — Innovation Sprint Plan

**Status: LOCKED before any model was fitted or evaluated.**
**Branch:** `stage4-innovation-sprint`, from `0251f76658c8e8134e37b6e86afb0de63e83b0d6`.
**Owner:** Vedavit Amit Dave (Solo 7). **Date:** 11 September 2026.
**Campaigns 67–82: SEALED.** Not opened, not read, not counted, not used, in any form.

> Protocol `spec/C22_Stage4_Protocol_LOCKED_v1.3.md` is untouched and remains the
> governing fallback. This sprint cannot modify, supersede or unlock it. If nothing here
> clears the promotion bar, v1.3 is what we submit, and that is a legitimate outcome —
> arguably the most likely one.

---

## 0. The question

Can we build something materially stronger than locked v1.3 **before** spending the single
fresh-data test on campaigns 67–82? Three families, bounded search, one honest answer.

This document exists so that the answer cannot be reverse-engineered from the results. Every
target, feature, boundary, grid, metric and promotion rule below is fixed now, while the
numbers do not yet exist.

---

## 1. Data boundary, enforced at file level

| | |
|---|---|
| trades | `User Trades` campaigns **33–66 only**, via `s4loader.load_development`, which resolves campaign→file and applies the seal **before opening any file** |
| user data | `User Data` campaigns **33–66 only**, subject to §3 |
| market | `M1 XAUUSD` rows at times relevant to campaigns 33–66 only |
| prior work | Stage 1–4 development evidence, all of it already on this branch's parent |

**Forbidden, absolutely:** any campaign 67–82 trade outcome, profit, size, timestamp,
feature, subgroup, coverage or prediction; any campaign 67–82 User Data content; running
`run_holdout.py`; changing `STAGE4_HOLDOUT_AUTHORIZED`; reading current-trade close-time
fields as predictors; using the saved 67–82 metadata counts to make any model choice.

Every sprint script asserts `max(campaign) == 66` after loading and prints it. A test asserts
that a loader pointed at the shared folder still cannot reach 67.

---

## 2. The three families, and the exact number of fits

**Hard cap: 12 fitted configurations across the whole sprint.** Allocation below. Unused
slots are **not** reallocated to more searching — an unused slot stays unused. Every
configuration is written into the trials log when it is run, including the ones that fail.

| family | cap | what is fitted |
|---|---|---|
| **A** interpretable breach-risk model | 4 | regularised logistic / discrete-time hazard on the declared realised-equity breach proxy |
| **B** trader archetypes | 3 | one unsupervised segmentation, K = 4 primary plus two stability comparators |
| **C** combined fade prioritisation | 5 | regularised linear model ranking fade candidates inside the loss state |

No fourth family. No post-result feature invention. No manual threshold hunting outside the
declared grids. No notebook experiment that does not appear in the trials log.

---

## 3. User Data admissibility — the rule, fixed before the audit's conclusions are acted on

The full audit is `C22_Stage4_UserData_Admissibility_Audit.md`. The **rule** governing it is
fixed here:

1. A field may be used only if it is **provably known before the current trade opens**.
2. **Ambiguous fields are excluded, not guessed.** If the file cannot be shown to be a
   point-in-time snapshot as of the campaign, every field in it that could have been updated
   later is banned from modelling.
3. The audit classifies fields on **timing only**. It must not compute any association
   between a User Data field and any outcome — doing so would let the outcome choose the
   allowlist, which is the thing this document exists to prevent.
4. No raw account identifier, email address or IP address is displayed, written to any
   artefact, or committed. Identifiers are hashed on read.
5. If User Data cannot be joined without future leakage, it is excluded and the sprint
   continues on trade history alone. That is an acceptable outcome, not a failure.

---

## 4. Feature allowlist — exhaustive

Anything not on this list is not a predictor. This is strict on **presence**, enforced by the
same fail-closed allow-list assertion the locked pipeline uses.

**Same-campaign entry-time state** (`features.build_entry_features`, two clocks, strict `<`):

`size_ratio`, `log_size_ratio` = log(size_ratio), `prior_loss`, `prior_loss_streak`,
`trade_number`, `n_prior_open_campaign`, `n_prior_closed_campaign`, `equity_at_open`,
`in_drawdown`, `drawdown_used_frac` = (5000 − equity_at_open) / 200, `history_eligible`

**Historical habit geometry from already-closed trades** (Stage 3 `model.predict_all`,
close-clock strict, **cohort constants re-fitted inside each training window**):

`p_sl`, `p_tp`, `ell_hat_sl`, `ell_hat_tp`, `n_prior_stops_campaign`, `geometry_source`

**Strictly pre-entry market state** (`market.attach`, bar strictly before the open):

`mkt_vol_30m`, `mkt_bar_age_min`, `mkt_vol_30m_pctile` (percentile cut fitted on training
campaigns only)

**Admissible User Data:** whatever §3 and the audit permit — provisionally **none**.

**Model outputs used as inputs:** `breach_risk_oos` (Model A, out-of-sample only),
`archetype` (Model B, assigned from a prior-campaign fit only).

### Banned as predictors, without exception

`closePrice`, `closeDateTime`, `durationSec`, `profit`, `netProfit`, `commission`, `swap`,
`reverseProfit`, `slPrice`, `tpPrice`, `pl_per_lot` **of the current trade**; raw `ACCOUNT`,
`EMAIL`, `IP ADDRESS`; `n_prior_stops_account` and every other **cross-campaign** account
aggregate (see §4a); anything derived from campaigns > 66.

The breach proxy and `reverseProfit` are **labels only**. A label never enters a predictor.

### 4a. Why cross-campaign account aggregates are banned

The audit found that an `accountId` does not identify the same person across campaigns: 488
of 501 account ids in the development User Data carry a **different email address in every
campaign they appear in**. Within a campaign an account is one trader; across campaigns it is
a reused slot. Any feature that pools an account's behaviour across campaigns therefore mixes
different people, which is not future leakage but is identity contamination, and it would
make an archetype a fiction. Every historical feature in this sprint is **within-campaign**
or fitted at cohort level. `n_prior_stops_account` is banned for this reason alone.

This finding is reported to C22 and is **not** used to alter locked v1.3.

---

## 5. Training and walk-forward boundaries

- **Outer validation is expanding and by campaign, never a random row split.** For campaign
  *c*, train on campaigns **strictly less than** *c*, predict *c*, keep the prediction.
- **Minimum training window: 5 campaigns.** Campaigns 33–37 are therefore not scored. The
  scoreable set is **campaigns 38–66, 29 campaigns**. They are excluded, not silently dropped,
  and the count is reported.
- **All preprocessing is fitted inside the training window only**: imputation values,
  standardisation, quantile cuts, the Stage 3 cohort geometry constants, the market
  volatility percentile cut, the archetype scaler and cluster centres, and any coverage
  calibration.
- Hyperparameter selection, where a grid exists, uses an **inner** expanding split over the
  training campaigns only. The outer campaign's rows are never seen during selection.
- Grouping: within a campaign, `accountId` is the person, so account grouping is respected
  inside a fold. Across campaigns it is not (§4a), and no fold spans a person.
- `reverseProfit` never enters Model A or Model B at any point.

---

## 6. Model A — interpretable breach-risk model

**Target:** the already-declared realised-equity breach proxy,
`breach_score.breach_proxy_label` — does this account-campaign fall below $4,800 realised
equity *after* the current trade opens. It is a **proxy**, not the platform's breach event,
for the three reasons written in that function, and every number carries that label.

**Form:** regularised logistic regression (the discrete-time hazard reading of the same model,
one row per trade with `trade_number` carried as a covariate). No tree ensembles, no boosting:
the deliverable must be explainable to a risk desk, and coefficients are the explanation.

**Declared grid — 4 fits, the whole search:**

| id | form | penalty | strength | features |
|---|---|---|---|---|
| A1 | logistic | L2 | C = 1.0 | core: state + habit + market |
| A2 | logistic | L2 | C = 0.1 | core |
| A3 | logistic | L1 | C = 0.1 | core (sparsity, for a smaller desk-runnable model) |
| A4 | logistic | L2 | C = 1.0 | core + `trade_number` spline (explicit discrete-time hazard) |

Class weighting: `balanced`, declared now, not tuned. Optimisation target is **risk
discrimination and calibration, never fade profit**.

**Comparison:** the existing hand-built declared-weights score
(`prototype/breach_score.py`), scored on **identical walk-forward rows**, both restricted to
rows where the hand score does not abstain, so the comparison is like-for-like.

**Metrics:** PR-AUC, ROC-AUC, Brier, top-risk-band lift, coverage and abstention rate,
risk-band monotonicity (Spearman of band index against realised proxy rate), campaign
stability (per-campaign PR-AUC, its spread and its minimum), calibration plot **labelled
against the proxy, not the real breach event**. Explanation by coefficients and permutation
importance. No SHAP.

**Promotion (risk model only):** a trained model may replace the hand score only if it
improves **both** walk-forward PR-AUC **and** Brier score, retains useful alert coverage,
produces a monotone risk ordering, and stays operationally explainable.

---

## 7. Model B — trader archetypes

**Unit:** one row per (account, campaign) — the identity that §4a shows is real.

**Features (behaviour observable before the campaign being scored):** typical position size
and its variability, escalation frequency after a loss, loss-streak behaviour, drawdown
behaviour, stop/target habits, holding-time habits from completed historical trades, trading
frequency, and response to volatility — each computed from **already-completed trades in
campaigns strictly earlier than the scored campaign**, at cohort level where an account has
no usable history.

**Method:** standardise on the training window, then K-means with a fixed seed.
**K = 4 is the primary**, declared now. K = 3 and K = 5 are fitted **only** as the stability
comparators named in §2 and cannot be promoted to primary on the basis of results.

**Stability rule, declared now:** the K = 4 solution is called usable if the mean adjusted
Rand index between consecutive campaigns' assignments is **≥ 0.30** and no cluster holds
**< 5%** or **> 60%** of the population in the median campaign. If it fails, the archetypes
are reported as unusable and Model C runs without them. The rule is not relaxed afterwards.

**Naming:** plain-English names are assigned **after** inspecting input characteristics only —
size, escalation, stop habits, drawdown — and **never** from profitability. A cluster is not
named "profitable" or "fadeable".

**Evaluation:** cluster stability, population share, history coverage, transition frequency
between campaigns, breach-proxy rate by archetype, fade-rule behaviour by archetype
(**explicitly exploratory, no verdict**), and whether archetype membership adds information
beyond the risk score.

`reverseProfit` is not an input to anything in this section, and the number and meaning of
clusters are not selected using it.

---

## 8. Model C — combined fade prioritisation

**Question:** inside the loss-state opportunity, can strictly pre-entry risk and trader-state
information **prioritise better** than the flat 1.3× rule?

**Scope:** candidate rows are trades in the loss state (`prior_loss == 1`) with usable
history — the same opportunity set the locked rule draws from. Ranking happens inside it.

**Target:** `reverseProfit / amount` (per-lot reverse P&L), lot-weighted in evaluation.

**Form:** regularised linear model (Ridge), trained on earlier campaigns only, predicting
expected reverse profit per lot; the prediction is a **ranking score**.

**Declared grid — 5 fits, the whole search:**

| id | predictors |
|---|---|
| C1 | `log_size_ratio`, `prior_loss_streak`, `drawdown_used_frac`, `in_drawdown` |
| C2 | C1 + `breach_risk_oos` (Model A, out-of-sample) |
| C3 | C1 + archetype indicators (Model B, prior-campaign fit) |
| C4 | C1 + `breach_risk_oos` + archetype indicators + habit geometry + pre-entry volatility |
| C5 | one contingency slot, declared unused unless a listed configuration fails to fit |

**The Model A prediction handed to Model C must itself be out-of-sample.** For campaign *c*,
`breach_risk_oos` comes from the Model A fold trained on campaigns < *c*. An in-sample risk
prediction entering Model C is a leak and a test asserts it cannot happen.

**Operational rule:** one selection rule, targeting approximately **10–15% overall coverage**
by a score cut calibrated **inside earlier campaigns only**. The band is **not forced**: if
the model cannot support it, the realised coverage and the resulting MDE are reported as they
come out.

**We do not replace the locked 1.3× rule merely because a point estimate is higher.** §10.

---

## 9. Fixed evaluation method

- Out-of-sample expanding walk-forward predictions on campaigns 38–66 only.
- Campaign order throughout. Never a random row split.
- Account-clustered uncertainty, percentile bootstrap, **B = 2000, seed = 42**, accounts
  resampled whole. A (account, campaign)-clustered sensitivity is reported alongside,
  because §4a says the account is the person only within a campaign.
- Fade economics: **lot-weighted `sum(reverseProfit) / sum(amount)`**. Break-even exactly
  **zero**. Costs are already inside `reverseProfit`.
- Equal-trade-weighted results are reported **descriptively** for comparison with Stage 2/3
  and **cannot drive model selection**.
- Reported for every candidate: campaign-level results, selected trades, accounts, lots,
  coverage, MDE at 80% power, concentration analysis, and a complete trials log.

---

## 10. Promotion criteria — all twelve, or no recommendation

A new fade candidate may be recommended over locked v1.3 only if **every** one holds:

1. Every leakage and temporal test passes.
2. Its predictions are genuinely outer-walk-forward.
3. Coverage is at least **5%**.
4. Its MDE is small enough to detect the effect it claims.
5. Its lot-weighted walk-forward effect is **positive**.
6. The paired account-clustered difference versus v1.3 favours it and its interval does not
   clearly support deterioration.
7. It is positive in at least the Stage 3 campaign proportion, **≈ 9/14 of scoreable
   campaigns** — with 29 scoreable campaigns that is **19 of 29**.
8. Removing the three largest contributing campaigns leaves the result positive.
9. The top two campaigns do not supply **50% or more** of the pooled positive result.
10. The model is explainable and practically runnable by C22.
11. The improvement is **not** created solely by reduced coverage.
12. The trials log contains every attempted configuration, including the failures.

**If no model clears these, the explicit recommendation is to retain v1.3.** A winner is not
manufactured. A near miss is reported as a near miss.

---

## 11. Failure and non-estimable handling

- A configuration that will not fit, or that produces a degenerate solution, is recorded in
  the trials log **as a failure with its error**, and its slot is spent.
- A candidate that selects **nothing** in a campaign contributes that campaign to the
  denominator as non-positive, exactly as locked v1.3 requires. Zero coverage is never a null
  result; it is **NON-ESTIMABLE** and is labelled so.
- A candidate whose coverage falls below 5% fails criterion 3 and is reported, not rescued by
  lowering the threshold.
- If Model B's stability rule fails, archetypes are reported unusable and C3/C4 run without
  them rather than with a segmentation we do not believe.

---

## 12. The rule that outranks the rest

**No campaign 67–82 information may enter this sprint in any form** — not an outcome, not a
count, not a coverage rate, not a file listing used to choose a feature, not a recollection of
the sealed metadata counts. The seal stays closed. This sprint ends with a recommendation and
a commit, and nothing else.
