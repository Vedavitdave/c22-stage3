#!/usr/bin/env python3
"""Pre-run manifest: every hash that governs the combined one-look run.

    python stage4/innovation/onelook/make_prerun_manifest.py --write
    python stage4/innovation/onelook/make_prerun_manifest.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "stage4" / "innovation"))
sys.path.insert(0, str(REPO / "stage4" / "code"))

import preflight as PF                     # noqa: E402

OUT = HERE / "PRERUN_MANIFEST.md"
PACKAGE = ["stage4/innovation/run_final_onelook.py",
           "stage4/innovation/onelook/preflight.py",
           "stage4/innovation/onelook/sentinel_holdout.py",
           "stage4/innovation/onelook/pinned_hashes.json",
           "stage4/innovation/onelook/COMBINED_EXECUTION_PLAN.md",
           "stage4/innovation/onelook/EXECUTION_COMMAND.md",
           "stage4/innovation/onelook/FAILURE_PROCEDURE.md",
           "stage4/innovation/onelook/REHEARSAL_LOG.md",
           "stage4/innovation/onelook/templates/SENTINEL_RESULT_TEMPLATE.md",
           "stage4/innovation/onelook/templates/FADE_RESULT_TEMPLATE.md",
           "stage4/innovation/onelook/templates/COMPLIANCE_RESULT_TEMPLATE.md",
           "stage4/innovation/tests/test_onelook_runner.py"]
GOVERNING = ["stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md",
             "stage4/innovation/C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md",
             "stage4/innovation/sentinel/sentinel_model_v1_1.json",
             "stage4/innovation/sentinel/sentinel_baseline_constants.json",
             "stage4/model/stage4_model_artifact.json"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build() -> str:
    art = json.loads((REPO / PF.SENTINEL_ARTEFACT).read_text())
    bl = json.loads((REPO / PF.BASELINE_CONSTANTS).read_text())
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, text=True).stdout.strip()
    L = ["# Pre-run manifest — combined Campaign 67–82 one-look run", "",
         f"Generated {datetime.now(timezone.utc).isoformat()}.", "",
         "**NOT RUN. Authorisation FALSE. Campaigns 67–82 not opened.**", "",
         "Every hash below is verified by `onelook/preflight.py` before a sealed byte is "
         "read, and again after the run finishes.", "",
         "## Identities that decide a number", "", "| what | value |", "|---|---|",
         f"| branch | `{PF.BRANCH}` |",
         f"| package commit | `{head}` |",
         f"| locked `main` commit | `{PF.LOCKED_MAIN_COMMIT}` |",
         f"| Sentinel model version | `{art['model_version']}` |",
         f"| Sentinel product version | `{art['product_version']}` |",
         f"| **model_sha256** | `{art['model_sha256']}` |",
         f"| **artifact_sha256** | `{art['artifact_sha256']}` |",
         f"| hand-score baseline constants | `{bl['constants_sha256']}` |",
         f"| evaluation campaigns | {PF.HOLDOUT_CAMPAIGNS[0]}–{PF.HOLDOUT_CAMPAIGNS[-1]} "
         f"({PF.N_HOLDOUT_CAMPAIGNS} campaigns) |",
         f"| required files | {PF.N_HOLDOUT_CAMPAIGNS} User Trades + "
         f"{PF.N_HOLDOUT_CAMPAIGNS} User Data, one per campaign |",
         f"| bootstrap | B = 2000, seed 42 |", "",
         "## Governing documents and frozen artefacts", "",
         "| file | sha256 |", "|---|---|"]
    for rel in GOVERNING:
        L.append(f"| `{rel}` | `{sha(REPO / rel)}` |")
    L += ["", "## The execution package", "", "| file | bytes | sha256 |", "|---|---:|---|"]
    for rel in PACKAGE:
        p = REPO / rel
        L.append(f"| `{rel}` | {p.stat().st_size:,} | `{sha(p)}` |")
    L += ["", "## Pinned implementation files", "",
          "Bytes that decide a number. A change to any of these refuses the run.", "",
          "| file | sha256 |", "|---|---|"]
    for rel, h in sorted(PF.load_pins().items()):
        L.append(f"| `{rel}` | `{h}` |")
    L += ["", "## Seal state", "",
          "| | |", "|---|---|",
          "| `STAGE4_HOLDOUT_AUTHORIZED` | `False` |",
          f"| authorisation phrase | `{PF.seal.AUTHORIZATION_PHRASE}` |",
          f"| environment variable | `{PF.seal.AUTH_ENV_VAR}` |",
          "| campaigns 67–82 | **not opened, read, inspected, hashed, copied or scored** |",
          "", "Both gates are required; neither alone opens anything, and a test asserts it."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.write:
        OUT.write_text(build(), encoding="utf-8")
        print(f"wrote {OUT}")
        return 0
    txt = OUT.read_text(encoding="utf-8")
    bad = []
    for m in re.finditer(r"^\| `([^`]+\.(?:py|md|json))` \|(?: [\d,]+ \|)? `([0-9a-f]{64})` \|$",
                         txt, re.M):
        rel, h = m.group(1), m.group(2)
        p = REPO / rel
        if not p.exists():
            bad.append((rel, "MISSING"))
        elif sha(p) != h:
            bad.append((rel, "CHANGED"))
    for rel, why in bad:
        print(f"  {why}: {rel}")
    print(f"PRE-RUN MANIFEST {'OK' if not bad else 'MISMATCH'} -- {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
