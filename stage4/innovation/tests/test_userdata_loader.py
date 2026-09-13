"""Phase 1-2 — the dual-format User Data loader, and the defect it replaces.

The first version of `identity.load_user_data` globbed `*.xlsx` only. It read 20 of the 34
development files with no error, and the audit built on it reported that campaigns 44-56
and 59 "have no User Data file" and that identity coverage was 60.4%. Both were artefacts
of the loader. Every test here exists so that class of silent shortfall fails loudly.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "stage4" / "innovation"))
import identity as I                      # noqa: E402

UD = os.environ.get(
    "C22_USER_DATA_DIR",
    str(Path.home() / "mnt" / "C22" / "C22 x VeNTUre 2026 " / "Datasets" / "User Data"))
CSV_CAMPAIGNS = set(range(44, 57)) | {59}


@pytest.fixture(scope="module")
def resolved():
    if not Path(UD).is_dir():
        pytest.skip("User Data folder not reachable")
    return I.resolve_user_data_files(UD)


@pytest.fixture(scope="module")
def udata(resolved):
    return I.load_user_data(UD, verbose=False)


# --- resolution ------------------------------------------------------------------

def test_exactly_34_files_resolve_for_campaigns_33_to_66(resolved):
    assert len(resolved) == 34
    assert sorted(resolved) == list(range(33, 67))


def test_both_formats_are_loaded(resolved):
    ext = pd.Series([p.suffix.lower() for p in resolved.values()]).value_counts().to_dict()
    assert ext == {".xlsx": 20, ".csv": 14}, ext


def test_the_csv_campaigns_are_included(resolved):
    for c in sorted(CSV_CAMPAIGNS):
        assert c in resolved, f"campaign {c} missing"
        assert resolved[c].suffix.lower() == ".csv"


def test_regression_an_xlsx_only_resolver_fails(tmp_path):
    """THE defect, reproduced and caught.

    A resolver that sees only .xlsx finds 20 campaigns for a 34-campaign range. The old
    implementation returned that quietly; this one refuses.
    """
    if not Path(UD).is_dir():
        pytest.skip("User Data folder not reachable")
    xlsx_only = tmp_path / "xlsx_only"
    xlsx_only.mkdir()
    for c, p in I.resolve_user_data_files(UD).items():
        if p.suffix.lower() == ".xlsx":
            (xlsx_only / p.name).write_bytes(b"")          # name only; never opened
    assert len(list(xlsx_only.iterdir())) == 20
    with pytest.raises(I.IdentityError) as e:
        I.resolve_user_data_files(xlsx_only)
    msg = str(e.value)
    assert "SCOPE FAILURE" in msg
    for c in (44, 50, 56, 59):
        assert str(c) in msg


def test_campaigns_above_66_are_excluded_before_any_file_is_opened(resolved):
    assert max(resolved) == 66
    assert not [c for c in resolved if c > 66]
    # the sealed files exist in the same folder and are resolved away by FILENAME
    names = [p.name for p in Path(UD).iterdir() if p.is_file()]
    assert any(re.search(r"Campaign (6[7-9]|7\d|8[0-2])", n) for n in names), (
        "expected sealed campaigns to be present in the folder, so this test is meaningful")


def test_a_duplicate_campaign_file_hard_fails(tmp_path):
    d = tmp_path / "dupe"
    d.mkdir()
    for c in range(33, 67):
        (d / f"Campaign {c} Data X (1D).xlsx").write_bytes(b"")
    (d / "Campaign 40 Data Y (1D).csv").write_bytes(b"")
    with pytest.raises(I.IdentityError, match="duplicated"):
        I.resolve_user_data_files(d)


def test_a_missing_campaign_hard_fails(tmp_path):
    d = tmp_path / "gap"
    d.mkdir()
    for c in range(33, 67):
        if c == 51:
            continue
        (d / f"Campaign {c} Data X (1D).xlsx").write_bytes(b"")
    with pytest.raises(I.IdentityError, match=r"missing\s*: \[51\]"):
        I.resolve_user_data_files(d)


def test_an_unrecognised_file_type_is_refused_not_skipped(tmp_path):
    d = tmp_path / "odd"
    d.mkdir()
    for c in range(33, 67):
        (d / f"Campaign {c} Data X (1D).xlsx").write_bytes(b"")
    (d / "Campaign 45 Data X (1D).parquet").write_bytes(b"")
    with pytest.raises(I.IdentityError, match="UNEXPECTED FILE TYPE"):
        I.resolve_user_data_files(d)


# --- reading ---------------------------------------------------------------------

def _write_csv(p: Path, rows: list[dict], cols=None):
    cols = cols or ["account", "challenge_type_id", "email", "telegram_username", "ip_address"]
    pd.DataFrame(rows, columns=cols).to_csv(p, index=False)


def test_only_account_and_email_are_returned(udata):
    assert set(udata.columns) == {"campaign", "accountId", "source_format", "email_ok",
                                  "person_id"}
    for banned in I.NEVER_LOADED:
        assert banned not in udata.columns


def test_csv_only_extra_columns_are_never_loaded(tmp_path):
    p = tmp_path / "Campaign 44 Data X (1D).csv"
    _write_csv(p, [{"account": "D#1000001", "challenge_type_id": "7",
                    "email": "a@example.com", "telegram_username": "@example_handle",
                    "ip_address": "192.0.2.1"}])
    d = I._read_account_email(p)
    assert list(d.columns) == ["account", "email"]
    blob = d.to_csv(index=False)
    assert "192.0.2.1" not in blob and "example_handle" not in blob and "7" not in blob.split(",")[0]


def test_a_missing_required_column_hard_fails(tmp_path):
    p = tmp_path / "Campaign 44 Data X (1D).csv"
    _write_csv(p, [{"account": "D#1", "ip_address": "192.0.2.4"}],
               cols=["account", "ip_address"])
    with pytest.raises(I.IdentityError, match="missing required column"):
        I._read_account_email(p)


def test_an_unexpected_column_hard_fails(tmp_path):
    p = tmp_path / "Campaign 44 Data X (1D).csv"
    _write_csv(p, [{"account": "D#1", "email": "a@example.com", "surprise": "x"}],
               cols=["account", "email", "surprise"])
    with pytest.raises(I.IdentityError, match="UNEXPECTED User Data column"):
        I._read_account_email(p)


def test_column_names_are_normalised_conservatively():
    assert I._normalise_columns([" ACCOUNT ", "IP ADDRESS", "Email"]) == \
        ["account", "ip_address", "email"]


def test_account_ids_survive_as_exact_strings(tmp_path, udata):
    p = tmp_path / "Campaign 44 Data X (1D).csv"
    _write_csv(p, [{"account": "D#0000001", "challenge_type_id": "1",
                    "email": "a@example.com", "telegram_username": "t", "ip_address": "i"}])
    d = I._read_account_email(p)
    assert d["account"].iloc[0] == "D#0000001"
    assert d["account"].dtype == object
    # and on the real data: nothing became scientific notation
    assert not udata["accountId"].str.contains(r"[Ee]\+?\d", regex=True).any()
    assert udata["accountId"].str.match(r"^D#\d+$").all()


def test_embedded_header_rows_are_reported_not_silently_dropped(udata):
    assert udata.attrs["rejected_header_rows"] == 4
    assert not udata["accountId"].str.lower().isin(I.KNOWN_COLUMNS).any()


# --- identity semantics -----------------------------------------------------------

def test_the_same_email_across_campaigns_gives_the_same_person_id():
    salt = I.get_salt()
    a = I.person_id_of(I.normalize_email(" Sam.Doe@Example.COM "), salt)
    b = I.person_id_of(I.normalize_email("sam.doe@example.com"), salt)
    assert a == b


def test_the_same_account_id_with_different_emails_gives_different_people():
    salt = I.get_salt()
    panel = pd.DataFrame({"campaign": [40, 41], "accountId": ["D#1", "D#1"]})
    ident = pd.DataFrame({
        "campaign": [40, 41], "accountId": ["D#1", "D#1"], "email_ok": [True, True],
        "person_id": [I.person_id_of("one@example.com", salt),
                      I.person_id_of("two@example.com", salt)]})
    out = I.attach_person_id(panel, ident)
    assert out["person_id"].nunique() == 2, (
        "an account id reused by a different person must not collapse into one person")


def test_repeated_runs_are_deterministic_with_the_same_salt(udata):
    again = I.load_user_data(UD, verbose=False)
    pd.testing.assert_frame_equal(udata.reset_index(drop=True), again.reset_index(drop=True))


def test_no_raw_email_ip_or_telegram_reaches_the_returned_frame(udata):
    blob = udata.head(2000).to_csv(index=False)
    assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", blob)
    assert not re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", blob)
    assert "@" not in blob.replace("person_id", "")


def test_the_loader_prints_scope_without_exposing_pii(capsys):
    I.load_user_data(UD, verbose=True)
    out = capsys.readouterr().out
    assert "34 User Data files" in out and "20 xlsx, 14 csv" in out
    assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", out)
    assert not re.search(r"\bD#\d{5,}\b", out)
