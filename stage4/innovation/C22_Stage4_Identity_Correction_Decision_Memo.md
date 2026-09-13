# Decision memo — identity correction and the Stage 4 product

> **SUPERSEDED — XLSX-ONLY INGESTION DEFECT.** The User Data loader behind this document
> resolved its input with `glob("*.xlsx")` and read **20 of the 34** development campaigns;
> C22 supplies all 34, with campaigns 44–56 and 59 as `.csv`. Every identity count, coverage
> figure and personalisation result below is therefore built on 60.4% coverage instead of
> **99.69%**. This file is preserved unchanged as the historical record of that run
> (commit `254b96c`). The corrected versions are
> `C22_Stage4_Identity_and_Join_Audit_v3.md`,
> `C22_Stage4_Identity_Before_After_Report_v3.md`,
> `C22_Stage4_Identity_Correction_Decision_Memo_v3.md` and
> `C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md`.


**To:** Vedavit Dave · **Branch:** `stage4-innovation-sprint` · **Date:** 12 September 2026
**Scope accessed:** campaigns **33–66 only**. Campaigns 67–82 not opened, loaded, inspected,
hashed, copied or scored. `STAGE4_HOLDOUT_AUTHORIZED` is `False`; 20 locked artefacts are
byte-identical to `0251f76`.

---

## 1. What remained valid

**Locked v1.3, entirely.** Its fade rule uses two same-campaign clocks, so `(campaign,
accountId)` was always the correct key for it. Re-derived under the corrected identity system
the selections are **mechanically identical — 5,650 selected, zero differences.** Nothing about
the locked protocol, the runner, the seal or the one-look procedure changes.

**SPR-A3's predictions, bit for bit.** Maximum absolute change **0.00e+00**. Every input is
campaign-local: entry-time state on two same-campaign clocks, within-campaign habit
statistics, strictly pre-entry market state. There was no path by which cross-campaign
identity could reach it, and that is now verified rather than argued.

**70 of the 142 `accountId` uses in the codebase** were already campaign-local and correct.

## 2. What changed

**Eight uses were invalid.** The substantive one is `code/model.py:236`, where Stage 3's
geometry shrinks habits through an ACCOUNT level pooling a seat's trades across campaigns —
across different people. It is locked and untouched. What it feeds is the hand-built breach
score, so that baseline was rebuilt correctly.

**The correction to the baseline was worth 0.0004 PR-AUC** (0.5148 → 0.5144). I expected more.
Essentially the whole of SPR-A3's +0.075 edge survives, which is the honest answer and not the
dramatic one.

**Two active sprint defects were corrected:** `run_model_c`'s paired bootstrap resampled reused
account ids as if they were people, and `run_model_b` computed a cross-campaign archetype
transition table that was never used — dead code that reads as evidence is worse than wrong
code that runs.

**Uncertainty is now person-clustered.** Account clustering was wrong in *both* directions at
once: a person holding four seats in one campaign counted as four independent clusters
(understating uncertainty), a seat reused by eighteen people counted as one (overstating it).
Which dominated was an empirical question. It was the first, mildly: person-clustered
intervals are **slightly wider** (SE 6.561 vs 6.486). Every result reports both.

**The identity audit stands on its own as a finding.** 886 people appear in more than one
campaign and **886 of 886 used more than one account id**. 8,165 campaign-accounts correspond
to **2,331 people**. 26 people held more than one account *within* a single campaign (max 4),
so `(campaign, accountId)` is an account even inside a campaign.

## 3. Did SPR-A3 survive the correction

**Yes, unchanged.** PR-AUC **0.5890**, ROC **0.6838**, Brier **0.2239**, against a corrected
hand-score baseline of **0.5144**. Ahead in **29 of 29** walk-forward campaigns — now backed by
a committed, identifier-free per-campaign table so the claim is checkable without rerunning
anything. The smallest margin is **+0.0014**, which is a dead heat and is labelled as one.

Two caveats travel with it and must appear wherever it is quoted:

