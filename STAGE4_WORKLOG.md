# C22 Stage 4 worklog

This is the chronological handoff channel between Claude, Codex, and Vedavit.

Do not rewrite earlier entries. Append a new dated entry after every material analysis, implementation, test, run, or decision. Detailed artefacts should live in Stage 4 folders and be linked from the entry.

## Entry template

### YYYY-MM-DD HH:MM SGT — Short task name

- **Agent:** Claude / Codex / Human
- **Objective:**
- **Starting state:** branch and commit, or working-tree description
- **Ending state:** branch and commit, or working-tree description
- **Files changed:**
- **Data read:** exact datasets and campaigns
- **Campaigns 67–82 outcome seal:** INTACT / AUTHORIZED OPEN / VIOLATED
- **Commands or notebooks executed:**
- **Tests and safeguards:**
- **Results:**
- **Errors and fixes:**
- **Decisions made:**
- **Decisions needed from Vedavit:**
- **Next recommended step:**

## Entries

### 2026-09-09 — Repository handoff channel created

- **Agent:** Codex
- **Objective:** Make Claude-to-Codex continuity work through Git instead of copied chat messages.
- **Starting state:** `main` at `887bbe6`; README and Stage 4 handoff changes were uncommitted.
- **Ending state:** local working tree contains `STAGE4_HANDOFF.md`, root `AGENTS.md`, `CLAUDE.md`, this worklog, and an updated `README.md`.
- **Files changed:** `README.md`, `AGENTS.md`, `STAGE4_HANDOFF.md`, `CLAUDE.md`, `STAGE4_WORKLOG.md`.
- **Data read:** No Stage 4 data. Existing Stage 3 README and context only.
- **Campaigns 67–82 outcome seal:** INTACT.
- **Commands or notebooks executed:** None.
- **Tests and safeguards:** Markdown patch passed `git diff --check`; Stage 3 artefacts were not modified.
- **Results:** A durable cross-agent handoff process now exists in the repository.
- **Errors and fixes:** None.
- **Decisions made:** Git files, not chat transcripts, are the source of truth for cross-agent work.
- **Decisions needed from Vedavit:** Commit/push the setup if Claude works from the remote rather than this exact local clone.
- **Next recommended step:** Start Claude in this repository, have it read `CLAUDE.md`, and require every material task to update this worklog and commit its artefacts.


### 2026-09-09 11:00 SGT (03:00 UTC) — Stage 4 pre-holdout build: protocol ready for lock

- **Agent:** Claude (Opus 5, Cowork)
- **Objective:** Complete the entire pre-holdout Stage 4 build in one pass — understand the prior work, design the strongest defensible strategy under C22's direction, compute power before validation, implement and test it, build the risk-desk prototype, and produce a protocol ready for Vedavit's approval.
- **Starting state:** `main` at `887bbe6`. Working tree carried Codex's uncommitted `AGENTS.md`, `CLAUDE.md`, `STAGE4_HANDOFF.md`, `STAGE4_WORKLOG.md` and a modified `README.md`. All preserved; none rewritten.
- **Ending state:** `main` + two new commits (Codex handoff preserved separately, then the Stage 4 build). 51 new files under `stage4/`.
- **Files changed:** new `stage4/` tree (spec, trials, code + 6 test modules, notebooks + generator, prototype, model, evidence, report, README, requirements, python-version); `.gitignore` extended to bar account-keyed and holdout output. No frozen Stage 3 artefact was modified — `stage4/evidence/Stage4_PreLock_Manifest.md` hashes seven of them as proof.
- **Data read:** User Trades campaigns **33–66 only** (46,520 trades, 502 accounts), via a development-only symlink view; `M1 XAUUSD C33 to C82.csv` (market prices only); the updated programme PDF. Campaigns 67–82: **filenames, formats, sizes, SHA-256 and header lines only**, recorded in `stage4/evidence/Stage4_Sealed_Data_Inventory.md`. User Data (Traders): filename/size/hash only — headers not read, folder declared out of scope.
- **Campaigns 67–82 outcome seal:** **INTACT.** No row value, outcome, label, coverage, correlation or subgroup was computed from them, and nothing about them informed any design choice. See the disclosed incident below.
- **Commands or notebooks executed:** `stage4/code/run_calibration.py`, `run_development.py`, `prototype/run_prototype.py`, `make_sealed_inventory.py`, `run_holdout.py` (refused, exit 2, as designed), the full Stage 4 pytest suite twice (dev-only view and shared folder), the frozen Stage 3 suite, and `notebooks/C22_Stage4_Development_and_Preflight.ipynb` executed end to end with zero errors. Unedited output in `stage4/evidence/runs/`.
- **Tests and safeguards:** **116 Stage 4 tests pass** (115 + 1 skip against the dev-only view, where the shared-folder seal test correctly skips). Covered: the executed current-field allow-list assertion (11 banned fields, one parametrised test each); single-row mutation of nine banned fields cannot change a prediction or a selection; invented outcome-derived columns are inert; truncation on both clocks; deleting every later campaign changes 0 of 46,520 feature values; equal timestamps excluded on both clocks with no id tie-break; row order changes nothing; all 16 sealed campaigns individually refused; three independent seal layers; loader failure modes (missing dir, sequence gap, duplicate file, 41/66 `.csv`, missing column, `amount ≤ 0`, mangled account ids); determinism and artifact-hash tamper detection; and **row-for-row equivalence with the audited Stage 3 `_predict_point` on all 46,520 development rows**, reproducing Stage 3's golden P1 count of 686 and its eligibility counters (8 equal-timestamp, 2 still-open, 7 zero-duration on ≤52). The frozen Stage 3 suite also passes **45/45** on this stack.
- **Results (all development, none validated):**
  - Locked primary `P4_GATE`: `prior_loss == 1 AND size_ratio > 1.3`. Coverage **12.145%** of all 46,520 trades (5,650), **14.731%** of the 38,355 history-eligible. Chosen from **coverage alone** over a 12-value grid fixed beforehand; 1.3 wins the primary criterion and both tie-breaks.
  - Power, computed **before** the seal: ~2,471 selected trades across ~461 accounts; **MDE $41.79/lot** inference-matched, **$69.19/lot** on Stage 3's method, versus Stage 3's **$229.11** — 5.5× / 3.3× better; **~67% power** at the hypothesised +$35.83/lot. Key finding: power is **account-limited, not trade-limited** — across C22's whole 10–15% band the account count moves only 451→470, so no threshold in the band materially improves it.
  - Development effect at the locked threshold: **+7.57/lot, 95% CI [−12.05, +27.87], p = 0.431, 19/34 campaigns**. **The interval spans zero: development shows no edge.**
  - Pre-declared dose-response inside the loss state: **−9.11 / −4.68 / +15.66 / +38.35** per lot across bands (1.0,1.3], (1.3,2.0], (2.0,2.5], >2.5 — monotone increasing, and negative where the locked rule mostly fires. Stage 2's original cell was 2.5×. **Not evidence** (seven thresholds inspected; 53–66 already opened) and registered as a secondary readout.
  - Candidates B (`P4_SCORE`, −1.29/lot) and C (`P4_COMBO`, +5.81/lot) both underperform the primary on development data. A fitted ML candidate was rejected before implementation on Stage 2's own `S2-RB01` evidence (fitted threshold −$881 vs +$6,539 exogenous).
  - Breach-risk prototype: tiers monotone in the realised-equity proxy — NORMAL 31.4% < ELEVATED 39.1% < HIGH 51.3% < CRITICAL 58.1%; ABSTAIN 43.7% sits above NORMAL by design.
