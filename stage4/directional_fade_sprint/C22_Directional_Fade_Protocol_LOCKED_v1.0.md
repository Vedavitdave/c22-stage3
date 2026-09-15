# C22 Stage 4 — Direction-Aware Selective Fade — LOCKED PROTOCOL v1.0

**Status: LOCKED before any model is fitted. Development-only, exploratory.**

**Scope: campaigns 33–66 ONLY.** Campaigns 67–82 are not opened, read, loaded, copied,
hashed, counted or analysed by this sprint. The completed one-look evaluation is spent and
immutable; **no campaign 67–82 result informs any feature, threshold, model or
interpretation here.** A runtime scope assertion enforces this before any file is opened.

**This sprint cannot produce a confirmed Stage 4 finding.** Campaigns 33–66 have already
been explored; a pass here justifies *freezing a candidate for future validation* and
nothing more. **Sentinel remains the sole validated Stage 4 model regardless of the
outcome.**

---

## 1. Research question

Can strictly pre-entry trader behaviour and strictly pre-entry gold-market context identify
individual trades whose **direction** is wrong by enough that fading them has positive value
after the existing $7/lot cost?

The locked P4 rule used prior loss and size escalation and **failed** its one-look test. It
contained no information about *which way* the trader was pointing. Sentinel predicts
account-level breach risk, not whether this particular long or short will lose. This sprint
addresses that missing directional question.

## 2. Data boundary

**Permitted:** User Trades 33–66; User Data 33–66 for persistent identity and person-level
clustering only; M1 XAUUSD restricted to the range campaigns 33–66 require.

**Forbidden:** campaigns 67–82 in any form; any current-trade outcome; any future market
information; compliance flags as features; email, accountId, person_id, IP, device id or any
identity value as a predictor; current-trade `profit`, `netProfit`, `reverseProfit`,
`closePrice`, `closeDateTime`, `durationSec`, `slPrice`, `tpPrice`; M1 bars not fully
completed before entry.

**Identity.** Trades join User Data on `(campaign, accountId)`. `accountId` is a reused
campaign-specific slot and is **never** persistent across campaigns. The email-derived
pseudonymous `person_id` is used **only** to cluster bootstrap uncertainty. An unmatched
account gets a `(campaign, accountId)` singleton cluster. Raw emails are never written.

## 3. Time and leakage rules

For a trade opening at `t`:

- **Market features use only M1 bars that had FULLY COMPLETED before `t`.** A bar stamped
  `t_bar` covers `[t_bar, t_bar + 1min)`, so the anchor bar is the last one satisfying
  `t_bar + 1min <= t`. **This is deliberately stricter than the audited
  `market.attach`**, which takes the newest bar with `t_bar < t` and would admit the
  in-progress minute containing the trade. The audited function is not modified and not
  redefined; the new directional features simply use the conservative anchor.
- Historical outcome features use only trades with `closeDateTime < t`.
- **Equal timestamps are not earlier**: excluded and counted.
- `prior_loss`, `prior_loss_streak`, `prior_lot_mean`, `size_ratio`, drawdown state and
  prior SL/TP habits are **reused unchanged** from the audited Stage 4 / sprint definitions.
  Nothing is silently redefined.
- Entry-time information: current `amount`, `side`, `openPrice`, `openDateTime`, `campaign`.
- Current-trade stop or target geometry is forbidden; only prior-trade habits are used.

## 4. Target and economic estimand

- Modelling target: `fade_value_per_lot = reverseProfit / amount`.
- Economic evaluation (primary): **lot-weighted** `sum(reverseProfit) / sum(amount)`.
- Equal-trade-weighted reported for comparison, never substituted for the primary.
- `reverseProfit` already includes the full $7/lot cost. **No cost is added again.**
- Break-even is exactly **$0/lot**.

## 5. Frozen feature family

Closed before results. No feature may be added afterwards.

**Market-direction (strictly pre-entry, completed bars only)**

| feature | definition |
|---|---|
| `side_sign` | +1 BUY, −1 SELL, audited against the raw `side` values |
| `ret_1m`, `ret_5m`, `ret_15m`, `ret_30m` | log return of completed-bar Close over the window |
| `side_ret_5m`, `side_ret_15m`, `side_ret_30m` | `side_sign × ret_*` |
| `vol_5m`, `vol_30m` | realised sd of 1-minute log returns over the window |
| `extension_15m` | `side_ret_15m / (vol_30m + 1e-6)`, fixed guard |
| `hour_sin`, `hour_cos` | hour-of-day as sine and cosine |

A **positive** side-aligned return means the trader is following the recent move; negative
means trading against it.

**Behavioural (audited definitions, reused)**

`prior_loss`, `prior_loss_streak`, `log_size_ratio`, `prior_loss_x_log_size_ratio`,
`drawdown_used_frac`, `in_drawdown`, `trade_number`, `mins_since_prev_close`, `p_sl`,
`p_tp`, `ell_hat_sl`, `ell_hat_tp`, `n_prior_closed_campaign`, `n_prior_stops_campaign`.

**No trader archetype and no persistent identity variable is a feature.**

## 6. Exactly two models — the family is closed

No contingency model, alternative threshold or extra configuration may be introduced after
results are visible.

