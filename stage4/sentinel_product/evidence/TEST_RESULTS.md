# Test results

Recorded 16 September 2026. Every suite in the repository, run on Python 3.10.12 with the
pinned scientific stack (pandas 2.3.3, numpy 2.2.6, scikit-learn 1.7.2, scipy 1.15.3).

| suite | command | result |
|---|---|---|
| Stage 3 | `pytest code/tests` | **29 passed**, 16 skipped |
| Stage 4 locked | `pytest stage4/code/tests` | **206 passed**, 11 skipped |
| Stage 4 innovation | `pytest stage4/innovation/tests` | **284 passed**, 5 skipped |
| Directional fade sprint | `pytest stage4/directional_fade_sprint/tests` | **35 passed** |
| **Sentinel product** | `pytest stage4/sentinel_product/tests` | **89 passed** |
| | **total** | **643 passed, 32 skipped, 0 failed** |

## A note on running the innovation suite

The one-look runner's preflight refuses to start unless the repository is on branch
`stage4-innovation-sprint` with `main` at the locked commit `0251f76658c8`. That guard is
doing its job, so the innovation suite must be run from that branch — on
`stage4-sentinel-product` its rehearsal tests fail with exit code 2 and the message
`PREFLIGHT FAILED -- branch: on 'stage4-sentinel-product', expected 'stage4-innovation-sprint'`.

The figures above were produced from a clean clone checked out on
`stage4-innovation-sprint` at `653c01d`, with `main` pointed at the locked commit. Every
rehearsal in that suite runs on **development campaigns 33–66 only**; each one printed
`Campaigns 67-82 seal: INTACT`. Campaigns 67–82 were not rerun, reanalysed, subgrouped,
retuned, or opened.

The suite exceeds the shell's per-call time limit in this environment, so it was run in five
slices covering every collected test exactly once: 194 non-runner tests, then 70 runner tests,
then the nineteen rehearsal and fault-injection tests in four groups, then the last one
individually. 289 tests collected, 284 passed, 5 skipped, none deselected overall.

## What the Sentinel product suite covers

**Model integrity (5).** The product model hash equals the validated model hash; an altered
artefact refuses before any score exists; API and CLI produce identical scores; the dashboard
reimplements no model arithmetic; contributions reconstruct the logit exactly and a broken
explanation is caught.

**Scoring and banding (6).** Bands match the frozen thresholds; the queue takes each account's
latest event; the queue sorts Critical first; alerts fire on the upward crossing only; a long
run in Critical is one alert; ABSTAIN is never Green and never safe.

**Leakage and privacy (9).** Banned current-outcome fields cannot enter the model; identity
fields cannot enter the model; no banned field is in the frozen feature order; future trades
cannot alter a past score; future market bars cannot alter a past score; no email or real
account id appears in any committed product file; the synthetic demo contains no real
identifier; the identity review never returns a raw email and cannot change any score or band.

**Two modes (11).** The summary declares its mode; a cutoff hides trades after it; a live
shadow score equals the post-campaign score for the same trade to 1e-12; the evaluation counts
accounts and not trade rows; the outcome partition covers every account exactly once; warning
coverage is over accounts that hit the proxy; a late alert is never counted as a warning; the
evaluation states its proxy basis; an empty review yields an empty evaluation rather than an
invented one; the evaluation never changes a score or band; the rollout puts shadow mode first
and intervention last.

**Fail-closed behaviour (5).** A missing required column, an unrecognised `side`, an invalid
timestamp and campaign ambiguity all refuse; a refusal produces no partial scores.

**Claims and safeguards (5).** The product never claims production deployment — scanned line
by line, with a self-test proving the scanner would catch a real overclaim; fade is not an
active strategy anywhere in the product; no intervention option is a forbidden action; the
validation evidence matches the immutable one-look result byte for byte; the product makes no
network calls.

**Dashboard (28).** Every one of the seven tabs renders in both modes through Streamlit's
`AppTest` harness against the real engine output, with its mandatory caveats present, its
forbidden claims absent, and a bad input surfacing a refusal with no table.

See `VISUAL_VERIFICATION.md` for the per-tab element inventory and `DEMO_TRANSCRIPT.txt` for
the end-to-end synthetic demonstration.
