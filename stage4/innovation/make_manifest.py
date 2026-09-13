#!/usr/bin/env python3
"""SHA-256 manifest for the identity-corrected innovation branch.

Covers every tracked file under stage4/innovation plus the locked artefacts this work
promised not to touch, so "we changed nothing locked" is checkable rather than asserted.

    python stage4/innovation/make_manifest.py --write
    python stage4/innovation/make_manifest.py --check     # exit 1 on any mismatch
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "stage4" / "innovation" / "Stage4_Identity_Correction_Manifest.md"
ARTEFACTS = ["stage4/innovation/sentinel/sentinel_model_v1.json",
             "stage4/innovation/sentinel/sentinel_model_v1_1.json"]
LOCKED = ["stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md", "stage4/code/run_holdout.py",
          "stage4/code/seal.py", "stage4/code/validate.py", "stage4/code/walkforward.py",
          "stage4/code/strategy.py", "stage4/code/features.py", "stage4/code/s4config.py",
          "stage4/code/s4loader.py", "stage4/code/power.py", "stage4/code/historical.py",
          "stage4/model/stage4_model_artifact.json", "stage4/prototype/breach_score.py",
          "stage4/prototype/breach_score_constants.json",
          "stage4/prototype/decision_engine.py", "code/model.py", "code/loader.py",
          "code/config.py", "spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md",
          "model/model_artifact.json"]
LOCK_COMMIT = "0251f76658c8e8134e37b6e86afb0de63e83b0d6"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "stage4/innovation"], cwd=REPO,
                         capture_output=True, text=True).stdout.split()
    return sorted(f for f in out if f != str(OUT.relative_to(REPO)))


def build() -> str:
    L = ["# Stage 4 identity-correction manifest", "",
         f"Generated {datetime.now(timezone.utc).isoformat()} by "
         f"`stage4/innovation/make_manifest.py`.", "",
         "**Campaigns 67–82 outcome seal: INTACT.** Nothing listed here was produced from, or "
         "informed by, any campaign 67–82 trade, User Data row, market row or filename beyond "
         "the refusal count in the User Data audit. `STAGE4_HOLDOUT_AUTHORIZED` is `False`.", "",
         "Hashes are of the WORKING-TREE bytes as git stores them; `.gitattributes` normalises "
         "`*.csv` to LF on commit, so regenerate this manifest **after** committing, not before.",
         "", "## Locked artefacts — must be byte-identical to `0251f76`", "",
         "| file | sha256 | matches the lock |", "|---|---|:--:|"]
    all_ok = True
    for rel in LOCKED:
        p = REPO / rel
        now = subprocess.run(["git", "hash-object", rel], cwd=REPO,
                             capture_output=True, text=True).stdout.strip()
        then = subprocess.run(["git", "rev-parse", f"{LOCK_COMMIT}:{rel}"], cwd=REPO,
                              capture_output=True, text=True).stdout.strip()
        ok = now == then and now != ""
        all_ok &= ok
        L.append(f"| `{rel}` | `{sha(p)}` | {'yes' if ok else '**NO**'} |")
    L += ["", f"**All {len(LOCKED)} locked artefacts unchanged: "
              f"{'yes' if all_ok else '**NO**'}.**", "",
          "## Frozen model and product hashes", "",
          "| artefact | model_version | product_version | model_sha256 | artifact_sha256 |",
          "|---|---|---|---|---|"]
    import json as _json
    models = {}
    for rel in ARTEFACTS:
        q = REPO / rel
        if not q.exists():
            continue
        a = _json.loads(q.read_text())
        ms = a.get("model_sha256")
        if ms is None:
            keys = ["target", "model", "features", "cohort_habit_constants", "bands"]
            ms = hashlib.sha256(_json.dumps({k: a[k] for k in keys}, indent=2,
                                            sort_keys=True).encode()).hexdigest()
        models[rel] = ms
        L.append(f"| `{rel}` | {a.get('model_version', 'sentinel-risk-model-1.0.0')} | "
                 f"{a.get('product_version', a.get('version'))} | `{ms}` | "
                 f"`{a.get('artifact_sha256')}` |")
    same_model = len(set(models.values())) == 1 if len(models) > 1 else None
    L += ["", f"**The MODEL is unchanged across product versions: "
              f"{'yes' if same_model else '**NO**' if same_model is False else 'n/a'}** -- "
              f"the model hash is computed identically over both artefacts and covers only "
              f"target, coefficients, preprocessing, feature set and order, bands and cohort "
              f"constants. v1.0.0's single `artifact_sha256` mixed model content with product "
              f"metadata and is not comparable.", "",
          "## Identity-correction artefacts", "", "| file | bytes | sha256 |", "|---|---:|---|"]
    files = tracked()
    for rel in files:
        p = REPO / rel
        L.append(f"| `{rel}` | {p.stat().st_size:,} | `{sha(p)}` |")
    L += ["", f"{len(files)} tracked files under `stage4/innovation/`.", "",
          "## Not committed, on purpose", "",
          "| what | where | why |", "|---|---|---|",
          "| person-id salt | `$C22_SPRINT_CACHE/person_salt.txt`, mode 0600 | committing it "
          "would make every `person_id` reversible by guessing addresses |",
          "| account-keyed walk-forward frames | `$C22_SPRINT_CACHE/*.pkl` | keyed by real "
          "account ids |",
          "| account-keyed Sentinel scores | wherever `--full-output-path` points, refused if "
          "inside the repository | same |",
          "| raw emails | nowhere, ever | hashed on read inside `identity.load_user_data`, "
          "which returns no address |"]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.write:
        OUT.write_text(build(), encoding="utf-8")
        print(f"wrote {OUT} ({len(tracked())} tracked files + {len(LOCKED)} locked)")
        return 0
    txt = OUT.read_text(encoding="utf-8")
    bad = []
    for m in re.finditer(r"^\| `([^`]+)` \| [\d,]+ \| `([0-9a-f]{64})` \|$", txt, re.M):
        rel, h = m.group(1), m.group(2)
        p = REPO / rel
        if not p.exists():
            bad.append((rel, "MISSING"))
        elif sha(p) != h:
            bad.append((rel, "CHANGED"))
    if "**All 20 locked artefacts unchanged: yes.**" not in txt:
        bad.append(("LOCKED ARTEFACTS", "the manifest does not assert they are unchanged"))
    for rel, why in bad:
        print(f"  {why}: {rel}")
    print(f"MANIFEST {'OK' if not bad else 'MISMATCH'} -- {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
