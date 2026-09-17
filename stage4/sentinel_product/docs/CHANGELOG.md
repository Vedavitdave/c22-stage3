# Changelog

All versions are of the **product**. The underlying risk model has not changed since it was
frozen and is pinned by four SHA-256 hashes.

---

## 1.1.3 — 17 September 2026 — final corrective pass

No code path that produces a score changed. The frozen artefact, scorer, coefficients,
features, bands, thresholds and abstention rule are untouched; the Campaigns 67–82 one-look
result was not recomputed; the canonical score digest is still `a8a2741a…`.

### Disclosed — a known live-time market-bar timing limitation

The docs claimed Sentinel used completed market bars only, with a bar visible to a trade at
time *t* only when `t_bar + 1min <= t`. **That is not what the frozen code does.**
`market.attach` uses `merge_asof(direction="backward", allow_exact_matches=False)`, which
returns the newest bar stamped **strictly earlier** than the trade. A bar stamped 10:31 covers
10:31:00–10:31:59 and closes at 10:32:00, so a trade opening at 10:31:20 is joined to the 10:31
bar — the candle containing it, carrying that candle's final OHLC.

Every statement of the stricter rule has been removed from the report, model card,
architecture, input contract, integration guide, pilot plan, dashboard, demo script and
`START_HERE.md`, and replaced with the actual behaviour and its consequences: the affected
frozen features are `mkt_vol_30m` and `mkt_bar_age_min`; their frozen weights are small but
**the effect on the validated PR-AUC has not been quantified**; before operational shadow use
C22 should either supply only fully closed candles at each scoring instant or the integration
should enforce a completed-candle cutoff, followed by appropriate revalidation. This does not
invalidate the saved one-look result and is not claimed to be immaterial.

The frozen feature construction was **not** altered and `stage4/code/market.py` was **not**
edited — its own docstring states the stricter rule and is inaccurate, and it stays that way
because the module is frozen. `tests/test_market_bar_timing.py` (14 tests) demonstrates the
real behaviour, pins the frozen file's hash, and fails if any reviewer-facing document drifts
back to the unsupported claim.

### Withdrawn — the alert-workload numbers

`band_table["Critical"]["alerts"] = 4,457` counts **Critical trade rows**. It was reported as
"278 Critical alerts per campaign" of review workload, which it is not: it is not deduplicated
alert transitions, unique Critical accounts or review cases. That claim, and any judgement
about whether the volume is manageable, are withdrawn. "0.44 / 0.87 false alerts per breach
caught" is `(1 − rate) / rate` over trade rows — a descriptive band ratio, not an operational
alert cost — and no longer appears in the executive or business argument. The queue's
deduplication to one current row per account remains a tested software feature. **The actual
unique transition-alert volume per campaign was not preserved as a locked aggregate metric and
must be measured during the shadow pilot.**

### Fixed — the packaged launcher had no execute bit

`build_package.py` wrote every ZIP entry `0644`, so `./run_dashboard.sh` — the documented
quick-start command — failed with "permission denied" on a clean extraction. Shell launchers
now ship `0755` and everything else `0644`. The smoke test gained two checks: the launcher is
executable on a clean extraction, and it actually starts the dashboard and is then terminated
cleanly.

### Fixed — the archive was not byte-reproducible after all

`PACKAGE_MANIFEST.md` carried a wall-clock generation timestamp and ships **inside** the
archive, so two builds seconds apart produced two different archives while the builder
advertised the opposite. The manifest now carries the fixed release date. Two consecutive
builds verified identical.

### Corrected — a misstated secondary interpretation of PR-AUC

"0.17 of the distance from an uninformative ranking to a perfect one" conflated an absolute
gap with a normalised one: 0.6039 − 0.4308 = 0.173 absolute, while the normalised fraction is
0.304. The report now states only the absolute form — an improvement of 0.173 above the 0.431
base rate — and the normalised fraction is not promoted to a headline.

---

## 1.1.2 — 16 September 2026 — correctness and reproducibility pass

No retraining, refitting, recalibration or retuning. The frozen artefact, scorer,
coefficients, features, bands, thresholds, abstention rule and the Campaigns 67–82 one-look
results are untouched, and the canonical score digest is unchanged from commit `9cb18ec`.

### Fixed — "first appearance" was claimed from an incomplete history

