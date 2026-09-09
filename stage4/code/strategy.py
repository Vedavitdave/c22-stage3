"""The Stage 4 candidate strategies.

EXACTLY THREE candidates are considered, declared here BEFORE any of their
outcomes were computed, and the primary is fixed independently of how the other
two perform. Stage 2 lost its headline by reporting the winner of a large
unlogged search; the defence against repeating that is a small, closed, written
candidate set.

  A  P4_GATE   PRIMARY, CONFIRMATORY. The loss-state size gate C22 asked for.
                Binary, one threshold, two inputs, explainable to a risk desk in
                one sentence.
  B  P4_SCORE  Exploratory. The same behaviour as a graded score rather than a
                switch, so a desk could size its response. Adds loss-streak
                depth, which reorders trades inside the gate.
  C  P4_COMBO  Exploratory. A five-point scorecard adding challenge state and
                pre-entry market volatility. Tests whether context beyond
                sizing adds anything.

A stays primary whatever B and C show. If B or C looks better on development
data that is a finding to report, not a reason to promote it: development data
is where good-looking results come from.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CANDIDATES = ["P4_GATE", "P4_SCORE", "P4_COMBO"]
PRIMARY_CANDIDATE = "P4_GATE"


# ---------------------------------------------------------------------------
# A -- the primary rule
# ---------------------------------------------------------------------------

def gate_mask(feats: pd.DataFrame, threshold: float) -> pd.Series:
    """PRIMARY: fade when the trader escalates size after a resolved loss.

    Fires iff, within the SAME campaign:
      * the most recent trade that had already CLOSED when this one opened lost
        money  (prior_loss == 1), and
      * this ticket is more than `threshold` times the average size of the
        trader's earlier tickets in this campaign  (size_ratio > threshold).

    A row with no eligible history has size_ratio or prior_loss undefined. Such
    rows are NEVER selected and are never imputed -- "we do not know" is not
    "no". They are counted in the coverage audit instead.
    """
    m = (feats["size_ratio"] > threshold) & (feats["prior_loss"] == 1)
    return m.fillna(False)


# ---------------------------------------------------------------------------
# B -- the same behaviour as a graded score
# ---------------------------------------------------------------------------

SCORE_INPUTS = ["log_size_ratio", "prior_loss_streak"]


def fit_score_standardisation(feats: pd.DataFrame) -> dict:
    """Freeze the standardisation on development data only."""
    d = feats[feats["prior_loss"] == 1]
    ls = np.log(d["size_ratio"].where(d["size_ratio"] > 0))
    st = d["prior_loss_streak"].astype(float)
    return {
        "log_size_ratio_mean": float(ls.mean()), "log_size_ratio_sd": float(ls.std(ddof=1)),
        "streak_mean": float(st.mean()), "streak_sd": float(st.std(ddof=1)),
    }


def score_values(feats: pd.DataFrame, std: dict) -> pd.Series:
    """Continuous loss-state escalation score. Undefined outside the loss state.

    score = z(log size_ratio) + z(prior_loss_streak)
    Escalation magnitude on a log scale (doubling and halving are symmetric)
    plus how deep the losing run is. Both are entry-time quantities.
    """
    ls = np.log(feats["size_ratio"].where(feats["size_ratio"] > 0))
    z1 = (ls - std["log_size_ratio_mean"]) / std["log_size_ratio_sd"]
    z2 = (feats["prior_loss_streak"].astype(float) - std["streak_mean"]) / std["streak_sd"]
    s = z1 + z2
    return s.where(feats["prior_loss"] == 1)


def score_mask(feats: pd.DataFrame, std: dict, cut: float) -> pd.Series:
    return (score_values(feats, std) > cut).fillna(False)


def fit_score_cut(feats: pd.DataFrame, std: dict, target_coverage: float) -> float:
    """Frozen score cut giving `target_coverage` of ALL development trades."""
    s = score_values(feats, std).dropna()
    if not len(s):
        raise RuntimeError("no scoreable rows to calibrate the score cut")
    k = int(round(target_coverage * len(feats)))
    k = max(1, min(k, len(s)))
    return float(np.sort(s.to_numpy())[::-1][k - 1])


# ---------------------------------------------------------------------------
# C -- five-point scorecard
# ---------------------------------------------------------------------------

COMBO_POINTS = {
    "prior_loss": "the last resolved trade in this campaign lost",
    "size_escalation": "size above the locked escalation threshold",
    "loss_streak": "two or more consecutive resolved losses",
    "in_drawdown": "account equity at open is below the $5,000 start balance",
    "high_pre_entry_vol": "pre-entry 30-minute volatility in the frozen top quintile",
}
COMBO_MIN_POINTS = 3


def combo_points(feats: pd.DataFrame, market: pd.DataFrame | None,
                 threshold: float) -> pd.DataFrame:
    """One column per point, so every selection is explainable by its reasons."""
    pts = pd.DataFrame(index=feats.index)
    pts["prior_loss"] = (feats["prior_loss"] == 1).fillna(False).astype(int)
    pts["size_escalation"] = (feats["size_ratio"] > threshold).fillna(False).astype(int)
    pts["loss_streak"] = (feats["prior_loss_streak"] >= 2).fillna(False).astype(int)
    pts["in_drawdown"] = (feats["in_drawdown"] == 1).fillna(False).astype(int)
    if market is not None and "mkt_vol_30m_pctile" in market:
        pts["high_pre_entry_vol"] = (market["mkt_vol_30m_pctile"] == 1).fillna(False).astype(int)
    else:
        pts["high_pre_entry_vol"] = 0
    pts["total"] = pts[list(COMBO_POINTS)].sum(axis=1)
    return pts


def combo_mask(feats: pd.DataFrame, market: pd.DataFrame | None, threshold: float,
               min_points: int = COMBO_MIN_POINTS) -> pd.Series:
    """Fires on >= `min_points` points AND a resolved prior loss.

    The prior-loss requirement is kept so the candidate stays inside the
    behavioural family C22 nominated; without it the scorecard would drift into
    a different hypothesis and stop being comparable with A.
    """
    pts = combo_points(feats, market, threshold)
    return ((pts["total"] >= min_points) & (pts["prior_loss"] == 1)).fillna(False)


# ---------------------------------------------------------------------------
# coverage bookkeeping -- both denominators, always reported together
# ---------------------------------------------------------------------------

def coverage_report(mask: pd.Series, feats: pd.DataFrame) -> dict:
    """Coverage against BOTH denominators, plus the reason rows were unavailable.

    Reporting only the headline percentage hides whether a low number means
    "the rule is selective" or "most rows had no usable history".
    """
    n_all = len(feats)
    eligible = feats["history_eligible"].astype(bool)
    n_elig = int(eligible.sum())
    n_sel = int(mask.sum())
    return dict(
        n_selected=n_sel,
        n_all_trades=n_all,
        n_history_eligible=n_elig,
        coverage_all_trades=n_sel / n_all if n_all else float("nan"),
        coverage_history_eligible=n_sel / n_elig if n_elig else float("nan"),
        n_no_prior_open=int((feats["n_prior_open_campaign"] == 0).sum()),
        n_no_prior_closed=int((feats["n_prior_closed_campaign"] == 0).sum()),
        n_prior_loss_defined=int(feats["prior_loss"].notna().sum()),
        n_prior_loss_true=int((feats["prior_loss"] == 1).sum()),
    )
