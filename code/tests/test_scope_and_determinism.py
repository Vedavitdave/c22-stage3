"""Source-scope resolution, hard failures, determinism, and the NO_ACTION contract."""
import os
from pathlib import Path

import pandas as pd
import pytest

from config import DECISION_NO_ACTION
from loader import load_panel, resolve_source_files
from model import (build_history, fit_model_artifact, load_artifact, predict_decisions,
                   save_artifact)
from tests.synth import make_panel

# Proprietary data is not shipped. Point C22_TRADES_DIR at the campaign files to enable
# the tests that need them; without it those tests skip cleanly.
DATA = Path(os.environ.get("C22_TRADES_DIR", "")) if os.environ.get("C22_TRADES_DIR") else Path("__no_data__")
real_data = pytest.mark.skipif(not DATA.is_dir(), reason="proprietary data not present")


@real_data
def test_resolves_exactly_campaigns_33_to_66():
    res = resolve_source_files(DATA)
    assert set(res) == set(range(33, 67)), sorted(set(res) ^ set(range(33, 67)))
    assert len(res) == 34


@real_data
def test_campaigns_41_and_66_resolve_to_xlsx():
    res = resolve_source_files(DATA)
    assert res[41].suffix.lower() == ".xlsx"
    assert res[66].suffix.lower() == ".xlsx"


def test_missing_directory_hard_fails(tmp_path):
    with pytest.raises(RuntimeError, match="trades directory not found"):
        resolve_source_files(tmp_path / "nope")


def test_empty_directory_hard_fails(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(RuntimeError, match="no campaign files"):
        load_panel(tmp_path / "empty")


def test_missing_xlsx_for_campaign_41_hard_fails(tmp_path):
    d = tmp_path / "trades"; d.mkdir()
    (d / "Campaign 41 Data 27 Mar 2026 XAUUSD only (1D).csv").write_text("accountId\n")
    with pytest.raises(RuntimeError, match="must load from the re-issued .xlsx"):
        resolve_source_files(d)


def test_empty_current_trades_raises_environment_error(tmp_path):
    from model import predict_all, fit_cohort
    p = build_history(make_panel())
    with pytest.raises(RuntimeError, match="ENVIRONMENT/INPUT ERROR"):
        predict_all(p.iloc[0:0][["accountId", "campaign", "openDateTime", "amount", "side"]],
                    p, fit_cohort(p))


def _artifact(tmp_path):
    from model import fit_cohort, fit_state_multiplier, predict_all
    from config import ALLOWED_CURRENT_COLS
    p = build_history(make_panel())
    cohort = fit_cohort(p)
    pred = predict_all(p[ALLOWED_CURRENT_COLS], p, cohort, mmap=None)
    return dict(model_version="test", spec_version="test", cohort_prior=cohort,
                state_multiplier=fit_state_multiplier(pred, p, min_support=1),
                k_shrink=3), p


def test_every_decision_is_no_action_and_one_row_per_trade(tmp_path):
    art, p = _artifact(tmp_path)
    out = predict_decisions(p, p, art)
    assert len(out) == len(p)
    assert (out["decision"] == DECISION_NO_ACTION).all()
    assert (out["fade_flag"] == 0).all()
    assert (out["reason_code"] == "NO_SIGNAL_VALIDATED").all()
    assert out["row_id"].nunique() == len(p)


def test_required_output_columns_present(tmp_path):
    art, p = _artifact(tmp_path)
    out = predict_decisions(p, p, art)
    for c in ["row_id", "decision", "fade_flag", "reason_code", "monitor_C2_X1both",
              "monitor_C1_X1all", "monitor_C3_X5", "monitor_C4_X7", "geometry_source",
              "n_prior_stops_campaign", "n_prior_stops_account", "w_campaign",
              "w_account", "coverage_status", "model_version", "spec_version",
              "model_artifact_sha256"]:
        assert c in out.columns, c


def test_determinism_repeated_runs_are_byte_identical(tmp_path):
    art, p = _artifact(tmp_path)
    a = predict_decisions(p, p, art).to_csv(index=False)
    b = predict_decisions(p, p, art).to_csv(index=False)
    assert a == b


def test_artifact_hash_integrity(tmp_path):
    art, _ = _artifact(tmp_path)
    path = tmp_path / "art.json"
    save_artifact(art, path)
    load_artifact(path)                       # must not raise
    txt = path.read_text().replace('"k_shrink": 3', '"k_shrink": 7')
    path.write_text(txt)
    with pytest.raises(RuntimeError, match="INTEGRITY FAILURE"):
        load_artifact(path)
