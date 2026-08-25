# Post-Holdout Diagnostics — Run Log

**Executed:** 2026-08-26 10:37:10 SGT · **Status: COMPLETED, zero error cells, 41.5 s**
**Executor:** nbclient, fresh kernel, single top-to-bottom pass, cwd = execution tree.
**Non-confirmatory throughout.** No selector, threshold, statistic, correction, verdict or standing
interpretation was changed.

## 1. Artefacts

| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_PostHoldout_Diagnostics_FINAL.ipynb` (preserved, `DIAG_APPROVED=False`) | `4a970a68cdfeda930b3d4116f4e400d3645d420d566a1f152aaf9dbc0139b7c9` |
| `C22_Stage3_PostHoldout_Diagnostics_FINAL_RUN.ipynb` (execution copy) | `c2c61d0625f795af62d767a601c181682430618fd5b95cbc62b6aaed44b60a60` |
| `C22_Stage3_PostHoldout_Diagnostics_EXECUTED.ipynb` | `cb4748ed0993c4d980be7cc41af060dd3e0f50522907597367b70cd02ec3be2f` |
| `C22_Stage3_PostHoldout_Diagnostics_OUTPUT.txt` | `593a6d9aad2ce35fe8ff176c26a1ce02692f9ea90a8d9fdb73ed4a73ed034872` |
| `C22_Stage3_Diagnostics_v2_to_FINAL.diff` | `62fcade2d4b44ed0760636b3026030aa21308b7a149c53943d294c0fdc7e5ff8` |

Execution copy differs from the preserved FINAL notebook by **exactly one line**
(`DIAG_APPROVED = False` → `True`).

## 2. Final mechanical corrections applied (revision 2 → FINAL)

1. **D10 affected-target definition corrected.** Now scoped to P1's real history: same account **and
   same campaign**, `prior.openDateTime < target.openDateTime`, `prior.closeDateTime >=
   target.openDateTime`, prior ≠ target. `>=` is used because an equal close/open timestamp is also
   removed by close-clock truncation even though its entry-time `amount` is legitimate open-clock
   history. Reports the `==` set, the `>` set, their union, and per-target P1 selection.
2. **D11 printed typo fixed** — now reads "§6 runtime column-allowlist assertion".
3. **D2 enhanced** with account-clustered percentile intervals from the locked bootstrap
   implementation (B = 2,000, seed = 42). Descriptive uncertainty only; no baseline p-value; nothing
   added to Holm.
4. All revision-2 fixes preserved (index whitelist, scope assertions, non-confirmatory sign test,
   k-wording, full-row D9 with both weights, D10 prior/target distinction, D11 disclosure).

## 3. Reconciliation against the definitive confirmatory output — **PASS**

Every locked `k = 3` quantity matches exactly (display-rounding tolerance):

| Quantity | Confirmatory | Diagnostics |
|---|---|---|
| C2 eval n / effect | 488 / −3.54 | 488 / −3.54 |
| C1 eval n / effect | 1,572 / +10.65 | 1,572 / +10.65 |
| C3 eval n / effect | 1,183 / +21.69 | 1,183 / +21.69 |
| C4 eval n | 0 | 0 |
| geometry_source | account 9,475 · same_campaign 6,917 · blended 4,963 | identical |
| P1 (≤52) n / effect | 686 / +44.43 | 686 / +44.43 |
| C2 MDE @80% | $229.11/lot | $229.11/lot |
| Train masks | 541 / 2,306 / 1,491 / 0 / 686 | identical |

**No substantive discrepancy. No hard stop triggered.**

## 4. Standing results — unchanged

C2 **FAIL** (final, locked) · C1 no verdict · C3 **directionally positive but unsupported** ·
C4 **non-estimable; X7 unsupported, not refuted** · P1 **training-only descriptive, NOT validated**.
Holm family remains four; the D3 sign test is excluded from it.
