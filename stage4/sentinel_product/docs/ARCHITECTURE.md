# Architecture

## The shape of it

```
                      ┌──────────────────────────────────────────┐
  User Trades  ─────► │  sentinel_desk/engine.py                 │
  (one campaign)      │                                          │
  M1 XAUUSD    ─────► │   load → features → verify → score →     │ ──► SentinelResult
  (market bars)       │   bands → transitions → review →         │
                      │   pathways → cohorts → evaluation        │
  User Data    ─ ─ ─► │   (identity review only, optional)       │
  (optional)          └──────────────────────────────────────────┘
                                   ▲        ▲        ▲
                                   │        │        │
                            dashboard.py  score_    Python
                            (Streamlit)  campaign.py  API
```

**One engine, three front ends.** The dashboard, the CLI and the Python API all call
`sentinel_desk.score_campaign`. None of them computes a model number of its own — a test
scans the dashboard source and asserts it contains no scoring arithmetic, and another test
asserts the API and CLI produce byte-identical scores.

## The frozen artefact

Scoring is delegated to the Stage 4 innovation model, unchanged:

* artefact — `stage4/innovation/sentinel/sentinel_model_v1_1.json`
* scorer — the innovation scorer module, imported, never reimplemented

`verify_model()` runs **before every scoring run** and re-hashes both. Four hashes must match
the values pinned in `engine.py`:

| pinned constant | what it covers |
|---|---|
| `VALIDATED_MODEL_SHA` | the model block inside the artefact |
| `VALIDATED_ARTIFACT_SHA` | the artefact's declared self-hash |
| `VALIDATED_ARTEFACT_FILE_SHA` | the artefact file's bytes |
| `VALIDATED_SCORER_FILE_SHA` | the scorer source file's bytes |

Any mismatch raises `SentinelProductError` **before a single score is produced**. There is no
partial-result path.

## Pipeline, in order

1. **Load** — `load_campaign_trades` refuses a file whose schema it does not understand,
   whose timestamps do not parse, whose `side` values are unrecognised, or that contains more
   than one campaign. Fail-closed, never fail-quiet.
2. **`as_of` cutoff (live shadow) — the outcome firewall.** Two things happen, in order:

   * trades opened after the cutoff are dropped, so no future trade can influence a past
     score; and
   * **every outcome field is nulled on any trade that had not CLOSED by the cutoff** —
     `closeDateTime`, `netProfit`, `profit`, `reverseProfit`, `closePrice`, `durationSec`,
     `commission`, `swap` (`mask_future_outcomes`).

   The second step is the one that matters, and it was missing until release 1.1.1. Dropping
   trades by *open* time is not enough: a trade opened at 11:40 and closed at 13:10 is
   legitimately in the replay at a 12:00 cutoff, but its eventual profit is not. Leaving that
   value on the panel let the review, pathway, cohort and evaluation layers read the future.

   Nulling it means nothing downstream *can* read it, whether or not it remembers to check
   what mode it is in. The replay order and per-account sequence are then recomputed
   (`order_panel`), because `closeDateTime` breaks ties between trades opened in the same
   instant — otherwise a trade's position in the replay would depend on when it eventually
   closed.

   Outcome-derived results are then reported as **NOT AVAILABLE UNTIL CAMPAIGN CLOSE**:
   `breach_proxy_hit` and `flagged_before_proxy` are `pd.NA` rather than `False`,
   `breach_proxy_time` and `lowest_realised_equity` are null, `trades_of_warning` is NaN,
   pathway and cohort proxy rates are NaN, and the evaluation dict carries a status and no
   metrics. "Not yet known" is never rendered as "did not happen".
3. **Features** — 18 frozen features, built on two deliberately different history clocks:
   * `prior_lot_mean` runs on the **open** clock (what you could see when the trade opened);
   * `prior_loss` and the stop counters run on the **close** clock (only *resolved* history).
   Trades with equal timestamps are excluded from each other's history, not included.
