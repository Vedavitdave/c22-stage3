#!/usr/bin/env python3
"""Build the synthetic demonstration campaign. NO REAL USER OR TRADING RECORD APPEARS HERE.

Account ids use the reserved `SYNTH-` prefix, deliberately NOT C22's `D#<digits>` shape, so a
synthetic file can never be mistaken for real data and a test can assert the demo is clean.
Prices are generated. Emails, where User Data is demonstrated, use RFC 2606 documentation
domains.

The campaign is constructed to exercise every product behaviour C22 needs to see:
Green, Amber, a Red transition, a Critical transition, an ABSTAIN account, and -- through
sibling files -- a missing-field refusal and an altered-model refusal.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "synthetic_campaign"
START = pd.Timestamp("2026-04-06 08:00:00", tz="UTC")
SEED = 20260916


def _bars(n_min: int = 900) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    t = pd.date_range(START - pd.Timedelta(minutes=120), periods=n_min, freq="1min",
                      tz="UTC")
    close = 3300 + np.cumsum(rng.normal(0, 0.45, n_min))
    return pd.DataFrame({"t": t, "Open": close, "High": close + 0.9,
                         "Low": close - 0.9, "Close": close})


def _trade(acct, k, minute, amount, net, side="BUY", sl=True, tp=True, dur=420):
    o = START + pd.Timedelta(minutes=minute)
    c = o + pd.Timedelta(seconds=dur)
    px = 3300.0 + k
    return {
        "accountId": acct, "instrument": "XAUUSD", "lotSize": amount,
        "closeTradeId": f"S{k:06d}", "positionId": f"P{k:06d}",
        "closeOrderId": f"C{k:06d}", "openOrderId": f"O{k:06d}", "durationSec": dur,
        "openDateTime": o.strftime("%Y-%m-%d %H:%M:%S"),
        "closeDateTime": c.strftime("%Y-%m-%d %H:%M:%S"),
        "profit": net, "reverseProfit": -net - 7.0 * amount, "netProfit": net,
        "commission": 0.0, "swap": 0.0, "amount": amount,
        "openPrice": px, "closePrice": px + (net / max(amount, 0.01)) * 0.01,
        "slPrice": (px - 12.0 if sl else np.nan), "tpPrice": (px + 18.0 if tp else np.nan),
        "side": side, "currency": "USD",
        "openTradeCrossPrice": 1.0, "closeTradeCrossPrice": 1.0, "userGroupId": "SYNTH",
    }


def build() -> pd.DataFrame:
    rows, k = [], 0
    m = 10

    # GREEN -- small, consistent, stops used, no drawdown
    for i in range(8):
        k += 1; m += 11
        rows.append(_trade("SYNTH-GREEN-01", k, m, 0.05, 6.0 if i % 2 else -3.0))

    # AMBER -- mild escalation after losses, some stops missing
    for i, (amt, net) in enumerate([(0.05, -14), (0.06, -16), (0.07, 10), (0.08, -18),
                                    (0.08, -12), (0.09, 7), (0.10, -15)]):
        k += 1; m += 9
        rows.append(_trade("SYNTH-AMBER-01", k, m, amt, net, sl=(i % 3 == 0), tp=(i < 3)))

    # RED TRANSITION -- steady then a clear deterioration into Red
    for i, (amt, net) in enumerate([(0.05, 8), (0.05, -12), (0.06, -24), (0.09, -34),
                                    (0.12, -40), (0.15, -46), (0.16, -30), (0.17, -22)]):
        k += 1; m += 8
        rows.append(_trade("SYNTH-RED-01", k, m, amt, net, sl=(i < 3), tp=(i < 4)))

    # CRITICAL TRANSITION -- aggressive escalation, no stops, deep drawdown
    for i, (amt, net) in enumerate([(0.10, -40), (0.18, -85), (0.30, -120), (0.45, -150),
                                    (0.60, -170), (0.80, -190), (1.00, -150)]):
        k += 1; m += 6
        rows.append(_trade("SYNTH-CRIT-01", k, m, amt, net, sl=False, tp=False,
                           side="SELL"))

    # ABSTAIN -- one open trade, no prior CLOSED trade, so no resolved history
    k += 1; m += 5
    rows.append(_trade("SYNTH-ABSTAIN-01", k, m, 0.05, -4.0))

    # a second, quieter account so the queue has more than one Green row
    for i in range(5):
        k += 1; m += 13
        rows.append(_trade("SYNTH-GREEN-02", k, m, 0.03, 4.0 if i % 2 else -2.0))

    return pd.DataFrame(rows)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    df = build()
    trades = OUT / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
    df.to_csv(trades, index=False)

    _bars().to_csv(OUT / "M1_XAUUSD_synthetic.csv", index=False)

    # a deliberately broken file, for the missing-field refusal demo
    df.drop(columns=["slPrice"]).to_csv(
        OUT / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv",
        index=False)

    # optional User Data demonstrating ONE identity-review flag, documentation domains only
    ud = pd.DataFrame({
        "account": ["SYNTH-GREEN-01", "SYNTH-AMBER-01", "SYNTH-RED-01", "SYNTH-CRIT-01",
                    "SYNTH-ABSTAIN-01", "SYNTH-GREEN-02"],
        "email": ["alpha@example.com", "bravo@example.com", "charlie@example.com",
                  "delta@example.com", "echo@example.com",
                  "alpha@example.com"],          # same participant, two account ids
        "ip_address": ["203.0.113.10"] * 6,
    })
    ud.to_csv(OUT / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv", index=False)

    # Historical User Data for the returning / first-appearance cohort. Two EARLIER
    # campaigns, and the point of the fixture is in the account ids: `alpha@` traded in
    # campaign 97 under a completely different id, because C22 reassigns account ids every
    # campaign. Campaign 98 reuses the literal id SYNTH-CRIT-01 for a DIFFERENT person,
    # which must not make our SYNTH-CRIT-01 returning. Identity travels by email or not at
    # all.
    hist = OUT / "history"
    hist.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({
        "account": ["SYNTH-OLD-9701", "SYNTH-OLD-9702"],
        "email": ["alpha@example.com", "charlie@example.com"],
    }).to_csv(hist / "Campaign 97 Data 23 Mar 2026 Traders only (1D).csv", index=False)
    pd.DataFrame({
        # the `account_id` spelling: C22 confirmed it is a rename of `account`
        "account_id": ["SYNTH-CRIT-01", "SYNTH-OLD-9802"],
        "email": ["someone.else@example.org", "bravo@example.com"],
    }).to_csv(hist / "Campaign 98 Data 30 Mar 2026 Traders only (1D).csv", index=False)

    # A SECOND, tiny campaign that demonstrates the only situation in which the VALIDATED
    # returning / first-appearance cohort may be emitted: a complete observable history.
    # C22's history begins at campaign 33, so campaign 35 needs exactly 33 and 34 -- two
    # files. Campaign 99 would need sixty-six, which is why the main demo above shows the
    # incomplete case instead. Both are real situations and the product must be honest in
    # each.
    comp = OUT / "complete_history_campaign_35"
    (comp / "history").mkdir(parents=True, exist_ok=True)
    c35 = df.copy()
    c35["accountId"] = c35["accountId"].str.replace("SYNTH-", "SYNTH35-", regex=False)
    c35.to_csv(comp / "Campaign 35 Data 09 Mar 2026 XAUUSD only (1D).csv", index=False)
    accounts = sorted(c35["accountId"].unique())
    pd.DataFrame({
        "account": accounts,
        "email": [f"trader{i:02d}@example.com" for i in range(len(accounts))],
    }).to_csv(comp / "Campaign 35 Data 09 Mar 2026 Traders only (1D).csv", index=False)
    # trader00 and trader02 appeared before, under account ids that no longer mean anything
    pd.DataFrame({"account": ["SYNTH33-A", "SYNTH33-B"],
                  "email": ["trader00@example.com", "nobody@example.net"]}).to_csv(
        comp / "history" / "Campaign 33 Data 24 Feb 2026 Traders only (1D).csv", index=False)
    pd.DataFrame({"account_id": ["SYNTH34-A"],
                  "email": ["trader02@example.com"]}).to_csv(
        comp / "history" / "Campaign 34 Data 03 Mar 2026 Traders only (1D).csv", index=False)

    print(f"synthetic campaign written to {OUT}")
    print(f"  {len(df)} trades across {df.accountId.nunique()} accounts")
    print(f"  accounts: {sorted(df.accountId.unique())}")
    print("  NO REAL USER OR TRADING RECORD IS PRESENT. Account ids use the SYNTH- prefix "
          "and emails use RFC 2606 documentation domains.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
