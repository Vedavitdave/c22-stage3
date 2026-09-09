"""Equivalence with the audited Stage 3 predictor, on real development data.

Stage 4 reimplements the P1 state features so it can compute them without the
geometry and shrinkage machinery it does not need. A reimplementation is only
safe if it is provably the same thing, so these tests compare it row for row
against `code/model.py::_predict_point` -- the definition that was audited,
locked and shipped in Stage 3 -- and against Stage 3's published golden counts.

If these fail, Stage 4 has silently redefined the signal and every number
downstream is describing a different rule than the one C22 reviewed.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import s4loader
import strategy
from features import build_entry_features, eligibility_audit
from s4config import ALLOWED_CURRENT_COLS, SIZE_RATIO_THRESHOLD

import model as s3model
from config import ALLOWED_CURRENT_COLS as S3_COLS

DATA = Path(os.environ["C22_TRADES_DIR"]) if os.environ.get("C22_TRADES_DIR") else Path("__none__")
real_data = pytest.mark.skipif(not DATA.is_dir(), reason="C22 data not present")

# Stage 3 published these. They are hard stops: a change means the definition moved.
GOLD_P1_TRAIN_COUNT = 686          # size_ratio > 2.5 AND prior_loss == 1, campaigns <= 52
GOLD_EQUAL_TIMESTAMP_EXCLUDED = 8
GOLD_PRIOR_STILL_OPEN = 2
GOLD_ZERO_DURATION = 7


@pytest.fixture(scope="module")
def real():
    panel = s4loader.load_development(DATA)
    f4 = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    hist = s3model.build_history(panel)
    p3 = s3model.predict_all(hist[S3_COLS], hist, s3model.fit_cohort(hist), mmap=None)
    return panel, f4, p3


@real_data
@pytest.mark.parametrize("col", ["prior_lot_mean", "size_ratio", "prior_loss",
                                 "trade_number"])
def test_stage4_features_equal_the_audited_stage3_predictor(real, col):
    _, f4, p3 = real
    a, b = p3[col].astype(float), f4[col].astype(float)
    both_nan = a.isna() & b.isna()
    close = np.isclose(a.fillna(-9e18), b.fillna(-9e18))
    assert int((~(close | both_nan)).sum()) == 0, col


@real_data
def test_stage3_golden_p1_count_reproduces(real):
    panel, f4, _ = real
    train = (panel.campaign <= 52).to_numpy()
    p1 = ((f4.size_ratio > 2.5) & (f4.prior_loss == 1)).fillna(False).to_numpy()
    assert int((p1 & train).sum()) == GOLD_P1_TRAIN_COUNT


@real_data
def test_eligibility_counters_match_the_stage3_dry_run(real):
    """Spec v1.9 section 1 requires these exclusions to be counted, not just applied."""
    panel, _, _ = real
    a = eligibility_audit(panel[panel.campaign <= 52])
    assert a["equal_timestamp_excluded"] == GOLD_EQUAL_TIMESTAMP_EXCLUDED
    assert a["prior_still_open_at_t"] == GOLD_PRIOR_STILL_OPEN
    assert a["zero_duration_rows"] == GOLD_ZERO_DURATION


@real_data
def test_the_locked_threshold_still_gives_the_recorded_coverage(real):
    """Guards the artifact: if the data or the definition moved, coverage moves."""
    panel, f4, _ = real
    n = int(strategy.gate_mask(f4, SIZE_RATIO_THRESHOLD).sum())
    assert n == 5650
    cov = n / len(panel)
    assert abs(cov - 0.12145) < 1e-4
    rep = strategy.coverage_report(strategy.gate_mask(f4, SIZE_RATIO_THRESHOLD), f4)
    assert rep["n_history_eligible"] == 38355
    assert abs(rep["coverage_history_eligible"] - 0.14731) < 1e-4


@real_data
def test_rows_without_eligible_history_are_never_selected(real):
    _, f4, _ = real
    m = strategy.gate_mask(f4, SIZE_RATIO_THRESHOLD)
    assert not m[~f4.history_eligible.astype(bool)].any()
