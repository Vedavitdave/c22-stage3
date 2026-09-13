# Campaigns 67–82 — pre-registered evaluation protocol for C22 Sentinel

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


**Status: PRE-REGISTERED. Not run. Campaigns 67–82 are sealed and have not been opened,
loaded, inspected, hashed, copied or scored.** `STAGE4_HOLDOUT_AUTHORIZED` is `False` in
source and no runner in this branch can reach the holdout.

**This protocol and the frozen model are committed BEFORE Vedavit separately authorises the
one-look run.** Nothing below may change afterwards. If it changes, the run has not happened
yet and the changed version is the one that must be committed first.

---

## 1. The frozen model

| | |
|---|---|
| artefact | `stage4/innovation/sentinel/sentinel_model_v1.json` |
| version | `sentinel-risk-1.0.0` |
| `artifact_sha256` | `c30eabd53d619fc1330bfcc910e9e68e5b6babd954fcb3117f4a09f0baa5f4f9` |
| scorer | `stage4/innovation/sentinel/sentinel.py`, hash recorded in the artefact's `provenance` |
| form | logistic regression, L1, C = 0.1, `class_weight=balanced`, 18 features, 16 non-zero |
| fitted on | campaigns **33–66**, all of it |
| bands | quantile cuts of the development score distribution: Green ≥ 0, Amber ≥ 0.5066, Red ≥ 0.6110, Critical ≥ 0.6997 |

The hash covers the model-determining content only; timestamp and git commit sit in
`provenance`, outside it, so re-freezing an identical model reproduces the same hash. A test
asserts that.

**Verification at run time, before a single row is scored:** recompute `artifact_sha256`,
confirm it equals the value above, and confirm the scorer hash matches. If either differs,
**stop** — the model being tested is not the model that was pre-registered.

## 2. Primary metric and success criterion

**Primary: PR-AUC of `sentinel-risk-1.0.0` against the realised-equity breach proxy, on
non-abstaining campaign 67–82 trades.**

> **Success criterion, fixed now: PR-AUC ≥ 0.55, and PR-AUC strictly greater than the
> identity-corrected hand score's on the same rows.**

0.55 is set deliberately below the development figure of 0.5890 and above the development
hand score's 0.5144. A model that generalises should land between them; demanding 0.589 on
fresh data would be demanding that nothing regress, which nothing does.

**One primary. One look.** Everything in §3–§8 is reported and none of it can change the
verdict. This is the same family-size-one discipline as locked v1.3, for the same reason.

## 3. Comparisons — three arms, identical rows

| arm | what |
|---|---|
| **A** | `sentinel-risk-1.0.0`, frozen, as shipped |
| **B** | the **identity-corrected hand score** (`hand_local`): declared weights unchanged, within-campaign habit inputs, its two distribution-dependent cuts frozen at their campaign-33–66 values |
| **C** | **campaign-local SPR-A3 refit** — the same form refitted on campaigns 33–66 only, i.e. arm A. Reported as identical by construction, which is the point: the shipped artefact *is* the campaign-local model, and stating that prevents a later claim that some third thing was tested |

All three score the same rows, with the same abstention rule, so no arm is advantaged by a
different denominator.

**Not tested:** the personalised extension. All four configurations failed their
pre-registered promotion criteria on campaigns 33–66 (§7 of the personalisation protocol),
so they are not carried to fresh data. Spending a one-look test on a model that already
failed would be indefensible.

## 4. Calibration and alert volume

Reported, never a verdict:

- calibration by decile of predicted score, and by band, against the observed proxy rate;
- **absolute alert volume**: trades and distinct campaign-accounts in each band, per campaign
  and pooled — the number a desk actually has to staff;
- **band shares against the development design** (50 / 25 / 15 / 10). A band that drifts to a
  materially different share is a finding about the population, not a failure of the model,
  and is reported as such;
- the development-to-holdout shift in mean predicted score.

`class_weight=balanced` inflates predicted values, so **the output is a ranking**. Any
sentence in the final report that calls a band's score a breach probability is wrong.

