# The exact one-look execution command

**NOT RUN. `STAGE4_HOLDOUT_AUTHORIZED` is `False` in source.** Reproduced here so that what
will eventually execute is reviewable *before* anyone is in a position to execute it.

> **Nothing in a fenced block on this page contains a `#` comment line.** Interactive `zsh`
> does not treat `#` as a comment by default, so a pasted comment becomes
> `zsh: command not found: #`. Every block here is safe to paste whole. Explanations live
> outside the blocks.
>
> **Use `python3`, not `python`.** macOS ships no bare `python`.

---

## The three gates

All three are required. **No two of them together open anything**, and a test asserts each.

**Gate 1 — the source flag.** In `stage4/code/seal.py`, exactly one line changes:

```python
STAGE4_HOLDOUT_AUTHORIZED = False
```

becomes

```python
STAGE4_HOLDOUT_AUTHORIZED = True
```

This edit is made in the **working tree** and is **never committed**. Preflight reads the
*committed* bytes of `seal.py` for every hash comparison, and separately proves the
working-tree difference is exactly this one line — same indentation, same line ending, and
restoring the committed line restores the file byte for byte. Any second edit, anywhere in
that file, refuses the run. Editing the variable in memory instead of in the file also
refuses the run: preflight checks that the loaded flag agrees with the file on disk.

**Gate 2 — the environment phrase.**

```
C22_STAGE4_HOLDOUT_AUTHORIZED=VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN
```

**Gate 3 — the authorised commit.**

```
C22_AUTHORIZED_ONELOOK_COMMIT=<the full 40-character commit Vedavit authorises>
```

Preflight requires `HEAD`, `origin/stage4-innovation-sprint` and this value to be the same
commit. The manifest deliberately does not name it: the manifest is part of that commit, so
naming it there would be circular.

---

## Step 1 — check the preconditions

Paste this block. It changes nothing.

```bash
cd ~/c22-stage3
git checkout stage4-innovation-sprint
git status --porcelain
git rev-parse HEAD
git rev-parse origin/stage4-innovation-sprint
git rev-parse main
```

Expected: `git status --porcelain` prints **nothing at all** at this point. `HEAD` and
`origin/stage4-innovation-sprint` print the same commit — that is the value for Gate 3.
`main` prints `0251f76658c8e8134e37b6e86afb0de63e83b0d6`.

## Step 2 — make the one authorised edit

```bash
cd ~/c22-stage3
python3 - <<'PY'
import pathlib
p = pathlib.Path("stage4/code/seal.py")
s = p.read_text()
old, new = "STAGE4_HOLDOUT_AUTHORIZED = False", "STAGE4_HOLDOUT_AUTHORIZED = True"
assert s.count(old) == 1, f"expected exactly one {old!r}, found {s.count(old)}"
p.write_text(s.replace(old, new))
print("authorisation line flipped; nothing else touched")
PY
git diff --stat
```

`git diff --stat` must show `stage4/code/seal.py | 2 +-` and nothing else. Doing the edit
this way rather than by hand is what guarantees the exact-diff check will pass.

## Step 3 — set the paths

```bash
cd ~/c22-stage3
export TRADES="$HOME/Documents/C22/C22 x VeNTUre 2026 /Datasets/User Trades"
export UD="$HOME/Documents/C22/C22 x VeNTUre 2026 /Datasets/User Data"
export M1="$HOME/Documents/C22/M1 XAUUSD C33 to C82.csv"
export C22_AUTHORIZED_ONELOOK_COMMIT="$(git rev-parse HEAD)"
ls -d "$TRADES" "$UD" && ls -l "$M1"
echo "authorised commit: $C22_AUTHORIZED_ONELOOK_COMMIT"
```

The `ls` lines are there so a wrong path fails here, visibly, instead of inside preflight.
Note the trailing space in the `C22 x VeNTUre 2026 ` folder name: it is real.

## Step 4 — run it, once

```bash
cd ~/c22-stage3
C22_STAGE4_HOLDOUT_AUTHORIZED=VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN \
python3 stage4/innovation/run_final_onelook.py \
    --trades-dir        "$TRADES" \
    --user-data-dir     "$UD" \
    --dev-user-data-dir "$UD" \
    --market-file       "$M1" \
    --out-dir           stage4/innovation/onelook/onelook_run
```

`--dev-user-data-dir` supplies campaigns 33–66 for one thing only: the returning /
first-appearance split, where a person counts as "returning" if seen in a strictly earlier
campaign, including a development one. It is **no longer** used for the hand score's Platt
mapping — that mapping is now frozen in the hashed baseline constants and applied
algebraically, so nothing is fitted during the run.

**Run it once.** No re-runs, no threshold adjustment, no re-fit, no "quick check first".

## Step 5 — reverse the edit

```bash
cd ~/c22-stage3
git checkout -- stage4/code/seal.py
git status --porcelain
```

---

## What happens if something is wrong

| condition | behaviour |
|---|---|
| any gate missing or wrong | exits 2, prints the refusal, opens no sealed file, **creates no output directory** |
| `seal.py` differs from its commit by anything other than the one authorisation line | exits 2 |
| the flag is patched in memory but not in the file | exits 2 |
| tree dirty beyond `seal.py` | exits 2 before any file is opened |
| `HEAD` ≠ `origin`, or ≠ `C22_AUTHORIZED_ONELOOK_COMMIT`, or `main` ≠ the locked commit | exits 2 |
| a pinned implementation file changed since the freeze | exits 2 |
| any hash mismatch | exits 2 |
| not exactly 16 + 16 files, or a duplicate, or an unknown extension | exits 2 |
| **any** failure after loading, at any stage | exits 3, the staging directory is destroyed, and the output directory contains **only** `ONELOOK_FAILURE.txt` |

Every computation happens inside a private staging directory. Results are published into
`onelook_run/` by a single atomic directory rename, and only after Sentinel, fade,
compliance **and** post-run re-verification have all succeeded. There is no state in which a
fade artefact, a JSON, a CSV, a log or a manifest survives a failed run.

## After it finishes

`stage4/innovation/onelook/onelook_run/` will contain:

```
ONELOOK_LOG.txt        the complete execution log, Sentinel then fade then compliance
ONELOOK_RESULT.json    every number, machine-readable, incl. the column ledger
RESULT_MANIFEST.md     sha256 of every output file, and of the log
fade/                  the locked runner's own artefacts, incl. FADE_STDOUT.txt
```

Then: revert the `seal.py` edit (Step 5) and commit the results on
`stage4-innovation-sprint`. **Not `main`.**

## Authorisation status

**FALSE.** This document is a description, not a permission. Nothing here has been executed
and the Campaign 67–82 analytical outcome seal is intact.
