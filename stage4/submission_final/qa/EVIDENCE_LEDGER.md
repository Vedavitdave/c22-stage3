# Source-of-truth evidence ledger

Every number that appears in the Stage 4 final report, traced to the saved file it came from,
with its definition, its denominator and its evidence class. Built by reading the immutable
artefacts directly — not by copying figures from earlier report drafts.

Verified 17 September 2026 against the repository at commit `5d78764`.

## Evidence classes

| class | meaning | may be used to claim |
|---|---|---|
| **CONFIRMATORY** | pre-registered, tested once on sealed campaigns 67–82 | a validated result |
| **DEVELOPMENT** | fitted or selected on campaigns 33–66 | a design decision, an expectation |
| **DESCRIPTIVE** | computed on the holdout but carrying no pre-registered verdict | context, never a verdict |
| **SYNTHETIC** | produced by the product on invented data | that the software works |
| **PROPOSED** | a pilot design or measurement plan | what could be measured, never an outcome |

---

## 1. The primary confirmatory result — CONFIRMATORY

Source: `stage4/innovation/onelook/onelook_run/ONELOOK_RESULT.json` → `sentinel`

| claim | saved value | where |
|---|---|---|
| Sentinel PR-AUC | **0.6039320025856248** → 0.6039 | `sentinel.arm_A_sentinel.pr_auc` |
| corrected hand-score PR-AUC | **0.524958149127241** → 0.5250 | `sentinel.arm_B_hand_score_corrected.pr_auc` |
| difference | **0.07897385345838381** → +0.0790 | `sentinel.uncertainty.primary_person_clustered.difference` |
| 95% CI, person-clustered | **[0.059090112053365035, 0.09841372060629994]** → [+0.0591, +0.0984] | same block, 1,776 person clusters, 2,000 bootstrap resamples |
| account-clustered sensitivity | [+0.0581, +0.0980], 3,967 clusters | `primary_account_clustered_sensitivity` |
| criterion | PR-AUC ≥ 0.55 **and** > hand score | `sentinel.primary.criterion` |
| verdict | `SUCCESS: true` | `sentinel.primary` |

**Population.** 26,751 **scored trade rows** out of 31,498 (4,747 abstained), across 16
campaigns. Base rate **0.4308**. Unmatched row share 0.00045.

**Definition in plain language.** PR-AUC is the area under the precision–recall curve: a
single number for how well a ranking concentrates the eventual breach-proxy cases near the
top. A ranking that carries no information scores about the base rate — here **0.431**. A
perfect ranking scores 1.0. **0.6039 is not 60.39% accuracy, and it is not a probability.**

**Against the uninformative benchmark.** 0.6039 − 0.4308 = **an absolute PR-AUC improvement of
0.173 above the base rate**. That absolute difference is the only form of this comparison the
report makes. An earlier draft described it as "0.17 of the distance from an uninformative
ranking to a perfect one", which was wrong: that normalised fraction would be
0.1731 / (1 − 0.4308) = 0.304, not 0.17. The sentence conflated an absolute gap with a
normalised one. It has been replaced with the absolute statement, and the normalised fraction
is deliberately **not** promoted to a headline anywhere.

**Comparator.** The corrected hand score is the Stage 3 SL/TP habit reconstruction, rebuilt
without the close-time leakage. It is a genuine alternative a desk could have used, not a
straw man.

---

## 2. Band separation — CONFIRMATORY (rates) / DESCRIPTIVE (operational columns)

Source: `ONELOOK_RESULT.json` → `sentinel.band_table`, CIs in `sentinel.uncertainty.band_rates_person_clustered`

