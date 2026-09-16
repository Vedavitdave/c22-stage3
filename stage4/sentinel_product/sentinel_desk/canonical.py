"""A canonical serialisation of Sentinel's scored output, for comparing two runs honestly.

WHY THIS EXISTS. The first version of the regression digest hashed
`events[cols].to_csv(index=False)`. That looked rigorous and was not: `to_csv` renders floats
with `repr`-like shortest-round-trip formatting, which depends on the Python build and can
depend on pandas and numpy versions. Two runs whose scores are identical to the last
representable bit could therefore produce different digests, and the test would have failed
for a reason that had nothing to do with the model. The digest claimed more than it proved,
and it would have proved it in the wrong direction -- a spurious failure on a different
runtime, reported as a changed model.

WHAT THIS DOES INSTEAD. It builds a deterministic structure and hashes that:

  * fixed row order   -- sorted by (accountId, trade_seq), both stable keys;
  * fixed column order -- declared here, not taken from the frame;
  * explicit null token -- "__NA__", so a missing value can never be confused with the
    string "nan", an empty cell, or a zero;
  * stable booleans and strings -- "true"/"false", and strings passed through unchanged;
  * numeric quantisation -- every float is rounded to DECIMALS and rendered with a fixed
    format, so shortest-round-trip formatting cannot enter the hash. Negative zero is
    normalised to zero;
  * JSON with sorted keys and no whitespace variation -- not CSV.

DECIMALS = 12 is far finer than any meaningful change to a ranking score. Band thresholds are
separated by ~0.09, and the smallest frozen coefficient that moves a score is 4e-4; a change
this digest cannot see is a change no downstream decision can see either.

This module is pure Python and pandas. It imports nothing from the engine, so an older
checkout can be scored with today's serialiser -- which is exactly how the baseline for the
regression test was established.
"""
from __future__ import annotations

import hashlib
import json
import math

import pandas as pd

DECIMALS = 12
NA_TOKEN = "__NA__"

# The columns that describe what the model decided. Declared here so the digest does not
# silently change when a presentational column is added to `events`.
DIGEST_COLUMNS = [
    "accountId", "trade_seq", "risk_score", "risk_band", "scored", "coverage_flag",
    "model_drivers_up", "model_drivers_down", "context_flags", "new_alert_transition",
    "risk_change_since_previous_trade",
]
NUMERIC_COLUMNS = {"risk_score", "risk_change_since_previous_trade"}
INTEGER_COLUMNS = {"trade_seq"}


def _num(v) -> str:
    if v is None:
        return NA_TOKEN
    try:
        f = float(v)
    except (TypeError, ValueError):
        return NA_TOKEN
    if math.isnan(f):
        return NA_TOKEN
    if math.isinf(f):
        return "inf" if f > 0 else "-inf"
    r = round(f, DECIMALS)
    if r == 0.0:
        r = 0.0                      # normalise -0.0
    return f"{r:.{DECIMALS}f}"


def _cell(col: str, v) -> object:
    if v is None or (isinstance(v, float) and math.isnan(v)) or v is pd.NaT:
        return NA_TOKEN
    try:
        if pd.isna(v):
            return NA_TOKEN
    except (TypeError, ValueError):
        pass
    if col in NUMERIC_COLUMNS:
        return _num(v)
    if col in INTEGER_COLUMNS:
        return int(v)
    if isinstance(v, (bool,)):
        return "true" if v else "false"
    # numpy bool and anything else boolean-shaped
    if str(type(v)).endswith("bool_'>"):
        return "true" if bool(v) else "false"
    return str(v)


def canonical_rows(events: pd.DataFrame) -> list:
    """The declared columns, in a fixed row order, as JSON-ready primitives."""
    missing = [c for c in DIGEST_COLUMNS if c not in events.columns]
    if missing:
        raise KeyError(f"canonical digest: missing column(s) {missing}")
    df = events[DIGEST_COLUMNS].copy()
    df = df.sort_values(["accountId", "trade_seq"], kind="mergesort").reset_index(drop=True)
    return [{c: _cell(c, row[c]) for c in DIGEST_COLUMNS}
            for _, row in df.iterrows()]


def canonical_json(events: pd.DataFrame) -> str:
    return json.dumps(
        {"schema": "c22-sentinel-canonical-score-digest/1",
         "decimals": DECIMALS, "na_token": NA_TOKEN, "columns": DIGEST_COLUMNS,
         "rows": canonical_rows(events)},
        sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def canonical_digest(events: pd.DataFrame) -> str:
    return hashlib.sha256(canonical_json(events).encode("utf-8")).hexdigest()


def compare(a: pd.DataFrame, b: pd.DataFrame, tol: float = 1e-12) -> dict:
    """Column-wise comparison alongside the digest: numerics by tolerance, the rest exactly.

    The digest answers "is this the same?". This answers "if not, where, and by how much?",
    which is what anybody investigating a failure actually needs.
    """
    ra, rb = canonical_rows(a), canonical_rows(b)
    out = {"rows_a": len(ra), "rows_b": len(rb), "row_count_equal": len(ra) == len(rb),
           "max_abs_diff": {}, "mismatched_cells": {}, "equal": False}
    if len(ra) != len(rb):
        return out
    for c in DIGEST_COLUMNS:
        if c in NUMERIC_COLUMNS:
            worst, bad = 0.0, 0
            for x, y in zip(ra, rb):
                xv, yv = x[c], y[c]
                if xv == NA_TOKEN or yv == NA_TOKEN:
                    bad += int(xv != yv)
                    continue
                d = abs(float(xv) - float(yv))
                worst = max(worst, d)
                bad += int(d > tol)
            out["max_abs_diff"][c] = worst
            out["mismatched_cells"][c] = bad
        else:
            out["mismatched_cells"][c] = sum(1 for x, y in zip(ra, rb) if x[c] != y[c])
    out["equal"] = not any(out["mismatched_cells"].values())
    return out
