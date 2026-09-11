"""The one-look expanding walk-forward runner.

WHAT WALK-FORWARD MEANS, IN PLAIN LANGUAGE
------------------------------------------
Campaigns are scored in time order, and when scoring campaign 67 the model may
use only what existed by the end of campaign 66. Campaign 68 may additionally
use campaign 67, and so on to campaign 82. Nothing later ever reaches back to
change an earlier prediction. It is a simulation of running the rule live: on
the day campaign 67 traded, campaigns 68-82 had not happened yet.

WHAT IS FROZEN AND WHAT UPDATES
-------------------------------
FROZEN before the first holdout row is read: the rule, the size threshold, the
feature list, the estimand, the uncertainty method, the success criteria, the
market volatility cut, and every standardisation constant. There is NO global
refit at any point in the walk. Refitting would mean the rule that gets judged
on campaign 82 is not the rule that was locked, and the whole exercise would
stop being a test.

UPDATES CAUSALLY: each trader's own history. That is not refitting -- it is the
model seeing the trades that had already happened, which is exactly what it
would see in production.

A NOTE ON WHY THIS IS BELT AND BRACES FOR THE PRIMARY RULE
----------------------------------------------------------
The primary rule reads only SAME-CAMPAIGN history, so a campaign-67 prediction
could not have used campaign 82 even if the runner were careless. Restricting
the pool to campaigns <= c is therefore redundant for the primary rule -- and
kept anyway, because the breach-score prototype does use cross-campaign account
history, and because a guard that only works when you remember to need it is
not a guard.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import market as mkt
import s4loader
import seal
import strategy
from features import build_entry_features, build_history
from s4config import ALLOWED_CURRENT_COLS, N_BOOT, SEED
from validate import (account_clustered_boot, boot_pvalue, campaign_positivity,
                      cluster_boot_statistic, per_campaign, per_lot, sign_test,
                      stat_equal_weighted, theta, theta_equal_weighted, verdict)


def score_campaign(panel: pd.DataFrame, campaign: int, artifact: dict,
                   bars: pd.DataFrame | None = None) -> pd.DataFrame:
    """Score one campaign using only campaigns <= `campaign`.

    Returns the campaign's trades with the entry features, market state and the
    three candidate masks attached. The information cut is enforced here, once,
    rather than trusted to every caller.
    """
    pool = panel[panel["campaign"] <= campaign]
    if pool["campaign"].max() > campaign:
        raise AssertionError("walk-forward violation: history pool exceeds the scored campaign")
    current = panel[panel["campaign"] == campaign]
    if len(current) == 0:
        raise RuntimeError(f"WALK-FORWARD ERROR: campaign {campaign} has no trades")

    feats = build_entry_features(current[ALLOWED_CURRENT_COLS], pool)
    market_state = (mkt.attach(current, bars, vol_cut=artifact["market_vol_cut"])
                    if bars is not None else None)

    tau = artifact["size_ratio_threshold"]
    out = current.copy()
    for c in feats.columns:
        out[c] = feats[c].to_numpy()
    if market_state is not None:
        for c in market_state.columns:
            out[c] = market_state[c].to_numpy()
    out["sel_P4_GATE"] = strategy.gate_mask(feats, tau).to_numpy()
    out["sel_P4_SCORE"] = strategy.score_mask(
        feats, artifact["score_standardisation"], artifact["score_cut"]).to_numpy()
    out["sel_P4_COMBO"] = strategy.combo_mask(feats, market_state, tau).to_numpy()
    out["score_P4_SCORE"] = strategy.score_values(
        feats, artifact["score_standardisation"]).to_numpy()
    return out


def run_walk_forward(panel: pd.DataFrame, campaigns, artifact: dict,
                     bars: pd.DataFrame | None = None) -> pd.DataFrame:
    """Score `campaigns` in ascending time order, expanding the history each step."""
    campaigns = sorted(int(c) for c in campaigns)
    frames = []
    for c in campaigns:
        frames.append(score_campaign(panel, c, artifact, bars=bars))
    scored = pd.concat(frames, ignore_index=False).sort_index()
    scored["_walkforward_campaigns"] = str((campaigns[0], campaigns[-1]))
    return scored


def evaluate(scored: pd.DataFrame, candidate: str, campaigns,
             n_boot: int = N_BOOT, seed: int = SEED,
             confirmatory: bool = False) -> dict:
    """Apply the locked PRIMARY estimand and inference to one candidate's selection.

    Primary = lot-weighted per-lot reverse profit, sum(rP)/sum(amount).

    THE CAMPAIGN DENOMINATOR IS THE LIST PASSED IN, ALWAYS.
    Every campaign in `campaigns` appears in the per-campaign table, including one
    that selects zero trades, and a campaign with no selected trades counts as NOT
    POSITIVE. It is never dropped. When `confirmatory=True` the denominator and the
    required count are additionally pinned to the locked 16 and 11 by
    `verdict(official=True)`, which raises rather than adapts if they disagree.
    """
    campaigns = [int(c) for c in campaigns]
    col = f"sel_{candidate}"
    sel = scored[scored[col].astype(bool)]
    n = len(sel)
    res = dict(candidate=candidate, confirmatory=bool(confirmatory), n_selected=n,
               n_all=len(scored), coverage_all=n / len(scored) if len(scored) else np.nan,
               accounts=int(sel["accountId"].nunique()) if n else 0,
               lots=float(sel["amount"].sum()) if n else 0.0)
    # The per-campaign table spans the FULL campaign list either way, so a
    # zero-selection campaign is visible rather than absent.
    pc = per_campaign(sel, campaigns)
    pos = campaign_positivity(pc, len(campaigns))
    if n == 0:
        res.update(effect_per_lot=np.nan, ci_low=np.nan, ci_high=np.nan, p_value=np.nan,
                   equal_weighted_per_lot=np.nan, per_campaign=pc, **pos,
                   n_campaigns=len(campaigns), sign_test_p=pos["sign_test_p_on_estimable"],
                   **verdict(0, 0.0, np.nan, np.nan, pos["campaigns_positive"],
                             len(campaigns), official=confirmatory))
        return res
    th, lo, hi, boot = account_clustered_boot(sel, n_boot=n_boot, seed=seed)
    p = boot_pvalue(th, boot)
    eq, eqlo, eqhi, _ = cluster_boot_statistic(sel, stat_equal_weighted,
                                               n_boot=n_boot, seed=seed)
    res.update(effect_per_lot=th, ci_low=lo, ci_high=hi, p_value=p,
               equal_weighted_per_lot=eq, equal_weighted_ci=(eqlo, eqhi),
               per_campaign=pc, **pos, n_campaigns=len(campaigns),
               sign_test_p=pos["sign_test_p_on_estimable"],
               **verdict(n, res["coverage_all"], th, p, pos["campaigns_positive"],
                         len(campaigns), official=confirmatory))
    return res


def format_result(res: dict) -> str:
    """Human-readable result block. Zero coverage prints UNDEFINED, never zero."""
    lines = [f"--- {res['candidate']}"
             f"{'  [CONFIRMATORY]' if res['confirmatory'] else '  [exploratory/development]'}"]
    if res["n_selected"] == 0:
        lines += ["    n=0 · effect=undefined · CI=undefined · p=undefined",
                  "    status: NON-ESTIMABLE (zero coverage). This is NOT a null result:",
                  "            the effect, interval and p-value do not exist, and the rule",
                  "            is therefore unsupported rather than refuted."]
        return "\n".join(lines)
    lines += [
        f"    n={res['n_selected']:,}  coverage={100*res['coverage_all']:.2f}% of all trades"
        f"  accounts={res['accounts']}  lots={res['lots']:,.1f}",
        f"    PRIMARY lot-weighted  = {res['effect_per_lot']:+.2f}/lot   95% CI "
        f"[{res['ci_low']:+.2f}, {res['ci_high']:+.2f}]   p = {res['p_value']:.4f}",
        f"    (Stage 3 equal-weighted, comparability only) "
        f"{res['equal_weighted_per_lot']:+.2f}/lot",
        f"    campaigns positive: {res['campaigns_positive']}/"
        f"{res['n_campaigns_official']}   (required "
        f"{res.get('campaign_sign_required','-')}; estimable in "
        f"{res['campaigns_with_estimate']}, zero-selection in "
        f"{res['campaigns_zero_selection']}; sign-test p on estimable = "
        f"{res['sign_test_p_on_estimable']:.4f})",
        f"    verdict    = {res['verdict']} -- {res['meaning']}",
    ]
    return "\n".join(lines)
