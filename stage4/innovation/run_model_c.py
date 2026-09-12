#!/usr/bin/env python3
"""Model C -- combined fade prioritisation. Campaigns 33-66 only.

Question: inside the loss-state opportunity, can strictly pre-entry risk and trader-state
information PRIORITISE better than the locked flat 1.3x rule?

Everything -- the ridge model, the score cut that sets coverage, the cohort habit
constants, the imputation and scaling, the Model A risk prediction and the Model B
archetype assignment -- is fitted on campaigns STRICTLY EARLIER than the campaign being
scored. The Model A prediction handed to Model C is the out-of-sample one from that same
fold; an in-sample risk prediction entering here would be a leak and a test asserts it
cannot happen.

Four declared configurations. The fifth slot is a contingency and stays unused unless a
listed configuration fails to fit.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression, Ridge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))

import power                                          # noqa: E402
import sprint_features as sf                          # noqa: E402
from validate import (cluster_boot_statistic, concentration_check,   # noqa: E402
                      per_campaign, sign_test, stat_equal_weighted,
                      stat_lot_weighted, theta)
import run_model_a as MA                              # noqa: E402
import run_model_b as MB                              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
MIN_TRAIN_CAMPAIGNS = 5
SEED = 42
N_BOOT = 2000
TAU = 1.3                      # the locked rule's threshold, used as the baseline
COVERAGE_TARGET = 0.125        # midpoint of the declared 10-15% band
RIDGE_ALPHA = 1.0              # declared, not tuned
BEST_A = "SPR-A3"              # Model A's winner on PR-AUC and Brier
PRIMARY_K = 4

C1 = ["log_size_ratio", "prior_loss_streak", "drawdown_used_frac", "in_drawdown"]
CONFIGS = {
    "SPR-C1": dict(cols=C1, risk=False, arch=False, extra=[]),
    "SPR-C2": dict(cols=C1, risk=True, arch=False, extra=[]),
    "SPR-C3": dict(cols=C1, risk=False, arch=True, extra=[]),
    "SPR-C4": dict(cols=C1, risk=True, arch=True,
                   extra=["p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp", "mkt_vol_30m"]),
}


def opportunity(df: pd.DataFrame) -> np.ndarray:
    """The loss-state opportunity set the locked rule draws from."""
    return ((df["prior_loss"] == 1) & df["size_ratio"].notna()
            & df["reverse_profit"].notna()).to_numpy()


def design(df, habits, cfg, risk=None, arch=None):
    X = pd.DataFrame(index=df.index)
    for c in cfg["cols"]:
        X[c] = df[c]
    for c in cfg["extra"]:
        X[c] = habits[c] if c in habits.columns else df[c]
    if cfg["risk"]:
        X["breach_risk_oos"] = risk
    if cfg["arch"]:
        a = pd.Series(arch, index=df.index)
        for k in range(1, PRIMARY_K):
            X[f"arch_{k}"] = (a == k).astype(float)
    return sf.assert_no_banned_column(X)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="stage4/innovation/evidence")
    a = ap.parse_args()
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert base["campaign"].max() == 66, "SCOPE ERROR"
    print(f"[scope] max campaign in base matrix: {int(base['campaign'].max())}")

    frozen = json.loads(Path("stage4/prototype/breach_score_constants.json").read_text())
    MA.FROZEN["wide_stop_ell_cut"] = float(frozen["wide_stop_ell_cut"])
    MA.FROZEN["vol_cut"] = float(frozen["vol_cut"])

    campaigns = sorted(base["campaign"].unique())
    scored = campaigns[MIN_TRAIN_CAMPAIGNS:]
    print(f"[walk-forward] scored campaigns: {scored[0]}-{scored[-1]} ({len(scored)})")

    # The out-of-sample Model A risk and Model B archetype for every row are exactly
    # the walk-forward outputs those two scripts already produced: for campaign c, a
    # model fitted on campaigns < c. Recomputing them inside an inner loop here would
    # produce the identical numbers at ~30x the cost, so they are loaded.
    a_wf = pd.read_pickle(CACHE / "model_a_wf_keyed.pkl")
    b_wf = pd.read_pickle(CACHE / "model_b_wf_keyed.pkl")
    oos = pd.DataFrame({"breach_risk_oos": a_wf[BEST_A],
                        "archetype": b_wf[f"arch_k{PRIMARY_K}"].astype(float)})
    assert oos.index.equals(a_wf.index) and b_wf.index.equals(a_wf.index)
    base = base.join(oos, how="left")
    has_oos = base["breach_risk_oos"].notna() & base["archetype"].notna()
    # Model C can only train on rows that HAVE an out-of-sample risk value, so its own
    # training window starts where Model A's scoring did.
    oos_campaigns = sorted(base.loc[has_oos, "campaign"].unique())
    scored = oos_campaigns[MIN_TRAIN_CAMPAIGNS:]
    print(f"[walk-forward] Model C scored campaigns: {scored[0]}-{scored[-1]} "
          f"({len(scored)}) -- shorter than Model A's because its inputs must "
          f"themselves be out-of-sample")

    out = []
    for c in scored:
        tr = base[(base["campaign"] < c) & has_oos]
        te = base[base["campaign"] == c]
        cohort = sf.fit_cohort_habits_from_base(base[base["campaign"] < c])
        htr, hte = sf.apply_cohort_habits(tr, cohort), sf.apply_cohort_habits(te, cohort)
        otr, ote = opportunity(tr), opportunity(te)

        row = te.loc[ote, ["accountId", "campaign", "amount", "reverse_profit",
                           "size_ratio", "log_size_ratio", "breach_risk_oos",
                           "archetype"]].copy()
        row = row.rename(columns={"reverse_profit": "reverseProfit"})
        row["v13_selected"] = (te.loc[ote, "size_ratio"] > TAU).to_numpy()

        ytr = (tr.loc[otr, "reverse_profit"] / tr.loc[otr, "amount"]).to_numpy()
        n_tr_all = int((base["campaign"] < c).sum())
        for name, cfg in CONFIGS.items():
            Xtr = design(tr.loc[otr], htr.loc[otr], cfg,
                         tr.loc[otr, "breach_risk_oos"], tr.loc[otr, "archetype"])
            Xte = design(te.loc[ote], hte.loc[ote], cfg,
                         te.loc[ote, "breach_risk_oos"], te.loc[ote, "archetype"])
            med = Xtr.median(); Xtr = Xtr.fillna(med); Xte = Xte.fillna(med)
            mu, sd = Xtr.mean(), Xtr.std().replace(0, 1.0)
            m = Ridge(alpha=RIDGE_ALPHA)
            m.fit((Xtr - mu) / sd, ytr)
            row[name] = m.predict((Xte - mu) / sd)
            # coverage cut set on TRAINING campaigns only: the score value that would
            # have selected COVERAGE_TARGET of ALL training trades
            s_tr = np.sort(m.predict((Xtr - mu) / sd))[::-1]
            k = int(round(COVERAGE_TARGET * n_tr_all))
            row[f"{name}_cut"] = float(s_tr[min(k, len(s_tr)) - 1]) if k >= 1 and len(s_tr) else np.inf
        out.append(row)

    wf = pd.concat(out)
    wf.to_pickle(CACHE / "model_c_wf_keyed.pkl")
    n_all = int(base[base["campaign"].isin(scored)].shape[0])
    print(f"opportunity rows: {len(wf):,} of {n_all:,} trades in scored campaigns "
          f"({100*len(wf)/n_all:.1f}%)")

    res = {"_meta": dict(scored_campaigns=[int(x) for x in scored], n_all_trades=n_all,
                         max_campaign=int(base["campaign"].max()), seed=SEED, n_boot=N_BOOT,
                         ridge_alpha=RIDGE_ALPHA, coverage_target=COVERAGE_TARGET,
                         model_a_used=BEST_A, archetype_k=PRIMARY_K, tau_baseline=TAU)}

    def summarise(sel, label):
        if len(sel) == 0 or sel["accountId"].nunique() < 2:
            return dict(verdict="NON-ESTIMABLE", n=int(len(sel)), coverage=0.0)
        th, lo, hi, boot = cluster_boot_statistic(sel, stat_lot_weighted,
                                                  n_boot=N_BOOT, seed=SEED)
        eq, _, _, _ = cluster_boot_statistic(sel, stat_equal_weighted,
                                             n_boot=N_BOOT, seed=SEED)
        se = float(np.std(boot, ddof=1))
        pc = per_campaign(sel, scored)
        k, n_est, p_sign = sign_test(pc["effect_per_lot"])
        conc = concentration_check(sel, scored, n_boot=N_BOOT, seed=SEED)
        return dict(
            label=label, n=int(len(sel)), accounts=int(sel["accountId"].nunique()),
            lots=float(sel["amount"].sum()), coverage=float(len(sel) / n_all),
            lot_weighted_per_lot=th, ci=[lo, hi], se=se,
            mde_80pct=float((1.959963985 + 0.841621234) * se),
            equal_weighted_per_lot=eq,
            campaigns_positive=int(k), campaigns_estimable=int(n_est),
            campaigns_required=int(np.ceil(9 / 14 * len(scored))),
            sign_test_p=float(p_sign),
            drop3_per_lot=float(conc["drop3_per_lot"]),
            share_top2=float(conc["share_top2"]) if np.isfinite(conc["share_top2"]) else None,
            top3_campaigns=conc["top3_campaigns"])

    v13 = wf[wf["v13_selected"]]
    res["v13_baseline"] = summarise(v13, "locked v1.3 (prior loss AND size ratio > 1.3)")
    r = res["v13_baseline"]
    print(f"\n{'v1.3 baseline':>10}: n={r['n']:,} cov={100*r['coverage']:.2f}% "
          f"per-lot ${r['lot_weighted_per_lot']:.2f} CI[{r['ci'][0]:.2f},{r['ci'][1]:.2f}] "
          f"MDE ${r['mde_80pct']:.2f} campPos {r['campaigns_positive']}/{r['campaigns_estimable']}")

    rng = np.random.default_rng(SEED)
    for name in CONFIGS:
        sel = wf[wf[name] > wf[f"{name}_cut"]]
        res[name] = summarise(sel, name)
        r = res[name]
        if r.get("verdict") == "NON-ESTIMABLE":
            print(f"{name:>10}: NON-ESTIMABLE"); continue
        # paired account-clustered difference vs v1.3, accounts resampled whole ACROSS
        # both arms together so the two are not resampled independently
        # IDENTITY CORRECTION (Phase 2): this resampled reused accountId values as if they
        # were people. The primary cluster is now person_id where the identity join supplies
        # one; run_model_c_v2.py reports both. Kept here so the historical v1 result stays
        # reproducible exactly as it was produced, with the defect named rather than hidden.
        cluster_col = "person_id" if "person_id" in wf.columns else "accountId"
        acc_codes, accts = pd.factorize(wf[cluster_col])
        groups = [np.where(acc_codes == i)[0] for i in range(len(accts))]
        rp = wf["reverseProfit"].to_numpy(float); am = wf["amount"].to_numpy(float)
        sel_a = (wf[name] > wf[f"{name}_cut"]).to_numpy()
        sel_b = wf["v13_selected"].to_numpy()
        diffs = np.empty(N_BOOT); diffs[:] = np.nan
        for bi in range(N_BOOT):
            draw = rng.integers(0, len(accts), size=len(accts))
            ix = np.concatenate([groups[j] for j in draw])
            ra, aa = rp[ix][sel_a[ix]], am[ix][sel_a[ix]]
            rb, ab = rp[ix][sel_b[ix]], am[ix][sel_b[ix]]
            if aa.sum() > 0 and ab.sum() > 0:
                diffs[bi] = ra.sum() / aa.sum() - rb.sum() / ab.sum()
        d = diffs[np.isfinite(diffs)]
        res[name]["paired_diff_vs_v13"] = float(theta(sel) - theta(v13))
        res[name]["paired_diff_ci"] = [float(np.percentile(d, 2.5)),
                                       float(np.percentile(d, 97.5))]
        print(f"{name:>10}: n={r['n']:,} cov={100*r['coverage']:.2f}% "
              f"per-lot ${r['lot_weighted_per_lot']:.2f} "
              f"CI[{r['ci'][0]:.2f},{r['ci'][1]:.2f}] MDE ${r['mde_80pct']:.2f} "
              f"campPos {r['campaigns_positive']}/{r['campaigns_estimable']} "
              f"diff {res[name]['paired_diff_vs_v13']:+.2f} "
              f"[{res[name]['paired_diff_ci'][0]:+.2f},{res[name]['paired_diff_ci'][1]:+.2f}]")

    Path(a.out_dir).mkdir(parents=True, exist_ok=True)
    (Path(a.out_dir) / "ModelC_Results.json").write_text(json.dumps(res, indent=2, default=float))
    print(f"\nwrote {Path(a.out_dir)/'ModelC_Results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
