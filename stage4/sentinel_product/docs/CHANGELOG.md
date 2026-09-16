# Changelog

All versions are of the **product**. The underlying risk model has not changed since it was
frozen and is pinned by four SHA-256 hashes.

---

## 1.1.1 — 16 September 2026 — product-correctness pass

A focused correctness pass. **No retraining, refitting, recalibration or retuning.** The model
coefficients, features, bands, thresholds, hashes, validated statistics and the Campaigns
67–82 one-look results are all untouched, and a regression test asserts that every change
below leaves the scores bit-identical.

(The artefact's own `product_version` field stays `sentinel-risk-product-1.1.0`, because it is
verified against the frozen artefact. The product's release number now travels separately as
`PRODUCT_RELEASE`.)

### Fixed — live mode could report outcomes that had not happened yet

`score_campaign(..., as_of=...)` dropped trades **opened** after the cutoff but left the
eventual `closeDateTime`, `netProfit`, `closePrice` and `durationSec` of already-open trades
sitting on the panel. The review, failure-pathway, cohort and evaluation layers read them. A
live-mode result could therefore report a breach proxy, a realised-equity trough, a warning
lead time or a whole evaluation scorecard built from information that did not exist at the
cutoff.

The fix is structural rather than conditional. `mask_future_outcomes` nulls every outcome
field on any trade not closed by the cutoff, before any outcome layer runs, and `order_panel`
then recomputes the replay order — because `closeDateTime` breaks ties between trades opened
in the same instant, a detail that would otherwise have let a future close time decide a
trade's position in the sequence. Nothing downstream *can* see the future, whether or not it
checks the mode.

On top of that, every outcome-dependent value reports `NOT AVAILABLE UNTIL CAMPAIGN CLOSE`:
`breach_proxy_hit` and `flagged_before_proxy` are `pd.NA` rather than `False`,
`breach_proxy_time` and `lowest_realised_equity` are null, `trades_of_warning` is NaN, pathway
and cohort proxy rates are NaN, and `evaluation` carries a status and no metrics. **Withheld,
never zeroed.**

Added `trades_since_first_high_risk` — the outcome-free count that *is* knowable live — and
`outcome_status` on every review row.

### Fixed — returning vs first appearance was advertised but not implemented

`cohort_comparison()` took `user_data_path` and never used it, and one current-campaign file
cannot establish a prior appearance in any case.

Added `user_data_history` (a directory or a list of files) to the Python API, the CLI
(`--user-data-history`) and the dashboard. Each file's campaign is inferred and validated;
files from the current or a later campaign, duplicate campaigns, unattributable files and
missing paths are all refused by name. Participants are linked **only** by normalised email,
because C22 confirmed account IDs are randomly reassigned each campaign. Both the `account`
and `account_id` spellings are accepted. Emails are hashed with a salt generated fresh per
call and never returned; the only thing that leaves the cohort layer is
`{account_id: label}`. Without history the cohort is reported unavailable, not guessed.

The current campaign's User Data file is now validated against the trades file's campaign
before it is used at all — for the identity review as well as for cohorts.

### Fixed — the Platt mapping belongs to the hand-score baseline, not to Sentinel

Sentinel is a regularised logistic regression with `class_weight=balanced`, used directly with
**no calibration layer** — which is exactly why its output is a ranking and its bands are
quantile-defined. The frozen Platt mapping belongs to the **corrected hand-score baseline**,
Platt-scaled on training campaigns only so the hand score could be compared with Sentinel on a
like-for-like probability and Brier footing. Corrected in the model card, the architecture
document and the final-report section, with a test that scans every product text.

A wording correction only: no score, ranking, band or validated result changes.

### Fixed — null outcomes on an open trade

`realised_equity_proxy_outcome` summed `netProfit` with pandas' default NaN-skipping, which
quietly treated an unclosed trade as a closed one worth zero. It now uses resolved trades only
and reports `unresolved_trades` per account. The input contract states explicitly that the
outcome columns must be **present** but may be **null**, that a null means "not yet known",
and that a null `openDateTime` remains fatal.