4. **Market anchoring** — the frozen `market.attach` joins the newest bar with
   `t_bar < t_trade` (strictly earlier), **not** `t_bar + 1min <= t_trade`. It can therefore
   attach the final OHLC values of the candle *containing* the trade when the trade opens after
   that candle's timestamp but before the minute closes. The affected frozen features are
   `mkt_vol_30m` and `mkt_bar_age_min`; their frozen coefficients are small, but **the effect
   on the validated PR-AUC has not been quantified**. Before operational shadow use, C22
   should either provide only **fully closed candles** at each scoring instant, or the
   integration should enforce a **completed-candle cutoff**, followed by appropriate
   revalidation. This is a known live-time timing limitation, recorded in full in
   `docs/MODEL_CARD.md` and `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md`.
5. **Boundary guard** — `assert_no_banned_at_boundary` refuses on the **presence** of any
   banned column in the feature frame, not on its use. Outcome fields (`profit`, `netProfit`,
   `reverseProfit`, `closePrice`, `closeDateTime`, `durationSec`, `slPrice`, `tpPrice`,
   `commission`, `swap`), identity fields and compliance fields all fail this check.
6. **Score** — the frozen scorer, used directly. The model is a regularised logistic
   regression with `class_weight=balanced`, and its output is taken as it comes: **no
   calibration layer is applied to a Sentinel score**, which is precisely why the score is a
   ranking rather than a probability and why the bands are quantile-defined.

   The frozen Platt mapping that appears in the Stage 4 evidence belongs to the **corrected
   hand-score baseline**, not to Sentinel. It was fitted on training campaigns only and
   exists so the hand score could be compared with Sentinel on a like-for-like probability
   and Brier footing. It is not part of this scoring path, and nothing in this product
   refits anything, ever.
7. **Bands** — fixed thresholds from the development quantiles. They do not move.
8. **Abstention** — `n_prior_closed_campaign == 0` produces ABSTAIN, which is ranked below
   Green and is never treated as safe.
9. **Transitions** — an alert is an *upward crossing* into Red or Critical, deduplicated per
   account. Repeated Critical rows are one alert.
10. **Explanations** — each driver is standardised feature value × frozen coefficient. They
    sum with the intercept to the model logit, and a guard asserts the reconciliation to
    within a tolerance recorded in the audit record.
11. **Review, pathways, cohorts, evaluation** — the post-campaign layer. These read outcomes
    and therefore run *after* scoring is complete; a test asserts scores are identical whether
    or not they are computed. In live mode they run against the masked panel and withhold
    every outcome-dependent value.

## Cohort identity — returning vs first appearance

C22 confirmed two facts that decide the design. `account_id` is simply the renamed `account`
— one field, two spellings. And **account IDs are randomly reassigned each campaign**.

The second is the important one: an account ID cannot carry identity across campaigns, so the
only honest cross-campaign link is the **normalised email address**. It also means one
current-campaign User Data file cannot establish that anybody appeared before — there is no
earlier campaign in it to have appeared in.

`resolve_participant_cohorts` therefore takes an optional `user_data_history`: a directory, or
a list of User Data files, from campaigns **strictly earlier** than the one being scored. It
infers each file's campaign from its name and refuses a file it cannot attribute, the same
campaign supplied twice, or any file from the current or a later campaign. The current
campaign's own User Data is validated against the trades file's campaign before it is used at
all.

Emails are read locally, normalised, hashed with a **salt generated fresh for the call**, and
used only for a set-membership test. The function returns nothing but `{account_id: label}`
keyed by the *current* campaign's own account ids — no address, and no hash that could be
matched against another run. Without history the cohort is reported **unavailable**, never
guessed.

None of this can affect a score: identity enters after scoring is complete, and a test asserts
that scores, bands, drivers, context flags and transitions are bit-identical with and without
every identity file.

## The outcome firewall

The realised-equity proxy is an **outcome**. It is computed only so a post-campaign review can
say what eventually happened. It never touches the feature path. Two separate tests protect
this: one asserts the banned-field guard fires on presence, and one asserts scores are
bit-identical with the outcome layer switched off.

## Identity review

A separate, optional path. It reads the User Data file only when one is supplied, uses a
salted person ID, never materialises IP, device or telegram columns, and never writes a raw
email address. Its output is labelled **Identity review flag — pending C22 policy
interpretation**. It cannot change a score, a band, or a validation metric, and a test asserts
that.

## Determinism and locality

No network call exists anywhere in the application; a test greps for one. No randomness is
introduced at scoring time. The same inputs produce the same outputs, and the audit record
carries the input file hashes, the model hashes, the feature order, the band thresholds and
the explanation reconciliation error so any result can be reproduced and checked.
