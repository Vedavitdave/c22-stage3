# Changelog

All versions are of the **product**. The underlying risk model has not changed since it was
frozen and is pinned by four SHA-256 hashes.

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
