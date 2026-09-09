"""Wave 3 -- M5 PLAN QUALITY: order geometry as an unconditional marker.

MECHANISM
A stop and a target together encode the trader's implicit probability estimate.
Risking 3 to make 1 requires winning >75% of the time merely to break even.
Placing such an order reveals miscalibration -- or the absence of a plan -- at the
moment of entry. Unlike an emotional state, this property does not change with
circumstance, which is why W5 found no interaction: the effect is a MAIN effect.

WHY THIS MATTERS OPERATIONALLY
These features read only the order ticket. They need no history, so they are defined
on the 17.6% of trades that have no prior trade in the challenge -- exactly the
population that every state-conditional feature must leave as NaN.
"""

from __future__ import annotations
import numpy as np, pandas as pd

GROUP = ["accountId", "campaign"]


def add_wave3(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    has_sl = d["slPrice"].notna()
    has_tp = d["tpPrice"].notna()

    # --- plan completeness: which halves of a plan did the trader specify? ---
    d["no_plan"] = (~has_sl & ~has_tp).astype(int)  # neither
    d["sl_only"] = (has_sl & ~has_tp).astype(int)  # protection, no objective
    d["tp_only"] = (~has_sl & has_tp).astype(int)  # objective, no protection
    d["full_plan"] = (has_sl & has_tp).astype(int)

    # --- plan geometry (defined only where both legs exist) ---
    # rr_ratio = reward distance / risk distance. <1 means risking more than the target.
    d["rr_extreme"] = np.where(
        d["rr_ratio"].notna(), (d["rr_ratio"] < 0.5).astype(float), np.nan
    )

    # --- risk taken as a share of the account, at order time ---
    d["risk_pct_equity"] = np.where(has_sl, d["risk_usd"] / d["equity_at_open"], np.nan)
    d["risk_gt_1pct"] = np.where(has_sl, (d["risk_pct_equity"] >= 0.01).astype(float), np.nan)

    # --- stop placement vs the trader's OWN norm (Layer 4 on a structural marker) ---
    prior_sl_med = d.groupby(GROUP)["sl_dist"].transform(
        lambda s: s.shift().expanding().median()
    )
    d["sl_dist_vs_own"] = d["sl_dist"] / prior_sl_med
    d["sl_widened"] = np.where(
        d["sl_dist_vs_own"].notna(), (d["sl_dist_vs_own"] >= 1.5).astype(float), np.nan
    )

    # --- round-number targets: heuristic rather than analytical planning ---
    tp = d["tpPrice"]
    d["tp_round"] = np.where(has_tp, ((tp % 10).abs() < 0.51).astype(float), np.nan)
    return d
