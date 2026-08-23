# Stage 3 Holdout Run — PRE-RUN MANIFEST

**Created:** 2026-08-24 01:10:00 SGT (2026-08-23 17:10:00 UTC)
**Authorisation:** Vedavit Dave — one-time Stage 3 holdout validation on campaigns 53–66 under
`C22_Stage3_Validation_Spec_LOCKED_v1.9.md`.
**Status at manifest time:** holdout NOT yet executed.

## 1. SHA-256 of governing artefacts (as authorised)

| Artefact | SHA-256 | Bytes |
|---|---|---|
| `C22_Stage3_Validation_Spec_LOCKED_v1.9.md` | `00d49b27ba6107cef08b6162687daaefcf781fd4866c07112e07f3c421b5e303` | 31,690 |
| `C22_Stage3_Validation.ipynb (RUN=False, preserved)` | `6f1f0257aef746623a6d8491669dc071d47934bb1bcb0f83ff0ee6b31ec4510d` | 39,112 |
| `C22_Stage3_DryRun_Log_2026-08-20.md` | `3b7552c7d0224f207e53356a64bfc6d8a0cbf22a9e6153bc92f5c1e5b501fa3c` | 6,799 |

## 2. Execution copy

The `RUN=False` notebook above is **preserved unchanged**. A separate execution copy was created whose
**only intentional source change** is the run flag:

```
cell 28, line 0
-  RUN = False   # <-- leave False. Set True ONLY when you have decided to score the holdout.
+  RUN = True    # <-- leave False. Set True ONLY when you have decided to score the holdout.
```

A line-by-line diff of the concatenated cell sources of the two notebooks reports **exactly one
changed line** (one removal, one addition) and no others.

| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_Validation_RUN.ipynb` (pre-execution, RUN=True) | `cfe48b5c4bbd6247e7692320334467e28e6238c3ac4f263ee68eeaaad2b33ada` |

No definition, selector, threshold, statistic, correction or reporting rule was altered.

## 3. Data scope

Campaigns **33–66**, all 34 campaign files (33–52 previously staged for the training-only dry run;
53–66 staged for this authorised run). Campaigns 41 and 66 load from the re-issued `.xlsx`.
The evaluation era 53–66 is opened **once**, by this run.

## 4. Environment

| Component | Version |
|---|---|
| Python | 3.11.15 |
| pandas | 3.0.2 |
| numpy | 2.4.4 |
| scipy | 1.17.1 |
| nbclient (fresh-kernel executor) | 0.11.0 |

Determinism: `SEED = 42`, `N_BOOT = 2000`, no fitted ML, no randomised model selection.

## 5. Execution protocol

Fresh kernel (no carried-over state), execute the copy **once**, top to bottom, capturing all outputs
into `C22_Stage3_Validation_EXECUTED.ipynb`. On any runtime error: stop immediately, preserve the
traceback and the partially executed notebook, and make no edit or rerun pending review.
