# Test results

Recorded 16 September 2026, product release **1.1.1**. Every suite in the repository, run on
Python 3.10.12 with the pinned scientific stack (pandas 2.3.3, numpy 2.2.6,
scikit-learn 1.7.2, scipy 1.15.3).

| suite | command | result |
|---|---|---|
| Stage 3 | `pytest code/tests` | **29 passed**, 16 skipped |
| Stage 4 locked | `pytest stage4/code/tests` | **206 passed**, 11 skipped |
| Stage 4 innovation | `pytest stage4/innovation/tests` | **284 passed**, 5 skipped |
| Directional fade sprint | `pytest stage4/directional_fade_sprint/tests` | **35 passed** |
| **Sentinel product** | `pytest stage4/sentinel_product/tests` | **135 passed** |
| | **total** | **689 passed, 32 skipped, 0 failed** |

## The frozen model's output did not change

Release 1.1.1 corrected the live-mode outcome contract, added the cohort identity layer, fixed
the Platt attribution and changed how open trades are handled. None of it was allowed to move
a score, and that is asserted rather than claimed.

The digest below covers every score, band, driver, context flag, coverage flag and transition
on the synthetic campaign. It was computed from commit `9cb18ec` — the state *before* this
pass — and from the working tree afterwards:

```
9cb18ec (before) : 52a8ca28e10173b224abed35a60c7184a1671fa49067e1cbd2080c2b300a1708
1.1.1   (after)  : 52a8ca28e10173b224abed35a60c7184a1671fa49067e1cbd2080c2b300a1708
```

`test_the_frozen_model_output_digest_is_unchanged` pins it, so any future change to a model
number fails a test instead of passing quietly. The four model hashes, the band thresholds and
the abstention rule were compared across the same two commits and are identical.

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

The suite exceeds the shell's per-call time limit in this environment, so it was run in six
slices covering every collected test exactly once: 194 non-runner tests, 70 runner tests, then
the nineteen rehearsal and fault-injection tests in four groups. 289 collected, 284 passed,
5 skipped.

## What the Sentinel product suite covers

**Live-mode contract — `tests/test_live_mode_contract.py` (17).** The centrepiece is a
twin-file experiment: two synthetic campaigns identical in every value resolved by the cutoff
and opposite in everything after it — profit, close time, close price, duration, commission,
swap. Their live results must be byte-identical across `events`, `queue`, `review`,
`pathways`, `cohorts`, `identity_review`, `evaluation`, `summary`, `health` and the `audit`
(excluding its own timestamps and the input-file hashes, which must differ). A companion test
asserts the twins really do reach opposite conclusions once the campaign closes, so the first
test cannot pass vacuously.

Also covered: no future P&L, close price, duration or close time appears anywhere in a live
result, by exact-value search rather than substring; outcome columns are `pd.NA`, never
`False`; the summary and evaluation report `NOT AVAILABLE UNTIL CAMPAIGN CLOSE`; pathway and
cohort proxy rates are NaN and not zero; the masking is structural, verified on the panel
itself, and leaves already-closed trades untouched; replay order does not depend on a future
close time; post-campaign mode still uses outcomes correctly; an in-progress trade with null
outcome fields is scored, contributes no history, and is not counted as a closed trade worth
zero; a missing column is still refused and a null `openDateTime` is still fatal.

**Cohort identity — `tests/test_cohort_identity.py` (18).** The same email under a different
account ID across campaigns is returning; a new email is first appearance; an account ID
reused by a different person does not make anybody returning; the `account_id` alias is
accepted; email matching is normalised. Current, future, duplicate, unattributable and missing
historical files are each refused by name; a directory of history files is accepted; the
current User Data must match the trades file's campaign; without history the cohort is
unavailable rather than guessed. Identity files change no score, band, driver, context flag or
transition. No raw email, email local-part or persistent person hash appears in any output.
Live mode shows cohort labels and counts and withholds cohort outcome rates; post-campaign
mode reports both.

**Model integrity, leakage, banding, fail-closed behaviour and claims —
`tests/test_sentinel_product.py` (62).** As at 1.1.0, plus the pinned score digest, the
Platt-attribution scanner across every product text and the report section, and a check that
the frozen model block carries no calibration mapping.

**Dashboard — `tests/test_dashboard_tabs.py` (36).** All seven tabs render in both modes
through Streamlit's `AppTest` harness against the real engine output. Live mode: the header
states the outcome contract, Campaign Evaluation is withheld with no metric card rendered, the
review table omits outcome columns and marks every row, pathway and cohort outcome rates are
declared unavailable, and the lead-time card is replaced by the knowable trades-since-alert
count. Post-campaign mode still shows the evaluation. The cohort split is declared unavailable
without history, and the sidebar offers the historical User Data input.

See `VISUAL_VERIFICATION.md` for the per-tab element inventory in both modes and
`DEMO_TRANSCRIPT.txt` for the end-to-end synthetic demonstration, which now includes the
live-mode withholding and the returning-versus-first-appearance walkthrough.
