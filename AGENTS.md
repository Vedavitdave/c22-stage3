# C22 repository instructions

Before taking any action, read `STAGE4_HANDOFF.md`, `CONTEXT.md`, and `README.md`.

`STAGE4_WORKLOG.md` is the cross-agent handoff channel. Inspect its newest entry when resuming work and append an entry after every material Stage 4 task. Material work must be saved in the repository rather than existing only in a Claude or Codex chat.

Campaigns 67–82 User Trades and User Data are sealed. Until `STAGE4_HANDOFF.md` records a locked Stage 4 protocol and Vedavit explicitly authorizes execution, do not open or inspect row values, load the files, run notebooks against them, or calculate any outcome, label, effect, subgroup, or correlation. Before lock, only filenames, file sizes, hashes, and headers/schema may be inspected.

Do not modify frozen Stage 3 specifications, executed notebooks, evidence, results, model artefacts, manifests, or submission files. Stage 4 changes belong in new Stage 4 files and must be recorded in the trials log.

At the scoring boundary, current-trade predictors must pass an executed fail-closed allow-list assertion. Current-trade close-time fields are banned. See `STAGE4_HANDOFF.md` for the timing rules and confirmed C22 field semantics.

Explain decisions to Vedavit in plain language before consequential runs. State the campaigns and fields that will be read and what remains sealed.

When asked to "sync with the repo," first inspect Git status and the current branch, then fetch/pull safely if the working tree permits it. Syncing does not authorize experiments or opening sealed data.

After syncing, review the commits and `STAGE4_WORKLOG.md` entries added since the last reviewed commit. Report what changed, what was run, what data was accessed, what results were produced, and which decisions require Vedavit.