| band | share of scored | observed breach-proxy rate | 95% CI (person-clustered) | lift vs base | non-hit : hit trade-row ratio |
|---|---:|---:|---|---:|---:|
| Green | 37.8% | **26.4715%** → 26.5% | [23.97%, 29.24%] | 0.614 | 2.778 |
| Amber | 26.7% | **42.8071%** → 42.8% | [40.04%, 45.77%] | 0.994 | 1.336 |
| Red | 18.9% | **53.6117%** → 53.6% | [50.26%, 56.90%] | 1.244 | 0.865 |
| Critical | 16.7% | **69.2618%** → 69.3% | [65.13%, 73.16%] | 1.608 | 0.444 |

Critical-to-Green rate ratio = 0.692618 / 0.264715 = **2.617** → "approximately 2.6×".
Monotone across all four bands; the Green and Critical intervals do not overlap.

**Population.** Trade rows, not accounts. This is **discrimination**, not warning usefulness.

**The last column is a descriptive trade-row band ratio, not an operational alert cost.** It is
`(1 − rate) / rate` within the band, counted over trade rows. It is **not** "false alerts per
breach caught": a desk does not review one case per trade row, and no deduplicated alert
population was preserved. It was previously reported under that operational heading in the
report; that framing has been removed and the column is retained here only as the descriptive
ratio it is. **It must not be used in an executive or business argument.**

**Alert workload is NOT an established figure.** `band_table["Critical"]["alerts"] = 4,457`
counts **Critical trade rows**. 4,457 / 16 = 278.6 **Critical trade-row assignments per
campaign** — not deduplicated alert transitions, not unique Critical accounts, not review
cases. The earlier report statement of "278 Critical alerts per campaign" as review workload,
and any claim about whether that volume is manageable, are withdrawn. **The actual unique
transition-alert volume per campaign was not preserved as a locked aggregate metric and must
be measured during the shadow pilot.** The queue's deduplication to one current row per account
remains a tested software feature; it is not a validated historical workload number.

---

## 3. Abstention — CONFIRMATORY (rate) / DESCRIPTIVE (its breach rate)

| claim | saved value | where |
|---|---|---|
| holdout abstention rate | **15.07%** (4,747 of 31,498) | `sentinel.scope.abstention_rate` |
| development abstention rate | **17.55%** | artefact `abstention.development_rate` |
| breach-proxy rate among ABSTAIN rows | **42.24%** | `fade/Stage4_Holdout_Risk_TierDistribution.csv` |
| overall base rate | 43.08% | `sentinel.arm_A_sentinel.base_rate` |

**This is the evidence for "ABSTAIN means unknown, not safe."** Abstained rows breach at
42.24% against a 43.08% base rate — statistically indistinguishable from the population.
An abstention is an absence of information, not a clean bill of health.

Report the **15.07%** holdout figure as the observed rate; the 17.55% figure is development
and must be labelled as such.

---

## 4. Warning timing — CONFIRMATORY

Source: `ONELOOK_RESULT.json` → `sentinel.lead_time`

| claim | saved value |
|---|---|
| breaching account-campaigns (the denominator) | **2,005** |
| Red-or-above recall before the proxy event | **0.6244389027431422** → 62.4% |
| Red median warning | **3 trades**, 0.39041666 h → **≈23 minutes** |
| Red late-alert rate | **0.2995207667731629** → 30.0% |
| Critical recall before the proxy event | **0.40448877805486283** → 40.4% |
| Critical median warning | **2 trades**, 0.10055555 h → **≈6 minutes** |
| Critical late-alert rate | **0.3810110974106042** → 38.1% |

The "approximately 30–38% of Red/Critical alerts arrived too late" statement is the span of
those two rates (30.0% and 38.1%). **Population: account-campaigns that hit the proxy, not
trades.** This is warning usefulness, a different question from the band discrimination above,
and the report must not merge the two.

---

## 5. Cohorts — CONFIRMATORY, and predicted in advance

Source: `ONELOOK_RESULT.json` → `sentinel.cohorts`; expectation recorded pre-run in the same file

| cohort | n (scored rows) | PR-AUC | base rate | development expectation |
|---|---:|---:|---:|---:|
| returning person | 20,465 | **0.6170451564894498** → 0.6170 | 0.4296 | 0.6141 |
| first appearance | 6,274 | **0.5628323424027838** → 0.5628 | 0.4358 | 0.5493 |

