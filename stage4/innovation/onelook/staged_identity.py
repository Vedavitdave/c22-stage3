#!/usr/bin/env python3
"""Stage-one read: identity columns ONLY, before any outcome column exists in memory.

WHY THIS MODULE EXISTS
----------------------
The combined runner reports identity coverage "before any outcome is read". In the first
version of the package that sentence was not true. The runner loaded the full trade panel
-- every outcome column with it -- and only then computed coverage. Coverage was reported
first, but it was not *computed* first, and a claim about what has been read is worth
nothing if the reading already happened.

So the read is staged:

    1. resolve campaign -> file BY FILENAME (the seal runs here, before any open)
    2. read ONLY `accountId` out of each trade file; campaign comes from the filename
    3. read ONLY `account` and `email` out of each User Data file (identity.py does this)
    4. compute and buffer identity coverage
    5. ONLY THEN load the full panel for the locked analyses

This module is step 2. It reads exactly one column. If a reader hands back anything else
-- a stray index column, a renamed header, a file whose schema drifted -- it raises rather
than dropping the extra quietly, because "we discarded it afterwards" is the same failure
this module exists to prevent.

It reimplements no definition. File resolution is the locked `s4loader.resolve_scope`;
the account-id integrity rule is the locked `s4loader` regex, imported rather than retyped.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(REPO / "stage4" / "code"))

import s4loader                            # noqa: E402
import seal                                # noqa: E402

IDENTITY_COLUMN = "accountId"

# Every column of the trade schema that is NOT an identity key. None of these may exist in
# memory before coverage is computed. Listed explicitly so a schema change is a test
# failure rather than a silent widening.
NON_IDENTITY_COLUMNS = frozenset({
    "instrument", "lotSize", "closeTradeId", "positionId", "closeOrderId", "openOrderId",
    "durationSec", "openDateTime", "closeDateTime", "profit", "reverseProfit", "netProfit",
    "commission", "swap", "amount", "openPrice", "closePrice", "slPrice", "tpPrice",
    "side", "currency", "openTradeCrossPrice", "closeTradeCrossPrice", "userGroupId",
})

# The subset whose presence would mean an OUTCOME was in memory. A stricter statement than
# the one above, and the one the seal language actually turns on.
OUTCOME_COLUMNS = frozenset({
    "profit", "reverseProfit", "netProfit", "commission", "swap", "closePrice",
    "closeDateTime", "durationSec",
})


class StagedReadError(RuntimeError):
    """Raised when the identity-only read would pull in more than identity."""


class ColumnLedger:
    """An ordered record of every column set this run has materialised, and when.

    Written into the result JSON. Its point is that the ordering claim in the log becomes
    checkable after the fact by someone who was not in the room, instead of being a
    sentence the runner prints about itself.
    """

    def __init__(self):
        self.entries: list[dict] = []

    def record(self, stage: str, columns=None, **extra) -> None:
        e = {"seq": len(self.entries), "stage": stage}
        if columns is not None:
            e["columns"] = sorted(str(c) for c in columns)
        e.update(extra)
        self.entries.append(e)

    def mark(self, stage: str, **extra) -> None:
        self.record(stage, columns=None, **extra)

    def index_of(self, stage: str) -> int:
        for e in self.entries:
            if e["stage"] == stage:
                return e["seq"]
        raise KeyError(stage)

    def outcome_columns_before(self, stage: str) -> list[str]:
        """Every outcome column that had been materialised before `stage` was reached."""
        cut = self.index_of(stage)
        seen: set[str] = set()
        for e in self.entries:
            if e["seq"] >= cut:
                break
            seen |= set(e.get("columns", [])) & OUTCOME_COLUMNS
        return sorted(seen)

    def as_list(self) -> list[dict]:
        return list(self.entries)


def _read_one(path: Path) -> pd.DataFrame:
    """Exactly one column out of one file. Anything else is an error, not a filter."""
    kw = {"usecols": [IDENTITY_COLUMN], "dtype": {IDENTITY_COLUMN: str}}
    df = (pd.read_excel(path, **kw) if path.suffix.lower() == ".xlsx"
          else pd.read_csv(path, **kw))
    got = list(df.columns)
    if got != [IDENTITY_COLUMN]:
        raise StagedReadError(
            f"STAGED READ VIOLATION: reading {path.name} for identity returned columns "
            f"{got}, expected exactly ['{IDENTITY_COLUMN}']. The extra columns are NOT "
            f"dropped and the run is refused: an outcome column that reached memory has "
            f"already defeated the guarantee that coverage is computed pre-outcome.")
    return df


def read_identity_only(trades_dir, *, max_campaign: int, allow_holdout: bool | None = None,
                       campaigns=None, ledger: "ColumnLedger | None" = None) -> pd.DataFrame:
    """Return a frame of exactly [campaign, accountId]. No outcome column is opened.

    `campaign` comes from the resolved FILENAME, never from a row -- the same rule the
    authorised sealed-metadata count used.
    """
    resolved = s4loader.resolve_scope(trades_dir, max_campaign=max_campaign,
                                      allow_holdout=allow_holdout)
    if campaigns is not None:
        wanted = sorted(int(c) for c in campaigns)
        missing = [c for c in wanted if c not in resolved]
        if missing:
            raise StagedReadError(f"STAGED READ: no file resolved for campaigns {missing}")
        resolved = {c: p for c, p in resolved.items() if c in wanted}
    seal.assert_file_scope(resolved.keys(), allow_holdout=allow_holdout)

    frames = []
    for c, path in sorted(resolved.items()):
        df = _read_one(Path(path))
        df["campaign"] = int(c)                      # from the filename, not from a row
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)[["campaign", IDENTITY_COLUMN]]

    seal.assert_campaign_scope(out["campaign"].unique(), allow_holdout=allow_holdout)
    assert_identity_only(out)

    ids = out[IDENTITY_COLUMN].astype(str)
    bad = int((~ids.str.match(s4loader._ACCOUNT_ID_RE)).sum())
    if bad:
        raise StagedReadError(
            f"ACCOUNT ID INTEGRITY FAILURE in the staged identity read: {bad:,} of "
            f"{len(ids):,} account ids do not match the expected D#<digits> form. This is "
            f"the fault that forced campaigns 41 and 66 to be re-issued as .xlsx. Values "
            f"are withheld from this message. The run is refused.")

    if ledger is not None:
        ledger.record("trade_identity_read", out.columns,
                      rows=int(len(out)), campaigns=sorted(int(x) for x in resolved))
    return out


def assert_identity_only(frame: pd.DataFrame) -> None:
    """Hard guard: this frame may carry identity keys and nothing else."""
    cols = set(map(str, frame.columns))
    leaked = sorted(cols & (NON_IDENTITY_COLUMNS | OUTCOME_COLUMNS))
    if leaked:
        raise StagedReadError(
            f"STAGED READ VIOLATION: the pre-outcome identity frame carries {leaked}. "
            f"Coverage may not be computed from a frame that has already touched an "
            f"outcome column.")
    unexpected = sorted(cols - {"campaign", IDENTITY_COLUMN})
    if unexpected:
        raise StagedReadError(
            f"STAGED READ VIOLATION: unexpected columns {unexpected} in the identity "
            f"frame; expected exactly ['campaign', '{IDENTITY_COLUMN}'].")


def assert_same_population(staged: pd.DataFrame, panel: pd.DataFrame) -> dict:
    """The staged identity read and the later full panel must describe the same rows.

    The full loader sorts by (accountId, campaign, openDateTime), so row ORDER differs by
    construction and is not compared. What is compared is the multiset of
    (campaign, accountId) pairs: if the two reads disagree on a single row, the coverage
    reported pre-outcome does not describe the data the metrics were computed on, and the
    run is refused rather than reconciled.
    """
    a = staged.groupby(["campaign", IDENTITY_COLUMN]).size().sort_index().rename("n")
    b = panel.groupby(["campaign", IDENTITY_COLUMN]).size().sort_index().rename("n")
    if not a.equals(b):
        union = a.index.union(b.index)
        only_a = int(len(a.index.difference(b.index)))
        only_b = int(len(b.index.difference(a.index)))
        diff = int((a.reindex(union).fillna(0) - b.reindex(union).fillna(0)).abs().sum())
        raise StagedReadError(
            f"STAGED READ MISMATCH: the identity-only read and the full panel disagree. "
            f"{only_a} (campaign, account) pair(s) only in the staged read, {only_b} only "
            f"in the panel, {diff} row(s) of count difference. The coverage reported "
            f"before the outcome columns were opened would not describe the rows the "
            f"metrics ran on. Refusing.")
    return {"pairs": int(len(a)), "rows": int(a.sum()), "identical": True}
