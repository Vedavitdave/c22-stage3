"""Pre-holdout power analysis: how big an edge could this design actually see?

WHY THIS RUNS BEFORE THE HOLDOUT IS OPENED
------------------------------------------
Stage 3's primary test selected 2.3% of trades and could only have detected an
edge of about $229 per lot. The effect it was looking for was around $36 per
lot. The test was incapable of finding what it was designed to find, and that
was discovered AFTERWARDS. C22's Stage 3 feedback asks for this number in
advance, and for an inadequate number to trigger a redesign rather than a
footnote.

MDE = MINIMUM DETECTABLE EFFECT, in plain language
--------------------------------------------------
The smallest true edge (in dollars per lot) that this design would detect at
least 80% of the time, at a 5% two-sided significance level. If the MDE is $229
and the real edge is $36, the test will usually miss it and report "no effect"
regardless of whether an effect exists.

    MDE = (z(1 - alpha/2) + z(power)) * SE(theta)

The standard error is CLUSTERED BY ACCOUNT: one trader generates many correlated
trades, so the effective sample size is the number of ACCOUNTS, not the number
of trades. This is why coverage alone does not fix power -- selecting more
trades from the same few accounts buys much less than it looks like it does.

TWO SE ESTIMATES, BOTH REPORTED
-------------------------------
  method_A  the Stage 3 method: SD of account-level mean per-lot, divided by
            sqrt(number of accounts). Reported ONLY so the Stage 4 figure can be
            read against Stage 3's published $229.11/lot. It is the standard
            error of a DIFFERENT (account-equal-weighted) estimator and is not
            the number to act on.
  method_B  the standard error of the account-clustered bootstrap actually used
            for inference on the PRIMARY LOT-WEIGHTED estimand. This is the one
            that matches the procedure that will produce the real p-value, and
            the one quoted as the projected MDE.

  Since v1.1 the primary estimand is lot-weighted, so method_B bootstraps
  sum(rP)/sum(amount). The equal-weighted MDE is also reported, labelled, for
  continuity with protocol v1.0.

NO HOLDOUT OUTCOME ENTERS ANY OF THIS. Variance comes from campaigns 33-66;
the projected holdout account and trade counts come from 16-campaign windows
inside 33-66, never from campaigns 67-82.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from s4config import N_BOOT, SEED
from validate import (account_clustered_boot, cluster_boot_statistic, per_lot,
                      stat_equal_weighted, stat_lot_weighted)


def account_level_sd(df_sel: pd.DataFrame) -> tuple[float, int]:
    """SD across accounts of each account's mean per-lot outcome, and the count."""
    d = df_sel.assign(_pl=per_lot(df_sel)).dropna(subset=["_pl"])
    means = d.groupby("accountId")["_pl"].mean()
    if len(means) < 2:
        return float("nan"), int(len(means))
    return float(means.std(ddof=1)), int(len(means))


def window_scan(panel: pd.DataFrame, selected_mask: np.ndarray, window: int = 16,
                n_boot: int = N_BOOT, seed: int = SEED) -> pd.DataFrame:
    """Measure the rule inside every `window`-campaign slice of the development era.

    WHY WINDOWS AND NOT THE POOLED ERA
    ----------------------------------
    The holdout is exactly 16 consecutive campaigns. An account that trades in
    all 34 development campaigns contributes twice as many trades to a pooled
    34-campaign average as it will to the 16-campaign holdout, which shrinks its
    account-level mean toward the middle and makes the between-account spread
    look smaller than it will actually be. Estimating the spread inside
    16-campaign windows removes that mismatch, so the projected standard error
    is like-for-like with the test that will actually be run.

    Returns one row per window: selected trades, distinct accounts, the
    account-level SD, and the account-clustered bootstrap SE.
    """
    sel = panel[selected_mask]
    lo, hi = int(panel["campaign"].min()), int(panel["campaign"].max())
    rows = []
    for start in range(lo, hi - window + 2):
        w = sel[(sel["campaign"] >= start) & (sel["campaign"] < start + window)]
        sd, n_acc = account_level_sd(w)
        th, cl, ch, boot = account_clustered_boot(w, n_boot=n_boot, seed=seed)
        _, _, _, boot_eq = cluster_boot_statistic(w, stat_equal_weighted,
                                                  n_boot=n_boot, seed=seed)
        rows.append(dict(start=start, end=start + window - 1, n=len(w), accounts=n_acc,
                         lots=float(w["amount"].sum()), sd_account=sd,
                         se_boot=float(np.std(boot, ddof=1)) if boot.size else np.nan,
                         se_boot_equal_weighted=(float(np.std(boot_eq, ddof=1))
                                                 if boot_eq.size else np.nan),
                         effect=th))
    return pd.DataFrame(rows)


