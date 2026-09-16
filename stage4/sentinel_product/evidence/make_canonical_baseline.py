#!/usr/bin/env python3
"""Recompute the canonical score baseline from an isolated export of a past commit.

This is how `CANONICAL_BASELINE_9CB18EC` in `tests/test_sentinel_product.py` was established,
and it is runnable so the claim can be checked rather than taken on trust:

    python evidence/make_canonical_baseline.py 9cb18ec

It exports the commit with `git archive` into a temporary directory -- no checkout, no branch
switch, nothing touched in the working tree -- scores that code's synthetic campaign with
TODAY's canonical serialiser, and prints the digest alongside the current tree's.

The serialiser is deliberately taken from the working tree rather than from the export: the
question being asked is whether the MODEL's output changed, so both sides must be measured
with the same ruler.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCT = HERE.parent
REPO = PRODUCT.parents[1]

SCORE_SNIPPET = r'''
import sys, json
from pathlib import Path
root, serialiser, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
prod = root / "stage4" / "sentinel_product"
for p in (prod, prod / "demo", root / "stage4" / "innovation",
          root / "stage4" / "innovation" / "sentinel", root / "stage4" / "code",
          root / "code"):
    sys.path.insert(0, str(p))
sys.path.insert(0, str(serialiser))
import canonical as C
from sentinel_desk import score_campaign
D = prod / "demo" / "synthetic_campaign"
r = score_campaign(trades_path=D / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv",
                   market_path=D / "M1_XAUUSD_synthetic.csv")
out.write_text(C.canonical_json(r.events), encoding="utf-8")
print(C.canonical_digest(r.events))
'''


def score(root: Path, out: Path) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(SCORE_SNIPPET)
        script = f.name
    res = subprocess.run([sys.executable, script, str(root),
                          str(PRODUCT / "sentinel_desk"), str(out)],
                         capture_output=True, text=True)
    if res.returncode:
        raise SystemExit(f"scoring {root} failed:\n{res.stderr}")
    return res.stdout.strip().splitlines()[-1]


def main(commit: str = "9cb18ec") -> int:
    with tempfile.TemporaryDirectory() as td:
        export = Path(td) / "export"
        export.mkdir()
        tar = subprocess.run(["git", "-C", str(REPO), "archive", commit],
                             capture_output=True)
        if tar.returncode:
            raise SystemExit(f"git archive {commit} failed")
        subprocess.run(["tar", "-x", "-C", str(export)], input=tar.stdout, check=True)
        base_json = Path(td) / "base.json"
        cur_json = Path(td) / "cur.json"
        base = score(export, base_json)
        cur = score(REPO, cur_json)

        sys.path.insert(0, str(PRODUCT / "sentinel_desk"))
        import canonical as C                                    # noqa: E402
        import pandas as pd                                      # noqa: E402
        a = pd.DataFrame(json.loads(base_json.read_text())["rows"])
        b = pd.DataFrame(json.loads(cur_json.read_text())["rows"])
        cmp = C.compare(a, b)

        print(f"commit {commit} canonical digest : {base}")
        print(f"working tree canonical digest    : {cur}")
        print(f"digests equal                    : {base == cur}")
        print(f"column comparison equal          : {cmp['equal']}")
        print(f"max abs diff                     : {cmp['max_abs_diff']}")
        mism = {k: v for k, v in cmp["mismatched_cells"].items() if v}
        print(f"mismatched cells                 : {mism or 'none'}")
        return 0 if (base == cur and cmp["equal"]) else 1


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
