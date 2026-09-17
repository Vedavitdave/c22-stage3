# C22 veNTUre Stage 4 handoff

**Owner:** Vedavit Amit Dave (Solo 7)  
**Last updated:** 2026-09-09  
**Stage 4 deadline:** 2026-09-18

> ## ⚠️ SUPERSEDED — historical record only
>
> **This document describes the state on 2026-09-09, before the Stage 4 protocol was locked
> and before the one-look evaluation ran.** Its status line, its "not yet locked" sections and
> its proposed-direction sections are obsolete and must not be read as current.
>
> **What is current:** the newest entries in `STAGE4_WORKLOG.md`, the saved evidence under
> `stage4/innovation/onelook/onelook_run/`, the product documentation under
> `stage4/sentinel_product/docs/`, and the final submission in `stage4/submission_final/`.
>
> **What has happened since:** the protocol was locked; the Campaigns 67–82 one-look
> evaluation ran **once** and the seal is spent; Sentinel was validated and frozen; the fade
> gate failed; a direction-aware fade sprint rejected both candidates; the Sentinel product was
> built, corrected twice and released as 1.1.2; and the Stage 4 final submission was assembled
> on 2026-09-17.
>
> This file is preserved because it records the reasoning and the field-timing facts that were
> true at the time. Sections 1–4 (the project, Stages 1–3, confirmed field semantics, C22's
> feedback) remain accurate. **Section 6's seal status and Section 7's "proposed, not yet
> locked" are not.**

**Status (2026-09-09, superseded):** Stage 3 is complete. Stage 4 setup has begun. Campaigns 67–82 trade outcomes are sealed and must not be inspected until the Stage 4 protocol is locked and Vedavit explicitly authorizes the run.

This is the main continuity document for a new assistant or collaborator. Read it before opening data, changing code, or proposing tests. The detailed Stage 3 record remains in `CONTEXT.md`, `README.md`, `spec/`, `results/`, `trials/`, and `evidence/`.

## 1. The project in plain English

C22 supplied gold-trading records. The research question is whether information known when a trader opens a position can identify trades that C22 should fade (take the opposite side of), or otherwise help C22 manage risk.

The work must produce something C22 could use in real operations. The owner is aiming for a top-three finish and a possible continuing role with C22. Statistical honesty, live-time feasibility, and business usefulness are all required. A profitable-looking backtest obtained through repeated searching is not an acceptable result.

## 2. What happened in Stages 1–3

### Stage 1

Descriptive analysis found that the client cohort loses money. Roughly 96% of the loss was commission and roughly 4% directional. This was descriptive, not a predictive trading claim.

### Stage 2

Nine possible fade signals were explored. The later audit found that eight of the nine were inflated by close-time leakage: `slPrice` and `tpPrice` had been used as though they were known when the trade opened, but the supplied fields reflect information available only once the trade closes.

The most promising admissible Stage 2 pattern was conditional sizing behaviour:

- size escalation of at least 2.5 times the trader's prior same-campaign mean after a prior loss: approximately **+$35.83/lot** to the fade side, n = 1,403;
- the same behaviour after a prior win: approximately **−$52.15/lot**, n = 1,249;
- difference: approximately **$87.98/lot**;
- 24 of 34 campaigns showed the reversal, sign-test p = 0.024;
- the after-loss cell's own interval was **[−$4.04, +$73.90]**, so the positive cell was not independently conclusive.

These figures were exploratory and are motivation for a fresh test, not a validated result.

### Stage 3

Stage 3 reconstructed SL/TP habits using only previously closed trades, locked the specification, trained on campaigns 33–52, and opened campaigns 53–66 once.

Primary C2 result:

- selected 488 of 21,355 evaluation trades, approximately 2.29% coverage;
- effect: **−$3.54/lot**;
- 95% account-clustered interval: **[−$66.84, +$58.20]**;
- raw p = 0.9110; Holm-adjusted p = 1.0000;
- positive in 7 of 14 campaigns, below the predeclared 9 of 14 requirement;
- verdict: **FAIL**.

C1 and C3 were unsupported. C4 selected zero trades and was correctly reported as **NON-ESTIMABLE**, not as a zero effect. P1 was a training-only descriptive re-estimation and was not holdout validated. The shipped Stage 3 policy is `NO_ACTION` for every trade.

Stage 3's primary MDE was approximately **$229.11/lot at 80% power**. The intended effect was much smaller, so the primary test was underpowered. The result means failure to validate the exact rule, not proof that no edge exists.

## 3. Confirmed field-timing facts

C22 confirmed:

