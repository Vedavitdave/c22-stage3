# Visual verification — all seven tabs, both modes

Generated 2026-09-16 05:15:14 UTC by `evidence/make_visual_verification.py`, on the synthetic demonstration campaign only. No real campaign data was used.

Pixel screenshots were not possible in this build environment (the browser download is blocked). Streamlit's own `AppTest` harness is used instead: it executes the real `dashboard.py` against the real engine output and records what each tab produced. A tab that failed to render would appear here as an empty inventory; an exception would abort this script.

---

## What rendered

### Post-campaign evaluation mode

* exception raised: **none**
* tabs rendered: **7** — `Live Shadow Queue`, `Account Risk Journey`, `Campaign Evaluation`, `Failure Pathways`, `Cohort Comparison`, `Model Health & Evidence`, `Pilot & Intervention Framework`
* plotly charts: **7**
* dataframes: **8** — shapes (2, 11), (36, 9), (7, 13), (6, 13), (6, 5), (6, 7), (18, 2), (1, 6)
* download buttons: **2**
* multiselect / selectbox / checkbox / text filters: **1 / 2 / 1 / 6**
* markdown + caption blocks: **83**

### Live shadow mode

* exception raised: **none**
* tabs rendered: **7** — `Live Shadow Queue`, `Account Risk Journey`, `Campaign Evaluation`, `Failure Pathways`, `Cohort Comparison`, `Model Health & Evidence`, `Pilot & Intervention Framework`
* plotly charts: **6**
* dataframes: **8** — shapes (1, 11), (25, 9), (8, 13), (4, 12), (5, 4), (6, 5), (18, 2), (1, 6)
* download buttons: **2**
* multiselect / selectbox / checkbox / text filters: **1 / 2 / 1 / 6**
* markdown + caption blocks: **79**

---

## Every tab is present

1. `Live Shadow Queue` — **present**
2. `Account Risk Journey` — **present**
3. `Campaign Evaluation` — **present**
4. `Failure Pathways` — **present**
5. `Cohort Comparison` — **present**
6. `Model Health & Evidence` — **present**
7. `Pilot & Intervention Framework` — **present**

---

## Mandatory caveats, verified present in the rendered page

* score is a ranking, not a probability — **present**
* target is a proxy, not the platform breach event — **present**
* ABSTAIN means unknown, not safe — **present**
* alerts are deduplicated per account — **present**
* evaluation is counted in accounts — **present**
* cohorts are predeclared — **present**
* pathways are descriptive, not causal — **present**
* bands are frozen — **present**
* interventions are unproven pilot options — **present**
* no financial ROI is claimed — **present**
* identity review is pending policy — **present**
* live outcomes are withheld, not zero — **present**
* live evaluation is unavailable — **present**
* live outcomes are not estimated — **present**
* cohorts are linked by email, not account id — **present**
* incomplete history withholds the validated cohort — **present**
* the missing campaigns are named — **present**
* partial labels do not inherit the validated evidence — **present**
* enforcement remains the source of truth — **present**
* local processing, no network calls — **present**

---

## Forbidden claims, verified absent

* "production deployed" — **absent**
* "proven profitable" — **absent**
* "validated fade strategy" — **absent**
* "confirmed on unseen data" — **absent**
* "compliance breach" — **absent**
* "held accounts at once" — **absent**
* "simultaneous" — **absent**

---

## Cohort completeness

The validated returning / first-appearance split is defined against C22's complete observable history (campaign 33 through C-1). The dashboard must show it only when that window is complete, and must say what is missing when it is not.

* campaign 99 with campaigns [97, 98] — incomplete window declared: **yes**
* the missing campaigns are named on screen: **yes**
* validated cohort evidence NOT shown beside partial labels: **yes**
* campaign 35 with campaigns [33, 34] — complete window, validated cohort shown: **yes**
* validated cohort evidence shown there: **yes**
* tabs rendered on the complete-history campaign: **7**, exception: **none**

---

## Live mode withholds outcomes

Setting a cutoff blanks every outcome field on trades that had not closed by it, so nothing on screen can have been computed from something that had not happened yet.

* live review table rendered without outcome columns — **yes**
* every live review row marked `NOT AVAILABLE UNTIL CAMPAIGN CLOSE` — **yes**
* no evaluation metric card rendered live — **yes**
* post-campaign mode still shows them — **yes**

---

## Mode equivalence

The mode selector changes what is visible and how it is presented. It must never change a model number.

* live shadow cutoff applied: `2026-04-06 12:00:00`
* trades visible: full replay **36**, live shadow **25** (the cutoff hid 11)
* every trade visible in both modes scored identically to 1e-12, in the same band — **yes**
