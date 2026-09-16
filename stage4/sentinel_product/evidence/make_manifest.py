#!/usr/bin/env python3
"""Write docs/SUBMISSION_MANIFEST.md -- every shipped product file with its SHA-256.

Regenerate:  python evidence/make_manifest.py
The manifest necessarily excludes itself.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCT = HERE.parent
sys.path.insert(0, str(PRODUCT))

import sentinel_desk.engine as E                        # noqa: E402

MANIFEST = PRODUCT / "docs" / "SUBMISSION_MANIFEST.md"
SKIP_DIRS = {"__pycache__", ".pytest_cache"}

GROUPS = [
    ("Engine", ["sentinel_desk/__init__.py", "sentinel_desk/engine.py",
                "sentinel_desk/canonical.py", "sentinel_desk/charts.py"]),
    ("Interfaces", ["dashboard.py", "score_campaign.py", "run_dashboard.sh",
                    "requirements.txt", "requirements-dev.txt", "README.md"]),
    ("Documentation", None),          # docs/*, filled in below
    ("Tests", None),                  # tests/*
    ("Synthetic demonstration", None),    # demo/*
    ("Evidence", None),               # evidence/*
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def collect(sub: str) -> list[Path]:
    root = PRODUCT / sub
    return sorted(p for p in root.rglob("*")
                  if p.is_file() and not SKIP_DIRS & set(p.parts) and p != MANIFEST)


def main() -> int:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    h = E.verify_model()

    out = [
        "# Submission manifest — C22 Sentinel", "",
        f"Generated {ts} by `evidence/make_manifest.py`. Every shipped file with its "
        "SHA-256. This manifest necessarily excludes itself.", "",
        f"* product release — `{E.PRODUCT_RELEASE}`",
        f"* product version (field inside the frozen artefact) — `{E.PRODUCT_VERSION}`",
        f"* model version — `{E.MODEL_VERSION}`",
        "", "---", "",
        "## The frozen model — verified before every scoring run", "",
        "These four hashes are pinned in `sentinel_desk/engine.py`. A mismatch in any one of "
        "them raises before a single score is produced.", "",
        "| what | sha256 |", "|---|---|",
        f"| model block | `{h['model_sha256']}` |",
        f"| artefact self-hash | `{h['artifact_sha256']}` |",
        f"| artefact file (`stage4/innovation/sentinel/sentinel_model_v1_1.json`) | "
        f"`{h['artefact_file_sha256']}` |",
        f"| scorer source file | `{h['scorer_file_sha256']}` |",
        "",
        "Verified at generation time: **"
        + ("all four match" if h["ok"] else f"MISMATCH {h['mismatches']}") + "**.",
        "", "---", "",
        "## Immutable upstream evidence — not produced by this product", "",
        "| file | sha256 |", "|---|---|",
    ]
    repo = PRODUCT.parents[1]
    for rel in ("stage4/innovation/onelook/onelook_run/ONELOOK_RESULT.json",
                "stage4/innovation/onelook/onelook_run/ONELOOK_LOG.txt",
                "stage4/innovation/onelook/attempt_1_SCHEMA_FAILURE_NOT_A_RESULT/"
                "ONELOOK_FAILURE.txt"):
        p = repo / rel
        if p.is_file():
            out.append(f"| `{rel}` | `{sha(p)}` |")
    out += ["",
            "The Campaigns 67–82 one-look evaluation was run once, under a spent seal. This "
            "product reads its published numbers and recomputes none of them. Campaigns "
            "67–82 were not rerun, reanalysed, subgrouped or retuned for this build.",
            "", "---", ""]

    named = {f for _, fs in GROUPS if fs for f in fs}
    for title, files in GROUPS:
        if files is None:
            sub = {"Documentation": "docs", "Tests": "tests",
                   "Synthetic demonstration": "demo", "Evidence": "evidence"}[title]
            paths = collect(sub)
        else:
            paths = [PRODUCT / f for f in files]
        paths = [p for p in paths if p.is_file()]
        if not paths:
            continue
        out += [f"## {title}", "", "| file | bytes | sha256 |", "|---|---|---|"]
        for p in paths:
            rel = p.relative_to(PRODUCT).as_posix()
            out.append(f"| `{rel}` | {p.stat().st_size:,} | `{sha(p)}` |")
        out.append("")

    # anything shipped but not listed above
    listed = set()
    for title, files in GROUPS:
        if files is None:
            sub = {"Documentation": "docs", "Tests": "tests",
                   "Synthetic demonstration": "demo", "Evidence": "evidence"}[title]
            listed |= {p.relative_to(PRODUCT).as_posix() for p in collect(sub)}
        else:
            listed |= set(files)
    everything = {p.relative_to(PRODUCT).as_posix() for p in PRODUCT.rglob("*")
                  if p.is_file() and not SKIP_DIRS & set(p.parts) and p != MANIFEST}
    missing = sorted(everything - listed - named)
    if missing:
        out += ["## Other shipped files", "", "| file | bytes | sha256 |", "|---|---|---|"]
        for rel in missing:
            p = PRODUCT / rel
            out.append(f"| `{rel}` | {p.stat().st_size:,} | `{sha(p)}` |")
        out.append("")

    out += ["---", "",
            "## Verify this manifest", "",
            "```bash", "cd stage4/sentinel_product",
            "python evidence/make_manifest.py     # regenerates; the diff should be empty",
            "sha256sum sentinel_desk/engine.py    # spot-check any row",
            "```", "",
            f"{len(everything)} files listed, excluding `__pycache__` and this manifest.", ""]

    MANIFEST.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {MANIFEST} ({len(everything)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
