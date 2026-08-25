# Post-Holdout Diagnostics — PRE-EXECUTION MANIFEST

**Created:** 2026-08-26 10:35:14 SGT · **Status at manifest time:** diagnostics NOT yet executed.

## 1. Governing artefact hashes
| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_PostHoldout_Diagnostics_FINAL.ipynb` | `4a970a68cdfeda930b3d4116f4e400d3645d420d566a1f152aaf9dbc0139b7c9` |
| `C22_Stage3_PostHoldout_Diagnostics_FINAL_RUN.ipynb (exec copy)` | `c2c61d0625f795af62d767a601c181682430618fd5b95cbc62b6aaed44b60a60` |
| `C22_Stage3_PostHoldout_Diagnostics.ipynb (rev2)` | `32786fbf287ff17d368ef7141a18dde9da9dd7986f3a8b9ecbc2069679c6d6f4` |
| `C22_Stage3_Diagnostics_v2_to_FINAL.diff` | `62fcade2d4b44ed0760636b3026030aa21308b7a149c53943d294c0fdc7e5ff8` |
| `C22_Stage3_Validation_PATCHED.ipynb` | `b37ad6bc53fcf8d7ad96a4f31dd1ec51216098a2a2c088bbafb6608dd0c8a47c` |
| `C22_Stage3_Validation_EXECUTED_RETRY.ipynb` | `442b55db0fa2658041b99f1bb4115210a609b58be00a74dc6e68caf9b7282eba` |
| `C22_Stage3_Validation_Spec_LOCKED_v1.9.md` | `00d49b27ba6107cef08b6162687daaefcf781fd4866c07112e07f3c421b5e303` |
| `C22_Stage3_Holdout_Run_OUTPUT_2026-08-24.txt` | `6fc723fe2ee68cb08396d34dcc38fb791b96008421b8f077b8a539f418a44aae` |
| `C22_Stage3_Data_Inventory.md` | `23b4972760573fe8b74a265e1dc77fac295460798825ee0ed53ef80c6a8e3dd6` |

## 2. Execution copy
Only change vs the preserved FINAL notebook: `DIAG_APPROVED = False` → `DIAG_APPROVED = True`
(**exactly one changed line**, verified by line diff). Source diff vs revision 2:
`C22_Stage3_Diagnostics_v2_to_FINAL.diff`.

## 3. Environment
Python 3.11.15 · pandas 3.0.2 · numpy 2.4.4 ·
scipy 1.17.1 · nbclient 0.11.0. Determinism: SEED=42, N_BOOT=2000.

## 4. Data scope — confirmed
Resolved campaigns: **exactly 33–66** (34 files); no missing, no unexpected.
Campaign **41 → `Campaign 41 Data 27 Mar 2026 XAUUSD only (1D).xlsx`** (.xlsx) · Campaign **66 → `Campaign 66 Data 03 July 2026 XAUUSD only (1D).xlsx`** (.xlsx).

| Campaign | Selected file | Ext | Bytes |
|---|---|---|---|
| 33 | `Campaign 33 Data 24 Feb 2026 XAUUSD only (1D).csv` | `.csv` | 175,399 |
| 34 | `Campaign 34 Data 03 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 219,862 |
| 35 | `Campaign 35 Data 06 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 239,141 |
| 36 | `Campaign 36 Data 09 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 339,547 |
| 37 | `Campaign 37 Data 13 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 332,721 |
| 38 | `Campaign 38 Data 17 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 295,976 |
| 39 | `Campaign 39 Data 20 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 274,924 |
| 40 | `Campaign 40 Data 24 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 333,816 |
| 41 | `Campaign 41 Data 27 Mar 2026 XAUUSD only (1D).xlsx` | `.xlsx` | 196,937 |
| 42 | `Campaign 42 Data 31 Mar 2026 XAUUSD only (1D).csv` | `.csv` | 390,780 |
| 43 | `Campaign 43 Data 6 Apr 2026 XAUUSD only (1D).csv` | `.csv` | 327,130 |
| 44 | `Campaign 44 Data 10 Apr 2026 XAUUSD only (1D).csv` | `.csv` | 367,179 |
| 45 | `Campaign 45 Data 14 Apr 2026 XAUUSD only (1D).csv` | `.csv` | 293,644 |
| 46 | `Campaign 46 Data 17 Apr 2026 XAUUSD only (1D).csv` | `.csv` | 318,045 |
| 47 | `Campaign 47 Data 24 Apr 2026 XAUUSD only (1D).csv` | `.csv` | 227,062 |
| 48 | `Campaign 48 Data 28 Apr 2026 XAUUSD only (1D).csv` | `.csv` | 341,255 |
| 49 | `Campaign 49 Data 01 May 2026 XAUUSD only (1D).csv` | `.csv` | 319,591 |
| 50 | `Campaign 50 Data 07 May 2026 XAUUSD only (1D).csv` | `.csv` | 273,640 |
| 51 | `Campaign 51 Data 12 May 2026 XAUUSD only (1D).csv` | `.csv` | 271,371 |
| 52 | `Campaign 52 Data 15 May 2026 XAUUSD only (1D).csv` | `.csv` | 230,320 |
| 53 | `Campaign 53 Data 19 May 2026 XAUUSD only (1D).csv` | `.csv` | 243,561 |
| 54 | `Campaign 54 Data 22 May 2026 XAUUSD only (1D).csv` | `.csv` | 348,039 |
| 55 | `Campaign 55 Data 26 May 2026 XAUUSD only (1D).csv` | `.csv` | 281,810 |
| 56 | `Campaign 56 Data 29 May 2026 XAUUSD only (1D).csv` | `.csv` | 398,657 |
| 57 | `Campaign 57 Data 02 June 2026 XAUUSD only (1D).csv` | `.csv` | 288,106 |
| 58 | `Campaign 58 Data 05 June 2026 XAUUSD only (1D).csv` | `.csv` | 290,410 |
| 59 | `Campaign 59 Data 09 June 2026 XAUUSD only (1D).csv` | `.csv` | 342,375 |
| 60 | `Campaign 60 Data 12 June 2026 XAUUSD only (1D).csv` | `.csv` | 360,611 |
| 61 | `Campaign 61 Data 16 June 2026 XAUUSD only (1D).csv` | `.csv` | 359,082 |
| 62 | `Campaign 62 Data 19 June 2026 XAUUSD only (1D).csv` | `.csv` | 365,809 |
| 63 | `Campaign 63 Data 23 June 2026 XAUUSD only (1D).csv` | `.csv` | 390,915 |
| 64 | `Campaign 64 Data 26 June 2026 XAUUSD only (1D).csv` | `.csv` | 386,401 |
| 65 | `Campaign 65 Data 30 June 2026 XAUUSD only (1D).csv` | `.csv` | 400,128 |
| 66 | `Campaign 66 Data 03 July 2026 XAUUSD only (1D).xlsx` | `.xlsx` | 293,045 |