### Tests

134, up from 89. New: `tests/test_live_mode_contract.py` (17) and
`tests/test_cohort_identity.py` (18), plus dashboard coverage of live mode and the
hand-score-baseline wording scanners. The central one is a twin-file experiment: two synthetic campaigns identical
in everything resolved by the cutoff and opposite in everything after it, asserted to produce
byte-identical live results across every returned frame, the summary, the audit and the health
record — with a companion test proving the twins really do diverge once the campaign closes,
so the first test cannot pass vacuously.

---

## sentinel-risk-product-1.1.0 — 16 September 2026

**Reframed from a post-campaign analytics tool to pre-breach early warning with two modes.**

C22's existing system detects a breach when it occurs; the trade information Sentinel needs is
available during the campaign. The product now leads with that.

### Added
* **Two modes over one frozen model.** Live shadow (campaign in progress, `as_of` cutoff) and
  post-campaign evaluation (closed campaign, full file). `summary["mode"]` declares which.
* **`evaluate_warnings()`** — warning coverage, late alerts, false alerts per proxy caught,
  median trades of warning and alert rate, all counted in **accounts**.
* **`SentinelResult.evaluation`** and a seventh dashboard tab structure:
  Live Shadow Queue · Account Risk Journey · Campaign Evaluation · Failure Pathways ·
  Cohort Comparison · Model Health & Evidence · Pilot & Intervention Framework.
* **`INTERVENTION_OPTIONS`** — six pilot-only options, each labelled unproven, none
  implemented.
* **`ROLLOUT`** — shadow first, intervention last, contingent on the preceding steps.
* Documentation set: architecture, input data contract, output data dictionary, model card,
  business user guide, technical integration guide, shadow pilot, limitations and responsible
  use, changelog, submission manifest.
* Tests: 87 in total (59 engine and safeguard tests, 28 dashboard tab tests), including mode
  equivalence, the evaluation partition, and both modes rendered headlessly.

### Fixed
* `ROLLOUT` and `INTERVENTION_OPTIONS` were used by the dashboard without being imported — the
  seventh tab raised `NameError` at render. Caught by the tab tests, not by inspection.
* Sidebar widgets now carry stable keys. Without them, changing mode changed the run button's
  label and therefore its widget identity, so a click registered against the old widget and
  the run silently did not fire.

### Unchanged, deliberately
The model, its coefficients, the band thresholds, the abstention rule, the target definition
and every validation number. The one-look result for Campaigns 67–82 is immutable and is not
recomputed by this product.

---

## sentinel-risk-product-1.0.0 — 15 September 2026

First product build on the frozen model, following the authorised Campaigns 67–82 one-look
evaluation.

* Shared engine (`sentinel_desk/engine.py`) behind a Python API, a CLI and a Streamlit
  dashboard — no front end computes a model number of its own.
* Hash verification of the artefact and scorer before every scoring run.
* Alert transitions deduplicated to the upward crossing into Red or Critical.
* Model contributions that reconcile to the logit, kept separate from behavioural context
  flags.
* Account review, failure pathways and predeclared cohorts.
* Optional identity review, labelled pending C22 policy interpretation, unable to affect any
  score.
* Synthetic demonstration campaign with `SYNTH-` identifiers and RFC 2606 domains.
* Fail-closed input handling: schema, timestamp, `side` and campaign-ambiguity refusals
  produce no partial scores.

---

## Model history (not product history)

* **sentinel-risk-model-1.0.0** — frozen on development Campaigns 33–66; validated once on
  Campaigns 67–82 under a pre-registered protocol, seal now spent. Not refitted since.
* **Directional fade research** — the locked P4 gate failed its confirmatory one-look test, and
  a subsequent direction-aware sprint rejected both pre-registered candidates on development
  data. Fade is not an active strategy in this product.
