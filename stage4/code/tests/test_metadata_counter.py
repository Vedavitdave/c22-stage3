"""Guards on the Campaigns 67-82 metadata counter.

C22 authorised ONE narrow counting operation: trade rows and unique accounts,
by campaign. These tests are what make "it only read accountId" checkable rather
than merely stated -- including by reading the counter's own source to confirm it
cannot reach the modelling code at all.
"""
import csv
import re
from pathlib import Path

import pytest

import count_sealed_metadata as cnt

SRC = Path(cnt.__file__).read_text()


# --- what it reads, and what it cannot -------------------------------------------

def test_it_declares_exactly_one_readable_column():
    assert cnt.THE_ONLY_COLUMN == "accountId"


@pytest.mark.parametrize("banned", [
    "amount", "openDateTime", "closeDateTime", "openPrice", "closePrice",
    "slPrice", "tpPrice", "profit", "netProfit", "reverseProfit", "commission",
    "swap", "durationSec", "side", "lotSize",
])
def test_every_outcome_and_trade_field_is_on_the_refused_list(banned):
    assert banned in cnt.REFUSED_COLUMNS


def test_the_reader_slices_exactly_one_column_index(tmp_path):
    """Structural, not promised: only row[idx] survives the read."""
    body = re.search(r"def _account_ids_only.*?return rows, seen", SRC, re.S).group(0)
    indexed = set(re.findall(r"row\[([^\]]+)\]", body))
    assert indexed == {"idx"}, indexed
    assert "header.index(" in body
    # exactly one column index is ever computed
    assert len(re.findall(r"header\.index\(", body)) == 1


def test_it_cannot_reach_the_modelling_code():
    """Imports nothing that could compute a gate, a feature or an effect."""
    imports = set(re.findall(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", SRC, re.M))
    forbidden = {"s4loader", "loader", "features", "strategy", "walkforward",
                 "validate", "power", "artifact", "model", "pandas", "numpy",
                 "breach_score", "decision_engine", "historical"}
    assert not (imports & forbidden), imports & forbidden


def test_the_source_computes_no_strategy_quantity():
    """No strategy quantity appears as CODE.

    Tokenised rather than grepped: string literals and comments are stripped
    first, so the refused-column list and the explanatory prose do not trip it.
    What is left is the code the interpreter would actually run.
    """
    import io
    import tokenize
    code_tokens = [
        t.string for t in tokenize.generate_tokens(io.StringIO(SRC).readline)
        if t.type not in (tokenize.STRING, tokenize.COMMENT, tokenize.NL,
                          tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)
    ]
    joined = " ".join(code_tokens)
    for token in ["size_ratio", "prior_loss", "gate_mask", "reverseProfit",
                  "netProfit", "amount", "openPrice", "coverage",
                  "effect_per_lot", "bootstrap", "p_value", "theta"]:
        assert token not in joined, token


# --- behaviour -------------------------------------------------------------------

def _write_campaign(dirpath: Path, campaign: int, rows: int, accounts: int):
    header = ["accountId", "instrument", "amount", "openPrice", "reverseProfit",
              "netProfit", "closeDateTime"]
    p = dirpath / f"Campaign {campaign} Data 01 Jan 2026 XAUUSD only (1D).csv"
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i in range(rows):
            w.writerow([f"D#{1600000 + (i % accounts)}", "XAUUSD", 0.5, 4500.0,
                        99.0, -12.0, "2026-01-01T00:00:00Z"])
    return p


def _full_dir(tmp_path, rows=10, accounts=4):
    d = tmp_path / "trades"; d.mkdir()
    for c in range(67, 83):
        _write_campaign(d, c, rows, accounts)
    return d


def test_campaign_comes_from_the_filename_not_a_row(tmp_path):
    d = _full_dir(tmp_path)
    p = next(d.iterdir())
    assert cnt.campaign_of(p.name) in range(67, 83)
    assert cnt.campaign_of("no campaign here.csv") is None


def test_counts_rows_and_unique_accounts(tmp_path):
    d = _full_dir(tmp_path, rows=10, accounts=4)
    rows, hashed = cnt._account_ids_only(next(iter(sorted(d.iterdir()))))
    assert rows == 10
    assert len(hashed) == 4


def test_identifiers_are_hashed_never_returned_raw(tmp_path):
    d = _full_dir(tmp_path, rows=6, accounts=3)
    _, hashed = cnt._account_ids_only(sorted(d.iterdir())[0])
    assert all(not h.startswith("D#") for h in hashed)
    assert all(re.fullmatch(r"[0-9a-f]{24}", h) for h in hashed)
    assert cnt._hash_id("D#1600000") == cnt._hash_id("D#1600000")      # stable
    assert cnt._hash_id("D#1600000") != cnt._hash_id("D#1600001")      # injective enough


def test_output_contains_no_account_identifier(tmp_path):
    d = _full_dir(tmp_path)
    out = tmp_path / "counts.md"
    cnt.main(["--trades-dir", str(d), "--out", str(out)])
    text = out.read_text()
    assert "D#" not in text
    assert "31,498" not in text          # this fixture is synthetic, not the real data
    assert "trade rows" in text and "unique accounts" in text


def test_it_refuses_the_user_data_folder(tmp_path):
    d = tmp_path / "User Data"; d.mkdir()
    with pytest.raises(cnt.MetadataScopeError, match="User Data"):
        cnt.main(["--trades-dir", str(d), "--out", str(tmp_path / "x.md")])


def test_it_refuses_a_missing_campaign(tmp_path):
    d = tmp_path / "trades"; d.mkdir()
    for c in range(67, 82):                      # 82 missing
        _write_campaign(d, c, 4, 2)
    with pytest.raises(cnt.MetadataScopeError, match="missing"):
        cnt.main(["--trades-dir", str(d), "--out", str(tmp_path / "x.md")])


def test_it_refuses_a_file_without_the_account_column(tmp_path):
    d = tmp_path / "trades"; d.mkdir()
    p = d / "Campaign 67 Data 01 Jan 2026 XAUUSD only (1D).csv"
    p.write_text("somethingElse,amount\n1,2\n")
    with pytest.raises(cnt.MetadataScopeError, match="no `accountId` column"):
        cnt._account_ids_only(p)


def test_it_ignores_campaigns_outside_67_to_82(tmp_path):
    d = _full_dir(tmp_path)
    _write_campaign(d, 40, 999, 99)              # a development campaign, must be skipped
    out = tmp_path / "counts.md"
    cnt.main(["--trades-dir", str(d), "--out", str(out)])
    assert "| 40 |" not in out.read_text()
