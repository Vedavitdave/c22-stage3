"""Campaign file resolution and panel loading.

Two correctness concerns, carried over from the audited Stage 2 loader:

1. Campaigns 41 and 66 exist twice on disk -- a corrupt .csv (ID columns collapsed to
   scientific notation) and a re-issued .xlsx. Reading the .csv would silently destroy
   the ID columns, so .xlsx is REQUIRED for those campaigns.
2. ID columns must be read as strings; pandas will parse a 19-digit integer as float64
   and lose low-order digits without warning.

The trades directory is always an argument. No absolute paths.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from config import ID_COLS, XLSX_PREFERRED_CAMPAIGNS


def _campaign_number(filename: str) -> int | None:
    m = re.search(r"Campaign\s+(\d+)", filename)
    return int(m.group(1)) if m else None


def resolve_source_files(trades_dir: str | Path) -> dict[int, Path]:
    """Map campaign number -> the file that must actually be read.

    Reads no file contents: this is a directory listing only, so scope can be
    validated before any data is opened.
    """
    trades_dir = Path(trades_dir)
    if not trades_dir.is_dir():
        raise RuntimeError(f"DATA ERROR: trades directory not found: {trades_dir}")
    by_campaign: dict[int, list[Path]] = {}
    for path in sorted(trades_dir.iterdir()):
        if path.suffix.lower() not in {".csv", ".xlsx"} or path.name.startswith("~$"):
            continue
        c = _campaign_number(path.name)
        if c is not None:
            by_campaign.setdefault(c, []).append(path)

    resolved: dict[int, Path] = {}
    for c, paths in by_campaign.items():
        if c in XLSX_PREFERRED_CAMPAIGNS:
            xlsx = [p for p in paths if p.suffix.lower() == ".xlsx"]
            if not xlsx:
                raise RuntimeError(
                    f"DATA ERROR: campaign {c} must load from the re-issued .xlsx "
                    f"(the .csv export is corrupt); found only "
                    f"{[p.name for p in paths]}")
            resolved[c] = xlsx[0]
        else:
            resolved[c] = sorted(paths, key=lambda p: p.suffix.lower())[0]
    return resolved


def load_panel(trades_dir: str | Path, max_campaign: int | None = None) -> pd.DataFrame:
    """Load campaign files, optionally only those at or below `max_campaign`.

    Files above the cutoff are DISCARDED BEFORE BEING READ -- filtering after a full
    load would read excluded rows into memory.
    """
    resolved = resolve_source_files(trades_dir)
    selected = {c: p for c, p in resolved.items()
                if max_campaign is None or c <= max_campaign}
    if not selected:
        raise RuntimeError(
            f"DATA ERROR: no campaign files at or below {max_campaign} in {trades_dir}")

    frames = []
    for c, path in sorted(selected.items()):
        dtype = {col: str for col in ID_COLS}
        df = (pd.read_excel(path, dtype=dtype) if path.suffix.lower() == ".xlsx"
              else pd.read_csv(path, dtype=dtype))
        df["campaign"] = c
        df["source_file"] = path.name
        frames.append(df)

    panel = pd.concat(frames, ignore_index=True)
    for col in ("openDateTime", "closeDateTime"):
        panel[col] = pd.to_datetime(panel[col], utc=True, format="mixed")

    # Decision order: within an account-challenge, order by WHEN THE DECISION WAS MADE
    # (open time). Close-time ordering would both drop positions already held and admit
    # trades not yet placed.
    panel = panel.sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"], kind="mergesort"
    ).reset_index(drop=True)
    panel["trade_seq"] = panel.groupby(["accountId", "campaign"]).cumcount()
    panel["row_id"] = (panel["accountId"].astype(str) + "|" + panel["campaign"].astype(str)
                       + "|" + panel["trade_seq"].astype(str))
    if max_campaign is not None:
        assert panel["campaign"].max() <= max_campaign, "campaign above cutoff was loaded"
    return panel
