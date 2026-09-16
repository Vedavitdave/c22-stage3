# Output data dictionary

`score_campaign()` returns a `SentinelResult` with ten members. Every table is a pandas
DataFrame; `summary`, `audit`, `health` and `evaluation` are dicts.

```python
r = score_campaign(trades_path=..., market_path=..., as_of=None, user_data_path=None)
r.events r.queue r.summary r.audit r.health r.identity_review r.review r.pathways r.cohorts r.evaluation
```

---

## `events` — one row per trade

The full trade-level history. 21 columns.

| column | meaning |
|---|---|
| `campaign` | campaign number parsed from the file |
| `accountId` | account identifier. **Never a model feature** |
| `trade_seq` | 1-based trade index within the account-campaign |
| `openDateTime` | the decision clock for this row |
| `amount` | position size, lots |
| `side` | `BUY` / `SELL` |
| `risk_score` | **a RANKING, not a probability.** Higher = higher ranked breach risk |
| `risk_band` | `Green` / `Amber` / `Red` / `Critical` / `ABSTAIN` |
| `scored` | `False` when the abstention rule fired |
| `coverage_flag` | why this row was or was not scored |
| `model_drivers_up` | top features pushing the score **up**, with their signed contributions |
| `model_drivers_down` | top features pushing the score **down** |
| `context_flags` | human-readable behavioural conditions — see below |
| `n_prior_closed_campaign` | resolved prior trades in this campaign (drives abstention) |
| `drawdown_used_frac` | share of the drawdown allowance consumed (proxy) |
| `size_ratio` | this trade's size vs the account's own prior average |
| `risk_change_since_previous_trade` | signed score change |
| `previous_risk_band` | the band at the previous trade |
| `new_alert_transition` | `True` on an **upward crossing** into Red or Critical |
| `alert_reason` | `"newly entered or escalated within Red/Critical"` when alerting |
| `recommended_action` | the review note for the band (see `REVIEW_NOTES`) |

### `model_drivers_*` vs `context_flags` — different things

* **Model drivers** are the arithmetic: standardised feature value × frozen coefficient. They
  sum with the intercept to the model logit, and a guard asserts that reconciliation.
* **Context flags** describe the *trader*, not the score: `came off a loss`,
  `sized up 1.8x vs own average`, `in drawdown`, `72% of allowance used`,
  `rarely sets a stop`, `4 losses in a row`.

A context flag can be true while contributing almost nothing to *this row's* score. Sentinel
never presents one as the other.

---

## `queue` — one current row per account

The same 21 columns as `events`, filtered to each account's **latest** row and sorted Critical
first, then Red, then largest score increase. This is the live shadow view. Trade-level
history is kept separately so a long run in Critical does not flood the queue.

---

## `review` — one row per account (post-campaign)

| column | meaning |
|---|---|
| `campaign`, `accountId` | keys |
| `trades` | trades in the account-campaign |
| `peak_band`, `final_band` | highest band reached; band at the last trade |
| `peak_score`, `final_score` | the corresponding ranking scores |
| `first_high_risk_time` | first entry into Red or Critical. `NaT` = never alerted |
| `first_critical_time` | first entry into Critical |
| `trades_of_warning` | trades between the first high-risk alert and the proxy event |
| `principal_drivers` | the account's dominant model drivers |
| `context_flags` | behavioural conditions at the high-risk moment |
| `max_drawdown_used_frac` | peak share of the allowance consumed |
| `scored_trades`, `abstained_trades` | coverage within the account |
| `breach_proxy_hit` | **outcome.** Realised equity fell below $4,800 after a trade opened |
| `breach_proxy_time` | when |
| `flagged_before_proxy` | `True` only when the alert came **strictly before** the proxy |
| `lowest_realised_equity` | the trough |

**`breach_proxy_hit` is a proxy, not C22's official breach event.** It is an outcome and never
a model input.

---

## `evaluation` — mode 2, counted in accounts

