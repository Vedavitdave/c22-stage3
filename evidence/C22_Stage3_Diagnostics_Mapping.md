# Post-Holdout Diagnostics — Cell → Spec v1.9 Mapping (REVISION 2, UNEXECUTED)

**Created:** 2026-08-26 10:22:05 SGT
**Artefact:** `C22_Stage3_PostHoldout_Diagnostics.ipynb` — **not executed**, `DIAG_APPROVED = False`.
**Governing spec:** `C22_Stage3_Validation_Spec_LOCKED_v1.9.md`.
**Supersedes:** revision 1 (preserved as `C22_Stage3_PostHoldout_Diagnostics_v1.ipynb`).
**Exact source diff:** `C22_Stage3_Diagnostics_v1_to_v2.diff` (+302 / −166 source lines).

## 1. Standing results this notebook cannot alter

| Test | Standing result |
|---|---|
| **C2 (primary)** | **FAIL — final and locked.** |
| **C1** | Own construct terms; no verdict, no economic floor. |
| **C3** | **Directionally positive but unsupported.** |
| **C4** | **Non-estimable; original X7 unsupported, not refuted.** |
| **P1** | **Training-only descriptive; NOT validated.** |

`C22_Stage3_Validation_EXECUTED_RETRY.ipynb` remains **the definitive confirmatory artefact**.

## 2. Revision-2 changes (all seven requested)

| # | Requested | Implementation |
|---|---|---|
| 1 | Fix D0 `NameError` risk; explicit hash-bound whitelist, no broad substring logic | `DEF_CELL_INDICES = [2,4,6,8,10,12,14,16,18,20,22]`, `LOADER_DEF_CELL = 24` (function def sliced, loads dropped), `EXCLUDED_CELLS = {26, 28}`. Positive asserts that cell 26 **is** the leakage runner and cell 28 **is** `run_validation`, plus an assert that `train`/`COHORT`/`MMAP` were **not** imported |
| 2 | Reproduce confirmatory scope guards before any file read | `_assert_source_scope()` (resolved == 33–66 exactly; no missing/unexpected; 41 & 66 `.xlsx`) runs first in `prepare()`; `_assert_eval_scope()` (non-empty; exactly 53–66; every campaign ≥1 row) runs after load, **before** any prediction |
| 3 | Include the pre-declared exact two-sided binomial sign test | `binomtest(pos, tot, 0.5, alternative="two-sided")` in D3, labelled **NON-CONFIRMATORY, excluded from Holm**; D3 prints that C2's `≥9/14` axis is unchanged |
| 4 | Reword D5 | Now: *"k = 1 and k = 10 may change diagnostic effects/coverage but cannot change the locked specification or verdict."* |
| 5 | D9 scope and weights | States it **diagnoses but does not retroactively cure** the §5 gap; computes over **all** evaluation rows (no sampling); reports **both** `w_campaign` and `w_account` instead of presenting the same-campaign weight as the single effective `w` |
| 6 | D10 correctness | Removes the unverified exclusion claim; identifies **affected targets** (distinct rows, not pairs) and reports `selected_by_P1` for each; explicitly separates *ineligibility of the unresolved PRIOR ROW* from *eligibility of the CURRENT TARGET* |
| 7 | §6 disclosure | New **D11**: the frozen artefact implements only guard (1); `BANNED_CURRENT` is declared but never enforced at runtime. Recorded as a **compliance / test-enforcement gap, NOT evidence that C2 leaked**, and requires the final Stage 3 runnable model to implement the assertion |

## 3. Exact cell → spec mapping

