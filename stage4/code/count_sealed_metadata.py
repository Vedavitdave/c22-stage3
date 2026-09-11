#!/usr/bin/env python3
"""Count Campaign 67-82 metadata. ONE COLUMN. NO OUTCOMES. NO STRATEGY.

    python count_sealed_metadata.py --trades-dir "<User Trades>" --out <path.md>

AUTHORISATION
-------------
C22, 10 September 2026, answering our question about the total number of trade
rows and unique accounts across Campaigns 67-82, ideally by campaign:

    "Yes that's correct. The new data is already uploaded into the respective
     folders."

Vedavit authorised this narrowly limited metadata-counting operation on that
basis. It is NOT authorisation to run the strategy or to inspect outcomes, and
this script is built so that it could not do either if someone tried.

WHAT THIS READS, EXACTLY
------------------------
  * the `accountId` column, and nothing else;
  * the campaign number, derived from the FILENAME, never from a row.

WHAT IT REFUSES TO READ
-----------------------
Every other column: `amount`, `openDateTime`, `closeDateTime`, `openPrice`,
`closePrice`, `slPrice`, `tpPrice`, `profit`, `netProfit`, `reverseProfit`,
`commission`, `swap`, `durationSec`, and the rest. The refusal is structural,
not a promise: `_account_ids_only()` slices exactly one index out of each row
and the rest of the row is discarded before the function returns.

WHY IT IS A SEPARATE SCRIPT
---------------------------
It deliberately does NOT import the modelling loader, the feature builder, the
strategy, or the seal module's authorisation path. The Stage 4 holdout loader
stays sealed and untouched. Nothing here can compute the 1.3x gate, prior-loss
state, coverage, selected trades, effects or any strategy result, because none
of that code is reachable from this file.

WHAT IT EMITS
-------------
Aggregate counts only: rows per campaign, unique accounts per campaign, and the
totals across 67-82. Account identifiers are hashed on read -- the script holds
a set of truncated SHA-256 digests, never the identifiers themselves -- so
cardinality is preserved while no raw id is retained, displayed or written.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

MIN_CAMPAIGN = 67
MAX_CAMPAIGN = 82

THE_ONLY_COLUMN = "accountId"

# Named so that a reviewer can see at a glance what is being refused, and so a
# test can assert the refusal actually happens.
REFUSED_COLUMNS = [
    "instrument", "lotSize", "closeTradeId", "positionId", "closeOrderId",
    "openOrderId", "durationSec", "openDateTime", "closeDateTime", "profit",
    "reverseProfit", "netProfit", "commission", "swap", "amount", "openPrice",
    "closePrice", "slPrice", "tpPrice", "side", "currency",
    "openTradeCrossPrice", "closeTradeCrossPrice", "userGroupId",
]


class MetadataScopeError(RuntimeError):
    """Raised when the counter is pointed at anything beyond its remit."""


def campaign_of(name: str) -> int | None:
    """Campaign number from the FILENAME. No row is consulted."""
    m = re.search(r"Campaign\s+(\d+)", name)
    return int(m.group(1)) if m else None


def _hash_id(value: str) -> str:
    """Hash on read. Cardinality survives; the identifier does not."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def _account_ids_only(path: Path) -> tuple[int, set[str]]:
    """Stream one CSV and return (row_count, set of HASHED account ids).

    The only value taken from each row is `row[idx]`. Everything else in the row
    goes out of scope when the loop advances, and no other column index is ever
    computed.
    """
    with path.open("r", newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            raise MetadataScopeError(f"EMPTY FILE: {path.name}")
        if THE_ONLY_COLUMN not in header:
            raise MetadataScopeError(
                f"SCHEMA ERROR: {path.name} has no `{THE_ONLY_COLUMN}` column")
        idx = header.index(THE_ONLY_COLUMN)
        rows = 0
        seen: set[str] = set()
        for row in reader:
            if not row:
                continue
            rows += 1
            if idx < len(row):
                seen.add(_hash_id(row[idx]))
        return rows, seen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    trades = Path(a.trades_dir)
    if not trades.is_dir():
        raise MetadataScopeError(f"trades directory not found: {trades}")
    if "User Data" in str(trades):
        raise MetadataScopeError(
            "REFUSED: this counter must never be pointed at the User Data "
            "(Traders) folder. It is out of scope for Stage 4 and carries "
            "direct identifiers.")

    files = {}
    for p in sorted(trades.iterdir()):
        if p.suffix.lower() != ".csv" or p.name.startswith("~$"):
            continue
        c = campaign_of(p.name)
        if c is not None and MIN_CAMPAIGN <= c <= MAX_CAMPAIGN:
            files[c] = p
    expected = list(range(MIN_CAMPAIGN, MAX_CAMPAIGN + 1))
    missing = [c for c in expected if c not in files]
    if missing:
        raise MetadataScopeError(f"CAMPAIGN SCOPE ERROR: missing {missing}")
    if sorted(files) != expected:
        raise MetadataScopeError(f"CAMPAIGN SCOPE ERROR: resolved {sorted(files)}")

    print("=" * 78)
    print("CAMPAIGNS 67-82 METADATA COUNT -- accountId ONLY, no outcome fields")
    print("=" * 78)
    print(f"run (UTC)        : {datetime.now(timezone.utc).isoformat()}")
    print(f"column read      : {THE_ONLY_COLUMN}")
    print(f"columns refused  : {len(REFUSED_COLUMNS)} "
          f"(amount, prices, timestamps, profit, netProfit, reverseProfit, "
          f"SL/TP, commission, swap, ...)")
    print(f"campaign source  : filename")
    print(f"account ids      : hashed on read; never retained, shown or written")
    print()

    per_campaign = []
    all_accounts: set[str] = set()
    total_rows = 0
    for c in expected:
        rows, accounts = _account_ids_only(files[c])
        total_rows += rows
        all_accounts |= accounts
        per_campaign.append((c, rows, len(accounts)))
        print(f"  campaign {c}: {rows:>6,} rows   {len(accounts):>4,} unique accounts")

    print()
    print(f"  TOTAL 67-82 : {total_rows:>6,} rows   {len(all_accounts):>4,} unique accounts")
    print()
    print("No outcome, price, size, timestamp or strategy value was read.")

    lines = [
        "# Campaigns 67-82 — metadata counts (accountId only)", "",
        f"Generated {datetime.now(timezone.utc).isoformat()} by "
        f"`stage4/code/count_sealed_metadata.py`.", "",
        "## Authorisation", "",
        "C22, 10 September 2026, answering our question about the total number of trade "
        "rows and unique accounts across Campaigns 67–82, ideally by campaign:", "",
        "> \"Yes that's correct. The new data is already uploaded into the respective "
        "folders.\"", "",
        "Vedavit authorised this one narrowly limited counting operation on that basis. "
        "It is **not** authorisation to run the strategy or inspect outcomes.", "",
        "## Exactly what was accessed", "",
        f"| | |", "|---|---|",
        f"| column read | `{THE_ONLY_COLUMN}` — and nothing else |",
        f"| campaign source | the **filename**, never a row |",
        f"| columns refused | all {len(REFUSED_COLUMNS)} others, including `amount`, "
        f"`openDateTime`, `closeDateTime`, `openPrice`, `closePrice`, `slPrice`, "
        f"`tpPrice`, `profit`, `netProfit`, `reverseProfit`, `commission`, `swap`, "
        f"`durationSec` |",
        f"| identifiers | hashed on read (truncated SHA-256); no raw id retained, "
        f"displayed or written |",
        f"| modelling code reached | none — this script imports no loader, feature "
        f"builder, strategy or seal-authorisation path |", "",
        "## Counts", "",
        "| campaign | trade rows | unique accounts |", "|---|---|---|",
    ]
    for c, rows, accts in per_campaign:
        lines.append(f"| {c} | {rows:,} | {accts:,} |")
    lines += [
        f"| **TOTAL 67–82** | **{total_rows:,}** | **{len(all_accounts):,}** |", "",
        "Per-campaign account counts sum to more than the total because accounts "
        "recur across campaigns — the total is the count of DISTINCT accounts across "
        "all sixteen.", "",
        "## What was NOT done", "",
        "- No outcome, price, size, timestamp, SL/TP or P&L field was read.",
        "- No 1.3× gate, prior-loss state, coverage, selected-trade set, effect, "
        "p-value or strategy result was calculated.",
        "- The User Data (Traders) folder was not accessed.",
        "- The Stage 4 holdout loader remains sealed and was not used.", "",
        "**Campaigns 67–82 outcome seal: INTACT.** No outcome, summary, effect or "
        "statistic from these campaigns has been viewed, retained, or used.",
    ]
    Path(a.out).write_text("\n".join(lines) + "\n")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
