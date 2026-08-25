"""Leakage guards: the runtime allowlist, current-row mutation, future-row truncation."""
import numpy as np
import pandas as pd
import pytest

from config import ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS
from model import (LeakageError, assert_current_allowlist, build_history, fit_cohort,
                   predict_all)
from tests.synth import make_panel


def test_allowlist_accepts_exact_permitted_columns():
    p = build_history(make_panel())
    assert_current_allowlist(p[ALLOWED_CURRENT_COLS])          # must not raise


@pytest.mark.parametrize("banned", BANNED_CURRENT_COLS)
def test_allowlist_rejects_every_banned_current_field(banned):
    """Each banned current-trade field must trigger the assertion (spec 6)."""
    p = build_history(make_panel())
    df = p[ALLOWED_CURRENT_COLS].copy()
    df[banned] = 1.0
    with pytest.raises(LeakageError) as e:
        assert_current_allowlist(df)
    assert banned in str(e.value)


def test_allowlist_rejects_unexpected_extra_column():
    p = build_history(make_panel())
    df = p[ALLOWED_CURRENT_COLS].copy()
    df["some_new_feature"] = 0.0
    with pytest.raises(LeakageError):
        assert_current_allowlist(df)


def test_predict_all_runs_the_guard():
    p = build_history(make_panel())
    bad = p[ALLOWED_CURRENT_COLS + ["slPrice"]]
    with pytest.raises(LeakageError):
        predict_all(bad, p, fit_cohort(p))


def _predict_one(panel, ix, cohort):
    tgt = panel.loc[[ix], ALLOWED_CURRENT_COLS]
    return predict_all(tgt, panel[panel.accountId == panel.at[ix, "accountId"]], cohort)


def test_current_row_mutation_cannot_change_its_own_prediction():
    """Corrupting the target's own outcome / SL / TP / close fields changes nothing."""
    panel = build_history(make_panel())
    cohort = fit_cohort(panel)
    keys = ["p_sl", "p_tp", "rhat", "prior_loss", "size_ratio", "trade_number"]
    for ix in panel.index[10:40:7]:
        base = _predict_one(panel, ix, cohort).iloc[0]
        mut = panel.copy()
        for col, val in [("slPrice", 1.0), ("tpPrice", 9e6), ("closePrice", 1.0),
                         ("netProfit", -9e6), ("profit", -9e6), ("reverseProfit", 9e6),
                         ("has_sl", not bool(mut.at[ix, "has_sl"])),
                         ("has_tp", not bool(mut.at[ix, "has_tp"])),
                         ("ell_sl", 99.0), ("ell_tp", -99.0), ("d_sl", 9e9)]:
            mut.at[ix, col] = val
        after = _predict_one(mut, ix, cohort).iloc[0]
        for k in keys:
            a, b = base[k], after[k]
            assert (pd.isna(a) and pd.isna(b)) or np.isclose(float(a), float(b)), k


def test_future_row_truncation_cannot_change_prediction():
    """Deleting every row that closes at/after the target leaves its prediction identical."""
    panel = build_history(make_panel())
    cohort = fit_cohort(panel)
    keys = ["p_sl", "p_tp", "rhat", "prior_loss", "trade_number"]
    for ix in panel.index[20:60:9]:
        t = panel.loc[ix]
        acct = panel[panel.accountId == t.accountId]
        full = predict_all(panel.loc[[ix], ALLOWED_CURRENT_COLS], acct, cohort).iloc[0]
        trunc = acct[acct.closeDateTime < t.openDateTime]
        if len(trunc) == 0:
            continue
        cut = predict_all(panel.loc[[ix], ALLOWED_CURRENT_COLS], trunc, cohort).iloc[0]
        for k in keys:
            a, b = full[k], cut[k]
            assert (pd.isna(a) and pd.isna(b)) or np.isclose(float(a), float(b)), k
