"""The User Data schema adapter: `account` and `account_id`, and the read-path privacy fix.

TWO DEFECTS ARE PINNED HERE.

1. C22 renamed the User Data account column from `account` to `account_id` at campaign 78
   and confirmed on 15 September 2026: "Yes that's correct. It's simply renamed." The first
   authorised one-look attempt failed on that rename, 2.76 seconds in, inside the
   identity-only read. No outcome was read and no metric computed -- see
   `onelook/attempt_1_SCHEMA_FAILURE_NOT_A_RESULT/`.

2. The `.xlsx` read path ran `pd.read_excel(path, dtype=str)` and subset afterwards, so the
   whole sheet -- IP addresses included -- entered memory while the module's own docstring
   claimed those columns were "never loaded". The CSV path was fine. A privacy claim that
   does not match the code is worse than no claim, because it stops anyone looking.

Everything here uses SYNTHETIC data with RFC 5737 documentation IP addresses and RFC 2606
documentation domains. No Campaign 67-82 file is opened by any test in this file.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
for p in ("stage4/innovation", "stage4/code"):
    sys.path.insert(0, str(REPO / p))

import identity as I                        # noqa: E402

LEGACY = {"ACCOUNT": ["D#1000001", "D#1000002", "D#1000003"],
          "EMAIL": ["A@Example.com", " b@example.com ", "c@example.org"],
          "IP ADDRESS": ["203.0.113.1", "203.0.113.2", "203.0.113.3"]}
NEW = {"account_id": ["D#1000001", "D#1000002", "D#1000003"],
       "email": ["A@Example.com", " b@example.com ", "c@example.org"],
       "IP Address (Sign Up)": ["203.0.113.1", "203.0.113.2", "203.0.113.3"],
       "IP Address (TL User Activity)": ["203.0.113.4", "203.0.113.5", "203.0.113.6"],
       "Device ID": ["dev-1", "dev-2", "dev-3"],
       "Platform": ["ios", "web", "android"],
       "Device Type": ["phone", "desktop", "tablet"]}
SECRETS = ["203.0.113.", "dev-1", "dev-2", "dev-3", "ios", "web", "android",
           "phone", "desktop", "tablet"]


def _write(d: Path, name: str, data: dict, ext: str) -> Path:
    f = d / f"{name}{ext}"
    df = pd.DataFrame(data)
    df.to_csv(f, index=False) if ext == ".csv" else df.to_excel(f, index=False)
    return f


def _blob(frame: pd.DataFrame) -> str:
    return frame.to_csv(index=False)


# --- the four accepted shapes ------------------------------------------------------

@pytest.mark.parametrize("ext", [".csv", ".xlsx"])
@pytest.mark.parametrize("schema,data", [("legacy", LEGACY), ("new", NEW)])
def test_both_schemas_in_both_formats_read_to_the_canonical_frame(tmp_path, schema,
                                                                  data, ext):
    out = I._read_account_email(_write(tmp_path, schema, data, ext))
    assert list(out.columns) == ["account", "email"]
    assert out["account"].tolist() == ["D#1000001", "D#1000002", "D#1000003"]
    assert len(out) == 3


def test_the_two_schemas_produce_byte_identical_canonical_output(tmp_path):
    """The whole point of an adapter: nothing downstream can tell which spelling was used."""
    frames = {}
    for schema, data in (("legacy", LEGACY), ("new", NEW)):
        for ext in (".csv", ".xlsx"):
            frames[(schema, ext)] = I._read_account_email(
                _write(tmp_path, schema, data, ext))
    ref = _blob(frames[("legacy", ".csv")])
    for k, f in frames.items():
        assert _blob(f) == ref, f"{k} differs from the legacy CSV canonical output"


# --- the three refusals ------------------------------------------------------------

def test_neither_account_column_is_a_refusal(tmp_path):
    f = _write(tmp_path, "none", {"email": ["a@example.com"], "platform": ["ios"]}, ".csv")
    with pytest.raises(I.IdentityError, match="no account column"):
        I._read_account_email(f)


@pytest.mark.parametrize("ext", [".csv", ".xlsx"])
def test_both_account_columns_present_is_a_refusal_not_a_precedence_rule(tmp_path, ext):
    """A precedence rule would be a fact we invented. The rename is a fact C22 supplied."""
    f = _write(tmp_path, "both", {"account": ["D#1000001"], "account_id": ["D#9999999"],
                                  "email": ["a@example.com"]}, ext)
    with pytest.raises(I.IdentityError, match="BOTH present"):
        I._read_account_email(f)


@pytest.mark.parametrize("data", [LEGACY, NEW])
def test_missing_email_is_a_refusal(tmp_path, data):
    d = {k: v for k, v in data.items() if k.lower() != "email"}
    f = _write(tmp_path, "noemail", d, ".csv")
    with pytest.raises(I.IdentityError, match="missing required column 'email'"):
        I._read_account_email(f)


def test_an_outcome_column_in_user_data_is_still_refused(tmp_path):
    f = _write(tmp_path, "outcome", {"account_id": ["D#1000001"],
                                     "email": ["a@example.com"],
                                     "netProfit": ["12.5"]}, ".csv")
    with pytest.raises(I.IdentityError, match="REFUSED COLUMN"):
        I._read_account_email(f)


def test_an_unknown_column_is_still_refused(tmp_path):
    f = _write(tmp_path, "unknown", {"account_id": ["D#1000001"],
                                     "email": ["a@example.com"],
                                     "passport_number": ["X"]}, ".csv")
    with pytest.raises(I.IdentityError, match="UNEXPECTED User Data column"):
        I._read_account_email(f)


# --- exact strings -----------------------------------------------------------------

@pytest.mark.parametrize("ext", [".csv", ".xlsx"])
def test_account_ids_survive_as_exact_strings(tmp_path, ext):
    """A reader that infers a numeric dtype turns an id into something that joins to
    nothing while looking perfectly healthy. This is the campaign 41/66 fault."""
    data = {"account_id": ["D#1000001", "0012345", "1234567890123456789"],
            "email": ["a@example.com", "b@example.com", "c@example.com"]}
    out = I._read_account_email(_write(tmp_path, "str", data, ext))
    assert out["account"].tolist() == ["D#1000001", "0012345", "1234567890123456789"]
    assert all(isinstance(v, str) for v in out["account"])


# --- the privacy guarantee, measured -----------------------------------------------

@pytest.mark.parametrize("ext", [".csv", ".xlsx"])
def test_no_ip_device_or_platform_value_reaches_the_returned_frame(tmp_path, ext):
    out = I._read_account_email(_write(tmp_path, "pii", NEW, ext))
    blob = _blob(out)
    for secret in SECRETS:
        assert secret not in blob, f"{secret!r} reached the returned frame"
    assert list(out.columns) == ["account", "email"]


def test_the_excel_body_read_does_not_go_through_pandas_whole_sheet_path(tmp_path,
                                                                        monkeypatch):
    """Instrumented: the defect was that pandas materialises every cell before subsetting.

    `pd.read_excel` is replaced with a function that fails the test if it is ever called
    with a row budget. The header read is by name and does not use it.
    """
    called = []
    real = pd.read_excel
    monkeypatch.setattr(pd, "read_excel",
                        lambda *a, **k: (called.append(k), real(*a, **k))[1])
    out = I._read_account_email(_write(tmp_path, "nopandas", NEW, ".xlsx"))
    assert list(out.columns) == ["account", "email"]
    assert not called, (
        "the xlsx path still routes through pd.read_excel, which reads every cell into "
        f"memory before applying usecols; calls: {called}")


def test_the_excel_reader_is_never_handed_a_column_outside_the_two_wanted(tmp_path,
                                                                         monkeypatch):
    """Instrumented at the openpyxl boundary: which columns the row iterator was asked for.

    Patched on the CLASS, not the instance -- `wb[name]` is a dunder lookup and Python
    resolves dunders on the type, so an instance attribute is silently ignored. A first
    version of this test did exactly that and recorded nothing, which would have passed as
    "no wide reads" if it had been written to assert on an empty list.
    """
    from openpyxl.worksheet._read_only import ReadOnlyWorksheet
    windows = []
    real_iter = ReadOnlyWorksheet.iter_rows

    def spy(self, **kw):
        windows.append((kw.get("min_col"), kw.get("max_col")))
        return real_iter(self, **kw)

    monkeypatch.setattr(ReadOnlyWorksheet, "iter_rows", spy)
    out = I._read_account_email(_write(tmp_path, "window", NEW, ".xlsx"))
    assert list(out.columns) == ["account", "email"]

    body = [w for w in windows if w[0] is not None]
    assert body, f"the body read did not restrict the column window at all: {windows}"
    lo, hi = body[-1]
    assert (lo, hi) == (1, 2), (
        f"body read window was columns {lo}..{hi}; account_id and email are adjacent at "
        f"1..2 in C22's schema, so anything wider reads columns it does not need")


def test_the_column_window_stays_tight_when_the_two_columns_are_far_apart(tmp_path,
                                                                         monkeypatch):
    """The window spans the two wanted columns; columns beyond it are never yielded."""
    from openpyxl.worksheet._read_only import ReadOnlyWorksheet
    windows = []
    real_iter = ReadOnlyWorksheet.iter_rows
    monkeypatch.setattr(ReadOnlyWorksheet, "iter_rows",
                        lambda self, **kw: (windows.append((kw.get("min_col"),
                                                            kw.get("max_col"))),
                                            real_iter(self, **kw))[1])
    spread = {"account_id": ["D#1000001"], "Device ID": ["dev-1"], "Platform": ["ios"],
              "email": ["a@example.com"], "Device Type": ["phone"]}
    out = I._read_account_email(_write(tmp_path, "spread", spread, ".xlsx"))
    assert out["account"].tolist() == ["D#1000001"]
    assert out["email"].tolist() == ["a@example.com"]
    blob = _blob(out)
    for secret in ("dev-1", "ios", "phone"):
        assert secret not in blob
    lo, hi = [w for w in windows if w[0] is not None][-1]
    assert (lo, hi) == (1, 4), f"expected the 1..4 span, got {lo}..{hi}"
    assert hi < 5, "the trailing Device Type column must be outside the window entirely"


def test_the_returned_frame_guard_catches_a_widened_read(tmp_path):
    bad = pd.DataFrame({"account": ["D#1"], "email": ["a@example.com"],
                        "ip_address": ["203.0.113.1"]})
    with pytest.raises(I.IdentityError, match="PII LEAK"):
        I.assert_no_pii_columns(bad)


def test_every_never_materialised_name_is_a_known_column_name(tmp_path):
    """Expected in a header, never in a frame. The two lists must not drift apart."""
    for c in I.NEVER_MATERIALISED:
        assert c in I.KNOWN_COLUMNS, f"{c} is barred but not expected; a file with it refuses"
    assert not set(I.NEVER_MATERIALISED) & set(I.REQUIRED_COLUMNS)


# --- the join ----------------------------------------------------------------------

def _roster(tmp_path, data, ext, campaigns=(33, 34)):
    """A resolved multi-campaign roster built through the real loader."""
    d = tmp_path / f"ud{ext}{len(data)}"
    d.mkdir(parents=True, exist_ok=True)
    for c in campaigns:
        f = d / f"Campaign {c} Data 01 Jan 2026 Traders only (1D){ext}"
        df = pd.DataFrame(data)
        df.to_csv(f, index=False) if ext == ".csv" else df.to_excel(f, index=False)
    return d


@pytest.mark.parametrize("ext", [".csv", ".xlsx"])
@pytest.mark.parametrize("schema,data", [("legacy", LEGACY), ("new", NEW)])
def test_user_data_joins_many_to_one_to_trades_without_multiplying_rows(tmp_path, schema,
                                                                       data, ext,
                                                                       monkeypatch):
    monkeypatch.setattr(I, "DEV_MIN", 33)
    roster = I.load_user_data(str(_roster(tmp_path, data, ext)), dev_max=34, verbose=False)
    trades = pd.DataFrame({
        "campaign": [33, 33, 33, 34, 34],
        "accountId": ["D#1000001", "D#1000001", "D#1000002", "D#1000003", "D#9999999"]})
    joined = I.attach_person_id(trades, roster)
    assert len(joined) == len(trades), "the identity join multiplied rows"
    assert joined["person_matched"].tolist() == [True, True, True, True, False]
    # the unmatched account gets a campaign-scoped singleton, never a persistent identity
    assert joined.loc[4, "account_key"].endswith("D#9999999")


def test_a_conflicting_duplicate_identity_mapping_fails(tmp_path, monkeypatch):
    """Two different emails for the same (campaign, account) is a many-to-many join and
    must be refused, not silently resolved."""
    d = tmp_path / "conflict"
    d.mkdir()
    pd.DataFrame({"account_id": ["D#1000001", "D#1000001"],
                  "email": ["a@example.com", "different@example.com"]}).to_csv(
        d / "Campaign 33 Data 01 Jan 2026 Traders only (1D).csv", index=False)
    roster = I.load_user_data(str(d), dev_max=33, verbose=False)
    trades = pd.DataFrame({"campaign": [33], "accountId": ["D#1000001"]})
    with pytest.raises(Exception) as e:
        I.attach_person_id(trades, roster)
    assert "many" in str(e.value).lower() or "duplicate" in str(e.value).lower()


@pytest.mark.parametrize("ext", [".csv", ".xlsx"])
def test_the_roster_never_carries_a_raw_email_or_a_pii_column(tmp_path, ext, monkeypatch):
    roster = I.load_user_data(str(_roster(tmp_path, NEW, ext)), dev_max=34, verbose=False)
    blob = roster.to_csv(index=False)
    assert "@" not in blob, "a raw email reached the roster"
    for secret in SECRETS:
        assert secret not in blob, f"{secret!r} reached the roster"
    assert "email" not in [str(c).lower() for c in roster.columns]


def test_account_id_is_never_treated_as_persistent_across_campaigns(tmp_path, monkeypatch):
    """Same account id, different people, different campaigns. C22's stated ground truth."""
    d = tmp_path / "reuse"
    d.mkdir()
    for c, email in ((33, "first@example.com"), (34, "second@example.com")):
        pd.DataFrame({"account_id": ["D#1000001"], "email": [email]}).to_csv(
            d / f"Campaign {c} Data 01 Jan 2026 Traders only (1D).csv", index=False)
    roster = I.load_user_data(str(d), dev_max=34, verbose=False)
    ids = roster.loc[roster["campaign"].isin([33, 34]), "person_id"].tolist()
    assert ids[0] != ids[1], (
        "the same account id in two campaigns resolved to one person; account ids are "
        "reused and reassigned, and only email identifies a person")