- **The lift has one source.** Permutation importance gives `drawdown_used_frac` a 0.076 PR-AUC
  drop and every other feature ≤ 0.015. It wins by treating how much of the 4% allowance is
  already spent as continuous rather than as the scorecard's two coarse steps. That is a real
  improvement, not a discovery of hidden behavioural structure.
- **It is a ranking, not a probability.** `class_weight=balanced` inflates predicted values and
  the calibration curve runs high in the middle deciles. The frozen artefact declares
  `interpret_as: "ranking score"` and the bands are quantile-defined for exactly this reason.

## 4. Did personalisation earn promotion

**No.** Four configurations, all rejected against criteria fixed before any was fitted.

| | Δ PR-AUC | person-clustered 95% CI | Δ Brier | campaigns ahead |
|---|---:|---:|---:|:--:|
| SPR-P1 all person-history | **−0.0092** | [−0.0271, +0.0086] | +0.0029 | 6/15 |
| SPR-P2 risk history only | **−0.0096** | [−0.0222, +0.0035] | +0.0033 | 8/15 |
| SPR-P3 deviation from personal norm | **+0.0002** | [−0.0069, +0.0069] | +0.0015 | 8/15 |
| SPR-P4 blend | **−0.0087** | [−0.0258, +0.0080] | +0.0028 | 6/15 |

The bar was Δ ≥ +0.010 with an interval excluding zero. Three of four are *negative*; the
fourth is two ten-thousandths with an interval straddling zero either way. All four worsen
Brier. None is ahead in more than 8 of 15 campaigns against a required 70%. Cold-start rows are
provably untouched and coverage is unchanged, but those criteria are irrelevant when the first
three fail.

**Personal history added no dependable incremental value.** The protocol anticipated the
arithmetic: 62% of people appear in exactly one campaign, only 31.7% of scored rows are
eligible, and that eligible minority is the cohort SPR-A3 already handles best (PR-AUC 0.6296
on returning people against 0.5154 on first appearances — a split that was impossible to
compute before the correction, and the reason Phase 4 was worth running even though it failed).

## 5. The proposed Stage 4 product

**Two things, deliberately separate, neither able to change the other's verdict.**

1. **The fade test — locked protocol v1.3, unchanged.** The primary scientific result. One
   confirmatory test on campaigns 67–82, τ = 1.3, lot-weighted per-lot, its own verdict table.
   Unaffected by everything in this branch.
2. **C22 Sentinel — the risk-desk product.** `sentinel-risk-1.0.0`, artefact hash
   `c30eabd5…`, 18 features (16 non-zero), quantile bands at 50/75/90 with development rates
   0.302 / 0.448 / 0.582 / 0.704 and top-band lift 1.67. The prototype emits one reason-coded
   row per trade: anonymous reference, score, band, change since that account's previous trade,
   reason codes in plain English, coverage flag, a **separate** fade-eligibility flag, and a
   suggested desk response framed as decision support. It **fails closed** on a missing feature,
   a banned or identity column, a reordered frame, or a wrong artefact hash.

Mixing them would let a monitoring tool become a second headline result, which is the
multiple-comparisons habit this project was built to avoid.

## 6. What still requires your explicit authorisation

**Everything that touches campaigns 67–82.** Nothing in this branch has, and nothing can:

- opening the seal for the **fade** test under locked v1.3 — still gated on the push
  safeguard, which is unchanged and still outstanding;
- opening it for the **Sentinel** evaluation under
  `C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED.md`, which is committed **before**
  authorisation precisely so it cannot be adjusted afterwards;
- **merging into `main`** — not done, and not to be done without you.

## 7. One thing to take back to C22

The identity finding is now confirmed ground truth, but two consequences are worth raising:

- **26 people held up to 4 accounts simultaneously within one campaign.** If that is not
  intended by the challenge rules, it is a programme-integrity question rather than a
  modelling one.
- **User Data exists for only 20 of 34 development campaigns** (44–56 and 59 are missing).
  Where a file exists the match rate is 99.9%; overall it is 60.4%. If the missing files exist,
  having them would materially improve person coverage — and would be the single highest-value
  data request we could make.

---

**Campaigns 67–82 outcome seal: INTACT.**
