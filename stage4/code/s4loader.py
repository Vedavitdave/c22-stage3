"""Sealed panel loading for Stage 4.

Wraps the shipped, audited Stage 3 loader (`code/loader.py`) instead of
re-implementing it: that loader already handles the two known data faults
(campaigns 41 and 66 must come from the re-issued .xlsx; ID columns must be read
as strings or pandas silently truncates 19-digit integers to float64).

What this module ADDS is the Stage 4 seal and the data-integrity guards:

  * the campaign->file map is resolved from a DIRECTORY LISTING ONLY, and the
    seal is checked against those campaign numbers BEFORE any file is opened;
  * a second campaign-scope check runs on the rows actually loaded;
  * account identifiers are validated after load -- the 41/66 .csv fault
    collapsed them to scientific notation, and campaigns 67-82 ship only as
    .csv, so the same fault would silently merge or split trader histories.
    We cannot inspect those values before authorisation, so the check is a
    fail-closed runtime guard instead.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "code"))

from loader import load_panel as _s3_load_panel          # noqa: E402
from loader import resolve_source_files                   # noqa: E402

import seal                                               # noqa: E402


class DataIntegrityError(RuntimeError):
    """Raised when a loaded panel fails a structural expectation."""


EXPECTED_COLUMNS = [
    "accountId", "instrument", "lotSize", "closeTradeId", "positionId",
    "closeOrderId", "openOrderId", "durationSec", "openDateTime", "closeDateTime",
    "profit", "reverseProfit", "netProfit", "commission", "swap", "amount",
    "openPrice", "closePrice", "slPrice", "tpPrice", "side", "currency",
    "openTradeCrossPrice", "closeTradeCrossPrice", "userGroupId",
]

# Account ids in campaigns 33-66 all take the form D#<7 digits>. A value that has
# lost this shape is a mangled ID, not a new format.
_ACCOUNT_ID_RE = re.compile(r"^D#\d+$")


def resolve_scope(trades_dir, *, max_campaign: int, allow_holdout: bool | None = None):
    """Resolve campaign -> file WITHOUT reading any file, then apply the seal.

    Returns the resolved map restricted to campaigns <= max_campaign.
    Raises SealError before any file is opened if the request reaches 67-82
    while the seal is closed.
    """
    resolved = resolve_source_files(trades_dir)
    seal.assert_file_scope(resolved.keys(), allow_holdout=True)   # study-range check only
    wanted = {c: p for c, p in resolved.items() if c <= max_campaign}
    if not wanted:
        raise DataIntegrityError(
            f"DATA ERROR: no campaign files at or below {max_campaign} in {trades_dir}")
    # The seal is applied to what we are ABOUT TO READ, not to what exists on disk.
    seal.assert_file_scope(wanted.keys(), allow_holdout=allow_holdout)
    _assert_no_duplicate_or_missing(wanted, max_campaign)
    return wanted


def _assert_no_duplicate_or_missing(resolved: dict, max_campaign: int) -> None:
    """The loader must fail loudly on a gap or an unexpected campaign."""
    got = sorted(resolved)
    expected = list(range(seal.DEV_MIN_CAMPAIGN, min(max_campaign, seal.HOLDOUT_MAX_CAMPAIGN) + 1))
    missing = sorted(set(expected) - set(got))
    unexpected = sorted(set(got) - set(expected))
    if missing or unexpected:
        raise DataIntegrityError(
            f"CAMPAIGN SCOPE ERROR: expected {expected[0]}-{expected[-1]} contiguous.\n"
            f"  missing    : {missing}\n  unexpected : {unexpected}\n"
            f"  resolved   : {got}")
    paths = [str(p) for p in resolved.values()]
    if len(set(paths)) != len(paths):
        raise DataIntegrityError(
            f"CAMPAIGN SCOPE ERROR: two campaigns resolved to the same file: {paths}")


def _assert_panel_integrity(panel: pd.DataFrame) -> None:
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in panel.columns]
    if missing_cols:
        raise DataIntegrityError(f"SCHEMA ERROR: missing columns {missing_cols}")

    ids = panel["accountId"].astype(str)
    bad = ids[~ids.str.match(_ACCOUNT_ID_RE)]
    if len(bad):
        sample = sorted(bad.unique())[:3]
        raise DataIntegrityError(
            f"ACCOUNT ID INTEGRITY FAILURE: {len(bad):,} of {len(ids):,} account ids "
            f"do not match the expected D#<digits> form ({len(sample)} distinct examples "
            f"withheld from this message). This is the "
            f"same fault that forced campaigns 41 and 66 to be re-issued as .xlsx: a "
            f".csv export collapsed the ID columns to scientific notation. Trader "
            f"histories built from mangled ids would be silently wrong, so the load "
            f"is refused. Ask C22 to re-issue the affected campaign as .xlsx.")

    for col in ("openDateTime", "closeDateTime"):
        if not pd.api.types.is_datetime64_any_dtype(panel[col]):
            raise DataIntegrityError(f"SCHEMA ERROR: {col} did not parse to datetime")
    if panel["amount"].le(0).any():
        n = int(panel["amount"].le(0).sum())
        raise DataIntegrityError(
            f"DATA ERROR: {n} rows have amount <= 0; the per-lot estimand would divide by zero")


def load_upto(trades_dir, *, max_campaign: int, allow_holdout: bool | None = None) -> pd.DataFrame:
    """Load campaigns 33..max_campaign, sealed and integrity-checked.

    Files above the cutoff are discarded BEFORE being read (inherited from the
    Stage 3 loader) -- filtering after a full load would pull sealed rows into
    memory, which is exactly what the seal exists to prevent.
    """
    resolve_scope(trades_dir, max_campaign=max_campaign, allow_holdout=allow_holdout)
    panel = _s3_load_panel(trades_dir, max_campaign=max_campaign)
    seal.assert_campaign_scope(panel["campaign"].unique(), allow_holdout=allow_holdout)
    _assert_panel_integrity(panel)
    return panel


def load_development(trades_dir) -> pd.DataFrame:
    """Campaigns 33-66 only. Cannot reach the holdout even if the seal were open."""
    panel = load_upto(trades_dir, max_campaign=seal.DEV_MAX_CAMPAIGN, allow_holdout=False)
    seal.require_dev_only(panel["campaign"].unique())
    return panel