- **Errors and fixes:**
  1. **DISCLOSED INCIDENT — campaigns 67–82 were loaded into memory once.** Running the frozen Stage 3 test suite with `C22_TRADES_DIR` pointed at the shared `User Trades` folder read all 50 campaign files, because `code/loader.py::load_panel` has no cutoff by default and C22 delivered the new campaigns into the same folder. **No holdout value was printed, aggregated, reported or used; no outcome, coverage, effect, label, correlation or subgroup was computed from them; no design decision was informed by them; the process exited and nothing was persisted.** Remedies applied: (a) a development-only symlink view containing campaigns 33–66 alone, outside the repository, now used for all Stage 4 and Stage 3 runs; (b) the Stage 4 loader is sealed at path level *before any file is opened*; (c) a regression test proves the Stage 4 loader refuses exactly what the Stage 3 loader accepted; (d) recorded in protocol §11. **The outcome seal is intact; the containment failure is disclosed rather than described as a near miss.**
  2. A prototype run wrote account-keyed development scores into `stage4/prototype/`. Contents overwritten immediately, file deleted, `.gitignore` extended, and the runner changed so account-keyed output is written only on explicit request to a path outside the repository; the worked-alert evidence now masks account ids.
  3. Walk-forward was quadratic (history regrouped per campaign); restricted to the `(account, campaign)` keys actually being scored — a pure speed-up, proven by an identity test.
  4. Verdict tiers in the prototype all collapsed to NORMAL: the tier list is written highest-first and was being applied in that order. Applied lowest-first.
  5. Campaign-consistency was a fixed count (11), which is trivially satisfied on the 34-campaign development era. Re-expressed as Stage 3's *proportion* (9/14), rounded up: 11 of 16, 22 of 34.
- **Decisions made (all logged in `stage4/trials/`, 38 rows):** threshold τ = 1.3 by the coverage rule and **not** revisited after the development effects were seen; confirmatory family of exactly one test; estimand, zero hurdle, account-clustered bootstrap B = 2,000 seed 42 and the NON-ESTIMABLE contract inherited unchanged; materiality floor declared at **$7.00/lot as a safety margin, not a measurement** (Stage 3's $26 explicitly not reused); campaign consistency ≥ 11/16; minimum coverage 5% for a verdict; User Data excluded; no fitted ML; the breach score reported as a **tier, never a probability**; three secondary readouts pre-declared (aggregate estimand, winsorised, dose-response).
- **Decisions needed from Vedavit:** (1) confirm τ = 1.3 stands despite development favouring ≥ 2.0; (2) confirm the $7.00/lot materiality floor, or set it to 0, or another figure; (3) accept ~67% power at the hypothesised effect, or direct a redesign; (4) confirm User Data stays out of scope; (5) authorise the one-look run, or not.
- **Next recommended step:** Vedavit reviews `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md` §12 and answers the five decisions. On approval: set `STAGE4_HOLDOUT_AUTHORIZED = True` in `stage4/code/seal.py`, export the authorisation phrase, and run `stage4/code/run_holdout.py` **exactly once**, against the shared `User Trades` folder. Then write the report from `stage4/report/C22_Stage4_Report_SCAFFOLD.md` — including if the answer is a null.
