"""Load raw campaign files into one analysis-ready panel.

Two correctness concerns drive this module:

1. Campaigns 41 and 66 exist twice on disk -- a corrupt .csv (IDs collapsed to
   scientific notation) and a re-issued .xlsx. Silently reading the .csv would
   destroy the ID columns with no error raised. We prefer .xlsx for those two.

2. ID columns must be read as strings. Pandas will happily parse an 19-digit
   integer as float64 and lose the low-order digits without warning.
"""

from __future__ import annotations

import re
import pandas as pd

from config import TRADES_DIR, XLSX_PREFERRED_CAMPAIGNS

ID_COLS = ["accountId", "closeTradeId", "positionId", "closeOrderId", "openOrderId"]


def _campaign_number(filename: str) -> int | None:
    m = re.search(r"Campaign\s+(\d+)", filename)
    return int(m.group(1)) if m else None


def _resolve_source_files() -> dict[int, "Path"]:
    """Map campaign number -> the file we should actually read.

    Prefers .xlsx where C22 re-issued a corrupted export.
    """
    by_campaign: dict[int, list] = {}
    for path in TRADES_DIR.iterdir():
        if path.suffix.lower() not in {".csv", ".xlsx"} or path.name.startswith("~$"):
            continue
        c = _campaign_number(path.name)
        if c is not None:
            by_campaign.setdefault(c, []).append(path)

    resolved = {}
    for c, paths in by_campaign.items():
        if c in XLSX_PREFERRED_CAMPAIGNS:
            xlsx = [p for p in paths if p.suffix.lower() == ".xlsx"]
            if not xlsx:
                raise FileNotFoundError(
                    f"Campaign {c} needs the re-issued .xlsx but only found: "
                    f"{[p.name for p in paths]}"
                )
            resolved[c] = xlsx[0]
        else:
            resolved[c] = sorted(paths, key=lambda p: p.suffix.lower())[0]
    return resolved


def load_panel() -> pd.DataFrame:
    """Return every trade across all campaigns, sorted into decision order."""
    frames = []
    for campaign, path in sorted(_resolve_source_files().items()):
        dtype = {c: str for c in ID_COLS}
        if path.suffix.lower() == ".xlsx":
            df = pd.read_excel(path, dtype=dtype)
        else:
            df = pd.read_csv(path, dtype=dtype)
        df["campaign"] = campaign
        df["source_file"] = path.name
        frames.append(df)

    panel = pd.concat(frames, ignore_index=True)

    for col in ("openDateTime", "closeDateTime"):
        panel[col] = pd.to_datetime(panel[col], utc=True, format="mixed")

    # Decision order: within a trader's challenge, order by WHEN THE DECISION
    # WAS MADE (open time), never by close time. Close-time ordering both drops
    # positions the trader already held and admits trades not yet placed.
    panel = panel.sort_values(
        ["accountId", "campaign", "openDateTime", "closeDateTime"], kind="mergesort"
    ).reset_index(drop=True)

    panel["trade_seq"] = panel.groupby(["accountId", "campaign"]).cumcount()
    return panel


def concurrency_report(panel: pd.DataFrame) -> pd.Series:
    """Flag trades opened while an earlier position in the same challenge was open.

    Empirically 2 / 46,520 rows. We rely on this being ~0 so that equity at any
    decision point carries no floating P&L.
    """

    def _flag(g: pd.DataFrame) -> pd.Series:
        prev_close_max = g["closeDateTime"].shift().cummax()
        return g["openDateTime"] < prev_close_max

    return panel.groupby(["accountId", "campaign"], group_keys=False).apply(
        _flag, include_groups=False
    )
