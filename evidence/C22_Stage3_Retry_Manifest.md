# Stage 3 Holdout — RETRY MANIFEST (attempt 2)

**Created:** 2026-08-24 01:22:02 SGT
**Authorisation:** unchanged — one-time Stage 3 holdout validation on campaigns 53–66 under
`C22_Stage3_Validation_Spec_LOCKED_v1.9.md`.

## 1. Status of the previous attempt (attempt 1)

Attempt 1 **halted on a runtime error** (`KeyError: 'geometry_source'`) raised inside
`build_masks()` after `predict_all()` returned a column-less frame. Root cause was an **execution
environment fault**: only the 20 campaign files ≤52 had been copied into the execution tree, so the
evaluation slice was empty.

> **Attempt 1 loaded ZERO campaign 53–66 rows and produced NO holdout finding. It failed before the
> preflight MDE and before any `reverseProfit` from the evaluation era was read. The authorised
> holdout therefore remained UNOPENED. This retry is the FIRST ACTUAL HOLDOUT ACCESS.**

Preserved unchanged from attempt 1: the executed notebook, the error/traceback capture, the original
pre-run manifest, the canonical `RUN=False` notebook, and spec v1.9 (hashes below).

## 2. Mechanical implementation patch applied (no locked quantity touched)

Purely **additive** — a line diff of canonical vs patched reports **54 added lines, 0 removed**:

1. `run_validation()` resolves the campaign→file map **before** `loader.load_panel()` reads anything,
   and requires the resolved set to equal exactly **33–66**; otherwise raises `RuntimeError` listing
   missing campaigns, unexpected campaigns, resolved campaign numbers and resolved filenames.
2. Confirms campaigns **41 and 66 resolve to the re-issued `.xlsx`**, else raises.
3. After loading, hard-fails **before** `predict_all()`, MDE or scoring unless: evaluation rows are
   non-empty; evaluation campaigns are exactly 53–66; every campaign 53–66 has ≥1 row.
4. `predict_all()` raises an explicit **ENVIRONMENT/INPUT ERROR** on an empty target set (or empty
   history pool). Empty target data can never be treated as selector zero-coverage or NON-ESTIMABLE.

Verified unchanged in the patched notebook: `M_THRESHOLD=1.5`, `M_MIN_SUPPORT=50`,
`FLOOR_PER_LOT=26.00`, `CAMPAIGN_SIGN_MIN=9`, `ALPHA=0.05`, `N_BOOT=2000`, `SEED=42`, `K_SHRINK=3`,
`PRESENCE_CUT=0.5`, `TRAIN_MAX_CAMPAIGN=52`, `EVAL_CAMPAIGNS=53..66`, Holm logic, four-test family
order, verdict rule and the zero-coverage reporting contract.

## 3. Pre-retry environment verification

- All **34** resolved campaign files staged into the execution tree.
- Resolved scope equals **exactly campaigns 33–66** (missing: none; unexpected: none).
- Campaign 41 → `Campaign 41 … (1D).xlsx`; campaign 66 → `Campaign 66 … (1D).xlsx`.
- Training-only loader re-verified on the full tree: `NOT read: [53, 54, 55, 56, 57, 58, 59, 60, 61,
  62, 63, 64, 65, 66]`, 25,165 train rows / 502 accounts — identical to the 20 Aug dry run.
- Training leakage guards re-verified after the patch: truncation **200/200**, self-row **200/200**.
- Data inventory (campaign, filename, extension, size, SHA-256): `C22_Stage3_Data_Inventory.md`.

## 4. SHA-256 of all artefacts at retry time

| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_Validation_Spec_LOCKED_v1.9.md (governing, unchanged)` | `00d49b27ba6107cef08b6162687daaefcf781fd4866c07112e07f3c421b5e303` |
| `C22_Stage3_Validation.ipynb (canonical RUN=False, PRESERVED)` | `6f1f0257aef746623a6d8491669dc071d47934bb1bcb0f83ff0ee6b31ec4510d` |
| `C22_Stage3_DryRun_Log_2026-08-20.md (unchanged)` | `3b7552c7d0224f207e53356a64bfc6d8a0cbf22a9e6153bc92f5c1e5b501fa3c` |
| `C22_Stage3_PreRun_Manifest.md (original, PRESERVED)` | `3e4bddcc547093154260ac129a261371d0f26ba4ff8fd3bedd4c5fef4be5487a` |
| `C22_Stage3_Validation_EXECUTED.ipynb (failed attempt, PRESERVED)` | `00fc8935a8205372ee398f50e30bf0181601b5b9e531a67f14a8672a107113f1` |
| `C22_Stage3_Holdout_Run_ERROR_2026-08-24.txt (PRESERVED)` | `5c1b352ce23dcb46de8c746158c9b976e11966d8c54c50232992a7729ea7bcc8` |
| `C22_Stage3_Validation_PATCHED.ipynb (patched, RUN=False)` | `b37ad6bc53fcf8d7ad96a4f31dd1ec51216098a2a2c088bbafb6608dd0c8a47c` |
| `C22_Stage3_Validation_PATCHED_RUN.ipynb (execution copy, RUN=True)` | `9d38d03779c5d0f9a6c3022026ab78f5764e7fca7ad2675e437c6cbdf2a39b8e` |
| `C22_Stage3_Data_Inventory.md` | `23b4972760573fe8b74a265e1dc77fac295460798825ee0ed53ef80c6a8e3dd6` |

The execution copy differs from the patched notebook by **exactly one line** (`RUN = False` →
`RUN = True`).

## 5. Environment

Python 3.11.15 · pandas 3.0.2 · numpy 2.4.4 ·
scipy 1.17.1 · nbclient 0.11.0 (fresh kernel).
Determinism: `SEED = 42`, `N_BOOT = 2000`, no fitted ML.

## 6. Protocol

Fresh kernel, execute the copy **once**, top to bottom, all outputs captured. On any runtime error:
stop immediately, preserve traceback and partial notebook, no edit and no rerun, no interpretation of
partial output.