| Cell | Diagnostic | Spec v1.9 authority | Confirmatory? |
|---|---|---|---|
| **D0** | Gate, SHA-256 integrity, whitelist import of locked definitions | §6 enforcement; §7 boundary | No |
| **D1** | Source-scope + eval-scope guards, then re-derivation at `k = 3` | §4; §5; §7 | No |
| **D2** | Do-nothing and fade-everything baselines | §8 — *"Baselines are descriptive context only"* | No |
| **D3** | Per-campaign effects + exact two-sided binomial sign test | §8 — *"per-campaign breakdown … plus a sign test"* | **No** — non-confirmatory, excluded from Holm, cannot change C2 |
| **D4** | Effect and coverage by `geometry_source` | §5 — *"Required diagnostic … broken down by `geometry_source`"*; §8 | No |
| **D5** | Shrinkage sensitivity `k ∈ {1,3,10}` | §5 — *"robustness, never as selection"*; §8 | No — explicitly non-confirmatory |
| **D6** | Train (≤52) vs holdout (53–66) gap | §8; §2b for P1 | No |
| **D7** | Per-selector coverage and MDE | §8 coverage; §8 Power / MDE | No |
| **D8** | Refit ≤49, evaluate 50–66 | §7 — *"historical/non-confirmatory … cannot affect the locked verdict"* | No — explicitly non-confirmatory |
| **D9** | `n_prior_stops_campaign`, `n_prior_stops_account`, `w_campaign`, `w_account` | §5 — *"Published alongside every prediction"* | No — diagnoses, does not cure |
| **D10** | Truncation-test coverage of P1's `openDateTime` clock | §1; §2c two clocks; §6 | No — statement + targeted check |
| **D11** | §6 runtime column-allowlist assertion absent | §6 — two-guard requirement | No — compliance disclosure |
| **D12** | Gated orchestration + restatement of standing results | §2a; §2b; §9 | No |

## 4. Mechanical verification (revision 2)

| Check | Result |
|---|---|
| Syntax — all code cells compile | **PASS** (28 cells, 13 code) |
| Unexecuted — outputs empty, `execution_count` None | **PASS** |
| `DIAG_APPROVED = False` | **PASS** |
| `holm(` / `c2_verdict(` / `account_clustered_boot(` / `null_centred_p(` present | **Absent** (all four) |
| `binomtest` present | **Yes** — D3 only, pre-declared, non-confirmatory |
| File-write operations | **NONE** |
| Confirmatory index map matches whitelist (static check) | cell 26 = leakage runner, cell 28 = `run_validation`, cells 4–22 = definitions — **confirmed** |
| Prior artefacts unchanged | **PASS** — canonical, spec v1.9, executed retry, patched all re-hash identical |

## 5. Artefact hashes at review time

| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_PostHoldout_Diagnostics.ipynb (rev 2, UNEXECUTED)` | `32786fbf287ff17d368ef7141a18dde9da9dd7986f3a8b9ecbc2069679c6d6f4` |
| `C22_Stage3_PostHoldout_Diagnostics_v1.ipynb (rev 1, superseded)` | `bec8e82a307dd886478b8c2b96ea63569c281a6a193942038415904c42e93519` |
| `C22_Stage3_Diagnostics_v1_to_v2.diff` | `481cbdc25f80ea7c6d2ecd1c119cba52aac74345d6457763e6c20c3aceb72e14` |
| `C22_Stage3_Validation_EXECUTED_RETRY.ipynb (DEFINITIVE confirmatory)` | `442b55db0fa2658041b99f1bb4115210a609b58be00a74dc6e68caf9b7282eba` |
| `C22_Stage3_Validation_PATCHED.ipynb (definitions source)` | `b37ad6bc53fcf8d7ad96a4f31dd1ec51216098a2a2c088bbafb6608dd0c8a47c` |
| `C22_Stage3_Validation.ipynb (canonical RUN=False)` | `6f1f0257aef746623a6d8491669dc071d47934bb1bcb0f83ff0ee6b31ec4510d` |
| `C22_Stage3_Validation_Spec_LOCKED_v1.9.md (governing)` | `00d49b27ba6107cef08b6162687daaefcf781fd4866c07112e07f3c421b5e303` |
| `C22_Stage3_Validation_EXECUTED.ipynb (attempt 1, preserved)` | `00fc8935a8205372ee398f50e30bf0181601b5b9e531a67f14a8672a107113f1` |
| `C22_Stage3_Holdout_Run_ERROR_2026-08-24.txt (preserved)` | `5c1b352ce23dcb46de8c746158c9b976e11966d8c54c50232992a7729ea7bcc8` |
| `C22_Stage3_PreRun_Manifest.md (preserved)` | `3e4bddcc547093154260ac129a261371d0f26ba4ff8fd3bedd4c5fef4be5487a` |
| `C22_Stage3_Retry_Manifest.md (preserved)` | `6d40f4e2dabe397919c859d1a23f9a635cdc5de3bae968695172aa834d7d1d74` |

## 6. Approval

Nothing executes until approved. On approval the only change will be `DIAG_APPROVED = False → True`
in a separate execution copy, with this unexecuted notebook preserved — the same protocol used for
the confirmatory run.
