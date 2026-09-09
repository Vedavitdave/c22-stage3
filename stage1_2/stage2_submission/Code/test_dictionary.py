"""Guard: the data dictionary must document every column we add -- no more, no less.

This test exists because an earlier version shipped a dictionary that documented two
market-control columns which were never saved into the delivered table, and omitted
five working columns that were. Both were invisible without an explicit check.
"""

import pandas as pd
from pathlib import Path

RAW = {
    "accountId",
    "instrument",
    "lotSize",
    "closeTradeId",
    "positionId",
    "closeOrderId",
    "openOrderId",
    "durationSec",
    "openDateTime",
    "closeDateTime",
    "profit",
    "reverseProfit",
    "netProfit",
    "commission",
    "swap",
    "amount",
    "openPrice",
    "closePrice",
    "slPrice",
    "tpPrice",
    "side",
    "currency",
    "openTradeCrossPrice",
    "closeTradeCrossPrice",
    "userGroupId",
    "campaign",
}


def test_dictionary_matches_table(out=Path(__file__).parent / "output"):
    f = pd.read_parquet(out / "feature_table.parquet")
    dd = pd.read_csv(out / "data_dictionary.csv")
    ours = {c for c in f.columns if c not in RAW}
    doc = set(dd.feature)
    assert not (ours - doc), f"columns with no dictionary entry: {sorted(ours - doc)}"
    assert not (
        doc - set(f.columns)
    ), f"dictionary entries with no column: {sorted(doc - set(f.columns))}"
    assert dd.feature.is_unique, "duplicate dictionary entries"


if __name__ == "__main__":
    test_dictionary_matches_table()
    print("dictionary audit passed")
