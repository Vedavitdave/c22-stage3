#!/usr/bin/env python3
"""Pre-run manifest: every hash that governs the combined one-look run.

THE MANIFEST DOES NOT NAME ITS OWN COMMIT
-----------------------------------------
The first version of this manifest printed `git rev-parse HEAD` and called it "the package
commit". That was wrong twice over. It was wrong in fact -- the package was added in the
NEXT commit, so the manifest named its own parent -- and it was wrong in kind, because a
manifest that names the commit it is about to become cannot be correct: the hash does not
exist until the manifest is written, and writing the manifest changes it.

So the provenance is split three ways and nothing refers to itself:

  BASE / MODEL COMMIT      where the Sentinel model, the product and the identity
                           correction were established. Historical, fixed, printed here.
  IMPLEMENTATION FREEZE    the commit that froze the code that will run. Printed here, and
                           read from `freeze_ref.json` by preflight, which proves no pinned
                           implementation byte changed between it and HEAD.
  AUTHORISED COMMIT        the final pushed commit. NOT printed here, because this file is
                           part of it. It is supplied at run time in
                           C22_AUTHORIZED_ONELOOK_COMMIT, and preflight requires HEAD,
                           origin/<branch> and that value to be the same commit.

    python stage4/innovation/onelook/make_prerun_manifest.py --write
    python stage4/innovation/onelook/make_prerun_manifest.py --check
    python stage4/innovation/onelook/make_prerun_manifest.py --freeze-ref <commit>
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
BASE_MODEL_COMMIT = "01b6b960c95310e54a79a573732eb181fb0b7ecd"
FREEZE_REF = HERE / "freeze_ref.json"
# The manifest commit may touch ONLY these paths. Every one of them is a record ABOUT the
# implementation; none of them is implementation. preflight checks the actual diff against
# this list, so a fourth path appearing here in a future edit is a refused run, not a
# silently widened exception.
PERMITTED_AFTER_FREEZE = ["stage4/innovation/onelook/PRERUN_MANIFEST.md",
                          "stage4/innovation/onelook/freeze_ref.json",
                          "stage4/innovation/Stage4_Identity_Correction_Manifest.md"]

PACKAGE = ["stage4/innovation/run_final_onelook.py",
           "stage4/innovation/onelook/preflight.py",
           "stage4/innovation/onelook/staged_identity.py",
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
    freeze = json.loads(FREEZE_REF.read_text())["implementation_freeze_commit"] \
        if FREEZE_REF.exists() else "(not yet frozen)"
    L = ["# Pre-run manifest — combined Campaign 67–82 one-look run", "",
         f"Generated {datetime.now(timezone.utc).isoformat()}.", "",
         "**NOT RUN. `STAGE4_HOLDOUT_AUTHORIZED` is `False` in source. No Campaign 67–82 "
         "outcome has been viewed, computed, retained or used.**", "",
         "Every hash below is verified by `onelook/preflight.py` before a sealed byte is "
         "read, and again after the run finishes by the same function.", "",
         "## Provenance — three commits, none of them self-referential", "",
         "| role | commit | what it fixes |", "|---|---|---|",
         f"| base / model | `{BASE_MODEL_COMMIT}` | Sentinel model 1.0.0, product 1.1.0, "
         f"the identity correction and the corrected-input rerun. Historical. |",
         f"| implementation freeze | `{freeze}` | the exact bytes of the code that will "
         f"run. `preflight.check_implementation_freeze` proves no pinned file changed "
         f"between this commit and `HEAD`. |",
         "| authorised | **not printed here** | this manifest is part of that commit, so "
         "naming it here would be circular. It is supplied at run time in "
         "`C22_AUTHORIZED_ONELOOK_COMMIT` and must equal `HEAD` **and** "
         "`origin/stage4-innovation-sprint`. |",
         "", "## Identities that decide a number", "", "| what | value |", "|---|---|",
         f"| branch | `{PF.BRANCH}` |",
         f"| locked `main` commit | `{PF.LOCKED_MAIN_COMMIT}` |",
         f"| Sentinel model version | `{art['model_version']}` |",
         f"| Sentinel product version | `{art['product_version']}` |",
         f"| **model_sha256** | `{art['model_sha256']}` |",
         f"| **artifact_sha256** | `{art['artifact_sha256']}` |",
         f"| hand-score baseline constants | `{bl['constants_sha256']}` |",
         f"| baseline constants version | `{bl['version']}` |",
         f"| frozen Platt slope | `{bl['platt_calibration']['platt_slope']!r}` |",
         f"| frozen Platt intercept | `{bl['platt_calibration']['platt_intercept']!r}` |",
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
          "| `STAGE4_HOLDOUT_AUTHORIZED` in source | `False` |",
          f"| authorisation phrase | `{PF.seal.AUTHORIZATION_PHRASE}` |",
          f"| environment variable | `{PF.seal.AUTH_ENV_VAR}` |",
          f"| authorised-commit variable | `{PF.AUTHORIZED_COMMIT_ENV}` |",
          "| Campaign 67–82 **analytical outcome seal** | **INTACT** |",
          "",
          "Three gates are required and none alone opens anything: the source flag, the "
          "authorisation phrase, and the authorised commit. A test asserts each.", "",
          "### What the seal claim does and does not say", "",
          "No Campaign 67–82 outcome, effect, relationship or model result has been viewed, "
          "computed, retained or used in any design decision.", "",
          "It would not be accurate to say no byte of those campaigns has ever been read, "
          "and this manifest does not say it. Two events are on the record and are preserved "
          "rather than tidied away:", "",
          "1. **A disclosed containment incident (9 Sep 2026).** Running the frozen Stage 3 "
          "suite with `C22_TRADES_DIR` pointed at the shared folder loaded Campaign 67–82 "
          "rows into memory, because the Stage 3 loader has no cutoff by default. No value "
          "was printed, aggregated, reported or used; no outcome, coverage, effect, label, "
          "correlation or subgroup was computed; nothing was persisted; no design decision "
          "was informed by it. Remedied by a development-only view, a path-level seal and a "
          "regression test.",
          "2. **An authorised metadata count (11 Sep 2026).** With Vedavit's explicit "
          "authorisation and on C22's confirmation that the data was uploaded, "
          "`accountId` **and nothing else** was read from Campaigns 67–82 to obtain "
          "aggregate row and account counts; campaign came from the filename, identifiers "
          "were hashed on read and none was retained. All 24 other columns were refused.",
          "",
          "The seal that matters for the validity of the one-look test is the **analytical** "
          "one, and it is intact: nothing about how those campaigns behave has been seen, "
          "so nothing in this package could have been tuned to them."]
    return "\n".join(L) + "\n"


def write_freeze_ref(commit: str) -> str:
    """Record which commit froze the implementation. Written by the MANIFEST commit, which
    is why the freeze commit itself cannot contain it."""
    r = subprocess.run(["git", "rev-parse", "--verify", f"{commit}^{{commit}}"], cwd=REPO,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"not a commit: {commit}")
    full = r.stdout.strip()
    ref = {
        "implementation_freeze_commit": full,
        "purpose": ("the commit whose bytes are the implementation that runs. preflight "
                    "proves every pinned file is byte-identical at this commit and at HEAD, "
                    "so the manifest commit demonstrably changed no code."),
        "permitted_paths_changed_after_freeze": sorted(PERMITTED_AFTER_FREEZE),
        "authorised_commit": ("NOT recorded here. It is HEAD, it is supplied at run time in "
                              "C22_AUTHORIZED_ONELOOK_COMMIT, and preflight requires HEAD, "
                              "origin/stage4-innovation-sprint and that value to agree."),
        "written_utc": datetime.now(timezone.utc).isoformat(),
    }
    FREEZE_REF.write_text(json.dumps(ref, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return full


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--freeze-ref", metavar="COMMIT",
                   help="record COMMIT as the implementation freeze, then write the manifest")
    a = ap.parse_args()
    if a.freeze_ref:
        full = write_freeze_ref(a.freeze_ref)
        OUT.write_text(build(), encoding="utf-8")
        print(f"implementation freeze commit {full}")
        print(f"wrote {FREEZE_REF}")
        print(f"wrote {OUT}")
        return 0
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
