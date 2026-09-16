"""Synthetic campaign builders for the live-mode and cohort regression tests.

Everything here is invented. No real account, email, campaign or trading record is used, and
every identifier carries a SYNTH- prefix with RFC 2606 documentation domains.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

TRADE_COLUMNS = [
    "accountId", "instrument", "lotSize", "closeTradeId", "positionId", "closeOrderId",
    "openOrderId", "durationSec", "openDateTime", "closeDateTime", "profit", "reverseProfit",
    "netProfit", "commission", "swap", "amount", "openPrice", "closePrice", "slPrice",
    "tpPrice", "side", "currency", "openTradeCrossPrice", "closeTradeCrossPrice",
    "userGroupId",
]

DAY = "2026-04-06"


def t(hhmm: str) -> str:
    return f"{DAY} {hhmm}:00"


def trade(account, seq, open_hhmm, close_hhmm, net, amount=0.10, side="BUY",
          open_price=3300.0, close_price=None, sl=3280.0, tp=3320.0, duration=600):
    """One trade row. `close_hhmm=None` means STILL OPEN: every outcome field is null."""
    closed = close_hhmm is not None
    return {
        "accountId": account, "instrument": "XAUUSD", "lotSize": amount,
        "closeTradeId": f"S{seq:06d}" if closed else None,
        "positionId": f"P{seq:06d}", "closeOrderId": f"C{seq:06d}" if closed else None,
        "openOrderId": f"O{seq:06d}",
        "durationSec": duration if closed else None,
        "openDateTime": t(open_hhmm),
        "closeDateTime": t(close_hhmm) if closed else None,
        "profit": net if closed else None,
        "reverseProfit": (-net if closed else None),
        "netProfit": net if closed else None,
        "commission": 0.0 if closed else None,
        "swap": 0.0 if closed else None,
        "amount": amount, "openPrice": open_price,
        "closePrice": (close_price if close_price is not None else open_price + net / 10.0)
        if closed else None,
        "slPrice": sl, "tpPrice": tp, "side": side, "currency": "USD",
        "openTradeCrossPrice": 1.0,
        "closeTradeCrossPrice": 1.0 if closed else None,
        "userGroupId": "SYNTH",
    }


def write_trades(rows, tmp_path: Path, campaign: int = 99, tag: str = "") -> Path:
    df = pd.DataFrame(rows)[TRADE_COLUMNS]
    name = f"Campaign {campaign} Data 06 Apr 2026 XAUUSD only (1D){tag}.csv"
    p = tmp_path / name
    df.to_csv(p, index=False)
    return p


def write_user_data(pairs, tmp_path: Path, campaign: int, tag: str = "") -> Path:
    """`pairs` is [(account_id, email), ...]. Column is `account`; alias handled elsewhere."""
    df = pd.DataFrame(pairs, columns=["account", "email"])
    p = tmp_path / f"Campaign {campaign} Data 06 Apr 2026 Traders only (1D){tag}.csv"
    df.to_csv(p, index=False)
    return p


def twin_campaigns(tmp_path: Path, cutoff_hhmm: str = "12:00"):
    """Two files IDENTICAL in everything knowable at the cutoff, with opposite futures.

    Every trade that CLOSES at or before the cutoff is byte-identical between the two files.
    The trades that are still open at the cutoff diverge as violently as the schema allows:
    one file resolves them at a large profit, the other at a catastrophic loss that drives
    the account straight through the realised-equity breach proxy. Close times, close prices,
    durations, commissions and swaps all differ too.

    If any live-mode output differs between these two files, the product has read the future.
    """
    def base():
        rows = []
        s = 0
        for acct in ("SYNTH-A-01", "SYNTH-B-01"):
            # losses big enough to drive risk up, small enough that the account is NOT
            # through the breach proxy at the cutoff -- the divergence has to do that work
            for i, (o, c, net) in enumerate([
                ("09:00", "09:20", -30.0), ("09:30", "09:50", -35.0),
                ("10:00", "10:20", -25.0), ("10:30", "10:50", -40.0),
                ("11:00", "11:20", -20.0),
            ]):
                s += 1
                rows.append(trade(acct, s, o, c, net, amount=0.10 + 0.02 * i))
        return rows, s

    rows_a, s = base()
    rows_b = [dict(r) for r in rows_a]

    # the divergence: trades opened before the cutoff that close long after it
    for acct in ("SYNTH-A-01", "SYNTH-B-01"):
        s += 1
        # deliberately odd values, so a leak is unmistakable rather than coincidental
        rows_a.append(trade(acct, s, "11:40", "13:10", +913.77, amount=0.55,
                            close_price=3391.37, duration=5413))
        rows_b.append(trade(acct, s, "11:40", "12:55", -913.77, amount=0.55,
                            close_price=3211.37, duration=4513))
        s += 1
        rows_a.append(trade(acct, s, "11:50", "13:30", +617.29, amount=0.40,
                            close_price=3327.91, duration=6129))
        rows_b.append(trade(acct, s, "11:50", "14:05", -617.29, amount=0.40,
                            close_price=3271.91, duration=8129))

    a = write_trades(rows_a, tmp_path, tag=" A")
    b = write_trades(rows_b, tmp_path, tag=" B")
    return a, b, t(cutoff_hhmm)


def small_campaign(tmp_path: Path, campaign: int, accounts) -> Path:
    """A closed campaign with enough resolved history per account to be scoreable."""
    rows, s = [], 0
    for a in accounts:
        for i, (o, c, net) in enumerate([("09:00", "09:20", -30.0),
                                         ("09:30", "09:50", -40.0),
                                         ("10:00", "10:20", -35.0),
                                         ("10:30", "10:50", -25.0)]):
            s += 1
            rows.append(trade(a, s, o, c, net, amount=0.10 + 0.03 * i))
    return write_trades(rows, tmp_path, campaign=campaign, tag=" cohort")
