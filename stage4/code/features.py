"""Stage 4 entry-time features and the fail-closed scoring boundary.

THE ONE RULE THIS FILE ENFORCES
-------------------------------
A trade's score may depend only on (a) that trade's own order-time fields and
(b) history that had already RESOLVED before that trade opened. Everything else
is leakage. Stage 2 lost eight of nine findings to exactly this failure, so the
rule is enforced structurally (the feature function is handed only the
allowlisted columns) and by an executed runtime assertion, not by a comment.

THE TWO CLOCKS (carried over verbatim from Stage 3 spec v1.9 section 2c)
------------------------------------------------------------------------
  prior_lot_mean : same campaign, prior.openDateTime  < current.openDateTime
                   -> OPEN clock. `amount` is fixed the moment a ticket is
                      submitted, so an earlier ticket's size is known even if
                      that trade has not closed yet.
  prior_loss     : same campaign, prior.closeDateTime < current.openDateTime
                   -> CLOSE clock. A loss is an OUTCOME; it does not exist until
                      the earlier trade closes.

Equal timestamps are NOT earlier and are excluded (and counted). Trade IDs are
never used as a timing tie-break: they are not proven chronological, and an
equal-or-later id could smuggle a non-earlier trade into history.

WHY A SECOND IMPLEMENTATION OF P1
---------------------------------
Stage 3's `code/model.py::_predict_point` is the audited definition. This module
mirrors it line for line for the same-campaign quantities, and
`tests/test_p4_matches_stage3.py` proves the two agree on every row of the real
development panel. The reimplementation exists so Stage 4 can compute state
features without dragging in the geometry/shrinkage machinery it does not need;
the equivalence test exists so the reimplementation cannot silently drift.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from s4config import ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS, START_BALANCE


class LeakageError(AssertionError):
    """Raised when a banned current-trade field reaches feature construction."""


# ---------------------------------------------------------------------------
# 1. The fail-closed allowlist assertion -- EXECUTED at the scoring boundary
# ---------------------------------------------------------------------------

def assert_current_allowlist(df: pd.DataFrame) -> pd.DataFrame:
    """Reject any banned or unexpected current-trade column. Fail-closed.

    Strict on PRESENCE, not on use: a banned column that merely reaches this
    function is a failure, because "present but unused" is one refactor away
    from "present and used". Stage 3's confirmatory notebook declared this
    assertion but never ran it; C22 asked for it to actually execute. It runs
    on every call to `build_entry_features`.
    """
    cols = list(df.columns)
    banned = [c for c in cols if c in BANNED_CURRENT_COLS]
    if banned:
        raise LeakageError(
            f"LEAKAGE GUARD: banned current-trade column(s) reached feature "
            f"construction: {banned}. Permitted: {ALLOWED_CURRENT_COLS}")
    missing = [c for c in ALLOWED_CURRENT_COLS if c not in cols]
    if missing:
        raise LeakageError(f"LEAKAGE GUARD: missing required current columns: {missing}")
    extra = [c for c in cols if c not in ALLOWED_CURRENT_COLS]
    if extra:
        raise LeakageError(
            f"LEAKAGE GUARD: unexpected current-trade column(s): {extra}. "
            f"The feature builder accepts exactly {ALLOWED_CURRENT_COLS}.")
    return df


# ---------------------------------------------------------------------------
# 2. The historical layer -- outcomes live here and NEVER cross into (1)
# ---------------------------------------------------------------------------

HISTORY_COLS = ["accountId", "campaign", "openDateTime", "closeDateTime",
                "amount", "netProfit", "openPrice", "slPrice", "tpPrice"]


def build_history(panel: pd.DataFrame) -> pd.DataFrame:
    """Derive the historical habit labels. Valid as PRIOR history only.

    has_sl / d_sl and friends come from slPrice/tpPrice, which are close-time
    fields. That makes them legitimate labels for a trade that has already
    closed, and inadmissible for the trade being scored. The separation is
    positional: these columns exist only in the history frame, and the history
    frame is never passed to the current-feature path.
    """
    df = panel.copy()
    df["has_sl"] = df["slPrice"].notna()
    df["has_tp"] = df["tpPrice"].notna()
    d_sl = (df["slPrice"] - df["openPrice"]).abs()
    d_tp = (df["tpPrice"] - df["openPrice"]).abs()
    df["d_sl"], df["d_tp"] = d_sl, d_tp
    with np.errstate(divide="ignore", invalid="ignore"):
        df["ell_sl"] = np.where(df["has_sl"] & (d_sl > 0),
                                np.log(d_sl / df["openPrice"]), np.nan)
        df["ell_tp"] = np.where(df["has_tp"] & (d_tp > 0),
                                np.log(d_tp / df["openPrice"]), np.nan)
    return df


# ---------------------------------------------------------------------------
# 3. Same-campaign entry-time state -- the primary strategy's only inputs
# ---------------------------------------------------------------------------

_STATE_COLS = [
    "prior_lot_mean", "size_ratio", "prior_loss", "prior_loss_streak",
    "trade_number", "n_prior_open_campaign", "n_prior_closed_campaign",
    "equity_at_open", "in_drawdown", "history_eligible",
]


def _state_for_target(t, amt_i, to, tc, amt, net):
    """Same-campaign entry-time state for ONE target trade.

    `t`, `amt_i`   : the target's open time and its fixed entry size.
    `to,tc,amt,net`: aligned arrays for every trade in the target's own
                     (account, campaign) block, in panel order.

    Mirrors Stage 3 `_predict_point` exactly: strict `<` on both clocks, and
    among close-eligible trades the "most recent" is `argmax(tc)`, which
    resolves a tie to the FIRST such row in panel order. No trade-id tie-break.
    """
    open_elig = to < t            # OPEN clock, strict
    close_elig = tc < t           # CLOSE clock, strict; equal timestamps excluded
    n_open = int(open_elig.sum())
    n_closed = int(close_elig.sum())

    plm = float(amt[open_elig].mean()) if n_open else np.nan
    ratio = (amt_i / plm) if (plm == plm and plm > 0) else np.nan

    if n_closed:
        idxs = np.where(close_elig)[0]
        last = idxs[np.argmax(tc[idxs])]
        prior_loss = 1.0 if net[last] < 0 else 0.0
        # Consecutive losing trades immediately before t, walking back by close time.
        order = idxs[np.argsort(tc[idxs], kind="stable")]
        streak = 0
        for j in order[::-1]:
            if net[j] < 0:
                streak += 1
            else:
                break
        equity = START_BALANCE + float(net[close_elig].sum())
    else:
        prior_loss, streak, equity = np.nan, 0, START_BALANCE

    return dict(
        prior_lot_mean=plm,
        size_ratio=ratio,
        prior_loss=prior_loss,
        prior_loss_streak=int(streak),
        trade_number=n_open + 1,
        n_prior_open_campaign=n_open,
        n_prior_closed_campaign=n_closed,
        equity_at_open=equity,
        in_drawdown=int(equity < START_BALANCE),
        history_eligible=bool(n_open >= 1 and n_closed >= 1),
    )


_NO_HISTORY = dict(prior_lot_mean=np.nan, size_ratio=np.nan, prior_loss=np.nan,
                   prior_loss_streak=0, trade_number=1, n_prior_open_campaign=0,
                   n_prior_closed_campaign=0, equity_at_open=START_BALANCE,
                   in_drawdown=0, history_eligible=False)


def build_entry_features(current: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """Entry-time features for every row of `current`.

    `current` must carry EXACTLY the allowlisted columns -- the assertion below
    is the scoring boundary and it runs unconditionally.
    `history` is the full historical pool; eligibility is decided per trade by
    the two clocks, never by campaign ordering or row position.
    """
    if len(current) == 0:
        raise RuntimeError(
            "ENVIRONMENT/INPUT ERROR: empty current-trade set. This is an input-scope "
            "fault, not selector zero-coverage, and is never NON-ESTIMABLE.")
    assert_current_allowlist(current)                      # <-- executed, every call

    hist = history[["accountId", "campaign", "openDateTime", "closeDateTime",
                    "amount", "netProfit"]]
    # Every feature here is SAME-CAMPAIGN, so only history blocks whose
    # (account, campaign) key also appears in `current` can ever be read. Dropping
    # the rest first is a pure speed-up -- the lookup below is by key either way --
    # and it keeps an expanding walk-forward linear rather than quadratic.
    wanted = set(map(tuple, current[["accountId", "campaign"]].drop_duplicates().to_numpy()))
    keys = list(zip(hist["accountId"].to_numpy(), hist["campaign"].to_numpy()))
    hist = hist[[k in wanted for k in keys]]
    blocks = {key: g for key, g in hist.groupby(["accountId", "campaign"], sort=False)}

    rows, index = [], []
    for key, g in current.groupby(["accountId", "campaign"], sort=False):
        h = blocks.get(key)
        cur_to = g["openDateTime"].to_numpy()
        cur_amt = g["amount"].to_numpy(float)
        if h is None or len(h) == 0:
            rows.extend([dict(_NO_HISTORY) for _ in range(len(g))])
            index.extend(list(g.index))
            continue
        to = h["openDateTime"].to_numpy()
        tc = h["closeDateTime"].to_numpy()
        amt = h["amount"].to_numpy(float)
        net = h["netProfit"].to_numpy(float)
        for k, ix in enumerate(g.index):
            rows.append(_state_for_target(cur_to[k], cur_amt[k], to, tc, amt, net))
            index.append(ix)
    feats = pd.DataFrame(rows, index=index).reindex(current.index)
    return feats[_STATE_COLS]


def eligibility_audit(panel: pd.DataFrame) -> dict:
    """Count the exclusions the spec requires to be reported, not merely applied."""
    equal_ts = 0
    still_open = 0
    zero_duration = int((panel["closeDateTime"] == panel["openDateTime"]).sum())
    for _, g in panel.groupby(["accountId", "campaign"], sort=False):
        to = g["openDateTime"].to_numpy()
        tc = g["closeDateTime"].to_numpy()
        for i in range(len(g)):
            others = np.arange(len(g)) != i
            equal_ts += int(((tc[others] == to[i])).sum())
            still_open += int(((to[others] < to[i]) & (tc[others] > to[i])).sum())
    return dict(equal_timestamp_excluded=equal_ts,
                prior_still_open_at_t=still_open,
                zero_duration_rows=zero_duration,
                rows=len(panel),
                accounts=int(panel["accountId"].nunique()))