- `amount` is the complete entry position size. Partial closes are not represented. Treat trades as full open and full close.
- Only one position may be open at a time. To change the position, the trader must close it and open a new one.
- `openPrice` is therefore an immutable entry-time field.

Stage 3 rules that remain important:

- current-trade `slPrice` and `tpPrice` are not admissible as entry-time predictors;
- current-trade close price, close time, duration, profit, reverse profit, commission, swap, and any derived outcome are banned from predictors;
- historical outcomes may be used only when the historical trade closed strictly before the current trade opened;
- equal timestamps are not earlier and are excluded; trade IDs are not a timing tie-break;
- P1's prior lot mean uses the open clock: prior same-campaign trades with `prior.openDateTime < current.openDateTime`;
- P1's prior-loss state uses the close clock: `prior.closeDateTime < current.openDateTime`.

## 4. C22's Stage 3 feedback

C22's feedback was:

1. The locked-spec, one-look protocol was described as the template everyone should copy.
2. The Stage 2 loss-state finding — the same sizing behaviour at about +$36/lot after a loss and −$52/lot after a win — was described as the cleanest leakage-safe conditioning signal in the cohort.
3. The Stage 3 primary test failed because 2.3% coverage and an MDE of $229/lot left it unable to detect the expected modest effect reliably.
4. Stage 4 should re-scope to a loss-state size gate with approximately 10–15% coverage, calculate MDE before outcome access, and keep the rest of the locked one-look protocol.
5. The shrunken SL/TP habit reconstruction should become a risk-desk breach score rather than being forced to serve only as a binary fade signal.
6. The runtime current-field allow-list assertion must actually execute. The frozen confirmatory notebook declared it but did not run it. The shipped Stage 3 code does execute it and has tests, so this was an evidence-notebook enforcement gap, not evidence that Stage 3 leaked.

## 5. Stage 4 programme requirements

Stage 4 runs from 2026-09-07 through 2026-09-18 and is now the final stage. There will be no Stage 5.

The final submission requires:

1. one written report covering analysis, models explored, and conclusions;
2. one strategy framework or prototype, such as model logic, a rule system, or a simulation.

C22 doubled the data and asked teams able to perform walk-forward validation to choose that route.

New material announced by C22:

- Campaigns 67–82 in the User Trades folder;
- Campaigns 67–82 in the User Data folder;
- an updated veNTUre Programme Structure;
- one-minute XAUUSD market data covering campaigns 33–82.

## 6. Data locations and seal status

### Repository

`/Users/vedavitdaveicloud.com/c22-stage3`

This repository contains the retrospective Stage 3 history, specifications, code, tests, results, evidence, trials log, and submission artefacts. It also contains proprietary Stage 3 trade files and real account identifiers. It must remain private.

### Complete C22 folder

`/Users/vedavitdaveicloud.com/Documents/C22`

This is the complete local data and working-files folder. It is attached to the Codex local project as a secondary folder. Do not copy new proprietary data into Git without explicit authorization.

### Stage 4 market data already inspected

`M1 XAUUSD C33 to C82.csv` is market-only data. A basic structural check found:

- 202,145 rows;
- columns `t`, `Open`, `High`, `Low`, `Close`;
- UTC timestamps from 2026-02-09 16:28 through 2026-09-03 16:59;
- no nulls or duplicate timestamps;
- chronological ordering and no obvious OHLC inconsistencies;
- 156 gaps longer than one minute, likely session/weekend closures but requiring explicit alignment QA.

This file has no campaign, account, size, trade outcome, SL/TP, or profit fields. It cannot validate the Stage 4 strategy by itself.

### Sealed material

Campaigns 67–82 User Trades and User Data are the intended new evidence. Until the Stage 4 protocol is locked:

- do not load or inspect row values;
- do not calculate effects, returns, labels, correlations, coverage from outcome-dependent fields, or subgroup results;
- do not execute existing notebooks against them;
- do not include them in a broad automatic data scan;
- filename, file-size, hash, and header/schema-only inventory is allowed;
- do not treat the market-only OHLC file as permission to open user-trade outcomes.

The seal is lifted only when Vedavit explicitly authorizes the locked walk-forward execution.

## 7. Stage 4 direction — proposed, not yet locked

### Primary strategy candidate

The loss-state size gate:

> Consider fading a trader when the trader escalates position size and the most recent eligible prior trade was a loss.

The exact size threshold is not yet locked. It should be calibrated using campaigns 33–66 to produce approximately 10–15% coverage without selecting the threshold by Stage 4 profit. Coverage, operational frequency, and MDE must be computed before Campaigns 67–82 outcomes are opened.

### Preferred evaluation

