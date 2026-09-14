# Campaign 67–82 — Sentinel result

> **TEMPLATE. EMPTY ON PURPOSE.** Every `____` is filled from `ONELOOK_RESULT.json` after the
> single authorised run. Nothing here is a prediction of what those values will be, and no
> cell may be filled by hand from anywhere else.
>
> **Fill every row, including the unflattering ones.** An unfavourable result is written in
> the same sentence it would have had if it were favourable.

**Run:** ____ (UTC) · **commit:** ____ · **model_sha256:** `07682fe5…` ·
**artifact_sha256:** `23bd28b2…` · **product:** `sentinel-risk-product-1.1.0`

## 0. Identity coverage, read before any metric

| | |
|---|---:|
| trade rows | ____ |
| matched to a person | ____ (____%) |
| distinct persons | ____ |
| distinct campaign-accounts | ____ |
| User Data files resolved | 16 of 16 (____ xlsx, ____ csv) |

## 1. Primary — the only thing that decides success

| | |
|---|---:|
| **PR-AUC** | **____** |
| corrected hand score (arm B) | ____ |
| ≥ 0.55 | ____ |
| strictly greater than arm B | ____ |
| **SUCCESS** | **____** |

Criterion, fixed before the run: PR-AUC ≥ 0.55 **and** strictly greater than the corrected
hand score on identical rows.

## 2. Arms, identical rows

| arm | PR-AUC | ROC-AUC | Brier | n | base rate |
|---|---:|---:|---:|---:|---:|
| A Sentinel | ____ | ____ | ____ | ____ | ____ |
| B corrected hand score | ____ | ____ | ____ | ____ | ____ |
| C campaign-local SPR-A3 | identical to A by construction | | | | |

Difference A−B, **person-clustered** (B = 2000, seed 42): ____ CI [____, ____] over ____
persons. `(campaign, accountId)` sensitivity: ____ CI [____, ____]. Unmatched row share ____.

## 3. Bands and alert volume

| band | alerts | share | observed proxy rate | lift | alerts/campaign | false alerts per breach caught |
|---|---:|---:|---:|---:|---:|---:|
| Green | ____ | ____ | ____ | ____ | ____ | ____ |
| Amber | ____ | ____ | ____ | ____ | ____ | ____ |
| Red | ____ | ____ | ____ | ____ | ____ | ____ |
| Critical | ____ | ____ | ____ | ____ | ____ | ____ |

Development design was 50 / 25 / 15 / 10. Observed: ____. A drifted share is a finding about
the population, **not** a model failure — say which it is.

## 4. Calibration

Decile mean predicted → observed: ____

## 5. Cohorts

| cohort | n | PR-AUC | ROC-AUC | Brier |
|---|---:|---:|---:|---:|
| returning person | ____ | ____ | ____ | ____ |
| first appearance | ____ | ____ | ____ | ____ |
| unmatched account | ____ | ____ | ____ | ____ |

Development: returning 0.6141, first appearance 0.5493. **If returning does not score highest
here, report it as a finding — do not explain it away.**

## 6. Lead time before the breach proxy

| | Red | Critical |
|---|---:|---:|
| recall before breach | ____ | ____ |
| median trades of warning | ____ | ____ |
| median hours of warning | ____ | ____ |
| too-late alert rate | ____ | ____ |

Breaching account-campaigns: ____. **A model with good PR-AUC and no lead time is not
operationally useful** — if that is what this shows, say so here.

## 7. The two statements that travel with every number

- The output is a **RANKING, not a literal probability**.
- The target is the **realised-equity proxy**, not C22's official platform breach event.

## 8. What this result does not decide

It does not touch the fade verdict, and the compliance count is not evidence for or against
it.
