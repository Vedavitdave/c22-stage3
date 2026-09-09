# C22 veNTUre — Stage 3 (Vedavit Dave, Solo 7)

Leakage-safe validation of trade-fade signals on the C22 client trade panel.
Campaigns 33–66, 46,520 trades, 502 accounts.

**Status: Stage 3 complete and submitted. Result was a reported negative.
Stage 4 setup is underway; Campaigns 67–82 outcomes remain sealed.**

> This repository is a retrospective import, created 2026-09-09, of work carried out
> 2026-07 → 2026-08-26. Commits are grouped logically and dated from the artefacts'
> own timestamps; they are not the original working history, which did not exist in git.

---

## The result in one paragraph

None of the pre-declared candidate signals validated. The primary leakage-safe X1
reconstruction (C2) failed to reproduce the original headline effect: on the holdout
(campaigns 53–66, opened exactly once) it returned **−$3.54/lot**, 95% account-clustered
CI **[−66.84, +58.20]**, raw p = 0.9110, Holm p = 1.0000, positive in 7 of 14 campaigns
against a pre-declared ≥ 9/14 requirement. C1 carries no verdict. C3 was directionally
positive but statistically unsupported. C4 was **non-estimable** (zero coverage — effect,
CI and p undefined, *not* zero), so the original X7 is **unsupported, not refuted**.
P1 remains training-only descriptive and is not validated.

The design's minimum detectable effect was about **$229/lot at 80% power**, so this is an
**underpowered null** — a failure to validate, not proof that no edge exists. The frozen
policy is therefore **`NO_ACTION` on every trade**.

The policy **equals the do-nothing baseline by construction and cannot be claimed to beat it.**

---

## Why this repo exists

Two reasons, in order:

1. **A working base for Stage 4.** Everything Stage 4 must not silently re-litigate —
   the locked spec, the frozen model artifact, the one-time holdout evidence — is here
   under version control instead of scattered across a Documents folder.
2. **Cross-model continuity.** Read **[`STAGE4_HANDOFF.md`](STAGE4_HANDOFF.md) first**,
   followed by **[`CONTEXT.md`](CONTEXT.md)**, if you are picking this up cold. The Stage 4
   handoff records the new programme requirements, C22 feedback, sealed-data boundary,
   and next steps; `CONTEXT.md` preserves the detailed Stage 3 record.

---

## Layout

```
STAGE4_HANDOFF.md  START HERE for Stage 4, including the sealed-data rules
AGENTS.md          automatic repository instructions for assistants
CLAUDE.md           Claude-specific repository and handoff instructions
STAGE4_WORKLOG.md   chronological Claude/Codex handoff and run record
CONTEXT.md         detailed Stage 3 continuity and locked definitions
spec/           the locked validation spec, v1.0 -> v1.9, plus predictor methodology v0.1
code/           the shipped pipeline: model.py, run_model.py, reproduce_stage3.py,
                loader.py, config.py, tests/ (45 tests)
notebooks/      confirmatory + diagnostics notebooks, clean and executed
  build/        the generator scripts that produced them (s3core.py, build_nb*.py, ...)
results/        every regenerated number, plus Stage3_Validation_Results.md
model/          model_artifact.json — frozen, fitted on campaigns <= 52 only
stage1_2/       Stage 1/2 background. FINDINGS.md distils every significant prior
                result with its leakage verdict; stage2_submission/ is the curated
                Stage 2 deliverable (code, wave grids, temporal holdout, dictionary).
                Context only - superseded by Stage 3.
trials/         47-row trials log (every hypothesis tried across Stages 1-3)
brief/          the 3-page Stage 3 brief (docx + pdf)
evidence/       run logs, manifests, dry-run log, the failed first holdout attempt, diffs
data/trades/    the 34 campaign source files
docs/           the official Stage 3 problem statement
submission/     the frozen submission zip + manifest + compliance checklist
```

## Reproducing

Python 3.11.15; `pip install -r requirements.txt`.

```bash
# regenerate every number (~25 s)
python code/reproduce_stage3.py --data-dir "data/trades" --output-dir "./results"

# score every trade (~20 s)
python code/run_model.py --trades-dir "data/trades" --output "./predictions.csv"

# full test suite (45 tests, ~15 s)
export C22_TRADES_DIR="$PWD/data/trades"
cd code && python -m pytest tests/ -q
```

Six of the seven files in `results/` regenerate byte-identically.
`Stage3_Diagnostics_Summary.md` is static evidence from the diagnostics notebook, not script output.

Golden counts the suite asserts directly:

| Quantity | Expected |
|---|---|
| Training masks | C2 **541** · C1 **2,306** · C3 **1,491** · C4 **0** · P1 **686** |
| Evaluation masks | C2 **488** · C1 **1,572** · C3 **1,183** · C4 **0** |
| Evaluation effects/lot | C2 **−3.54** · C1 **+10.65** · C3 **+21.69** |
| `geometry_source` (eval) | account **9,475** · same_campaign **6,917** · blended **4,963** · cohort **0** |
| Prediction rows | **46,520**, every `decision` = `NO_ACTION` |
| C2 MDE @80% | **$229.11/lot** |

## Data

`data/trades/` holds C22's proprietary client trade files, and `results/Stage3_Model_Predictions.csv`
is keyed by real account IDs. **This repository is private and must stay private.**
Campaigns 41 and 66 must load from the re-issued `.xlsx` — the `.csv` exports for those two
mangled the ID columns.
