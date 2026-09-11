"""The locked Stage 4 estimand, uncertainty, secondary test and verdict machinery.

WHAT CHANGED IN v1.1, AND WHY
-----------------------------
C22 ruled on 9 September 2026 that the primary business estimand is LOT-WEIGHTED:

    theta = sum(reverseProfit over selected) / sum(amount over selected)

Protocol v1.0 made the equal-trade-weighted mean primary, inherited from Stage 3.
That choice gave a 0.02-lot ticket exactly as much say as a 0.63-lot ticket, while
the small ticket's per-lot figure is roughly thirty times noisier (measured on
development data). It is the right estimand for asking "does this BEHAVIOUR carry
signal" and the wrong one for asking "what does C22's book earn". C22 asked the
second question, so the second question is now primary. The equal-weighted mean
survives as a labelled secondary comparability readout against Stage 3 and
carries no verdict.

THE HURDLE IS EXACTLY ZERO
--------------------------
`reverseProfit` is C22's reverse-side P&L already net of the master spread, C22's
execution spread and C22's commission. Break-even IS zero. The $7/lot is inside
the number: it is never subtracted again, and the additional $7/lot materiality
floor proposed in v1.0 has been removed everywhere by C22's ruling.

THE ONE PRE-REGISTERED SECONDARY TEST
-------------------------------------
Within the locked gate, does per-lot reverse profit RISE with escalation?
Weighted least-squares slope of y = reverseProfit/amount on x = log(size_ratio),
lot weights, account-clustered bootstrap, ONE-SIDED positive direction. Retained
only if the pre-registered concentration check passes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from s4config import (ALPHA, CAMPAIGN_SIGN_MIN, CAMPAIGN_SIGN_PROPORTION,
                      ECONOMIC_HURDLE_PER_LOT, ESCALATION_TIERS,
                      MIN_COVERAGE_FOR_VERDICT, N_BOOT, N_HOLDOUT_CAMPAIGNS,
                      SECONDARY_SLOPE_ALPHA, SEED)


# ---------------------------------------------------------------------------
# 1. The estimands
# ---------------------------------------------------------------------------

def per_lot(df: pd.DataFrame) -> pd.Series:
    """reverseProfit per lot. Already net of the $7/lot -- NEVER subtract it again."""
    return (df["reverseProfit"] / df["amount"]).replace([np.inf, -np.inf], np.nan)


def theta(df_sel: pd.DataFrame) -> float:
    """PRIMARY: lot-weighted per-lot reverse profit = sum(rP) / sum(amount).

    The dollars per lot C22's book actually earns on the selected trades. A big
    ticket moves it more than a small one, which is the point: this is a P&L
    number, not a behavioural average.
    """
    d = df_sel.dropna(subset=["reverseProfit", "amount"])
    tot = d["amount"].sum()
    return float(d["reverseProfit"].sum() / tot) if tot else float("nan")


def theta_equal_weighted(df_sel: pd.DataFrame) -> float:
    """SECONDARY, comparability only: the Stage 3 equal-trade-weighted mean per-lot.

    Reported so Stage 4 can be read against Stage 3's published figures. It
    carries no verdict.
    """
    v = per_lot(df_sel).dropna()
    return float(v.mean()) if len(v) else float("nan")


def stat_lot_weighted(rp: np.ndarray, am: np.ndarray) -> float:
    """PRIMARY estimand as an array statistic (for the bootstrap)."""
    tot = am.sum()
    return float(rp.sum() / tot) if tot else float("nan")


def stat_equal_weighted(rp: np.ndarray, am: np.ndarray) -> float:
    """Stage 3 comparability estimand as an array statistic."""
    return float(np.mean(rp / am))


# ---------------------------------------------------------------------------
# 2. Account-clustered uncertainty
# ---------------------------------------------------------------------------

def cluster_boot_statistic(df_sel: pd.DataFrame, fn, n_boot: int = N_BOOT,
                           seed: int = SEED, extra: dict | None = None):
    """Account-clustered bootstrap for any statistic of the selected trades.

    Accounts (people) are resampled WHOLE and their rows pooled. One trader
    generates many correlated trades, so resampling individual trades would
    understate uncertainty; the effective sample size is the number of accounts,
    not the number of trades.

    `fn(rp, am, **extra_arrays) -> float`. `extra` supplies further per-row arrays
    (the slope test needs x = log(size_ratio)), sliced with the same indices so
    every array stays row-aligned through the resample.

    Returns (point_estimate, ci_low, ci_high, boot_draws).
    """
    cols = ["reverseProfit", "amount"] + list((extra or {}).keys())
    d = df_sel.dropna(subset=[c for c in cols if c in df_sel.columns])
    if extra:
        keep = np.ones(len(df_sel), bool)
        for name, arr in extra.items():
            keep &= np.isfinite(np.asarray(arr, float))
        keep &= np.isfinite(df_sel["reverseProfit"].to_numpy(float))
        keep &= np.isfinite(df_sel["amount"].to_numpy(float))
        d = df_sel[keep]
        extra = {k: np.asarray(v, float)[keep] for k, v in extra.items()}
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
        kw = {k: v[ii] for k, v in (extra or {}).items()}
        boot[b] = fn(rp[ii], am[ii], **kw)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    kw0 = dict(extra or {})
    return float(fn(rp, am, **kw0)), float(lo), float(hi), boot


def account_clustered_boot(df_sel: pd.DataFrame, n_boot: int = N_BOOT, seed: int = SEED):
    """The primary estimand with account-clustered percentile CI."""
    return cluster_boot_statistic(df_sel, stat_lot_weighted, n_boot=n_boot, seed=seed)


def boot_pvalue(theta_hat: float, boot: np.ndarray) -> float:
    """Two-sided, null-centred bootstrap p-value (Stage 3 spec v1.9 section 8).

    Re-centre the draws on zero, then ask how often a re-centred draw lands at
    least as far from zero as the observed estimate.
        p = (1 + #{ |theta*_b - theta_hat| >= |theta_hat| }) / (B + 1)
    The +1 in both places keeps p strictly positive: with B resamples you can
    never honestly report p = 0.
    """
    if boot.size == 0 or not np.isfinite(theta_hat):
        return float("nan")
    extreme = int(np.sum(np.abs(boot - theta_hat) >= abs(theta_hat)))
    return (1 + extreme) / (boot.size + 1)


def boot_pvalue_one_sided(stat_hat: float, boot: np.ndarray) -> float:
    """One-sided (positive-direction) null-centred bootstrap p-value.

    H0: the statistic is <= 0.  H1: it is > 0.
        p = (1 + #{ beta*_b - beta_hat >= beta_hat }) / (B + 1)
    the one-sided analogue of the two-sided construction above. Used only for the
    single pre-registered secondary slope test, where C22 specified the direction
    in advance -- which is the only thing that makes a one-sided test honest.
    """
    if boot.size == 0 or not np.isfinite(stat_hat):
        return float("nan")
    extreme = int(np.sum((boot - stat_hat) >= stat_hat))
    return (1 + extreme) / (boot.size + 1)


# ---------------------------------------------------------------------------
# 3. The ONE pre-registered secondary test: does fade value rise with escalation?
# ---------------------------------------------------------------------------

def weighted_slope(rp: np.ndarray, am: np.ndarray, x: np.ndarray) -> float:
    """Weighted least-squares slope of y = rP/amount on x, with lot weights w = amount.

        xbar_w = sum(w*x)/sum(w)
        ybar_w = sum(w*y)/sum(w)
        beta   = sum(w*(x-xbar_w)*(y-ybar_w)) / sum(w*(x-xbar_w)^2)

    Note that with w = amount, ybar_w = sum(amount * rP/amount)/sum(amount)
    = sum(rP)/sum(amount) -- the weighted mean of y IS the primary estimand. The
    slope is therefore a decomposition of the same business quantity, not a
    different one measured on a different scale.

    Units: dollars per lot per unit of log(size_ratio). A slope of +40 means a
    trader escalating e-fold (about 2.7x) further is worth roughly $40/lot more
    to fade than one at the gate's edge.
    """
    y = rp / am
    w = am
    sw = w.sum()
    if sw <= 0:
        return float("nan")
    xb = float((w * x).sum() / sw)
    yb = float((w * y).sum() / sw)
    dx = x - xb
    den = float((w * dx * dx).sum())
    if den <= 0:
        return float("nan")
    return float((w * dx * (y - yb)).sum() / den)


def secondary_slope_test(df_sel: pd.DataFrame, size_ratio: pd.Series,
                         n_boot: int = N_BOOT, seed: int = SEED,
                         alpha: float = SECONDARY_SLOPE_ALPHA) -> dict:
    """The single pre-registered secondary confirmatory test.

    x = log(size_ratio), y = reverseProfit/amount, weights = amount,
    account-clustered bootstrap, ONE-SIDED positive-direction hypothesis.
    """
    x = np.log(pd.to_numeric(size_ratio, errors="coerce").where(lambda v: v > 0))
    beta, lo, hi, boot = cluster_boot_statistic(
        df_sel, weighted_slope, n_boot=n_boot, seed=seed, extra={"x": x.to_numpy(float)})
    p = boot_pvalue_one_sided(beta, boot)
    lower_95 = float(np.percentile(boot, 5)) if boot.size else float("nan")
    return dict(
        statistic="weighted least-squares slope of reverseProfit/amount on "
                  "log(size_ratio), lot weights",
        slope_per_log_unit=beta, ci_low=lo, ci_high=hi,
        one_sided_lower_95=lower_95, p_value_one_sided=p, alpha=alpha,
        n=int(df_sel.shape[0]),
        accounts=int(df_sel["accountId"].nunique()) if len(df_sel) else 0,
        supported=bool(np.isfinite(p) and p < alpha),
        direction="positive (pre-declared)",
    )


def escalation_tiers(panel: pd.DataFrame, size_ratio: pd.Series,
                     prior_loss: pd.Series, tiers=ESCALATION_TIERS,
                     n_boot: int = N_BOOT, seed: int = SEED) -> pd.DataFrame:
    """DESCRIPTIVE tier table with confidence intervals. No verdict attaches.

    C22 was explicit: the tier table receives no independent PASS/FAIL and cannot
    replace the primary result. It exists so a risk desk can see the shape of the
    relationship rather than only its slope coefficient.
    """
    sr = pd.to_numeric(size_ratio, errors="coerce")
    loss = (prior_loss == 1).fillna(False)
    rows = []
    for lo_cut, hi_cut in tiers:
        m = (loss & (sr > lo_cut) & (sr <= hi_cut)).fillna(False).to_numpy()
        sub = panel[m]
        label = f"{lo_cut}x-{hi_cut}x" if np.isfinite(hi_cut) else f">{lo_cut}x"
        if len(sub) < 2 or sub["accountId"].nunique() < 2:
            rows.append(dict(tier=label, n=len(sub), accounts=int(sub["accountId"].nunique()),
                             lot_weighted_per_lot=np.nan, ci_low=np.nan, ci_high=np.nan,
                             equal_weighted_per_lot=np.nan, note="too few accounts to estimate"))
            continue
        th, cl, ch, _ = cluster_boot_statistic(sub, stat_lot_weighted,
                                               n_boot=n_boot, seed=seed)
        rows.append(dict(tier=label, n=len(sub), accounts=int(sub["accountId"].nunique()),
                         lot_weighted_per_lot=th, ci_low=cl, ci_high=ch,
                         equal_weighted_per_lot=theta_equal_weighted(sub),
                         note="descriptive; no verdict"))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 4. Per-campaign reporting and the concentration check
# ---------------------------------------------------------------------------

def per_campaign(df_sel: pd.DataFrame, campaigns) -> pd.DataFrame:
    """Per-campaign lot-weighted effect and its contribution to the pooled result.

    `contribution` is that campaign's reverseProfit divided by the WHOLE selected
    set's lots, so the contributions sum exactly to the pooled statistic. That is
    what makes "how much of the answer came from this campaign" a well-posed
    question instead of a rhetorical one.
    """
    total_lots = df_sel["amount"].sum()
    rows = []
    for c in campaigns:
        sub = df_sel[df_sel["campaign"] == c]
        rows.append(dict(
            campaign=int(c), n=len(sub),
            accounts=int(sub["accountId"].nunique()) if len(sub) else 0,
            lots=float(sub["amount"].sum()),
            effect_per_lot=theta(sub) if len(sub) else np.nan,
            contribution_per_lot=(float(sub["reverseProfit"].sum() / total_lots)
                                  if total_lots else np.nan),
        ))
    return pd.DataFrame(rows)


def campaign_positivity(pc: pd.DataFrame, n_campaigns_official: int) -> dict:
    """Count positive campaigns against the OFFICIAL denominator.

    THE BUG THIS FIXES
    ------------------
    `sign_test` drops campaigns whose effect is NaN, which is what a campaign
    that selects zero trades produces. Feeding its returned `n` into the
    consistency rule meant a zero-selection campaign vanished from the
    denominator, and `ceil(9/14 x n)` then quietly asked for 10 of 15 instead of
    11 of 16. A campaign where the rule fired on nothing would have made the
    criterion EASIER to satisfy.

    The locked criterion is, and always was, "positive in at least 11 of the 16
    campaigns 67-82". So:

      * the denominator is fixed at `n_campaigns_official` -- 16 -- always;
      * a campaign with no selected trades counts as NOT POSITIVE. It does not
        disappear. We did not observe a positive campaign there, and "we could
        not measure it" must never be scored as "it passed";
      * `campaigns_with_estimate` is reported separately, because how many
        campaigns the rule actually fired in is worth knowing -- it just is not
        the denominator.
    """
    e = pc["effect_per_lot"]
    positive = int((e > 0).fillna(False).sum())
    with_estimate = int(e.notna().sum())
    zero_selection = int((pc["n"] == 0).sum())
    if len(pc) != n_campaigns_official:
        raise AssertionError(
            f"CAMPAIGN SCOPE ERROR: per-campaign table has {len(pc)} rows but the "
            f"official denominator is {n_campaigns_official}. Every campaign in "
            f"scope must appear, including those that select nothing.")
    k, n_est, p = sign_test(e)
    return dict(campaigns_positive=positive,
                n_campaigns_official=int(n_campaigns_official),
                campaigns_with_estimate=with_estimate,
                campaigns_zero_selection=zero_selection,
                sign_test_p_on_estimable=p,
                sign_test_n_estimable=n_est)


def sign_test(effects: pd.Series) -> tuple[int, int, float]:
    """Count positive campaigns and give the exact two-sided binomial p (diagnostic)."""
    from scipy.stats import binomtest
    e = effects.dropna()
    k, n = int((e > 0).sum()), int(len(e))
    p = float(binomtest(k, n, 0.5, alternative="two-sided").pvalue) if n else float("nan")
    return k, n, p


def concentration_check(df_sel: pd.DataFrame, campaigns, n_boot: int = N_BOOT,
                        seed: int = SEED) -> dict:
    """The check pre-registered in stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md.

    Drop the confirmatory secondary slope if EITHER
      (a) removing the three largest CONTRIBUTING campaigns takes the pooled
          lot-weighted result to zero or below; or
      (b) the pooled result is positive and the top two campaigns alone account
          for >= 50% of it.
    The positive-campaign count is REPORTED but is deliberately not a trigger.

    The rule was fixed and committed before any of these numbers existed.
    """
    pc = per_campaign(df_sel, campaigns)
    pooled, lo, hi, _ = cluster_boot_statistic(df_sel, stat_lot_weighted,
                                               n_boot=n_boot, seed=seed)
    ranked = pc.dropna(subset=["contribution_per_lot"]).sort_values(
        "contribution_per_lot", ascending=False)
    top3 = [int(c) for c in ranked["campaign"].head(3)]
    top2 = top3[:2]
    kept = df_sel[~df_sel["campaign"].isin(top3)]
    if len(kept) and kept["accountId"].nunique() >= 2:
        p3, p3lo, p3hi, _ = cluster_boot_statistic(kept, stat_lot_weighted,
                                                   n_boot=n_boot, seed=seed)
    else:
        p3, p3lo, p3hi = theta(kept) if len(kept) else np.nan, np.nan, np.nan

    top2_contrib = float(ranked["contribution_per_lot"].head(2).sum())
    share_top2 = (top2_contrib / pooled) if (np.isfinite(pooled) and pooled > 0) else np.nan
    k_pos, n_camp, sign_p = sign_test(pc["effect_per_lot"])

    trigger_a = bool(np.isfinite(p3) and p3 <= 0)
    trigger_b = bool(np.isfinite(share_top2) and share_top2 >= 0.50)
    drop = trigger_a or trigger_b
    return dict(
        pooled_per_lot=pooled, pooled_ci=(lo, hi),
        n=len(df_sel), accounts=int(df_sel["accountId"].nunique()),
        campaigns_with_trades=n_camp, campaigns_positive=k_pos, sign_test_p=sign_p,
        top3_campaigns=top3, top2_campaigns=top2,
        top2_contribution_per_lot=top2_contrib, share_top2=share_top2,
        drop3_per_lot=p3, drop3_ci=(p3lo, p3hi),
        trigger_a_disappearance=trigger_a, trigger_b_concentration=trigger_b,
        decision="DROP the confirmatory secondary slope" if drop
                 else "RETAIN the confirmatory secondary slope",
        drop=drop, per_campaign=pc,
    )


# ---------------------------------------------------------------------------
# 5. The verdict table
# ---------------------------------------------------------------------------

VERDICT_MEANINGS = {
    "PASS": "significant, positive, and consistent across campaigns",
    "INCONSISTENT": "significant and positive, but not campaign-robust",
    "SIGNIFICANT-NEGATIVE": "significantly NEGATIVE: fading these trades loses money. "
                            "An actionable finding in its own right -- do not fade.",
    "PARTIAL": "positive and consistent but not statistically significant (underpowered)",
    "INDETERMINATE": "positive point estimate, neither significant nor consistent",
    "FAIL": "no positive effect at this design's power",
    "NON-ESTIMABLE": "zero coverage: effect, CI and p are UNDEFINED -- not zero, not null",
    "UNDERPOWERED-BY-COVERAGE": "coverage fell below the declared minimum; no verdict is issued",
}


def verdict(n_selected: int, coverage: float, theta_hat: float, p_value: float,
            campaigns_positive: int, n_campaigns: int,
            hurdle: float = ECONOMIC_HURDLE_PER_LOT,
            alpha: float = ALPHA, sign_min: int | None = None,
            min_coverage: float = MIN_COVERAGE_FOR_VERDICT,
            official: bool = False) -> dict:
    """Apply the pre-declared Stage 4 v1.1 verdict table.

    Axes:
      S  significant   -- two-sided bootstrap p < alpha
      E  above hurdle  -- theta_hat > 0. The hurdle is EXACTLY ZERO: reverseProfit
                          already nets C22's spreads and commission, and v1.0's
                          extra $7/lot floor was removed by C22's ruling.
      C  consistent    -- positive in at least the declared share of campaigns

    Zero coverage NEVER becomes a FAIL. Stage 3 established this contract: a
    selector that fires on nothing has an UNDEFINED effect, not a zero one, and
    calling that a failure would misreport "we could not test it" as "we tested
    it and it does not work".
    """
    if official:
        # The one-look run. The denominator and the required count are the LOCKED
        # values, taken from configuration rather than derived from whatever the
        # data happened to produce. A derived requirement is a requirement that
        # can move, and this one must not.
        if n_campaigns != N_HOLDOUT_CAMPAIGNS:
            raise AssertionError(
                f"OFFICIAL VERDICT SCOPE ERROR: denominator is {n_campaigns}, "
                f"must be exactly {N_HOLDOUT_CAMPAIGNS} (campaigns 67-82).")
        if sign_min is not None and sign_min != CAMPAIGN_SIGN_MIN:
            raise AssertionError(
                f"OFFICIAL VERDICT SCOPE ERROR: sign_min is {sign_min}, must be "
                f"exactly {CAMPAIGN_SIGN_MIN}.")
        sign_min = CAMPAIGN_SIGN_MIN
    elif sign_min is None:
        sign_min = int(np.ceil(CAMPAIGN_SIGN_PROPORTION * n_campaigns))
    if n_selected == 0:
        return dict(verdict="NON-ESTIMABLE", significant=None, above_hurdle=None,
                    consistent=None, meaning=VERDICT_MEANINGS["NON-ESTIMABLE"])
    if coverage < min_coverage:
        return dict(verdict="UNDERPOWERED-BY-COVERAGE", significant=None,
                    above_hurdle=None, consistent=None,
                    meaning=VERDICT_MEANINGS["UNDERPOWERED-BY-COVERAGE"])

    S = bool(np.isfinite(p_value) and p_value < alpha)
    E = bool(np.isfinite(theta_hat) and theta_hat > hurdle)
    C = bool(campaigns_positive >= sign_min)

    if S and E and C:
        v = "PASS"
    elif S and E and not C:
        v = "INCONSISTENT"
    elif S and not E:
        v = "SIGNIFICANT-NEGATIVE"
    elif not S and E and C:
        v = "PARTIAL"
    elif not S and E and not C:
        v = "INDETERMINATE"
    else:
        v = "FAIL"
    return dict(verdict=v, significant=S, above_hurdle=E, consistent=C,
                campaign_sign_required=int(sign_min),
                campaign_denominator=int(n_campaigns),
                official=bool(official), hurdle=hurdle,
                meaning=VERDICT_MEANINGS[v])