The development expectation is recorded in `ONELOOK_RESULT.json` at
`sentinel.cohorts._expectation` and in `onelook/templates/SENTINEL_RESULT_TEMPLATE.md`,
both written **before the seal was opened**: *"development: returning 0.6141, first appearance
0.5493. If returning does not score highest here, that is a finding to report, not a number to
explain away."* Source of the development figures:
`stage4/innovation/C22_Stage4_Identity_Before_After_Report_v3.md` (returning n=22,189;
first appearance n=11,434).

**What this supports:** the ordering replicated out of sample, which is evidence the model is
reading something stable rather than fitting noise. **What it does not support:** any causal
claim, and any claim that personalisation works — personalisation was tested separately and
rejected (§8).

---

## 6. The locked fade gate — CONFIRMATORY, FAILED

Source: `onelook_run/fade/Stage4_Holdout_Result.json`

| claim | saved value |
|---|---|
| rule | `P4_GATE` — `prior_loss == 1 AND size_ratio > 1.3` |
| selected | **3,915** trades of 31,498 = **12.43%** coverage, 481 accounts, 1,228.54 lots |
| lot-weighted effect | **−5.841234310645156** → **−$5.84/lot** |
| 95% CI | **[−15.45934112352947, +4.303826392405861]** → [−15.46, +4.30] |
| p-value | **0.25537231384307846** → 0.2554 |
| campaigns positive | **6 of 16**, required 11 |
| equal-weighted (Stage 3 comparability) | +0.20/lot, [−13.60, +14.29] |
| dose-response secondary | not supported, one-sided p 0.7081 |
| verdict | **FAIL** — `"meaning": "no positive effect at this design's power"` |

**Hurdle is exactly zero**, because `reverseProfit` is already net of the master spread, C22's
execution spread and C22's commission. Projected MDE at 80% power was **$27.93/lot**.

**Wording rule.** This is a failure to validate at this design's power. It is **not** proof
that no behavioural edge exists, and the report must not say otherwise.

---

## 7. Directional fade sprint — DEVELOPMENT, both candidates rejected

Source: `stage4/directional_fade_sprint/evidence/DF_TwoModelComparison.csv` and
`DF_PromotionCriteria.csv`. Campaigns 33–66 only; **no 67–82 file was opened by this sprint.**

| candidate | n | coverage | $/lot | 95% CI | Holm p | MDE(80%) | positive campaigns | criteria failed |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| F1 directional linear | 4,476 | 13.12% | **+0.13** | [−16.55, +16.94] | 0.9860 | 24.02 | 13/24 | 5 of 11 |
| F2 nonlinear + Sentinel | 2,671 | 7.83% | **−12.91** | [−41.59, +14.23] | 0.7170 | 39.92 | 11/24 | 6 of 11 |
| fade everything | 34,126 | 100% | −3.36 | [−9.12, +2.85] | — | 8.70 | 10/24 | — |
| locked P4 gate (dev) | 4,217 | 12.36% | +2.86 | [−10.27, +16.03] | — | 18.81 | 12/24 | — |

Neither beat P4 on a paired comparison (F1 −2.73/lot, F2 −15.78/lot). MDEs of $24 and $40 per
lot dwarf anything observed — **a real $5/lot edge would have been invisible to this design.**

---

## 8. Personalisation — DEVELOPMENT, rejected

Source: `stage4/innovation/evidence/ModelP_Results.json`. Eligible rows 10,678 (31.7% of
scored); baseline SPR-A3 PR-AUC 0.6338 on that subset.

| configuration | ΔPR-AUC vs baseline | campaigns ahead | Δ after dropping best 3 |
|---|---:|---:|---:|
| SPR-P1 | −0.0092 | 6/15 | −0.0155 |
| SPR-P2 | −0.0096 | 8/15 | −0.0138 |
| SPR-P3 | +0.0002 | 8/15 | −0.0030 |
| SPR-P4 | −0.0087 | 6/15 | −0.0148 |

