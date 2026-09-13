# Personalised Sentinel protocol — amendment v2 (data-correction rerun)

**Amends:** `C22_Stage4_Personalised_Sentinel_Protocol_LOCKED.md`, committed `e3c1e80`.
**Status: LOCKED before the corrected rerun was executed.**
**Scope: campaigns 33–66 only. Campaigns 67–82 sealed — not opened, read, inspected, hashed,
copied or scored.** No holdout test is run.

---

## 1. Why this amendment exists — the ingestion defect

`identity.load_user_data` resolved its input with `glob.glob(os.path.join(folder, "*.xlsx"))`.
C22 supplies User Data for **every** development campaign, in two formats:

| format | campaigns | files |
|---|---|---:|
| `.xlsx` | 33–43, 57, 58, 60–66 | **20** |
| `.csv` | **44–56, 59** | **14** |
| | | **34 of 34** |

The loader read the 20 Excel files and silently ignored the 14 CSVs. It raised nothing. The
audit built on it then reported that campaigns 44–56 and 59 "have no User Data file" and that
identity coverage was 60.4%, and the decision memo carried a request to C22 for the missing
files. **None of that was a fact about C22's data. It was a fact about my loader**, and the
request to C22 would have been embarrassing and wrong.

| | flawed run (`254b96c`) | corrected |
|---|---:|---:|
| User Data campaigns loaded | 20 of 34 | **34 of 34** |
| identity rows | 8,878 | **15,874** |
| trade rows matched to a person | 60.4% | **99.69%** |
| distinct persons in the trade panel | 2,331 | **3,550** |
| people in more than one campaign | 886 | **1,313** |
| unmatched singleton accounts | 3,457 | **29** |

**Consequence for this protocol:** SPR-P1–P4 were evaluated on an eligible population built
from 60% coverage. The rejection recorded at `254b96c` rested on evidence that did not exist
in the form it claimed, and **cannot stand**. It is superseded, not defended.

## 2. What this rerun is, and what it is not

**It is a data-correction rerun.** The input was wrong; the input is fixed; the same
experiment runs again.

**It is not a new hypothesis, a second bite, or a search restart.** No configuration is added,
removed or altered. No feature is added. No threshold is moved. No promotion criterion is
relaxed, tightened or reinterpreted. The four configurations, their features, the walk-forward
procedure, the cold-start treatment and all six promotion criteria are **exactly** those
committed at `e3c1e80`, which is the point of having committed them.

Writing this amendment **before** running is what keeps that true. If the corrected evidence
promotes a model, it promotes it under criteria fixed before either run; if it rejects again,
the rejection is finally based on the data C22 actually supplied.

## 3. Unchanged from the locked protocol

| | |
|---|---|
| configurations | **SPR-P1, SPR-P2, SPR-P3, SPR-P4** — exactly four, no fifth |
| features | the five `ph_*` person-history features plus `ph_available`, and the same subsets per configuration |
| eligibility | confirmed person, seen in a **strictly earlier** campaign with ≥ 3 closed trades, and not abstaining |
| walk-forward | expanding by campaign; campaign *c* trains on campaigns < *c*; person history from campaigns < *c* only; nothing later may impute, scale, select or build a baseline |
| cold start | ineligible rows receive the **SPR-A3 score unchanged**; coverage cannot fall |
| identity | email and `person_id` are grouping keys, never features; the runtime guard refuses them on presence |
| primary metric | PR-AUC on eligible rows |
| uncertainty | person-clustered bootstrap, persons resampled whole, B = 2000, seed 42 |
| promotion | all six criteria of §7, unchanged and quoted below |

**The six criteria, verbatim:** (1) PR-AUC on eligible rows improves by **≥ 0.010** and the
person-clustered 95% interval on the paired difference **excludes zero**; (2) Brier does not
worsen by more than **0.002**; (3) ahead in **≥ 70%** of scoreable campaigns *and* still
positive after removing the three campaigns contributing most; (4) cold-start rows unharmed;
(5) operational coverage does not fall; (6) the model stays explainable.

> A tiny aggregate improvement carried by a handful of campaigns is **not sufficient**.

## 4. What changes, and only this

The **input**: all 34 User Data files, both formats, resolved fail-closed with a proof that
every campaign 33–66 is present exactly once. Nothing else.

The eligible population will be larger — that is the whole point, and it is the reason the
previous rejection could not be trusted. A larger eligible population makes the test **more**
able to detect a real effect, not less, so if personalisation works, this is the run that
should show it.

## 5. The bar, restated with corrected numbers

On the corrected data SPR-A3 scores **PR-AUC 0.6141 on returning people** against **0.5493 on
first appearances**. Personalisation still has to beat a strong incumbent on its strongest
cohort. That gap is narrower than the flawed run suggested (0.6296 vs 0.5154), because most of
what the flawed run counted as "unmatched" was in fact matched — so the earlier framing
overstated both the opportunity and the incumbent's advantage on it.

## 6. Outcome handling, fixed in advance

- **If no configuration passes every criterion**, personalisation is rejected again — and this
  time on the data C22 actually supplied.
- **If exactly one passes**, it is promoted under the pre-declared selection rule.
- **If more than one passes**, the pre-declared rule applies: the highest PR-AUC on eligible
  rows, ties broken by the lower Brier.
- **A failed model is not rescued** by changing its threshold, its features, its eligibility,
  or the interpretation of a criterion.

## 7. Governance

The flawed run's artefacts are **preserved** at `254b96c` and marked superseded; they are not
deleted or overwritten. The trials log records the original configurations, their invalid
XLSX-only run, and this corrected rerun as distinct entries, so the search history shows what
was tried, what the answer was, and why the answer changed — without pretending the rerun was
an independent trial.

**Campaigns 67–82 outcome seal: INTACT.**
