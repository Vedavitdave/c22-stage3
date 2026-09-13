# Campaigns 67–82 — pre-registered evaluation protocol for C22 Sentinel, **v2**

**Supersedes** `C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED.md` (committed
`254b96c`), which froze a model whose identity layer read 20 of 34 User Data files. That
document is preserved and marked superseded; it is not deleted.

**Status: PRE-REGISTERED. Not run. Authorisation: FALSE.** Campaigns 67–82 have not been
opened, read, inspected, hashed, copied or scored. `STAGE4_HOLDOUT_AUTHORIZED` is `False` in
source and no runner on this branch can reach the holdout.

**This protocol is committed BEFORE Vedavit separately authorises the one-look run.** Nothing
below may change afterwards.

---

## 1. What changed since v1, and why

The User Data loader resolved its input with `glob("*.xlsx")`. C22 supplies all 34
development campaigns — 20 as `.xlsx`, 14 as `.csv` (campaigns 44–56 and 59). The loader read
20 and ignored 14 without raising. v1 of this protocol therefore froze a product whose
identity coverage was 60.4% when it should have been 99.69%.

**The model itself is unaffected and is not re-frozen.** Every SPR-A3 input is campaign-local,
and that is now asserted mechanically rather than argued: same row index, same row count, same
campaigns, same abstention mask, same labels, **bit-identical predictions (max change 0.0)**,
same 18 features in order, no identity column in the design matrix.

## 2. The frozen system

