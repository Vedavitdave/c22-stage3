#!/usr/bin/env python3
"""Regenerate or verify the Stage 4 pre-lock manifest.

    python verify_manifest.py --check     # exit 1 if any hash disagrees
    python verify_manifest.py --write     # regenerate

The manifest is what makes "nothing was edited after the protocol was declared
ready for lock" a checkable claim rather than an assertion. `--check` is the
command to run immediately before opening the seal, and again afterwards.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE4 = ROOT / "stage4"
MANIFEST = STAGE4 / "evidence" / "Stage4_PreLock_Manifest.md"
FROZEN_STAGE3 = ["code/model.py", "code/loader.py", "code/config.py",
                 "spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md",
                 "model/model_artifact.json", "results/Stage3_Validation_Results.md",
                 "trials/C22_Stage3_Trials_Log.csv"]


def tracked():
    skip = ("__pycache__", ".ipynb_checkpoints", ".pytest_cache")
    return sorted(p for p in STAGE4.rglob("*")
                  if p.is_file() and not any(s in str(p) for s in skip)
                  and p != MANIFEST)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write() -> int:
    files = tracked()
    L = ["# Stage 4 artefact manifest (pre-holdout)", "",
         f"Generated {datetime.now(timezone.utc).isoformat()} by "
         f"`stage4/code/verify_manifest.py`.", "",
         "**Campaigns 67-82 outcome seal: INTACT.** No Campaign 67-82 OUTCOME, summary, "
         "effect or statistic was read, retained or used to produce any file listed here. "
         "One authorised metadata count WAS performed on those files -- the `accountId` "
         "column only, campaign taken from the filename, under C22's explicit "
         "authorisation of 10 September 2026 -- and its aggregate results are in "
         "`Stage4_Sealed_Metadata_Counts.md`. Saying no sealed row was ever read would be "
         "inaccurate; saying no sealed outcome was read is accurate.", "",
         "Hashes are of the WORKING-TREE bytes as git stores them. `.gitattributes` "
         "normalises `*.csv` to LF on commit, so a CSV written with CRLF hashes "
         "differently before and after its first commit -- regenerate the manifest after "
         "committing, not before. (This bit us once on the trials log; the content was "
         "byte-identical modulo line endings.)", "",
         "SHA-256 of every Stage 4 artefact at the moment the protocol was declared ready "
         "for lock. Run `python stage4/code/verify_manifest.py --check` immediately before "
         "opening the seal, and again afterwards: together with the model artifact's own "
         "internal hash it is what lets *the model we locked* and *the model that produced "
         "the holdout numbers* be shown to be the same object rather than asserted to be.",
         "", "| file | bytes | sha256 |", "|---|---|---|"]
    for p in files:
        L.append(f"| `{p.relative_to(ROOT).as_posix()}` | {p.stat().st_size:,} | "
                 f"`{sha(p)}` |")
    L += ["", f"{len(files)} files.", "",
          "## Frozen Stage 3 artefacts referenced but NOT modified", "",
          "| file | sha256 |", "|---|---|"]
    for q in FROZEN_STAGE3:
        pp = ROOT / q
        if pp.exists():
            L.append(f"| `{q}` | `{sha(pp)}` |")
    MANIFEST.write_text("\n".join(L) + "\n")
    print(f"wrote {MANIFEST.relative_to(ROOT)} ({len(files)} files)")
    return 0


def check() -> int:
    if not MANIFEST.exists():
        print("MANIFEST MISSING"); return 1
    recorded = dict(re.findall(r"^\| `([^`]+)` \| [\d,]+ \| `([0-9a-f]{64})` \|$",
                               MANIFEST.read_text(), re.M))
    recorded.update(dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|$",
                                    MANIFEST.read_text(), re.M)))
    bad, missing, extra = [], [], []
    for rel, h in recorded.items():
        p = ROOT / rel
        if not p.exists():
            missing.append(rel)
        elif sha(p) != h:
            bad.append(rel)
    for p in tracked():
        if p.relative_to(ROOT).as_posix() not in recorded:
            extra.append(p.relative_to(ROOT).as_posix())
    for label, items in (("CHANGED", bad), ("MISSING", missing), ("UNRECORDED", extra)):
        for i in items:
            print(f"  {label}: {i}")
    total = len(bad) + len(missing) + len(extra)
    print(f"{'MANIFEST OK' if total == 0 else f'MANIFEST MISMATCH ({total})'} "
          f"-- {len(recorded)} entries checked")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--write", action="store_true")
    a = ap.parse_args()
    raise SystemExit(write() if a.write else check())
