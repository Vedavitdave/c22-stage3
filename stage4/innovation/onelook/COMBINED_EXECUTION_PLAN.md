# Combined Campaign 67–82 one-look execution plan

**Status: PREPARED, NOT EXECUTED. Authorisation: FALSE.**
`STAGE4_HOLDOUT_AUTHORIZED` is `False` in source.

No Campaign 67–82 outcome, effect, relationship or model result has been viewed, computed,
retained or used in any design decision. It would not be accurate to say no byte of those
campaigns has ever been read, and this document does not say so: a previously disclosed
containment incident loaded rows into memory with no analysis, metric or output of any
kind, and a separately authorised metadata count read `accountId` only. The **analytical
outcome seal is INTACT**, which is the seal the validity of this test depends on.

This plan is the operational wrapper around two protocols that are already frozen. **It adds
no science.** It does not change a model, a threshold, a feature, a metric, a success rule, a
confidence procedure or a verdict rule, and it refits nothing.

| governing document | what it decides |
|---|---|
| `stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md` | the fade test: rule, estimand, hurdle, verdict table, one-look discipline |
| `stage4/innovation/C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md` | Sentinel: primary metric, success criterion, arms, cohorts, lead time, uncertainty |
| C22 Phase 1 rules | one account and one challenge cycle per trader — the compliance rule |

---

## 1. Three conclusions, and why they are kept apart

| | what it is | what it can decide |
|---|---|---|
| **Sentinel** | a predictive ranking over the realised-equity breach **proxy** | its own PR-AUC criterion, nothing else |
| **Fade** | the locked v1.3 confirmatory test | its own verdict table, nothing else |
| **Compliance** | a **direct rule finding**, not a prediction | nothing — it has no metric and no verdict |

A Sentinel result may never alter the fade verdict. Fade eligibility never enters Sentinel.
The compliance flag enters neither predictive metric — it reads a stated rule off the identity
table, so including it anywhere predictive would inflate that metric for free.

A fourth thing exists and is deliberately demoted: `run_holdout.py` section 9 evaluates the
**superseded hand-built risk prototype** that Sentinel replaced. It is inside a locked file
and is not edited, so its output is captured to `fade/FADE_STDOUT.txt` and reported only under
a **HISTORICAL / DESCRIPTIVE ONLY** heading. It is not a headline and is never compared with
Sentinel.

## 2. The runner

`stage4/innovation/run_final_onelook.py` — sha256 `8543e6c7dc6f5b6b07b3c28cf05f78e8e40468e5c3cebde1e67a11f55c9631a6`

It **reuses the frozen implementations and retypes no formula**: the fade test is executed by
calling `run_holdout.main()`, Sentinel by the frozen scorer plus
`onelook/sentinel_holdout.py`, compliance by `compliance.py`. A runner that reimplemented a
formula would be a fourth copy of it, and the copy that ran would not be the one reviewed.

**Nothing is printed until everything is computed.** Every stage writes into a buffer;
results reach a human only after all three computations finish. A partial run therefore shows
no number at all — a half-finished one-look run that displayed a fade result but not a
Sentinel result would invite exactly the decision the pre-registration exists to prevent.

## 3. Preflight — every gate, before a sealed byte is read

`onelook/preflight.py`. Any failure raises and the run stops having written nothing.

| gate | check |
|---|---|
| authorisation | source flag **and** environment phrase, both required; neither alone opens anything |
| branch | `stage4-innovation-sprint` |
| provenance | local `HEAD` equals `origin/stage4-innovation-sprint`; `main` equals `0251f76…` |
| working tree | clean, **except** the deliberate `seal.py` authorisation edit, which is the only tolerated change |
| locked artefacts | 20 files byte-identical to the v1.3 lock commit |
| Sentinel model | `model_sha256 07682fe5…` |
| Sentinel artefact | `artifact_sha256 23bd28b2…`, versions `sentinel-risk-model-1.0.0` / `sentinel-risk-product-1.1.0` |
| scorer | `sentinel.py` sha256, and the scorer re-verifies both artefact hashes itself |
| identity loader | `identity.py` sha256 |
| hand-score baseline | `sentinel_baseline_constants.json` sha256 `d1a2016e…` |
| pinned sources | 15 implementation files whose bytes decide a number |
| file scope | exactly **16** User Trades and exactly **16** User Data files, one per campaign 67–82, recognised extensions only |
| partition | no campaign outside 67–82 can enter; those filenames are resolved away unopened |