All four failed the pre-registered promotion criteria. The frozen model is campaign-local and
carries no person history.

---

## 9. Model development — DEVELOPMENT

Source: `stage4/innovation/evidence/ModelA_Results.json`, walk-forward on campaigns 33–66,
29 scored campaigns, 33,716 rows, base rate 0.4207.

| variant | PR-AUC | top-band lift | monotone bands |
|---|---:|---:|---|
| hand score (frozen) | 0.5164 | 1.411 | yes |
| SPR-A1 | 0.5875 | 1.670 | yes |
| SPR-A2 | 0.5879 | 1.672 | yes |
| **SPR-A3 — selected** | **0.5890** | 1.674 | yes |
| SPR-A4 | 0.5831 | 1.637 | yes |

Development PR-AUC 0.5890 → holdout 0.6039. The holdout came out slightly **above**
development, which is worth stating plainly rather than smoothing over.

---

## 10. Stage 1–3 history — DEVELOPMENT and CONFIRMATORY(failed)

Source: `STAGE4_HANDOFF.md` §2, `CONTEXT.md`, Stage 3 frozen results.

| claim | value | class |
|---|---|---|
| Stage 1: cohort loses; ≈96% commission, ≈4% directional | — | DESCRIPTIVE |
| Stage 2: 8 of 9 signals inflated by close-time leakage in `slPrice`/`tpPrice` | — | audit finding |
| Stage 2 surviving pattern: ≥2.5× escalation after a loss ≈ +$35.83/lot (n=1,403); after a win ≈ −$52.15/lot (n=1,249); difference ≈ $87.98/lot; 24 of 34 campaigns; sign-test p 0.024; the after-loss cell's own CI [−$4.04, +$73.90] | — | DEVELOPMENT, not independently conclusive |
| Stage 3 primary C2: 488 of 21,355 trades (2.29% coverage), −$3.54/lot, 95% CI [−66.84, +58.20], Holm p 1.0000, 7 of 14 campaigns vs 9 required | **FAIL** | CONFIRMATORY |
| Stage 3 primary MDE at 80% power | ≈$229.11/lot | — |
| Stage 3 shipped policy | `NO_ACTION` for every trade | — |

---

## 11. Identity and compliance — DESCRIPTIVE, no verdict

Source: `ONELOOK_RESULT.json` → `identity_coverage_pre_outcome`, `compliance`

| claim | value |
|---|---|
| trade rows matched to a person | 31,483 of 31,498 = **99.95%** |
| distinct persons | 2,041 |
| distinct campaign-accounts | 4,746 |
| people holding multiple accounts within one campaign | 16 |
| person-campaign blocks | 21; campaign-accounts flagged 48; maximum held by one person 5 |
| campaigns in which this appears | 11 of 16 |

Identity coverage was measured **before any outcome column was opened**. These are **review
flags pending C22 policy interpretation** — not proven compliance breaches, and not proof of
simultaneous account use. Identity is never a model predictor.

---

## 12. The product — SYNTHETIC

Source: `stage4/sentinel_product/evidence/`

| claim | value | where |
|---|---|---|
| product release | 1.1.3 | `engine.PRODUCT_RELEASE` |
| frozen artefact internal product_version | `sentinel-risk-product-1.1.0` — **do not "correct" this** | artefact field, hash-verified |
| product tests | **182 passed, 0 failed** | run 17 Sep in the fresh environment, after the corrective pass |
| fresh-environment checks | **12 of 12 passed** | `FRESH_ENV_PROOF.md` |
| canonical synthetic score digest | `a8a2741aad055ef3b0ea3eddd9b37e8cf03a707d5ed9b1f3c65f9933bd849f1b` | `canonical.py`, baseline from commit `9cb18ec` |
| runtime | Python 3.10.12 + exact pins | `requirements.txt` |