| | |
|---|---|
| artefact | `stage4/innovation/sentinel/sentinel_model_v1_1.json` |
| **model version** | `sentinel-risk-model-1.0.0` — **unchanged** |
| **model_sha256** | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` |
| **product version** | `sentinel-risk-product-1.1.0` — corrected loader + compliance layer |
| **artifact_sha256** | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |
| form | logistic regression, L1, C = 0.1, `class_weight=balanced`, 18 features, 16 non-zero |
| fitted on | campaigns **33–66** |
| bands | Green ≥ 0, Amber ≥ 0.5066, Red ≥ 0.6110, Critical ≥ 0.6997 (development quantiles) |

**Two hashes, deliberately.** `model_sha256` covers only what decides a score — target,
coefficients, preprocessing, feature set and order, bands, cohort constants.
`artifact_sha256` covers the whole product. v1.0.0 had a single hash that mixed the two, so
adding a product field changed what looked like a model hash; that is fixed, and the model
hash above is **identical** to the one computed the same way over v1.0.0's artefact.

**The identity loader is part of what is frozen.** Both formats, all 34 campaigns proved
present exactly once by filename before anything is opened, `account` and `email` only,
account ids as strings, trim-and-lowercase normalisation, salted `person_id`.

**Verification before a single row is scored:** recompute `model_sha256` and
`artifact_sha256`, confirm both match; confirm the scorer hash matches. On any mismatch,
**stop** — what is being tested is not what was pre-registered.

## 3. Primary metric and success criterion — unchanged from v1

**PR-AUC of the frozen model against the realised-equity breach proxy, on non-abstaining
campaign 67–82 trades.**

> **Success: PR-AUC ≥ 0.55, and strictly greater than the identity-corrected hand score's on
> the same rows.**

One primary, one look. Everything in §4–§9 is reported and none of it can change the verdict.

## 4. Comparisons — three arms, identical rows

| arm | what |
|---|---|
| **A** | `sentinel-risk-product-1.1.0` as frozen |
| **B** | the **identity-corrected hand score** (`hand_local`): declared weights, within-campaign habit inputs, cuts frozen at their 33–66 values. Development: PR-AUC 0.5144 |
| **C** | campaign-local SPR-A3 — identical to arm A by construction, stated so that no third thing can later be claimed to have been tested |

**Not tested: the personalised extension.** All four configurations failed the pre-registered
criteria on corrected data (§6 of the amendment). Spending a one-look test on a model that
already failed would be indefensible.

## 5. Calibration and alert volume

Reported, never a verdict: calibration by decile and by band; **absolute alert volume** in
trades and distinct campaign-accounts, per campaign and pooled; band shares against the
50/25/15/10 development design; the development-to-holdout shift in mean predicted score.

`class_weight=balanced` inflates predicted values. **The output is a ranking.** Any sentence
calling a band's score a breach probability is wrong. And the target is the realised-equity
**proxy** — equity below \$4,800 after the trade opens — **not C22's official platform breach
event**; that caveat travels with every number.

## 6. Cohorts

| cohort | definition | development PR-AUC |
|---|---|---:|
| **returning person** | `person_id` appears in a **strictly earlier** campaign | 0.6141 |
| **first appearance** | confirmed person, no strictly earlier campaign | 0.5493 |
| **unmatched account** | no confirmed person | n = 93, too few to read |

Each reported with its own PR-AUC, ROC-AUC, Brier, band table and alert volume. The
pre-registered expectation is that returning scores highest on 67–82 too; **if it does not,
that is a finding to report, not a number to explain away.**

Identity for 67–82 uses the same frozen loader and the same rules. **Person coverage in
67–82 is unknown and must not be guessed** — it is measured at run time and reported before
any metric is read. Note that 67, 72 and 77 are `.csv` and the rest `.xlsx`; the resolver
requires all 16 campaigns present exactly once and hard-fails otherwise, which is the check
that would have caught the original defect.

## 7. Lead time before breach

For each account-campaign where the proxy fires: trades and elapsed time between the first
Red (and separately first Critical) alert and the first breach; share of breaching
account-campaigns **ever** flagged Red or above beforehand; share flagged **only** on the
immediately preceding trade, i.e. too late to act on. A model with good PR-AUC and no lead
time is not operationally useful.

## 8. Uncertainty

**Person-clustered bootstrap, persons resampled whole, B = 2000, seed 42**, on the arm A
versus arm B PR-AUC difference and on each band's observed rate.
**`(campaign, accountId)`-clustered figures reported beside them as a sensitivity.** On
development the two differ modestly (fade SE 6.664 person vs 6.486 account), and the gap is
reported rather than argued away. Unmatched rows form singleton clusters; their share is
stated next to every interval that uses them.

## 9. Compliance — counted separately, and never mixed in

The deterministic multiple-account finding is reported as its own section: people in breach,
campaign-accounts flagged, maximum accounts per person, breaches per campaign, and how many
flagged accounts actually traded.

> **The compliance flag must never enter a predictive metric.** It reads C22's rule directly
> off the identity table, so including it would inflate Sentinel's PR-AUC for free and make
> every number downstream meaningless. `compliance.assert_not_a_feature` refuses it on
> presence at runtime, the frozen artefact declares `is_a_model_feature: false`, and tests
> assert the risk score is bit-identical with and without it.

Development baseline, for comparison only: **51 people, 57 person-campaign blocks, 118
campaign-accounts, max 4 accounts, 31 of 34 campaigns**; 28 of the flagged accounts placed
XAUUSD trades.

## 10. Three conclusions, kept apart

1. **Sentinel** — a predictive ranking, judged by §3.
2. **The fade test** — locked protocol v1.3, a separate confirmatory test with its own
   verdict table and its own one-look discipline. Unchanged by any of this work: its
   selections are mechanically identical across two successive identity changes (5,650
   selected, zero differences).
3. **Compliance** — a direct rule finding, not a prediction, with no verdict attached.

None may change another's conclusion, and no combined write-up may let a reader mistake one
for another.

## 11. Execution rules

1. Verify `model_sha256`, `artifact_sha256` and the scorer hash. Refuse on any mismatch.
2. Resolve the 67–82 User Data files and prove all 16 are present exactly once, by filename,
   before opening anything.
3. Run the identity join and report coverage **before** reading any metric.
4. Score **once**. No re-runs, no threshold adjustment, no re-fit, no "quick check first".
5. Re-verify all hashes afterwards.
6. Report §3 first, then §4–§9 in order. An unfavourable primary is reported exactly as it
   came out.
7. 67–82 User Data is opened **only** for the identity join and the compliance count, under
   the same rules: `account` and `email` only, hashed on read, never printed, never committed.

## 12. Authorisation

**FALSE.** This is a plan, not a permission. The seal opens only when Vedavit says so in
writing, after reviewing this protocol and the frozen artefact.

**Campaigns 67–82 outcome seal: INTACT.**
