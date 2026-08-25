"""Golden reconciliation against the archived, once-opened validation.

Any substantive mismatch is a hard stop: adding diagnostics fields or enforcement
assertions must never change prediction values or selector membership.
"""
import os
from pathlib import Path

import pandas as pd
import pytest

from config import ALLOWED_CURRENT_COLS, EVAL_CAMPAIGNS, TRAIN_MAX_CAMPAIGN
from loader import load_panel
from model import (apply_state_multiplier, build_candidate_flags, build_history,
                   fit_cohort, fit_state_multiplier, predict_all, theta)

# Proprietary data is not shipped. Point C22_TRADES_DIR at the campaign files to enable
# the tests that need them; without it those tests skip cleanly.
DATA = Path(os.environ.get("C22_TRADES_DIR", "")) if os.environ.get("C22_TRADES_DIR") else Path("__no_data__")
real_data = pytest.mark.skipif(not DATA.is_dir(), reason="proprietary data not present")

GOLD_TRAIN = {"C2_X1both": 541, "C1_X1all": 2306, "C3_X5": 1491, "C4_X7": 0, "P1": 686}
GOLD_EVAL_N = {"C2_X1both": 488, "C1_X1all": 1572, "C3_X5": 1183, "C4_X7": 0}
GOLD_EVAL_EFF = {"C2_X1both": -3.54, "C1_X1all": 10.65, "C3_X5": 21.69}
GOLD_GEOM = {"account": 9475, "same_campaign": 6917, "blended": 4963}


@pytest.fixture(scope="module")
def fitted():
    train = build_history(load_panel(DATA, max_campaign=TRAIN_MAX_CAMPAIGN))
    cohort = fit_cohort(train)
    tr_pred = predict_all(train[ALLOWED_CURRENT_COLS], train, cohort, mmap=None)
    mmap = fit_state_multiplier(tr_pred, train)
    tr_pred["m_hat"] = [apply_state_multiplier(mmap, pl, dd, tn) for pl, dd, tn in
                        zip(tr_pred.prior_loss, tr_pred.in_drawdown, tr_pred.trade_number)]
    panel = build_history(load_panel(DATA))
    ev = panel[panel["campaign"].isin(EVAL_CAMPAIGNS)].copy()
    ev_pred = predict_all(ev[ALLOWED_CURRENT_COLS], panel, cohort, mmap=mmap)
    return dict(train=train, tr_flags=build_candidate_flags(tr_pred), ev=ev,
                ev_pred=ev_pred, ev_flags=build_candidate_flags(ev_pred))


@real_data
@pytest.mark.parametrize("sel,n", GOLD_TRAIN.items())
def test_training_mask_counts(fitted, sel, n):
    assert int(fitted["tr_flags"][sel].sum()) == n


@real_data
@pytest.mark.parametrize("sel,n", GOLD_EVAL_N.items())
def test_evaluation_mask_counts(fitted, sel, n):
    assert int(fitted["ev_flags"][sel].sum()) == n


@real_data
@pytest.mark.parametrize("sel,eff", GOLD_EVAL_EFF.items())
def test_evaluation_point_effects(fitted, sel, eff):
    got = theta(fitted["ev"][fitted["ev_flags"][sel].values])
    assert round(got, 2) == eff, f"{sel}: {got}"


@real_data
def test_evaluation_geometry_source_counts(fitted):
    got = fitted["ev_pred"]["geometry_source"].value_counts().to_dict()
    assert got == GOLD_GEOM, got
    assert got.get("cohort", 0) == 0 and got.get("unavailable", 0) == 0


@real_data
def test_c4_is_non_estimable_not_zero_effect(fitted):
    assert int(fitted["ev_flags"]["C4_X7"].sum()) == 0