**Do not pool test counts across branches.** The Stage 4 innovation suite (284 passed, 5
skipped) can only run on `stage4-innovation-sprint`; it is reported separately or not at all.
Earlier drafts said "89 tests" and "643 total" — both obsolete.

---

## 13. Pilot measures — PROPOSED

Source: `stage4/sentinel_product/docs/C22_Sentinel_Shadow_Pilot.md`. Every figure in the pilot
section is a **measurement plan**, not an achieved outcome. No financial ROI, no retained
customers, no prevented breaches are claimed anywhere.

---

## 14. Figures that must never appear

| forbidden | why |
|---|---|
| "60.39% accuracy" | PR-AUC is not accuracy |
| "probability of breach" | the score is a ranking; there is no calibration layer |
| "Sentinel uses Platt calibration" | Platt scales the **hand-score baseline**, for a like-for-like Brier comparison |
| "prevented N breaches" / "saved $X" | nothing was intervened on; no outcome was changed |
| "proved there is no fade edge" | a null at this power is not proof of absence |
| "production ready" / "deployed" | it is a prototype for shadow evaluation |
| "confirmed compliance breach" | identity flags are pending C22 policy interpretation |
| 17.55% as the holdout abstention rate | that is the development rate; the holdout was 15.07% |
| "Sentinel uses completed market bars only" / "the in-progress minute is never used" | the frozen join takes the newest **strictly earlier** bar and can attach the candle containing the trade |
| "278 Critical alerts per campaign" as review workload | 4,457 is a count of Critical **trade rows**; no deduplicated alert population was preserved |
| "0.44 / 0.87 false alerts per breach caught" as an operational alert cost | it is `(1 − rate) / rate` over trade rows — a descriptive band ratio |
| "the alert volume is manageable" (or unmanageable) | no validated desk workload figure exists at any confidence |
| "0.17 of the distance from an uninformative ranking to a perfect one" | conflates an absolute gap (0.173) with a normalised one (0.304) |

---

## 15. The known live-time market-bar timing limitation — DISCLOSED, UNQUANTIFIED

Source: `stage4/code/market.py` (frozen, SHA-256
`b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089`), read but not modified.

`market.attach` calls `merge_asof(direction="backward", allow_exact_matches=False)`, which
returns the newest bar whose timestamp is **strictly earlier** than the trade. It does **not**
enforce `t_bar + 1min <= t_trade`. A bar stamped 10:31 covers 10:31:00–10:31:59 and closes at
10:32:00, so a trade opening at 10:31:20 is joined to the 10:31 bar — the candle containing it.

| what | status |
|---|---|
| the frozen evaluation and product may attach the final OHLC of the candle containing the trade | **confirmed by test** (`tests/test_market_bar_timing.py`) |
| affected frozen features | `mkt_vol_30m` (coefficient +0.0034), `mkt_bar_age_min` (−0.0026) |
| effect on the validated PR-AUC | **NOT QUANTIFIED** — no sensitivity analysis exists and none can be produced; the seal is spent |
| does it invalidate the saved one-look result? | **no** — that result stands as recorded, produced under the pre-registered protocol with this feature construction |
| is the effect immaterial? | **not claimed** — small coefficients are not evidence of a small effect |
| what must happen before operational shadow use | C22 provides only fully closed candles at each scoring instant, **or** the integration enforces a completed-candle cutoff — followed by appropriate revalidation |

The frozen module's own docstring describes the stricter rule and is inaccurate. It is left
unmodified because the module is frozen; the disclosure above and `docs/MODEL_CARD.md` are the
authoritative description, and a regression test pins the file's hash so the inaccuracy cannot
be quietly patched out of the record.

The directional-fade sprint built its **own** stricter anchor (`t_bar + 1min <= t_trade`,
observed median anchor age 1.46 min) rather than reuse `market.attach`. That stricter rule was
never back-ported into the Sentinel feature path.
