# Decision memo — corrected ingestion, and the Stage 4 product (v3)

**To:** Vedavit Dave · **Branch:** `stage4-innovation-sprint` · **Date:** 13 September 2026
**Supersedes** `C22_Stage4_Identity_Correction_Decision_Memo.md` (commit `254b96c`), which is
preserved and marked superseded.
**Scope accessed:** campaigns **33–66 only**, all 34 User Data files. Campaigns 67–82 not
opened, read, inspected, hashed, copied or scored. `STAGE4_HOLDOUT_AUTHORIZED` is `False`;
20 locked artefacts byte-identical to `0251f76`. **Not merged into `main`.**

---

## 1. The defect, stated plainly

My User Data loader resolved its input with `glob("*.xlsx")`. C22 supplies all 34 development
campaigns — 20 as `.xlsx`, 14 as `.csv` (campaigns 44–56 and 59). It read 20 files, ignored 14,
and raised nothing.

Everything downstream inherited that. The previous memo reported 60.4% identity coverage, said
campaigns 44–56 and 59 "have no User Data file", and recommended asking C22 for the missing
files. **There were no missing files.** That recommendation would have gone to the client as a
data request about data they had already provided.

The failure mode is worth naming, because it is the one to watch for: **the bug failed by
producing less, and less looks exactly like a fact about the world.** A loader that returns a
smaller set with no error produces a plausible number, and a plausible number does not get
questioned. The resolver now proves completeness before opening anything and hard-fails on a
gap; a regression test reproduces the old behaviour and asserts it fails.

## 2. What the corrected data says

| | superseded | **corrected** |
|---|---:|---:|
| User Data campaigns | 20 of 34 | **34 of 34** |
| identity rows | 8,878 | **15,874** |
| trade rows matched to a person | 60.4% | **99.69%** |
| distinct persons (trade panel) | 2,331 | **3,550** |
| people in more than one campaign | 886 | **1,313** |
| unmatched singletons | 3,457 | **29** |
| people breaching the one-account rule | 26 | **51** |

**C22's ground truth holds on the complete data:** of 1,313 people appearing in more than one
campaign, **1,313 used more than one account id.**

## 3. What survived the correction, verified rather than assumed

**SPR-A3 is bit-identical.** Nine mechanical checks, not an argument from intent: same row
index, same row count, same campaigns, same abstention mask, same labels, **bit-identical
predictions (max absolute change 0.0)**, same 18 features in order, no identity column in the
design matrix. PR-AUC **0.5890**, ROC **0.6838**, Brier **0.2239**, ahead of the corrected
hand score in **29 of 29** campaigns (smallest margin +0.0014 — a dead heat, labelled as one).

**The locked v1.3 fade selections are unchanged** — 5,650 selected, **zero** differences,
across two successive identity changes. Point estimate **$3.61/lot**, unchanged.

**The hand score is unchanged** — 0.5144 corrected, 0.5148 uncorrected. Both use within-campaign
habits, so identity coverage cannot move them.

**What did move** is person-clustered uncertainty: clusters **1,877 → 1,436** as accounts
correctly collapse into people, so the fade interval widens slightly (SE 6.561 → **6.664**,
MDE $18.38 → **$18.67**). Correct direction, small magnitude.

## 4. Personalisation — rerun on complete data, rejected again

The previous rejection rested on 60% coverage and could not stand. The amendment was locked
**before** the rerun, so the four configurations, their features, the procedure and all six
criteria are provably those committed at `e3c1e80`.

| | Δ PR-AUC | person-clustered 95% CI | Δ Brier | campaigns ahead | drop top 3 |
|---|---:|---:|---:|:--:|---:|
| SPR-P1 | +0.0017 | [−0.0089, +0.0127] | +0.0030 | 18/29 (62%) | −0.0020 |
| SPR-P2 | −0.0004 | [−0.0092, +0.0082] | +0.0028 | 21/29 (72%) | −0.0041 |
| SPR-P3 | **+0.0025** | [−0.0026, +0.0080] | +0.0021 | 15/29 (52%) | +0.0002 |
| SPR-P4 | +0.0016 | [−0.0090, +0.0128] | +0.0029 | 18/29 (62%) | −0.0021 |

Eligible population nearly doubled: **21,047 rows / 933 people / 51.4%** of scored rows, from
10,678 / 615 / 31.7%.

**The direction flipped** — on the flawed data three of four were *negative*; on complete data
all four are positive or flat. That is a real change, and it is exactly why the rerun was
necessary rather than optional.

**It is still not enough.** Every configuration fails criterion 1 (needs ≥ +0.010 with an
interval excluding zero; the best is +0.0025 with an interval spanning zero), criterion 2
(Brier worsens by more than 0.002 — SPR-P3 by **0.0001 over** the line, which I note rather
than round away), and criterion 3 (SPR-P2 is the only one ahead in ≥ 70% of campaigns, and its
result turns negative when the top three are removed). No model is rescued by moving a
threshold.

**Decision: retain SPR-A3.** Personal history adds no dependable incremental value — now
established on the data C22 actually supplied.

## 5. New: the deterministic compliance layer

C22's Phase 1 rules allow one account and one challenge cycle per trader.

| | |
|---|---:|
| people in breach | **51** |
| (campaign, person) blocks | 57 |
| campaign-accounts flagged | 118 |
| maximum accounts held by one person in one campaign | **4** |
| campaigns with at least one breach | 31 of 34 |
| flagged accounts that placed XAUUSD trades | 28 |

This is a **direct rule finding, not a prediction**: no model, no threshold, no probability, no
interval. It is computed on the full roster — a person whose second account never traded still
breaches the rule — and it is isolated from everything predictive by a runtime guard, because a
flag that reads the answer key would inflate PR-AUC for free. Tests assert the risk score is
bit-identical with and without it.

**51 people, up to 4 accounts each, across 31 of 34 campaigns is a programme-integrity finding
that C22 should see**, and it is worth more to them than any model in this branch.

## 6. Versions

| | |
|---|---|
| **model** | `sentinel-risk-model-1.0.0` — **unchanged**, `model_sha256 07682fe5…`, identical to the model inside v1.0.0 |
| **product** | `sentinel-risk-product-1.1.0` — corrected dual-format loader and the compliance layer, `artifact_sha256 23bd28b2…` |

v1.0.0 carried a single hash that mixed model content with product metadata, so adding a
product field changed what looked like a model hash. The two are now separate, and the model
hash is the comparison that means anything.

## 7. What still requires your explicit authorisation

- opening the seal for the **Sentinel** evaluation under
  `C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md` — committed **before** any
  authorisation so it cannot be adjusted afterwards;
- opening it for the **fade** test under locked v1.3 — still gated on the outstanding push
  safeguard;
- **merging into `main`** — not done, and not to be done without you.

**Campaigns 67–82 outcome seal: INTACT.**