def project_holdout_scale(panel: pd.DataFrame, selected_mask: np.ndarray,
                          window: int = 16, n_boot: int = N_BOOT,
                          seed: int = SEED) -> dict:
    """Project holdout scale and variance from 16-campaign windows. Never touches 67-82."""
    w = window_scan(panel, selected_mask, window=window, n_boot=n_boot, seed=seed)
    def med(col):
        return float(np.nanmedian(w[col])), float(np.nanmin(w[col])), float(np.nanmax(w[col]))
    t_med, t_lo, t_hi = med("n")
    a_med, a_lo, a_hi = med("accounts")
    s_med, s_lo, s_hi = med("sd_account")
    e_med, e_lo, e_hi = med("se_boot")
    q_med, _, _ = med("se_boot_equal_weighted")
    return dict(
        windows=len(w),
        trades_median=int(t_med), trades_min=int(t_lo), trades_max=int(t_hi),
        accounts_median=int(a_med), accounts_min=int(a_lo), accounts_max=int(a_hi),
        sd_account_median=s_med, sd_account_min=s_lo, sd_account_max=s_hi,
        se_boot_median=e_med, se_boot_min=e_lo, se_boot_max=e_hi,
        se_boot_equal_weighted_median=q_med,
        window_table=w,
    )


def mde(sd_or_se: float, n_accounts: int, alpha: float = 0.05,
        power: float = 0.80) -> float:
    """Minimum detectable per-lot effect at the given power."""
    if not np.isfinite(sd_or_se) or n_accounts < 2:
        return float("nan")
    return float((norm.ppf(1 - alpha / 2) + norm.ppf(power)) * sd_or_se / np.sqrt(n_accounts))


def achieved_power(true_effect: float, se: float, alpha: float = 0.05) -> float:
    """Probability of detecting `true_effect` at two-sided `alpha`, given `se`."""
    if not np.isfinite(se) or se <= 0:
        return float("nan")
    z = norm.ppf(1 - alpha / 2)
    return float(norm.cdf(abs(true_effect) / se - z) + norm.cdf(-abs(true_effect) / se - z))


def mde_row(label: str, panel: pd.DataFrame, selected_mask: np.ndarray,
            window: int = 16, alpha: float = 0.05, power_target: float = 0.80,
            hypothesised_effect: float = 35.83,
            n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """One row of the pre-holdout power table for one selection rule.

    method_A  Stage 3's method, so the figure is directly comparable with Stage
              3's $229.11/lot: (z + z) * SD_account / sqrt(accounts).
    method_B  the standard error of the account-clustered bootstrap that will
              actually produce the p-value: (z + z) * SE_boot.
    Both use the median 16-campaign development window, which is the structural
    match for the 16-campaign holdout.
    """
    sc = project_holdout_scale(panel, selected_mask, window=window,
                               n_boot=n_boot, seed=seed)
    A = sc["accounts_median"]
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power_target)
    mde_A = mde(sc["sd_account_median"], A, alpha, power_target)
    se_B = sc["se_boot_median"]          # PRIMARY: lot-weighted bootstrap SE
    mde_B = float(z * se_B) if np.isfinite(se_B) else float("nan")

    n_sel = int(selected_mask.sum())
    return dict(
        label=label,
        dev_n_selected=n_sel,
        dev_coverage_all=n_sel / len(panel),
        dev_accounts=int(panel.loc[selected_mask, "accountId"].nunique()),
        proj_holdout_trades=sc["trades_median"],
        proj_holdout_trades_range=(sc["trades_min"], sc["trades_max"]),
        proj_holdout_accounts=A,
        proj_holdout_accounts_range=(sc["accounts_min"], sc["accounts_max"]),
        sd_account_per_lot=sc["sd_account_median"],
        sd_account_range=(sc["sd_account_min"], sc["sd_account_max"]),
        se_projected=se_B,
        se_projected_range=(sc["se_boot_min"], sc["se_boot_max"]),
        mde_per_lot_80pct_methodA=mde_A,
        mde_per_lot_80pct_methodB=mde_B,
        mde_per_lot_80pct_equal_weighted=float(z * sc["se_boot_equal_weighted_median"])
        if np.isfinite(sc["se_boot_equal_weighted_median"]) else float("nan"),
        power_at_hypothesised_A=achieved_power(hypothesised_effect,
                                               sc["sd_account_median"] / np.sqrt(A), alpha),
        power_at_hypothesised_B=achieved_power(hypothesised_effect, se_B, alpha),
        hypothesised_effect=hypothesised_effect,
    )