# --- the trailing-blank-header artefact, found by the real development data ---------

def test_a_trailing_empty_header_column_is_dropped(tmp_path):
    """C22's real .xlsx files carry one: campaign 33's header is
    ('ACCOUNT', 'EMAIL', 'IP ADDRESS', None) with no data under the fourth.

    pandas hid it; openpyxl reports it faithfully, so moving the header read to openpyxl
    made the unknown-column guard refuse every real file. Synthetic frames written by
    `to_excel` have no stray trailing column, so only the development data could catch it.
    """
    import openpyxl
    f = tmp_path / "trailing.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["ACCOUNT", "EMAIL", "IP ADDRESS", None])
    ws.append(["D#1000001", "a@example.com", "203.0.113.1", None])
    wb.save(f)
    out = I._read_account_email(f)
    assert list(out.columns) == ["account", "email"]
    assert out["account"].tolist() == ["D#1000001"]
    assert "203.0.113.1" not in _blob(out)


def test_an_empty_header_before_a_populated_one_is_still_refused(tmp_path):
    """Only TRAILING blanks are an artefact. A blank in the middle is a real column with a
    missing name -- possibly a new identity field or new PII -- and must refuse."""
    import openpyxl
    f = tmp_path / "middle.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["ACCOUNT", None, "EMAIL"])
    ws.append(["D#1000001", "something", "a@example.com"])
    wb.save(f)
    with pytest.raises(I.IdentityError, match="UNEXPECTED User Data column"):
        I._read_account_email(f)


def test_the_real_development_user_data_still_loads_under_the_new_reader(tmp_path):
    """Campaigns 33-66 only. The adapter must not change what the development data means."""
    import os
    ud = os.environ.get(
        "C22_USER_DATA_DIR",
        str(Path.home() / "mnt" / "C22" / "C22 x VeNTUre 2026 " / "Datasets" / "User Data"))
    if not Path(ud).is_dir():
        pytest.skip("development User Data not reachable")
    roster = I.load_user_data(ud, dev_max=66, verbose=False)
    assert len(roster) > 0
    assert sorted(roster["campaign"].unique().tolist()) == list(range(33, 67))
    assert set(roster["source_format"].unique()) <= {"csv", "xlsx"}
    blob = roster.head(2000).to_csv(index=False)
    assert "@" not in blob, "a raw email reached the roster"
