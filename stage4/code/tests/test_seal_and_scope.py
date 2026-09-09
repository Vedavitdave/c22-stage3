"""The Campaign 67-82 seal and the loader's scope and integrity guards.

The seal is the single most important control in Stage 4. If it can be bypassed
by accident, the Stage 4 result is not evidence. These tests exercise every
layer, including the case that actually happened during this build: the frozen
Stage 3 loader, pointed at the shared data directory, will happily read
campaigns 67-82 because it has no cutoff by default.
"""
import os
from pathlib import Path

import pandas as pd
import pytest

import seal
import s4loader
from s4loader import DataIntegrityError
from synth import make_panel

DATA = Path(os.environ["C22_TRADES_DIR"]) if os.environ.get("C22_TRADES_DIR") else Path("__none__")
real_data = pytest.mark.skipif(not DATA.is_dir(), reason="C22 data not present")


# --- layer 1 + 2: the flag and the environment phrase -------------------------

def test_the_seal_is_closed_in_source():
    """The committed source must never carry an open seal."""
    assert seal.STAGE4_HOLDOUT_AUTHORIZED is False
    src = Path(seal.__file__).read_text()
    assert "STAGE4_HOLDOUT_AUTHORIZED = False" in src


def test_seal_needs_both_the_flag_and_the_environment(monkeypatch):
    monkeypatch.setenv(seal.AUTH_ENV_VAR, seal.AUTHORIZATION_PHRASE)
    assert seal.holdout_authorized() is False        # env alone is not enough
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", True)
    assert seal.holdout_authorized() is True
    monkeypatch.setenv(seal.AUTH_ENV_VAR, "not-the-phrase")
    assert seal.holdout_authorized() is False        # flag alone is not enough
    monkeypatch.delenv(seal.AUTH_ENV_VAR)
    assert seal.holdout_authorized() is False


@pytest.mark.parametrize("campaign", list(range(67, 83)))
def test_every_sealed_campaign_is_refused_by_path(campaign):
    with pytest.raises(seal.SealError):
        seal.assert_file_scope([33, campaign])


@pytest.mark.parametrize("campaign", [33, 52, 53, 66])
def test_development_campaigns_are_allowed(campaign):
    seal.assert_file_scope([campaign])               # must not raise


def test_campaigns_outside_the_study_range_are_always_refused():
    with pytest.raises(seal.SealError, match="outside the study range"):
        seal.assert_file_scope([32])
    with pytest.raises(seal.SealError, match="outside the study range"):
        seal.assert_file_scope([83])


def test_row_level_scope_check_duplicates_the_path_level_one():
    """Deliberate redundancy: a loader change that slips past one must hit the other."""
    with pytest.raises(seal.SealError):
        seal.assert_campaign_scope([33, 70])


def test_development_only_path_refuses_holdout_even_when_authorised(monkeypatch):
    monkeypatch.setattr(seal, "STAGE4_HOLDOUT_AUTHORIZED", True)
    monkeypatch.setenv(seal.AUTH_ENV_VAR, seal.AUTHORIZATION_PHRASE)
    assert seal.holdout_authorized() is True
    with pytest.raises(seal.SealError, match="DEVELOPMENT-ONLY"):
        seal.require_dev_only([33, 67])


# --- layer 3: the loader, against the real directory --------------------------

@real_data
def test_the_sealed_loader_refuses_the_holdout_from_the_shared_directory():
    """The regression test for what actually went wrong during this build.

    C22 delivered campaigns 67-82 into the SAME `User Trades` folder as 33-66.
    The frozen Stage 3 loader has no cutoff by default, so pointing it at that
    folder reads the sealed campaigns straight into memory. The Stage 4 loader
    must refuse -- before opening any file.
    """
    if 67 not in _resolved_campaigns():
        pytest.skip("this data directory contains no holdout campaigns")
    with pytest.raises(seal.SealError):
        s4loader.resolve_scope(DATA, max_campaign=82)
    with pytest.raises(seal.SealError):
        s4loader.load_upto(DATA, max_campaign=82)


def _resolved_campaigns():
    from loader import resolve_source_files
    return set(resolve_source_files(DATA))


@real_data
def test_development_load_stops_at_campaign_66():
    panel = s4loader.load_development(DATA)
    assert int(panel.campaign.max()) <= seal.DEV_MAX_CAMPAIGN
    assert int(panel.campaign.min()) == seal.DEV_MIN_CAMPAIGN


@real_data
def test_loader_reports_the_expected_development_shape():
    panel = s4loader.load_development(DATA)
    assert len(panel) == 46_520
    assert panel.accountId.nunique() == 502
    assert sorted(panel.campaign.unique()) == list(range(33, 67))


# --- loader failure modes ------------------------------------------------------

def test_missing_directory_fails_loudly(tmp_path):
    with pytest.raises(RuntimeError, match="trades directory not found"):
        s4loader.resolve_scope(tmp_path / "nope", max_campaign=66)


def test_a_gap_in_the_campaign_sequence_fails_loudly(tmp_path):
    d = tmp_path / "trades"; d.mkdir()
    for c in (33, 35):
        (d / f"Campaign {c} Data 01 Jan 2026 XAUUSD only (1D).csv").write_text("accountId\n")
    with pytest.raises(DataIntegrityError, match="missing"):
        s4loader.resolve_scope(d, max_campaign=35)


def test_a_duplicate_campaign_file_is_resolved_or_refused(tmp_path):
    """Campaigns 41 and 66 exist twice on disk; the .xlsx is REQUIRED for them."""
    d = tmp_path / "trades"; d.mkdir()
    (d / "Campaign 41 Data 27 Mar 2026 XAUUSD only (1D).csv").write_text("accountId\n")
    with pytest.raises(RuntimeError, match="must load from the re-issued .xlsx"):
        s4loader.resolve_scope(d, max_campaign=41)


def test_mangled_account_ids_are_refused(tmp_path):
    """The 41/66 fault: a .csv export collapsed ids to scientific notation.

    Campaigns 67-82 ship only as .csv, and their values cannot be inspected
    before authorisation, so this is a fail-closed runtime guard rather than a
    check we could have done in advance.
    """
    panel = make_panel()
    panel["accountId"] = "1.58938E+12"
    with pytest.raises(DataIntegrityError, match="ACCOUNT ID INTEGRITY FAILURE"):
        s4loader._assert_panel_integrity(panel)


def test_zero_or_negative_amount_is_refused(tmp_path):
    panel = make_panel()
    panel.loc[panel.index[0], "amount"] = 0.0
    with pytest.raises(DataIntegrityError, match="amount <= 0"):
        s4loader._assert_panel_integrity(panel)


def test_a_missing_schema_column_is_refused():
    panel = make_panel().drop(columns=["reverseProfit"])
    with pytest.raises(DataIntegrityError, match="missing columns"):
        s4loader._assert_panel_integrity(panel)
