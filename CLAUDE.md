# Claude working instructions for C22 Stage 4

Read these files before doing anything:

1. `AGENTS.md`
2. `STAGE4_HANDOFF.md`
3. `CONTEXT.md`
4. `README.md`
5. `STAGE4_WORKLOG.md`

The repository is the handoff channel between Claude and Codex. Do not leave material work only inside chat. Code, specifications, notebooks, results, run logs, and decisions must be saved here.

## Stage 4 seal

Campaigns 67–82 User Trades and User Data remain sealed until a Stage 4 protocol is locked and Vedavit explicitly authorizes execution. Before that authorization, only filenames, file sizes, hashes, and headers/schema may be inspected. Do not load row values, calculate outcomes, or run notebooks against those files.

The market-only one-minute OHLC file may be inspected for structure and data quality, but it does not authorize access to Campaigns 67–82 user-trade outcomes.

## Frozen Stage 3 record

Do not edit the frozen Stage 3 specifications, executed notebooks, results, evidence, manifests, model artefacts, or submission package. Create new Stage 4 files instead.

## Required end-of-task handoff

Before finishing any material task, append one entry to `STAGE4_WORKLOG.md` containing:

- UTC and Singapore timestamp;
- objective;
- starting and ending Git commit or working-tree state;
- files created or changed;
- exact campaigns and datasets read;
- whether Campaigns 67–82 outcomes remained sealed;
- commands/notebooks executed;
- tests and guard outcomes;
- numerical results, including negative and non-estimable results;
- errors and fixes;
- scientific or business decisions made;
- decisions still requiring Vedavit;
- recommended next step.

Also save the complete unedited output of consequential runs under a new Stage 4 evidence path. Never rely on the chat transcript as the only record.

## Git workflow

- Work from the shared repository `/Users/vedavitdaveicloud.com/c22-stage3` or its configured remote branch.
- Inspect `git status` before editing.
- Preserve unrelated and user-authored changes.
- Use descriptive commits. Never force-push or rewrite Stage 3 history.
- Do not commit raw new C22 data unless Vedavit has confirmed C22 permits repository storage.
- If asked to push, push the task's commits before reporting completion so Codex can sync and review them.

## Analysis rules

- Use campaigns 33–66 as Stage 4 development data only with explicit disclosure that campaigns 53–66 were previously opened.
- Compute coverage and MDE before any Campaign 67–82 outcome access.
- Treat unacceptable power as a stop/redesign condition, not merely a number to report.
- Execute the fail-closed current-field allow-list assertion at the scoring boundary.
- Log every explored hypothesis and configuration. Do not select a winner from an unlogged search.
- Explain recommendations to Vedavit in plain language.