# ---------------------------------------------------------------------------
# Projection using C22's supplied sealed counts (non-outcome metadata only)
# ---------------------------------------------------------------------------

def window_selection_rates(panel: pd.DataFrame, selected_mask: np.ndarray,
                           window: int = 16, n_boot: int = N_BOOT,
                           seed: int = SEED) -> pd.DataFrame:
    """Per development window: how much of the era the rule selects, and of whom.

    Both RATES come from campaigns 33-66. They are the only things carried over
    to the holdout; the holdout contributes nothing but its row and account
    counts, which are metadata, not outcomes.
    """
    sel = panel[selected_mask]
    lo, hi = int(panel["campaign"].min()), int(panel["campaign"].max())
    rows = []
    for start in range(lo, hi - window + 2):
        w_all = panel[(panel["campaign"] >= start) & (panel["campaign"] < start + window)]
        w_sel = sel[(sel["campaign"] >= start) & (sel["campaign"] < start + window)]
        if len(w_sel) < 2 or w_sel["accountId"].nunique() < 2:
            continue
        _, _, _, boot = account_clustered_boot(w_sel, n_boot=n_boot, seed=seed)
        rows.append(dict(
            start=start, end=start + window - 1,
            trades_all=len(w_all), trades_sel=len(w_sel),
            accounts_all=w_all["accountId"].nunique(),
            accounts_sel=w_sel["accountId"].nunique(),
            trade_coverage=len(w_sel) / len(w_all),
            selected_account_rate=w_sel["accountId"].nunique() / w_all["accountId"].nunique(),
            se_boot=float(np.std(boot, ddof=1)) if boot.size else np.nan,
        ))
    return pd.DataFrame(rows)


def mde_from_supplied_counts(panel: pd.DataFrame, selected_mask: np.ndarray,
                             holdout_trades: int, holdout_accounts: int,
                             window: int = 16, alpha: float = 0.05,
                             power_target: float = 0.80,
                             hypothesised_effect: float = 35.83,
                             n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Project the MDE using C22's real Campaign 67-82 row and account counts.

    `holdout_trades` and `holdout_accounts` are METADATA supplied under C22's
    narrow counting authorisation. No holdout outcome enters this: the selection
    RATES and the outcome VARIANCE both still come from campaigns 33-66, exactly
    as before. All the sealed counts change is the scale those rates are applied
    to.

        projected selected trades   = median development trade coverage x holdout trades
        projected selected accounts = median development selected-account rate x holdout accounts
        SE                          = median development window SE
                                      x sqrt(dev selected accounts / projected selected accounts)

    The standard error is rescaled by the ACCOUNT count alone. The holdout also
    carries more trades per account than a development window does, which would
    shrink the SE a little further; that benefit is deliberately left on the
    table, so the projection errs toward being too pessimistic rather than too
    flattering.
    """
    w = window_selection_rates(panel, selected_mask, window=window,
                               n_boot=n_boot, seed=seed)
    if w.empty:
        return dict(error="no usable development windows")

    cov_rate = float(np.median(w["trade_coverage"]))
    acct_rate = float(np.median(w["selected_account_rate"]))
    se_dev = float(np.median(w["se_boot"]))
    a_dev = float(np.median(w["accounts_sel"]))

    proj_trades = int(round(cov_rate * holdout_trades))
    proj_accounts = int(round(acct_rate * holdout_accounts))
    se_proj = se_dev * np.sqrt(a_dev / proj_accounts) if proj_accounts else float("nan")
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power_target)
    return dict(
        holdout_trades=int(holdout_trades), holdout_accounts=int(holdout_accounts),
        dev_trade_coverage=cov_rate, dev_selected_account_rate=acct_rate,
        dev_window_accounts_selected=a_dev, dev_window_se=se_dev,
        proj_selected_trades=proj_trades, proj_selected_accounts=proj_accounts,
        se_projected=float(se_proj),
        mde_per_lot_80pct=float(z * se_proj),
        power_at_hypothesised=achieved_power(hypothesised_effect, se_proj, alpha),
        basis="C22-supplied Campaign 67-82 row and account counts (metadata only); "
              "selection rates and outcome variance from campaigns 33-66",
    )
