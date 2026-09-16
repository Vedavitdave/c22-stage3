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
2. **`as_of` cutoff (live shadow)** — trades after the cutoff are dropped before anything
   else happens, so no future trade can influence a past score.
3. **Features** — 18 frozen features, built on two deliberately different history clocks:
   * `prior_lot_mean` runs on the **open** clock (what you could see when the trade opened);
   * `prior_loss` and the stop counters run on the **close** clock (only *resolved* history).
   Trades with equal timestamps are excluded from each other's history, not included.
4. **Market anchoring** — completed bars only: a bar qualifies when `t_bar + 1min <= t_trade`.
   The in-progress minute is never visible.
5. **Boundary guard** — `assert_no_banned_at_boundary` refuses on the **presence** of any
   banned column in the feature frame, not on its use. Outcome fields (`profit`, `netProfit`,
   `reverseProfit`, `closePrice`, `closeDateTime`, `durationSec`, `slPrice`, `tpPrice`,
   `commission`, `swap`), identity fields and compliance fields all fail this check.
6. **Score** — the frozen scorer, then the frozen Platt calibration applied algebraically:
   `p = 1 / (1 + exp(-(slope·score + intercept)))`. Nothing is refitted, ever.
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
    or not they are computed.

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