**Filename resolution only.** Preflight opens no campaign 67–82 file and its report contains
no path, no size and no content hash of any sealed data file — only counts and campaign
numbers.

## 4. Execution order, once authorised

1. Preflight (§3). Refuse and write nothing on any failure. **No output directory is
   created until preflight has passed.**
2. Create a private staging directory beside the output directory. Every file this run
   produces is written there and nowhere else until §4.13.
3. Resolve and validate filenames.
4. **Stage A — identity only.** Read `accountId` from the trade files (campaign comes from
   the filename) and `account`/`email` from User Data. Nothing else. No price, no P&L, no
   timestamp, no label is in memory at this point.
5. Join with the frozen identity loader (both formats, all 16 campaigns proved present
   exactly once) and **compute identity coverage**. Coverage in 67–82 is unknown in advance
   and is measured, never guessed. The column ledger records the order so the claim is
   checkable afterwards rather than merely asserted.
6. **Stage B — the full panel.** Only now are the outcome columns opened. Coverage is
   recomputed on the panel and must equal the pre-outcome figure exactly, and the two reads
   must agree on the multiset of (campaign, account) pairs, or the run is refused.
7. Build the locked pre-entry features using the artefact's frozen cohort constants.
8. Score frozen Sentinel. Arm B's points→probability mapping is read from the hashed
   baseline constants and applied algebraically; nothing is fitted.
9. Compute the locked fade result via `run_holdout.main()`, writing into staging.
10. Compute compliance counts, separately, from the identity roster.
11. Compose the report: Sentinel primary first, then the fade verdict, then compliance.
12. Re-verify every hash, and the seal source state, using the **same function** that ran at
    preflight.
13. **Only now** publish: one atomic directory rename moves the staged results into place,
    and only then is a number printed. On any failure at any step, the staging directory is
    destroyed and the only surviving file is `ONELOOK_FAILURE.txt`.

### On "one look"

The sealed files are read by **two** fixed, pre-registered code paths in one uninterrupted
execution: this runner's staged read, and the locked fade runner's own loader. Modifying the
locked runner to accept an in-memory frame would mean editing a locked implementation to
make a sentence true, which is the wrong way round, so the sentence is corrected instead.

No human receives any result between the two reads. No model, threshold, feature, estimand
or decision changes between them. **One look means one non-adaptive analytical evaluation**,
not one physical file read.

## 5. What is reported

**Sentinel** — primary PR-AUC; the success criterion (≥ 0.55 **and** strictly above the
corrected hand score on identical rows); arm B corrected hand score; ROC-AUC; Brier;
calibration by decile and by band; alert volume by band and by campaign; returning /
first-appearance / unmatched cohorts; Red and Critical lead time before the breach proxy;
recall before breach; too-late alert rate; person-clustered bootstrap (B = 2000, seed 42) with
a `(campaign, accountId)` sensitivity; false alerts per breach caught per band; and the two
standing statements — the output is a **ranking, not a literal probability**, and the target is
a **realised-equity proxy, not C22's official platform event**.

**Fade** — the locked v1.3 output unchanged: primary effect, confidence interval, campaign
sign count, coverage, MDE, tier table, secondary slope, and the exact locked verdict.

**Compliance** — people with multiple accounts in one campaign, person-campaign breach blocks,
accounts flagged, maximum accounts per person, campaign breakdown, and how many flagged
accounts traded. No PR-AUC, probability, interval or verdict is attached, and none can be.

## 6. Failure handling

See `FAILURE_PROCEDURE.md`. In short: a refusal writes nothing; a mid-run failure writes only
`ONELOOK_FAILURE.txt` with the complete traceback and no result of any kind; and in neither
case is the run repeated without Vedavit's instruction.

## 7. Rehearsal

`REHEARSAL_LOG.md` records a full rehearsal of this exact code path on campaigns 51–66 with
both authorisation gates **closed**. The rehearsal cannot select a model or change a
definition: it runs the same frozen artefacts and the same hashes.

## 8. Authorisation

**Not given.** `EXECUTION_COMMAND.md` states the exact phrase and command. Neither has been
run, and the runner refuses without both gates.

**Campaigns 67–82 outcome seal: INTACT.**