Walk-forward evaluation is preferred if the official Stage 4 data layout supports it:

- Campaign 67 is scored using only campaigns 33–66;
- Campaign 68 is scored using only information available through Campaign 67;
- continue sequentially through Campaign 82;
- the update rule, thresholds, eligible history, and whether parameters refit must be declared before the first Stage 4 outcome is opened;
- no future campaign may influence an earlier prediction.

Campaigns 53–66 are no longer an untouched holdout. They may be used for Stage 4 development only if this reuse is stated openly.

### Risk-desk prototype

The existing shrunken habit-geometry work should be reframed as an explainable breach score. Possible components include abnormal size escalation, deviation from the trader's historical risk geometry, missing protection, and unusual combinations of sizing and geometry. The precise score is not yet specified.

Any current-order SL/TP component requires a genuinely entry-time SL/TP field. The existing current-trade `slPrice` and `tpPrice` remain inadmissible unless C22 supplies and confirms a new entry-time field. Historical closed-trade SL/TP can still support habit estimates.

### Runtime safety requirement

The Stage 4 model must execute a fail-closed allow-list assertion at the actual scoring boundary. The test must prove that adding or mutating banned current-trade fields cannot change a prediction. Merely declaring the list is insufficient.

## 8. Correct Stage 4 order of work

1. Sync the repository and record the starting commit.
2. Read this handoff, `CONTEXT.md`, `README.md`, the trials log, and the updated official programme document.
3. Inventory Campaigns 67–82 by filename, file size, hash, and headers only. Keep row values sealed.
4. Verify the Stage 4 schema and clarify any field-timing ambiguity with C22.
5. Reconstruct the loss-state sizing feature on campaigns 33–66 only.
6. Choose the size-gate calibration rule using coverage and business constraints, not Stage 4 returns.
7. Compute expected coverage and MDE before opening Stage 4 outcomes. Make unacceptable power a stop/redesign condition.
8. Specify the walk-forward update rule, estimand, costs, uncertainty method, success/failure criteria, and trials correction.
9. Specify the separate breach-score prototype and how C22 would use it.
10. Implement and execute leakage tests and the runtime allow-list assertion on development data.
11. Freeze hashes and produce a locked Stage 4 protocol.
12. Obtain Vedavit's explicit authorization.
13. Run campaigns 67–82 once according to the locked walk-forward protocol.
14. Report every result, including negative and non-estimable results, and do not tune after seeing the new outcomes.
15. Produce the final written report and strategy/risk prototype.

## 9. What must not happen

- Do not search hundreds of thresholds, models, or subgroups and report the winner.
- Do not use Campaigns 67–82 outcomes to design the model that will be judged on Campaigns 67–82.
- Do not silently alter a locked definition.
- Do not describe the Stage 3 result as proof that no edge exists.
- Do not promote the Stage 2 loss-state pattern as validated.
- Do not use current-trade close-time fields as predictors.
- Do not overwrite or rewrite frozen Stage 3 artefacts.
- Do not expose account-level rows or identifiers outside the private local environment.

## 10. Communication preferences

Vedavit wants explanations in plain language and needs to understand each decision rather than receive unexplained technical output. Lead with what a result means, why it matters to C22, and what decision follows. Define statistical terms such as coverage, MDE, confidence interval, and walk-forward when first used.

Before any consequential run, state exactly which campaigns and fields will be read, which outcomes remain sealed, and which files will be created or changed. Do not interpret a failed or underpowered test as proof that no useful signal exists.

## 11. First message for a new task

Use this:

> Read `AGENTS.md`, `STAGE4_HANDOFF.md`, `CONTEXT.md`, and `README.md`, then inspect Git status and the latest commits. Do not load, inspect, summarize, or execute Campaigns 67–82 User Trades or User Data beyond filenames, hashes, file sizes, and headers. Do not modify anything yet. First report the repository state, the Stage 1–3 history, the sealed-data boundary, the Stage 4 requirements, and the exact decisions still needed before the protocol can be locked.

## 12. Stage 3 source-of-truth files

- `CONTEXT.md`: detailed Stage 3 continuity and locked definitions;
- `spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md`: governing Stage 3 specification;
- `results/Stage3_Validation_Results.md`: formal result interpretation;
- `results/Stage3_Diagnostics_Summary.md`: post-holdout diagnostics;
- `trials/C22_Stage3_Trials_Log.csv`: full experiment record;
- `evidence/C22_Stage3_Holdout_Run_OUTPUT_2026-08-24.txt`: first successful holdout output;
- `code/`: shipped deterministic model and tests;
- `submission/`: frozen Stage 3 package.

