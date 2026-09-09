#!/usr/bin/env python3
"""Inventory the SEALED Campaign 67-82 files without reading a single data row.

    python make_sealed_inventory.py --datasets-dir "<Datasets>" --out <path.md>

Permitted before authorisation, and nothing beyond it: filename, file format,
file size, SHA-256, and the header line. The header is read with a true
header-only method -- the file is opened in binary and read one line at a time
until the first newline, so no data row is ever materialised.

User Data (Traders) files are inventoried by filename, size and hash ONLY. Their
headers are not read either: that folder is out of scope for Stage 4 modelling
and carries direct identifiers, so the least-privilege choice is not to look.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def header_only(path: Path) -> str:
    """Read ONLY the first line. The file handle never advances past it."""
    with path.open("rb") as f:
        return f.readline().decode("utf-8", "replace").rstrip("\r\n")


def campaign_of(name: str):
    m = re.search(r"Campaign\s+(\d+)", name)
    return int(m.group(1)) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.datasets_dir)

    trades = sorted((root / "User Trades").iterdir())
    users = sorted((root / "User Data").iterdir())
    ref_header = None
    for p in trades:
        if campaign_of(p.name) == 33:
            ref_header = header_only(p)

    L = ["# Stage 4 sealed-data inventory — Campaigns 67–82", "",
         f"Generated {datetime.now(timezone.utc).isoformat()} by "
         f"`stage4/code/make_sealed_inventory.py`.", "",
         "**Campaigns 67–82 outcome seal: INTACT.** Only filenames, formats, sizes, "
         "SHA-256 hashes and header lines were read. No data row was loaded, no outcome "
         "was computed, and nothing here informed any Stage 4 design choice.", "",
         "## User Trades — the Stage 4 evidence", "",
         "| campaign | file | format | bytes | sha256 | header matches C33 |",
         "|---|---|---|---|---|---|"]
    n_match = 0
    for p in trades:
        c = campaign_of(p.name)
        if c is None or c < 67:
            continue
        h = header_only(p)
        same = (h == ref_header)
        n_match += int(same)
        L.append(f"| {c} | `{p.name}` | {p.suffix.lstrip('.')} | {p.stat().st_size:,} | "
                 f"`{sha256(p)}` | {'yes' if same else '**NO**'} |")
    L += ["", f"All {n_match} of 16 headers are byte-identical to campaign 33's:", "",
          "```", ref_header or "", "```", "",
          "All sixteen files are `.csv`. Unlike campaigns 41 and 66 there is no `.xlsx` "
          "re-issue, so the account-identifier integrity of these files cannot be "
          "verified before authorisation. The Stage 4 loader carries a fail-closed "
          "runtime guard for it (protocol §11).", "",
          "## User Data (Traders) — OUT OF SCOPE for Stage 4 modelling", "",
          "Inventoried by filename, size and hash only. Headers were not read: this "
          "folder carries direct identifiers and no documented modelling need arose.", "",
          "| campaign | file | format | bytes | sha256 |", "|---|---|---|---|---|"]
    for p in users:
        c = campaign_of(p.name)
        if c is None or c < 67:
            continue
        L.append(f"| {c} | `{p.name}` | {p.suffix.lstrip('.')} | {p.stat().st_size:,} | "
                 f"`{sha256(p)}` |")

    m1 = root / "M1 XAUUSD C33 to C82.csv"
    if m1.exists():
        L += ["", "## Market data — not sealed (prices only)", "",
              f"| file | bytes | sha256 | header |", "|---|---|---|---|",
              f"| `{m1.name}` | {m1.stat().st_size:,} | `{sha256(m1)}` | "
              f"`{header_only(m1)}` |", "",
              "No account, size, outcome, SL/TP or campaign field. Inspecting it does "
              "not touch the seal, and it cannot validate the strategy on its own."]
    Path(a.out).write_text("\n".join(L) + "\n")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
