# Innovation sprint — campaigns 33–66

One bounded, leakage-safe sprint asking whether anything beats locked v1.3 **before** the
single fresh-data test is spent.

**Campaigns 67–82: sealed.** Not opened, not read, not counted, not used. `STAGE4_HOLDOUT_AUTHORIZED`
is still `False` and 13 tests assert every locked v1.3 file is byte-identical to `0251f76`.

## Corrected ingestion (v3, September 13) — read this first

The User Data loader globbed `*.xlsx` and read **20 of the 34** development campaigns;
44–56 and 59 are `.csv`. Nothing was missing from C22's data. Every identity figure below
dated September 12 is superseded.

| | flawed | **corrected** |
|---|---:|---:|
| User Data campaigns | 20 of 34 | **34 of 34** (20 xlsx + 14 csv) |
| trade rows matched to a person | 60.4% | **99.69%** |
| distinct persons | 2,331 | **3,550** |
| people in >1 campaign | 886 | **1,313** (all using >1 account id) |
| people breaching the one-account rule | 26 | **51** |
| personalisation eligible rows | 10,678 | **21,047** |

**What survived:** SPR-A3 bit-identical on nine mechanical checks; locked v1.3 fade
selections identical (5,650, zero differences); hand score unchanged. **What changed:**
person clusters 1,877 → 1,436, fade SE 6.561 → 6.664. **Personalisation rerun and rejected
again** — the direction flipped from negative to slightly positive, but no configuration
clears criteria fixed beforehand.

**Versions:** model `sentinel-risk-model-1.0.0` unchanged (`model_sha256 07682fe5…`);
product `sentinel-risk-product-1.1.0` (`artifact_sha256 23bd28b2…`) for the corrected loader
and the new compliance layer.

Read: [audit v3](C22_Stage4_Identity_and_Join_Audit_v3.md) ·
[memo v3](C22_Stage4_Identity_Correction_Decision_Memo_v3.md) ·
[before/after v3](C22_Stage4_Identity_Before_After_Report_v3.md) ·
[protocol amendment](C22_Stage4_Personalised_Sentinel_Protocol_AMENDMENT_v2.md) ·
[67–82 protocol v2](C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md)

## Identity correction (v2, September 12) — SUPERSEDED by the above

C22 confirmed that **account ids are reused and reassigned each campaign** and that **email
identifies the person**. Everything below was re-run on that basis.

| | |
|---|---|
| the confirmation, computed | **886 of 886** people in more than one campaign used more than one account id |
| locked v1.3 fade selections | **mechanically identical** — 5,650 selected, zero differences |
| SPR-A3 predictions | **bit-identical**, max change 0.00e+00 — every input was campaign-local |
| the corrected hand-score baseline | moved by **0.0004** PR-AUC, so SPR-A3's whole edge survives |
| personalisation | **rejected** — all four configurations fail the pre-registered bar |
| the frozen product | `sentinel-risk-1.0.0`, hash `c30eabd5…`, pre-registered for 67–82, **not run** |

Read: [decision memo](C22_Stage4_Identity_Correction_Decision_Memo.md) ·
[identity audit](C22_Stage4_Identity_and_Join_Audit.md) ·
[code-use map](C22_Stage4_Account_Identity_Code_Use_Map.md) ·
[before/after](C22_Stage4_Identity_Before_After_Report.md) ·
[personalisation protocol](C22_Stage4_Personalised_Sentinel_Protocol_LOCKED.md) ·
[67–82 protocol](C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED.md) ·
[manifest](Stage4_Identity_Correction_Manifest.md)

Email and `person_id` are **join and grouping keys, never features**; a runtime guard refuses
them on presence. No raw email, account id or reversible mapping is committed, and the
person-id salt lives outside the repository.

## The answer (v1 sprint, September 11 — preserved unchanged)

| | |
|---|---|
| fade rule | **nothing beat locked v1.3.** The best candidate fails 4 of 12 pre-registered promotion criteria. Keep v1.3. |
| risk model | **the trained model beats the hand-built score** on PR-AUC, Brier, lift and stability. Promote it. |
| archetypes | stable and real, and **useless predictively**. The striking descriptive split did not survive being asked to decide in advance. |
| risk + fade | combining them changes the economics by **26 cents per lot**. They answer different questions. |

## Read in this order

| file | what it is |
|---|---|
| [`C22_Stage4_Innovation_Sprint_Decision.md`](C22_Stage4_Innovation_Sprint_Decision.md) | **the decision**, answering the five questions |
| [`C22_Stage4_Innovation_Business_Recommendation.md`](C22_Stage4_Innovation_Business_Recommendation.md) | the same thing in plain English, for the desk |
| [`C22_Stage4_Innovation_Model_Comparison.md`](C22_Stage4_Innovation_Model_Comparison.md) | **the governing numbers**, generated from evidence; anything disagreeing is wrong |
| [`C22_Stage4_Innovation_Sprint_Plan_LOCKED.md`](C22_Stage4_Innovation_Sprint_Plan_LOCKED.md) | the pre-registration, committed before anything was fitted |
| [`C22_Stage4_UserData_Admissibility_Audit.md`](C22_Stage4_UserData_Admissibility_Audit.md) | why no User Data field is usable, and the account-identity finding |
| [`C22_Stage4_Innovation_Leakage_and_Test_Report.md`](C22_Stage4_Innovation_Leakage_and_Test_Report.md) | the 53 safeguards and what each one would catch |
| [`C22_Stage4_Innovation_Trials_Log.csv`](C22_Stage4_Innovation_Trials_Log.csv) | every declared configuration, run or not, with its result |

## Layout

```
*.md                     the documents above
requirements.txt         scikit-learn, needed by the sprint only; locked v1.3 does not use it
*.py                     the pipeline: features, base build, three model runners, charts
tests/                   53 safeguards
evidence/                results JSON, coefficients, permutation importance, test output
figures/                 five charts
notebooks/               the executed development-only notebook
```

## Running it

```bash
DEV=$HOME/c22_devdata/trades          # symlinks to campaigns 33-66 only
M1="<.../M1 XAUUSD C33 to C82.csv>"
UD="<.../Datasets/User Data>"

python stage4/innovation/audit_userdata.py --user-data-dir "$UD" --trades-dir "$DEV" \
       --out stage4/innovation/evidence/UserData_Audit_Facts.json
python stage4/innovation/sprint_base.py  --trades-dir "$DEV" --market-file "$M1"
python stage4/innovation/run_model_a.py
python stage4/innovation/run_model_b.py
python stage4/innovation/run_model_c.py
python stage4/innovation/make_comparison_table.py
python stage4/innovation/make_charts.py

C22_TRADES_DIR="$DEV" python -m pytest stage4/innovation/tests -q     # 158 tests
```

Every script prints and asserts `max campaign == 66` before doing anything.

## Two things not to misread

1. **The archetype names describe inputs, never profit.** "Escalating-after-loss" is named for
   what it does with position size, not for what fading it earned.
2. **The breach label is a proxy** — realised equity below \$4,800 after the trade opens — and
   not the platform's breach event. Every risk figure inherits that.

## Account-keyed data

None is committed. Walk-forward frames keyed by account live in `$HOME/c22_sprint_cache`,
outside the repository, and a test asserts no tracked file here contains an account id.