## 5. Cohort breakdown

Reported separately, each with its own PR-AUC, ROC-AUC, Brier, band table and alert volume:

| cohort | definition |
|---|---|
| **returning person** | the `person_id` appears in at least one campaign **strictly earlier** than the scored campaign, including campaigns 33–66 |
| **first appearance** | confirmed person, no strictly earlier campaign |
| **unmatched account** | no confirmed person (no User Data file, or no match) |

On campaigns 33–66 these split 13,427 / 9,098 / 18,385 scored rows and the model performed
**better on returning people** (PR-AUC 0.6296 vs 0.5154; ROC 0.7030 vs 0.6478, so part of the
gap is base rate and part is genuine ranking). The pre-registered expectation is therefore
that the returning cohort scores highest on 67–82 too. **If it does not, that is a finding to
report, not a number to explain away.**

Identity for 67–82 is established by the same join, under the same rules: normalize by trim
and lowercase only, `(campaign, accountId)` many-to-one onto one identity row, hard-fail on a
key mapping to more than one person, unmatched accounts given campaign-scoped singletons and
never treated as persistent. Person coverage in 67–82 is **unknown and must not be guessed**;
it is measured at run time and reported before any metric is read.

## 6. Lead time before breach

For each account-campaign where the breach proxy fires, measure **how many of that account's
trades before the first breach were already flagged**, per band:

- trades between the first Red (and separately first Critical) alert and the first breach;
- elapsed wall-clock time between them;
- share of breaching account-campaigns that were **ever** flagged Red or above before the
  breach — the recall a desk actually experiences;
- share flagged **only on the trade immediately preceding** the breach, i.e. warnings that
  arrived too late to act on.

A model with good PR-AUC and no lead time is not operationally useful, and this is the section
that would reveal it.

## 7. Uncertainty

**Person-clustered bootstrap, persons resampled whole, B = 2000, seed 42**, on:

- the PR-AUC difference between arm A and arm B;
- the observed proxy rate in each band.

`(campaign, accountId)`-clustered figures are reported beside them as a sensitivity. Unmatched
rows form singleton clusters, which mildly understates correlated uncertainty; the share of
such rows is stated next to every interval that uses them.

## 8. Operational usefulness of each band

For each of Green / Amber / Red / Critical: observed proxy rate, lift over base, share of all
breaching account-campaigns captured, alerts per campaign, and the false-alert count a desk
would work through per breach caught. **A band that cannot be staffed is not useful however
good its lift**, and the report says so in those terms.

## 9. The fade result, kept clearly secondary

Locked protocol v1.3 governs the fade test. It is a **separate** confirmatory test with its own
verdict table and its own one-look discipline, and it is unchanged by anything in this branch —
the identity correction left its selections mechanically identical (5,650 selected, zero
differences on campaigns 33–66).

If both are run in the same session, the Sentinel result **cannot** change the fade verdict and
the fade result cannot change the Sentinel verdict. In any combined write-up the fade test is
the primary Stage 4 scientific result and Sentinel is the risk-desk product; a reader must not
be able to mistake one for the other. Fade eligibility is reported beside the risk band and is
never an input to it — a test asserts that.

## 10. Execution rules

1. Verify the artefact and scorer hashes. Refuse to proceed on any mismatch.
2. Run the identity join on 67–82 and report coverage **before** reading any metric.
3. Score **once**. No re-runs, no threshold adjustment, no re-fit, no "quick check first".
4. Re-verify the hashes after the run and confirm the artefact is byte-identical.
5. Report §2 first, then §3–§8 in order. An unfavourable primary is reported as it came out,
   in the same sentence it would have had if it were favourable.
6. Campaigns 67–82 User Data is opened **only** for the identity join, under the same
   no-raw-email rules: hashed on read, never printed, never committed.

## 11. What still requires explicit authorisation

Everything in this document. It is a plan, not a permission. The seal opens only when Vedavit
says so in writing, after reviewing this protocol and the frozen artefact.

**Campaigns 67–82 outcome seal: INTACT.**