The cohort resolver labelled anyone absent from whichever historical files happened to be
supplied as `first appearance`. That does not follow. If campaign 40 was missing and the
participant traded in campaign 40, the label was false — and false in the direction that
flatters the product, because the validation evidence attaches 0.5628 PR-AUC to it.

The validated cohort is now defined as the Stage 4 definition always was: against the
**complete** observable history, every campaign from **33** through **C−1**. The resolver
reports expected, supplied and missing campaigns, the history span, duplicates,
current-or-future files and a `history_complete` flag. Only a complete window emits
`returning participant` and `first appearance`. An incomplete one emits
`observed previously in supplied history` and
`history incomplete — prior appearance unknown`, whose `basis` says in words that the
validated 0.6170 / 0.5628 evidence does not apply — and the dashboard withholds that evidence
paragraph entirely rather than printing it beside labels it does not describe. The missing
campaigns are named in the API, the CLI, the dashboard and the exports.

Also fixed: one account ID mapped to two different emails is now refused
(`AMBIGUOUS ACCOUNT IDENTITY`) rather than resolved by row order. Identical duplicate rows are
collapsed and counted.

### Fixed — the dashboard crashed on any Plotly 5.x

`fig.add_vline(x=<pandas Timestamp>, annotation_text=…)` does integer arithmetic on the x
value while placing the annotation, raising `TypeError: Addition/subtraction of integers and
integer-arrays with Timestamp is no longer supported` on Plotly 5.x. That killed the
post-campaign Account Risk Journey tab for any account with a breach-proxy time. It passed in
development only because the installed Plotly happened to be 7.x, while the requirements file
permitted `plotly>=5.20`.

`sentinel_desk/charts.py` now places the line as a shape and its label as an annotation, both
taking an ISO-8601 string, and it is verified on Plotly 5.24.1 and 7.1.0.

### Fixed — "pinned" requirements that were ranges

`streamlit>=1.40` and `plotly>=5.20` were described as pins. They are ranges, and that is
exactly how the crash above reached a product described as tested. Every version is now exact,
test tooling is separated into `requirements-dev.txt`, and `evidence/FRESH_ENV_PROOF.md`
records twelve checks — API, CLI, demo, dashboard start, all seven tabs in both modes, the
breach-proxy marker, fail-closed refusal, undeclared-import scan and the canonical digest —
run inside an environment built from those two files and nothing else.

The runtime is pinned to **Python 3.10.12**, not the repository root's 3.11.15. The root file
records the Stage 3 runtime; `stage4/python-version.txt` and, decisively, the immutable
one-look log and result both say the frozen model was validated on 3.10.12. Pinning a Python
the model was never validated on would weaken the claim the pin exists to support.

### Fixed — a runtime-sensitive regression digest

The 1.1.1 digest hashed `to_csv` output, whose float rendering depends on the Python build. It
could differ between two numerically identical runs — a failure with nothing to do with the
model, reported as a changed model. `sentinel_desk/canonical.py` replaces it: fixed row and
column order, an explicit `__NA__` token, stable booleans, floats quantised to 12 decimals and
rendered with a fixed format, serialised as sorted-key JSON.

The baseline was re-established honestly rather than by copying today's output:
`evidence/make_canonical_baseline.py` exports commit `9cb18ec` with `git archive` into a
temporary directory, scores it with today's serialiser, and compares. Digests equal
(`a8a2741a…`), maximum absolute difference **0.0** on every numeric column, zero mismatched
cells. The old conclusion survives; the old method did not.

### Fixed — `as_of=None` claimed a closed campaign without checking

Post-campaign mode now verifies that every trade has resolved. If any has not, the status is
`INCOMPLETE OUTCOMES`, the evaluation carries a reason and no metrics, and every outcome
column is withheld — the same treatment as live mode, under a deliberately different word.
Scores, bands and drivers are unaffected. An unreadable `as_of` now raises a
`SentinelProductError` naming the problem instead of a raw pandas traceback.

### Tests

168, up from 135. New: `tests/test_charts_compat.py` (8). `test_cohort_identity.py` rewritten
around the completeness contract (29), `test_live_mode_contract.py` extended with the
post-campaign completeness and invalid-`as_of` cases (26), and five canonical-digest tests
including one proving the digest ignores a sub-precision perturbation but catches a real one.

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
