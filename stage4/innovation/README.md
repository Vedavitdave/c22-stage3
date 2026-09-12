# Innovation sprint — campaigns 33–66

One bounded, leakage-safe sprint asking whether anything beats locked v1.3 **before** the
single fresh-data test is spent.

**Campaigns 67–82: sealed.** Not opened, not read, not counted, not used. `STAGE4_HOLDOUT_AUTHORIZED`
is still `False` and 13 tests assert every locked v1.3 file is byte-identical to `0251f76`.

## The answer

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

C22_TRADES_DIR="$DEV" python -m pytest stage4/innovation/tests -q     # 53 tests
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
