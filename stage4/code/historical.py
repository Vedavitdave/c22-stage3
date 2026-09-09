"""The Campaigns 33-66 historical walk-forward — supporting evidence, not a validation.

WHAT THIS SIMULATES
-------------------
Running the rule live through 34 campaigns, deciding each campaign's threshold on
the day it opened. For campaign c the threshold is calibrated from campaigns
STRICTLY BEFORE c, from COVERAGE ALONE — never from profit, never from
`reverseProfit`, never from what any threshold would have earned. Then campaign c
is scored with that threshold and the result is pooled.

The rule FORM is fixed and is not re-derived: loss state AND size escalation. Only
the numeric threshold is recalibrated, and only from prior-campaign coverage. This
is the difference between "we tuned a rule 34 times" and "we ran one rule and let
its one free parameter track the data the way it would in production".

WHY IT IS SUPPORTING EVIDENCE AND NOT A RESULT
-----------------------------------------------
Campaigns 53-66 were opened once during Stage 3, and 33-52 were Stage 3's training
era. None of it is fresh. It shows whether the rule form behaves sanely over time;
it cannot confirm anything. The confirmatory test is campaigns 67-82, once.

THE AFTER-A-WIN COUNTERPART
---------------------------
C22 registered escalation after a prior WIN as a DO-NOT-FADE result. It is scored
here with the same machinery and reported descriptively. It is not a confirmatory
profit test and no verdict attaches to it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import artifact as art_mod
import strategy
from features import build_entry_features
from s4config import ALLOWED_CURRENT_COLS, N_BOOT, SEED
from validate import (cluster_boot_statistic, boot_pvalue, per_campaign, sign_test,
                      stat_equal_weighted, stat_lot_weighted, theta)

MIN_PRIOR_CAMPAIGNS = 3        # declared: fewer than this and coverage is too noisy


def walk_forward_calibrated(panel: pd.DataFrame, feats: pd.DataFrame,
                            min_prior_campaigns: int = MIN_PRIOR_CAMPAIGNS) -> pd.DataFrame:
    """Score every campaign with a threshold derived only from earlier campaigns.

    Returns one row per trade with the campaign's calibrated threshold, whether the
    loss-state gate fired, and whether the after-a-win counterpart fired.

    Campaigns before `min_prior_campaigns` have no usable calibration history and
    are excluded from the pooled result rather than scored with a guessed
    threshold. They are counted, not silently dropped.
    """
    campaigns = sorted(int(c) for c in panel["campaign"].unique())
    camp_of = panel["campaign"]
    out = []
    for i, c in enumerate(campaigns):
        cur = panel[panel["campaign"] == c]
        if i < min_prior_campaigns:
            out.append(pd.DataFrame({
                "campaign": cur["campaign"], "tau": np.nan, "calibration_n": 0,
                "scoreable": False, "sel_gate": False, "sel_after_win": False},
                index=cur.index))
            continue
        tau, n_prior = art_mod.calibrate_threshold_from_history(feats, camp_of, c)
        f = feats.loc[cur.index]
        gate = strategy.gate_mask(f, tau)
        after_win = ((f["size_ratio"] > tau) & (f["prior_loss"] == 0)).fillna(False)
        out.append(pd.DataFrame({
            "campaign": cur["campaign"], "tau": tau, "calibration_n": n_prior,
            "scoreable": True, "sel_gate": gate.to_numpy(),
            "sel_after_win": after_win.to_numpy()}, index=cur.index))
    return pd.concat(out).reindex(panel.index)


def _pooled(sel: pd.DataFrame, campaigns, n_boot: int, seed: int) -> dict:
    if len(sel) == 0 or sel["accountId"].nunique() < 2:
        return dict(n=len(sel), accounts=int(sel["accountId"].nunique()) if len(sel) else 0,
                    lot_weighted_per_lot=np.nan, ci_low=np.nan, ci_high=np.nan,
                    p_value=np.nan, equal_weighted_per_lot=np.nan,
                    campaigns_positive=0, n_campaigns=0, sign_test_p=np.nan,
                    per_campaign=pd.DataFrame())
    th, lo, hi, boot = cluster_boot_statistic(sel, stat_lot_weighted,
                                              n_boot=n_boot, seed=seed)
    eq, _, _, _ = cluster_boot_statistic(sel, stat_equal_weighted,
                                         n_boot=n_boot, seed=seed)
    pc = per_campaign(sel, campaigns)
    k, ncamp, sp = sign_test(pc["effect_per_lot"])
    return dict(n=len(sel), accounts=int(sel["accountId"].nunique()),
                lots=float(sel["amount"].sum()),
                lot_weighted_per_lot=th, ci_low=lo, ci_high=hi,
                p_value=boot_pvalue(th, boot), equal_weighted_per_lot=eq,
                campaigns_positive=k, n_campaigns=ncamp, sign_test_p=sp,
                per_campaign=pc)


def summarise(panel: pd.DataFrame, wf: pd.DataFrame, n_boot: int = N_BOOT,
              seed: int = SEED) -> dict:
    """Pool the walk-forward selections and the after-a-win counterpart."""
    scoreable = wf["scoreable"].fillna(False).to_numpy()
    scored_campaigns = sorted(int(c) for c in
                              panel.loc[scoreable, "campaign"].unique())
    gate = panel[wf["sel_gate"].fillna(False).to_numpy()]
    win = panel[wf["sel_after_win"].fillna(False).to_numpy()]
    n_score = int(scoreable.sum())
    return dict(
        campaigns_scored=scored_campaigns,
        campaigns_excluded_no_history=sorted(
            set(int(c) for c in panel["campaign"].unique()) - set(scored_campaigns)),
        n_scoreable_trades=n_score,
        thresholds=wf.loc[scoreable, ["campaign", "tau"]].drop_duplicates()
                     .sort_values("campaign").reset_index(drop=True),
        gate=dict(_pooled(gate, scored_campaigns, n_boot, seed),
                  coverage_all=len(gate) / n_score if n_score else np.nan),
        after_win=dict(_pooled(win, scored_campaigns, n_boot, seed),
                       coverage_all=len(win) / n_score if n_score else np.nan),
    )
