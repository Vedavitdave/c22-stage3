# The exact one-look execution command

**NOT RUN. Authorisation FALSE.** Reproduced here so that what will eventually execute is
reviewable *before* anyone is in a position to execute it.

---

## The two gates

Both are required. **Neither alone opens anything**, and a test asserts that.

**Gate 1 — source flag.** In `stage4/code/seal.py`, change exactly one line:

```python
STAGE4_HOLDOUT_AUTHORIZED = False     # -> True
```

This is the **only** uncommitted change preflight tolerates. Any other modified file refuses
the run.

**Gate 2 — environment phrase.**

```
C22_STAGE4_HOLDOUT_AUTHORIZED=VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN
```

## The command

```bash
cd ~/c22-stage3

# preconditions preflight will verify and refuse without
git checkout stage4-innovation-sprint
git status --porcelain            # must show ONLY stage4/code/seal.py
git rev-parse HEAD                # must equal origin/stage4-innovation-sprint
git rev-parse main                # must equal 0251f76658c8e8134e37b6e86afb0de63e83b0d6

TRADES="$HOME/Documents/C22/C22 x VeNTUre 2026 /Datasets/User Trades"
UD="$HOME/Documents/C22/C22 x VeNTUre 2026 /Datasets/User Data"
M1="$HOME/Documents/C22/M1 XAUUSD C33 to C82.csv"

C22_STAGE4_HOLDOUT_AUTHORIZED=VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN \
python stage4/innovation/run_final_onelook.py \
    --trades-dir        "$TRADES" \
    --user-data-dir     "$UD" \
    --dev-user-data-dir "$UD" \
    --market-file       "$M1" \
    --out-dir           stage4/innovation/onelook/onelook_run
```

`--dev-user-data-dir` supplies campaigns 33–66 for two things only: the returning /
first-appearance split (a person is "returning" if seen in a strictly earlier campaign,
including a development one) and the hand score's Platt mapping, which must be fitted on
development rows or the Brier comparison becomes a unit mismatch.

**Run it once.** No re-runs, no threshold adjustment, no re-fit, no "quick check first".

## What happens if something is wrong

| condition | behaviour |
|---|---|
| either gate missing | exits 2, prints the refusal, opens no sealed file, writes nothing |
| tree dirty beyond `seal.py` | exits 2 before any file is opened |
| local ≠ remote, or `main` ≠ the locked commit | exits 2 |
| any hash mismatch | exits 2 |
| not exactly 16 + 16 files, or a duplicate, or an unknown extension | exits 2 |
| failure after loading | exits 3, writes **only** `ONELOOK_FAILURE.txt` with the full traceback and **no result** |

## After it finishes

`stage4/innovation/onelook/onelook_run/` will contain:

```
ONELOOK_LOG.txt        the complete execution log, Sentinel then fade then compliance
ONELOOK_RESULT.json    every number, machine-readable
RESULT_MANIFEST.md     sha256 of every output file, and of the log
fade/                  the locked runner's own artefacts, incl. FADE_STDOUT.txt
```

Then: re-verify hashes (the runner does this itself and records it), **revert the `seal.py`
edit**, and commit the results on `stage4-innovation-sprint`. **Not `main`.**

## Reversal

The `seal.py` change is the one thing to undo:

```bash
git checkout -- stage4/code/seal.py
```

## Authorisation status

**FALSE.** This document is a description, not a permission. Nothing here has been executed
and campaigns 67–82 remain sealed.
