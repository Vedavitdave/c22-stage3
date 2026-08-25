# Stage 3 Compliance Checklist

Every official requirement mapped to the exact artefact that satisfies it.

| # | Requirement | Status | Artefact / evidence |
|---|---|---|---|
| 1 | Runnable trained model / policy | **MET** | `code/model.py` + `model/model_artifact.json` (frozen, fitted on campaigns ≤ 52 only, SHA-256 recorded inside and verified on load) |
| 2 | One entry point returning one decision per trade | **MET** | `predict_decisions(current_trades, history, model_artifact) -> DataFrame`; CLI `code/run_model.py`. Asserts one output row per input trade; 46,520 rows for the historical panel |
| 3 | Deterministic / fixed seed | **MET** | `SEED = 42`, `N_BOOT = 2000`, no fitted ML, no randomised selection. `tests/test_scope_and_determinism.py::test_determinism_repeated_runs_are_byte_identical` |
| 4 | Pinned dependencies | **MET** | `requirements.txt` (pandas 3.0.2, numpy 2.4.4, scipy 1.17.1, openpyxl 3.1.5, pytest 9.1.1), `python-version.txt` (3.11.15) |
| 5 | One reproduction command | **MET** | `python code/reproduce_stage3.py --data-dir "<trades>" --output-dir "./results"` — a normal script, not manual notebook cells |
| 6 | Leakage test | **MET** | Runtime column-allowlist assertion (`assert_current_allowlist`), current-row mutation test, future-row truncation test — `code/tests/test_leakage_guards.py` (every banned field parametrised). Banned fields may exist in the raw historical panel, but the scoring boundary strips them before current-trade feature construction; the runtime assertion verifies that only the exact allowlist reaches the predictor. Confirmatory run: truncation 200/200, self-row 200/200 |
| 7 | Common-split backtest | **MET** | Fit/freeze ≤ 52, evaluate 53–66 opened once. `results/Stage3_Backtest_Summary.csv`, `results/Stage3_Validation_Results.md` |
| 8a | Do-nothing and fade-everything baselines **calculated and reported** | **MET** | `results/Stage3_Backtest_Summary.csv` — do-nothing 0.00 [0.00, 0.00]; fade-everything 53–66 −3.90 [−14.21, +6.22]; fade-everything ≤52 −6.64 [−20.05, +7.43]. All account-clustered, B = 2,000, seed = 42 |
| 8b | Requirement that the deployed policy **beat both baselines** | **NOT ACHIEVED** — openly reported under the permitted negative-result route | The `NO_ACTION` policy **equals** do-nothing by construction and **cannot** be claimed to beat it. It is arithmetically better than fade-everything only because fade-everything is negative (−3.90/lot), which describes how poor the naive baseline is rather than any validated edge. **The policy does not beat both baselines.** Stated in `brief/C22_Stage3_Brief.pdf` §7, `results/Stage3_Validation_Results.md` and `README.md` §8. This is a disclosed consequence of the negative-result route, not a concealed failure |
| 9 | Edge and coverage | **MET** | `results/Stage3_Power_and_Coverage.csv` — n, % of era, unique accounts, effect per lot for every selector |
| 10 | Per-campaign breakdown | **MET** | `results/Stage3_PerCampaign_Results.csv` (14 campaigns × 3 selectors); sign counts in `results/Stage3_Diagnostics_Summary.md` |
| 11 | Trials log | **MET** | `trials/C22_Stage3_Trials_Log.csv` (47 rows, 16 columns) + `.md`. Reconstructed only from real artefacts; documented lower bound; failed and inadmissible trials retained |
| 12 | Multiple-testing correction | **MET** | Holm–Bonferroni, family size **four** (C2, C1, C3, C4). C4's NaN retains its slot and frees no budget. Sign tests, k-sensitivity and the ≤49 cross-check are excluded by declaration |
| 13 | Holdout-once validation | **MET** | `evidence/C22_Stage3_Validation_EXECUTED_RETRY.ipynb` + `evidence/C22_Stage3_Holdout_Run_OUTPUT_2026-08-24.txt`; `evidence/C22_Stage3_Retry_Manifest.md` records that the first attempt loaded **zero** holdout rows, so the holdout was opened exactly once |
| 14 | Training-only thresholds | **MET** | Every quantity in `model/model_artifact.json` is fitted on ≤ 52. `load_campaigns_upto()` discards later campaign **files before reading them** and asserts `max(campaign) <= cutoff` |
| 15 | In-sample / out-of-sample gap | **MET** | `results/Stage3_Power_and_Coverage.csv` column `in_out_gap`; brief §7 |
| 16 | Account-clustered interval | **MET** | `account_clustered_boot()` — accounts resampled whole, B = 2,000, seed = 42. Used for every reported interval |
| 17 | Power / MDE | **MET** | `mde_preflight()` from ≤ 52 account-level variance + eval coverage counts only, computed **before** any holdout outcome is read. C2 MDE = **$229.11/lot** |
| 18 | 2–3 page brief | **MET** | `brief/C22_Stage3_Brief.pdf` — exactly **3 pages**, visually inspected, no clipping or overflow |
| 19 | Stage 4 frozen decision | **MET** | `NO_ACTION` on every trade; `fade_flag = 0`; `reason_code = NO_SIGNAL_VALIDATED`. Asserted in code and in tests |
| 20 | Negative results retained | **MET** | `trials/` retains all 28 Stage 2 cells including the 8 Holm-passing ones later ruled inadmissible; C2 FAIL is the headline of the brief, not a footnote |

## Disclosed gaps (in the frozen confirmatory artefact, not in this package)

| Gap | Disclosure | Remedy in this package |
|---|---|---|
| **§5** — confirmatory predictor did not emit `n_prior_stops_campaign`, `n_prior_stops_account`, shrinkage weights | Diagnosed post-hoc, **not** retro-fixed; artefact left frozen | Shipped model emits all four on **every** prediction row (`w_campaign` and `w_account` reported separately, since the estimator is a nested shrinkage) |
| **§6** — runtime column-allowlist assertion declared but never executed | Compliance / test-enforcement gap. **Not** evidence that C2 leaked: the boundary was enforced structurally and the self-row mutation guard passed 200/200 | Shipped model implements `assert_current_allowlist()` at the feature-construction boundary; a parametrised test fires it for **every** banned field. The assertion guards the boundary, not the raw input panel: banned fields may exist in the historical panel, and the boundary strips them before current-trade features are built |
| Truncation guard truncates by the close clock, so it does not validly exercise P1's open clock | 10 training targets affected (8 with `close == open`, 2 with `close > open`); 2 are P1-selected | Reported, not "fixed". P1 and its result are unchanged. Dedicated synthetic two-clock tests now cover both clocks directly |
