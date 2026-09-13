#!/usr/bin/env python3
"""Person-history features from STRICTLY EARLIER campaigns. Campaigns 33-66 only.

Every value here answers "what did THIS PERSON do before this campaign started", which is a
question that only became askable once C22 confirmed that a normalized email identifies the
same individual across campaigns.

THE TEMPORAL RULE, ENFORCED RATHER THAN DESCRIBED
-------------------------------------------------
`build(base, campaign)` is handed only the rows of campaigns strictly below `campaign`, and
it asserts it. It cannot see the campaign it is building features for, so there is no path by
which a later campaign could reach an earlier prediction -- the data is not in the function.

WITHIN AN EARLIER CAMPAIGN
--------------------------
Everything summarised is a COMPLETED trade in a campaign that has already finished, so
close-time fields are legitimate history. Nothing here is a current-trade field.

IDENTITY IS A KEY, NOT A FEATURE
--------------------------------
`person_id` groups; it never reaches the returned frame as a value.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PH_FEATURES = ["ph_n_prior_campaigns", "ph_breach_rate", "ph_max_drawdown_used",
               "ph_lot_dev", "ph_escalation_dev", "ph_available"]
MIN_PRIOR_CLOSED = 3        # declared in the protocol: a personal norm needs >= 3 trades


def person_profiles(prior: pd.DataFrame, campaign: int) -> pd.DataFrame:
    """One row per person, summarising campaigns strictly earlier than `campaign`."""
    if len(prior) and int(prior["campaign"].max()) >= campaign:
        raise AssertionError(
            f"TEMPORAL VIOLATION: person history for campaign {campaign} was handed rows from "
            f"campaign {int(prior['campaign'].max())}. Person history may use strictly earlier "
            f"campaigns only.")
    p = prior[prior["person_matched"]]
    if not len(p):
        return pd.DataFrame(columns=["n_prior_campaigns", "breach_rate", "max_drawdown_used",
                                     "median_lot", "escalation_rate", "n_closed"])
    blocks = p.groupby(["person_id", "campaign"]).agg(
        breached=("breach_proxy", "max"),
        max_dd=("drawdown_used_frac", "max"),
        n_rows=("amount", "size"))
    esc = p.groupby(["person_id", "campaign"])["b_escalate_after_loss"].mean()
    blocks["esc"] = esc
    prof = blocks.groupby("person_id").agg(
        n_prior_campaigns=("breached", "size"),
        breach_rate=("breached", "mean"),
        max_drawdown_used=("max_dd", "max"),
        escalation_rate=("esc", "mean"))
    prof["median_lot"] = p.groupby("person_id")["amount"].median()
    prof["n_closed"] = p.groupby("person_id")["amount"].size()
    return prof


def attach(current: pd.DataFrame, prof: pd.DataFrame) -> pd.DataFrame:
    """Person-history features for the rows of ONE campaign.

    `ph_available` is 1 only for a person with a usable prior record; everything else is left
    NaN for the caller to impute from the TRAINING window, so an imputed value is visibly
    imputed rather than silently typical.
    """
    out = pd.DataFrame(index=current.index, columns=PH_FEATURES, dtype=float)
    if not len(prof):
        out["ph_available"] = 0.0
        return out
    pid = current["person_id"].to_numpy()
    matched = current["person_matched"].to_numpy()
    usable = prof.index[prof["n_closed"] >= MIN_PRIOR_CLOSED]
    has = np.array([m and (p in prof.index) and (p in usable)
                    for m, p in zip(matched, pid)])
    out["ph_available"] = has.astype(float)
    if not has.any():
        return out
    sub = prof.reindex(pd.Index(pid[has]))
    out.loc[has, "ph_n_prior_campaigns"] = sub["n_prior_campaigns"].to_numpy()
    out.loc[has, "ph_breach_rate"] = sub["breach_rate"].to_numpy()
    out.loc[has, "ph_max_drawdown_used"] = sub["max_drawdown_used"].to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        cur_lot = current.loc[has, "prior_lot_mean"].to_numpy(float)
        med = sub["median_lot"].to_numpy(float)
        out.loc[has, "ph_lot_dev"] = np.where((cur_lot > 0) & (med > 0),
                                              np.log(cur_lot / med), np.nan)
    out.loc[has, "ph_escalation_dev"] = (
        current.loc[has, "b_escalate_after_loss"].to_numpy(float) - sub["escalation_rate"].to_numpy())
    return out


def eligible(current: pd.DataFrame, ph: pd.DataFrame) -> np.ndarray:
    """Protocol §1: confirmed person, seen strictly earlier with >= 3 closed trades, and not
    abstaining (at least one closed same-campaign prior trade)."""
    return ((ph["ph_available"].to_numpy() == 1.0)
            & (current["n_prior_closed_campaign"].to_numpy() > 0))
