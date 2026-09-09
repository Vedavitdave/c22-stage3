"""The locked Stage 4 estimand, uncertainty, and verdict machinery.

Inherited unchanged from Stage 3 spec v1.9 section 8, because that protocol is
what C22 called the template to copy. The only deliberate changes are recorded
in the Stage 4 protocol: the confirmatory family is size ONE (so Holm at family
size 1 is identical to an uncorrected alpha), the campaign-consistency
requirement is restated for 16 campaigns, and the economic anchor is the Stage 4
materiality floor rather than Stage 3's $26 X1-attenuation anchor.

ESTIMAND, IN PLAIN LANGUAGE
--------------------------
For the set of trades the rule selects, take each trade's fade profit per lot
(`reverseProfit / amount`) and average them with EQUAL weight. Equal weighting
is deliberate: a size-weighted average would let a handful of huge tickets
decide the answer, and the rule already selects unusually large tickets.

`reverseProfit` is C22's own reverse-side P&L and is ALREADY net of the master
spread, C22's execution spread and C22's commission (C22 glossary). The
break-even hurdle is therefore EXACTLY ZERO. The $7/lot cost is inside the
number and must never be subtracted a second time.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from s4config import (ALPHA, CAMPAIGN_SIGN_MIN, CAMPAIGN_SIGN_PROPORTION,
                      MATERIALITY_FLOOR_PER_LOT, MIN_COVERAGE_FOR_VERDICT, N_BOOT, SEED)


def per_lot(df: pd.DataFrame) -> pd.Series:
    """reverseProfit per lot. Already net of the $7/lot -- NEVER subtract it again."""
    return (df["reverseProfit"] / df["amount"]).replace([np.inf, -np.inf], np.nan)


def theta(df_sel: pd.DataFrame) -> float:
    """The locked estimand: equal-weighted mean of per-trade reverseProfit/amount."""
    v = per_lot(df_sel).dropna()
    return float(v.mean()) if len(v) else float("nan")


def account_clustered_boot(df_sel: pd.DataFrame, n_boot: int = N_BOOT, seed: int = SEED):
    """Percentile bootstrap clustered by ACCOUNT (whole accounts are resampled).

    Trades from one account are not independent -- one trader's habits generate
    many rows -- so resampling individual trades would understate uncertainty.
    Resampling accounts keeps each trader's whole block together.

    Returns (theta_hat, ci_low, ci_high, boot_draws).
    """
    d = df_sel.assign(_pl=per_lot(df_sel)).dropna(subset=["_pl"])
    if d["accountId"].nunique() < 2:
        return float("nan"), float("nan"), float("nan"), np.array([])
    groups = [g["_pl"].to_numpy() for _, g in d.groupby("accountId", sort=True)]
    rng = np.random.default_rng(seed)
    A = len(groups)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, A, A)
        boot[b] = np.concatenate([groups[j] for j in pick]).mean()
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(d["_pl"].mean()), float(lo), float(hi), boot


def boot_pvalue(theta_hat: float, boot: np.ndarray) -> float:
    """Two-sided, null-centred bootstrap p-value (Stage 3 spec v1.9 section 8).

    Re-centre the bootstrap draws on zero, then ask how often a re-centred draw
    is at least as far from zero as the observed estimate.
        p = (1 + #{ |theta*_b - theta_hat| >= |theta_hat| }) / (B + 1)
    The +1 in both places keeps p strictly positive: with B resamples you can
    never honestly report p = 0.
    """
    if boot.size == 0 or not np.isfinite(theta_hat):
        return float("nan")
    extreme = int(np.sum(np.abs(boot - theta_hat) >= abs(theta_hat)))
    return (1 + extreme) / (boot.size + 1)


def per_campaign(df_sel: pd.DataFrame, campaigns) -> pd.DataFrame:
    rows = []
    for c in campaigns:
        sub = df_sel[df_sel["campaign"] == c]
        rows.append(dict(campaign=int(c), n=len(sub),
                         accounts=sub["accountId"].nunique() if len(sub) else 0,
                         effect_per_lot=theta(sub) if len(sub) else np.nan))
    return pd.DataFrame(rows)


def sign_test(effects: pd.Series) -> tuple[int, int, float]:
    """Count positive campaigns and give the exact two-sided binomial p (diagnostic)."""
    from scipy.stats import binomtest
    e = effects.dropna()
    k, n = int((e > 0).sum()), int(len(e))
    p = float(binomtest(k, n, 0.5, alternative="two-sided").pvalue) if n else float("nan")
    return k, n, p


VERDICT_MEANINGS = {
    "PASS": "significant, materially sized, and consistent across campaigns",
    "INCONSISTENT": "significant and material, but not campaign-robust",
    "SIGNIFICANT-BUT-IMMATERIAL": "detectable but below the declared materiality floor",
    "PARTIAL": "sizeable and consistent but not statistically significant (underpowered)",
    "INDETERMINATE": "sizeable point estimate, neither significant nor consistent",
    "FAIL": "null and below the materiality floor",
    "NON-ESTIMABLE": "zero coverage: effect, CI and p are UNDEFINED -- not zero, not null",
    "UNDERPOWERED-BY-COVERAGE": "coverage fell below the declared minimum; no verdict is issued",
}


def verdict(n_selected: int, coverage: float, theta_hat: float, p_value: float,
            campaigns_positive: int, n_campaigns: int,
            floor: float = MATERIALITY_FLOOR_PER_LOT,
            alpha: float = ALPHA, sign_min: int | None = None,
            min_coverage: float = MIN_COVERAGE_FOR_VERDICT) -> dict:
    """Apply the pre-declared Stage 4 verdict table.

    Zero coverage NEVER becomes a FAIL. Stage 3 established this contract: a
    selector that fires on nothing has an UNDEFINED effect, not a zero one, and
    calling that a failure would misreport "we could not test it" as "we tested
    it and it does not work".
    """
    # The campaign-consistency requirement is a PROPORTION, so it means the same
    # thing on the 16-campaign holdout (11) as on the 34-campaign development era
    # (22). A fixed count would be trivially satisfied on the longer era.
    if sign_min is None:
        sign_min = int(np.ceil(CAMPAIGN_SIGN_PROPORTION * n_campaigns))
    if n_selected == 0:
        return dict(verdict="NON-ESTIMABLE", significant=None, material=None,
                    consistent=None, meaning=VERDICT_MEANINGS["NON-ESTIMABLE"])
    if coverage < min_coverage:
        return dict(verdict="UNDERPOWERED-BY-COVERAGE", significant=None, material=None,
                    consistent=None, meaning=VERDICT_MEANINGS["UNDERPOWERED-BY-COVERAGE"])

    S = bool(np.isfinite(p_value) and p_value < alpha)     # statistically significant
    M = bool(np.isfinite(theta_hat) and theta_hat >= floor)  # materially sized
    C = bool(campaigns_positive >= sign_min)                # campaign-consistent

    if S and M and C:
        v = "PASS"
    elif S and M and not C:
        v = "INCONSISTENT"
    elif S and not M:
        v = "SIGNIFICANT-BUT-IMMATERIAL"
    elif not S and M and C:
        v = "PARTIAL"
    elif not S and M and not C:
        v = "INDETERMINATE"
    else:
        v = "FAIL"
    return dict(verdict=v, significant=S, material=M, consistent=C,
                campaign_sign_required=int(sign_min), meaning=VERDICT_MEANINGS[v])


# ---------------------------------------------------------------------------
# Pre-declared SECONDARY readouts.
#
# These are declared before the seal is opened and reported alongside the
# primary. None of them can change the primary verdict: swapping in whichever
# secondary looks best after seeing the holdout would be the same error that
# produced the original Stage 2 headline.
# ---------------------------------------------------------------------------

def aggregate_per_lot(df_sel: pd.DataFrame) -> float:
    """SECONDARY: sum(reverseProfit) / sum(amount) -- the dollars C22 actually earns.

    The primary estimand weights every trade equally, which is the right choice
    for testing whether a BEHAVIOUR carries signal. It is the wrong choice for
    sizing a book: a 0.02-lot ticket and a 0.63-lot ticket count the same, even
    though the small one's per-lot figure is roughly thirty times noisier
    (measured on development data). This aggregate is what the desk's P&L would
    look like, and it is materially better powered for that reason.
    """
    d = df_sel.dropna(subset=["reverseProfit", "amount"])
    tot = d["amount"].sum()
    return float(d["reverseProfit"].sum() / tot) if tot else float("nan")


def winsorised_theta(df_sel: pd.DataFrame, lo_cut: float, hi_cut: float) -> float:
    """SECONDARY: the primary estimand with per-lot values clipped at FROZEN cuts.

    Answers one question: is the headline being decided by a handful of extreme
    tickets? The cuts are the 1st and 99th percentiles of the DEVELOPMENT
    selected distribution and are frozen in the model artifact, so they carry no
    holdout information.
    """
    v = per_lot(df_sel).dropna()
    return float(v.clip(lo_cut, hi_cut).mean()) if len(v) else float("nan")


def cluster_boot_statistic(df_sel: pd.DataFrame, fn, n_boot: int = N_BOOT,
                           seed: int = SEED):
    """Account-clustered bootstrap for any statistic of (reverseProfit, amount).

    `fn(reverse_profit_array, amount_array) -> float`. Accounts are resampled
    whole and their rows pooled, exactly as in `account_clustered_boot`; working
    on index arrays rather than reassembling DataFrames keeps 2,000 resamples to
    a couple of seconds instead of several minutes.
    """
    d = df_sel.dropna(subset=["reverseProfit", "amount"])
    if d["accountId"].nunique() < 2:
        return float("nan"), float("nan"), float("nan"), np.array([])
    codes, uniq = pd.factorize(d["accountId"].to_numpy())
    idx_by_account = [np.where(codes == a)[0] for a in range(len(uniq))]
    rp = d["reverseProfit"].to_numpy(float)
    am = d["amount"].to_numpy(float)
    rng = np.random.default_rng(seed)
    A = len(idx_by_account)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, A, A)
        ii = np.concatenate([idx_by_account[j] for j in pick])
        boot[b] = fn(rp[ii], am[ii])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(fn(rp, am)), float(lo), float(hi), boot


def stat_mean_per_lot(rp: np.ndarray, am: np.ndarray) -> float:
    """PRIMARY estimand as an array statistic."""
    return float(np.mean(rp / am))


def stat_aggregate_per_lot(rp: np.ndarray, am: np.ndarray) -> float:
    """SECONDARY: the desk's actual dollars per lot."""
    return float(rp.sum() / am.sum())


def make_stat_winsorised(lo_cut: float, hi_cut: float):
    """SECONDARY: primary estimand clipped at the frozen development cuts."""
    def _f(rp: np.ndarray, am: np.ndarray) -> float:
        return float(np.mean(np.clip(rp / am, lo_cut, hi_cut)))
    return _f


def dose_response(panel: pd.DataFrame, feats: pd.DataFrame, edges) -> pd.DataFrame:
    """SECONDARY: fade value by escalation band, inside the loss state.

    The primary rule is a switch: above the threshold, fade. This asks the more
    informative question -- does the fade value RISE with how far the trader
    escalated? A rule that only works far above its own threshold is a different
    finding from a rule that works at the threshold, and C22 needs to know which
    one it has. Bands come from the pre-declared threshold grid, so no new
    cut-point is invented after seeing anything.
    """
    rows = []
    sr = feats["size_ratio"]
    loss = feats["prior_loss"] == 1
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (loss & (sr > lo) & (sr <= hi)).fillna(False)
        sub = panel[m.to_numpy()]
        rows.append(dict(band=f"({lo}, {hi}]", n=len(sub),
                         accounts=int(sub["accountId"].nunique()) if len(sub) else 0,
                         effect_per_lot=theta(sub) if len(sub) else np.nan,
                         aggregate_per_lot=aggregate_per_lot(sub) if len(sub) else np.nan))
    m = (loss & (sr > edges[-1])).fillna(False)
    sub = panel[m.to_numpy()]
    rows.append(dict(band=f"> {edges[-1]}", n=len(sub),
                     accounts=int(sub["accountId"].nunique()) if len(sub) else 0,
                     effect_per_lot=theta(sub) if len(sub) else np.nan,
                     aggregate_per_lot=aggregate_per_lot(sub) if len(sub) else np.nan))
    return pd.DataFrame(rows)