| key | meaning |
|---|---|
| `accounts` | accounts reviewed |
| `accounts_alerted` | accounts that ever reached Red or Critical |
| `accounts_hitting_proxy` | accounts that hit the realised-equity proxy |
| `warned_before_proxy` | alerted **strictly before** the proxy — the number that matters |
| `warning_coverage` | `warned_before_proxy / accounts_hitting_proxy` |
| `late_alerts` | hit the proxy, alerted, but not in time |
| `late_alert_rate` | `late_alerts / accounts_alerted` |
| `false_alert_accounts` | alerted, never hit the proxy |
| `false_alerts_per_proxy_caught` | the cost of a warning |
| `median_trades_of_warning` | lead time, in trades |
| `alert_rate` | `accounts_alerted / accounts` |
| `basis` | `"realised-equity PROXY, not C22's official automatic breach record"` |

Empty dict `{}` when there is nothing to review. Every account falls into exactly one of:
warned before proxy · alerted late · alerted, no proxy hit · proxy hit, never alerted · quiet,
no proxy hit. A test asserts that partition covers every account.

---

## `pathways` — descriptive, not causal

Declared behavioural conditions evaluated at each account's **first** Red/Critical trade,
singly and in pairs.

| column | meaning |
|---|---|
| `pathway` | e.g. `sizing escalation (>1.3x) + weak stop-loss habit` |
| `accounts` | how many high-risk accounts matched |
| `share_of_high_risk` | share of high-risk accounts |
| `breach_proxy_rate` | proxy rate within that group |

The five declared conditions: `drawdown consumed` (>50% of allowance), `loss streak (3+)`,
`sizing escalation (>1.3x)`, `weak stop-loss habit` (`p_sl` < 0.25), `already in drawdown`.
These are fixed in code, not discovered from the campaign in front of you.

---

## `cohorts` — predeclared only

| column | meaning |
|---|---|
| `cohort` | returning participant / first appearance / band / coverage cohort |
| `accounts` | size |
| `breach_proxy_rate` | proxy rate |
| `median_peak_score` | median peak ranking score |
| `median_trades_of_warning` | median lead time |
| `basis` | what the cohort was defined from |

The returning-vs-first-appearance split needs User Data. No cohort is invented from the data
in front of us — that is how a subgroup search starts.

---

## `summary`, `health`, `audit`

* **`summary`** — campaign, `as_of`, input time range, trades processed, accounts, scoring
  coverage, accounts by current band, currently Red / Critical / abstained, new alert
  transitions, unique alerted accounts, the observed band mix against the development
  reference, identity review flag count, and `mode`
  (`"live shadow (campaign in progress)"` or `"post-campaign evaluation (full file)"`).
* **`health`** — `ok`, `mismatches`, the four hashes, `model_version`, `product_version`,
  `n_features` (18), `band_thresholds`, `abstention_rule`, `guards`
  (`model_integrity`, `feature_order`, `banned_fields_at_boundary`,
  `explanation_reconciliation`), `scored_share`, `band_mix_vs_development`,
  `feature_missingness`.
* **`audit`** — run start/finish UTC, input file paths and the trades file SHA-256, `as_of`,
  all model and scorer hashes, the explanation reconciliation max error, the feature order,
  the band thresholds, the abstention rule, the target definition, the score meaning, and
  `local_processing` / `network_calls` declarations.

---

## `identity_review` — separate from the model

Present only when User Data is supplied. Carries a salted person ID, never a raw email, and
the fixed wording **"Identity review flag — pending C22 policy interpretation."** It cannot
change a score, a band, or a validation metric, and a test asserts that. It is not a confirmed
compliance breach and makes no claim about accounts being held simultaneously.

---

## Exported CSVs

The dashboard exports the queue and the review table exactly as shown, with the column
renames visible on screen (e.g. `risk_score` → `ranking score (not a probability)`). A test
asserts the exported CSV reconciles with the in-memory table to 1e-12.

**Write real exports outside the repository.** Account-keyed outputs are never committed.