**F1 — Directional Linear.** `HuberRegressor(epsilon=1.35, alpha=1.0, max_iter=1000)` on the
frozen family. Preprocessing fitted on training campaigns only: median imputation, then
standardisation. `amount` is the sample weight so training matches the lot-weighted business
estimand.

**F2 — Directional Nonlinear + Sentinel.**
`GradientBoostingRegressor(loss="huber", n_estimators=100, learning_rate=0.05, max_depth=2,
min_samples_leaf=100, random_state=42)`. Receives the frozen family plus:

- `sentinel_oos` — the strictly out-of-sample walk-forward Sentinel/SPR-A3 score;
- `sent_x_extension` = `sentinel_oos × extension_15m` (predeclared);
- `sent_x_loss_escalation` = `sentinel_oos × prior_loss_x_log_size_ratio` (predeclared).

**F2's scored universe is restricted to rows with an available out-of-sample Sentinel
score.** Abstained rows carry no Sentinel value and F2 never selects them. This is declared
here, before results, rather than imputed after the fact.

**No tuning of either configuration.** Any mechanical compatibility adjustment forced by the
installed library is documented before results are produced.

## 7. Walk-forward design

Expanding campaign walk-forward. **Outer scoring campaigns 43–66.** For each outer campaign
`c`, every preprocessing quantity and both models are fitted on campaigns **strictly less
than `c`**. Trades are never shuffled and never split randomly across campaigns.

**Threshold.** Inner walk-forward predictions are generated within the outer training
campaigns. The action threshold is the **90th percentile of those inner out-of-sample
predicted values**, and the prediction must additionally be **> 0**. That frozen threshold is
applied to campaign `c`. The percentile is never chosen from observed economics, and the
current campaign's outcomes and score distribution never touch its own threshold. If an
early outer fold has too little history to form a valid inner walk-forward threshold, that
fold is marked **unavailable** and reported. No other threshold is improvised.

**Comparators** (they do not expand the candidate family and cannot replace F1 or F2):
fade nothing ($0), fade everything, the locked P4 gate, and the existing SPR-C1 development
candidate.

## 8. Statistical evaluation

Bootstrap clustered by persistent `person_id` across campaigns, `(campaign, accountId)`
singleton clusters for unmatched people. **B = 2,000, seed 42**, null-centred two-sided
p-values, 95% CIs, **Holm correction across exactly F1 and F2**.

Reported per candidate: selected trades; all-trade and history-eligible coverage; people and
campaign-accounts; total lots; lot-weighted $/lot + CI; equal-weighted $/lot + CI; raw and
Holm-adjusted p; MDE at 80% power; per-campaign results including zero-selection campaigns;
positive campaigns; result after removing the three largest contributing campaigns; share of
pooled profit from the two largest campaigns; paired difference from locked P4 with a
person-clustered CI; coefficients or feature importance; selection overlap F1/F2/P4.

## 9. Predeclared promotion rule

A candidate may be called a **"promising exploratory candidate awaiting fresh validation"**
only if **all eleven** hold:

1. Every leakage, scope, identity and determinism test passes.
2. Coverage is between **5% and 15%** of all scored trades.
3. Lot-weighted effect **> $0/lot**.
4. 95% person-clustered CI **excludes zero on the positive side**.
5. **Holm-adjusted p < 0.05** within the two-model family.
6. Observed effect **≥ the estimated 80% MDE**.
7. Positive in at least **ceil(9/14 × estimable campaigns)**.
8. Removing the **three best** contributing campaigns leaves it positive.
9. The best two campaigns contribute **< 50%** of pooled positive economics.
10. The effect is not created solely through extremely low coverage.
11. It is explainable and runnable from information available at trade entry.

The paired comparison with P4 is **supporting evidence only** and may not rescue a candidate
that fails any of the above.

**If neither model passes, that is stated plainly and the sprint stops.** No subgroup search,
no threshold movement, no feature change, no alternative algorithm, no inspection of
favourable tiers.

## 10. Reporting language

**Never:** "validated fade strategy", "proven profitable", "confirmed on unseen data",
"campaigns 67–82 support this model".

**On pass:** *Promising exploratory direction-aware fade candidate on development
walk-forward data, frozen for future validation.*

**On failure:** *No direction-aware fade candidate met the predeclared robustness bar.
Sentinel remains the sole validated Stage 4 model.*

## 11. Preserved prior state, recorded at lock time

| artefact | sha256 |
|---|---|
| one-look `ONELOOK_RESULT.json` | `55d67573b67bbc6b70c6ae24672ffacb45aa28e59c75912642422463318f2432` |
| one-look `ONELOOK_LOG.txt` | `e9196f2baf2f171765e889cada9c1ddb88e7a333034b32a91c9f9e72ab4ab11b` |
| Sentinel artefact `sentinel_model_v1_1.json` | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| locked fade protocol v1.3 | `8863e4d2a9316a73f17c6cde5ced43c31e2b7733fb0110345cffa65a5ea3e9ed` |
| attempt-1 failure record | `900ad38ae6c517c7996dbf610217720302bc550214b7d6967cc32a3053924de1` |

Post-run results commit: `653c01d4c8af9ef3c635df6bbc8920c9cdc16727`. Branch:
`stage4-directional-fade-sprint`. `main` and `stage4-innovation-sprint` are untouched.
