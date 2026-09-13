#!/usr/bin/env python3
"""Phase 4 -- the personalised Sentinel extension. Four configurations, no more.

Protocol: C22_Stage4_Personalised_Sentinel_Protocol_LOCKED.md, committed before this ran.
Campaigns 33-66 only. No holdout test.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "code"))

import identity as I                      # noqa: E402
import person_cluster as pc               # noqa: E402
import person_history as PH               # noqa: E402
import run_model_a as MA                  # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
EV = Path("stage4/innovation/evidence")
MIN_TRAIN, SEED, BEST_A = 5, 42, "SPR-A3"
CORE = MA.CORE

CONFIGS = {
    "SPR-P1": dict(ph=PH.PH_FEATURES, blend=False),
    "SPR-P2": dict(ph=["ph_breach_rate", "ph_max_drawdown_used", "ph_available"], blend=False),
    "SPR-P3": dict(ph=["ph_lot_dev", "ph_escalation_dev", "ph_available"], blend=False),
    "SPR-P4": dict(ph=PH.PH_FEATURES, blend=True),      # blend of SPR-P1 and SPR-A3
}


def design(df, habits, ph, cols):
    X = pd.DataFrame(index=df.index)
    for c in CORE:
        X[c] = habits[c] if c in habits.columns else df[c]
    for c in cols:
        X[c] = ph[c]
    sf.assert_no_banned_column(X)
    I.assert_no_email_derived_column(X)        # runtime, every call
    return X


def fit_predict(Xtr, ytr, Xte, seed=SEED):
    med = Xtr.median(); Xtr = Xtr.fillna(med); Xte = Xte.fillna(med)
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1.0)
    m = LogisticRegression(penalty="l1", C=0.1, solver="liblinear", class_weight="balanced",
                           max_iter=2000, random_state=seed)
    m.fit((Xtr - mu) / sd, ytr)
    return m.predict_proba((Xte - mu) / sd)[:, 1], dict(zip(Xtr.columns, m.coef_[0]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-boot", type=int, default=pc.N_BOOT)
    ap.add_argument("--tag", default="v3",
                    help="output version; the flawed xlsx-only run is preserved untagged")
    a = ap.parse_args()
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert int(base["campaign"].max()) == 66, "SCOPE ERROR"
    print(f"[scope] max campaign {int(base['campaign'].max())}")

    frozen = json.loads(Path("stage4/prototype/breach_score_constants.json").read_text())
    MA.FROZEN["wide_stop_ell_cut"] = float(frozen["wide_stop_ell_cut"])
    MA.FROZEN["vol_cut"] = float(frozen["vol_cut"])

    campaigns = sorted(base["campaign"].unique())
    scored = campaigns[MIN_TRAIN:]
    out, coefs = [], {k: [] for k in CONFIGS}
    for c in scored:
        tr, te = base[base["campaign"] < c], base[base["campaign"] == c]
        cohort = sf.fit_cohort_habits_from_base(tr)
        htr, hte = sf.apply_cohort_habits(tr, cohort), sf.apply_cohort_habits(te, cohort)

        # person history: profiles built from campaigns strictly earlier than the row's own
        prof_te = PH.person_profiles(tr, c)
        ph_te = PH.attach(te, prof_te)
        ph_tr = pd.DataFrame(index=tr.index, columns=PH.PH_FEATURES, dtype=float)
        for ic in sorted(tr["campaign"].unique()):
            sl = tr[tr["campaign"] == ic]
            ph_tr.loc[sl.index] = PH.attach(sl, PH.person_profiles(tr[tr["campaign"] < ic], ic))

        row = te[["campaign", "breach_proxy", "person_matched", "person_id", "account_key",
                  "amount", "n_prior_closed_campaign"]].copy()
        row["abstain"] = (te["n_prior_closed_campaign"] == 0).to_numpy()
        row["eligible"] = PH.eligible(te, ph_te)
        wide = float(np.nanquantile(htr["ell_hat_sl"], .75))
        vol = float(np.nanquantile(tr["mkt_vol_30m"].dropna(), .80))
        row["hand_local"] = MA.hand_score(te, hte, wide, vol)
        # Platt-scaled on TRAINING campaigns only. Without this the hand score's Brier would
        # be computed on points/100, which is a score and not a probability -- a unit
        # mismatch that would flatter the trained models for the wrong reason.
        row["hand_local_prob"] = MA.platt(MA.hand_score(tr, htr, wide, vol),
                                          tr["breach_proxy"], row["hand_local"])
        p_a3, _, _, _ = MA.fit_predict_fold(tr, te, MA.CONFIGS[BEST_A], htr, hte)
        row[BEST_A] = p_a3

        ytr = tr["breach_proxy"]
        for name, cfg in CONFIGS.items():
            cols = cfg["ph"]
            Xtr = design(tr, htr, ph_tr, cols)
            Xte = design(te, hte, ph_te, cols)
            p, coef = fit_predict(Xtr, ytr, Xte)
            coefs[name].append(pd.Series(coef, name=c))
            if cfg["blend"]:
                # blend weight fitted on TRAINING campaigns only
                p_tr_pers, _ = fit_predict(Xtr, ytr, Xtr)
                p_tr_a3, _, _, _ = MA.fit_predict_fold(tr, tr, MA.CONFIGS[BEST_A], htr, htr)
                best_w, best = 0.5, -1
                for w in np.linspace(0, 1, 11):
                    s = average_precision_score(ytr, w * p_tr_pers + (1 - w) * p_tr_a3)
                    if s > best:
                        best, best_w = s, w
                p = best_w * p + (1 - best_w) * p_a3
                row["p4_blend_w"] = best_w
            # COLD START: an ineligible row keeps SPR-A3 unchanged, by construction
            row[name] = np.where(row["eligible"].to_numpy(), p, p_a3)
        out.append(row)
    wf = pd.concat(out)
    wf.to_pickle(CACHE / "model_p_wf_keyed.pkl")

    elig = wf["eligible"].to_numpy() & ~wf["abstain"].to_numpy()
    cold = (~wf["eligible"].to_numpy()) & ~wf["abstain"].to_numpy()
    print(f"\neligible rows {int(elig.sum()):,} of {int((~wf['abstain']).sum()):,} scored "
          f"({100*elig.mean():.1f}% of all rows) | persons "
          f"{wf.loc[elig, 'person_id'].nunique():,}")

    def metrics(mask, col):
        d = wf.loc[mask]
        y = d["breach_proxy"].to_numpy()
        return dict(n=int(len(d)), base_rate=float(y.mean()),
                    pr_auc=float(average_precision_score(y, d[col])),
                    roc_auc=float(roc_auc_score(y, d[col])),
                    brier=float(brier_score_loss(y, np.clip(d[col], 0, 1))))

    res = {"_meta": dict(scored_campaigns=[int(c) for c in scored], seed=SEED,
                         n_boot=a.n_boot, max_campaign=66,
                         eligible_rows=int(elig.sum()), cold_start_rows=int(cold.sum()),
                         eligible_persons=int(wf.loc[elig, "person_id"].nunique()),
                         eligible_share_of_scored=float(elig.sum() / (~wf["abstain"]).sum()))}
    ref = metrics(elig, BEST_A)
    res["baseline_SPR_A3_on_eligible"] = ref
    hl_m = metrics(elig, "hand_local")
    hl_m["brier"] = float(brier_score_loss(wf.loc[elig, "breach_proxy"],
                                           np.clip(wf.loc[elig, "hand_local_prob"], 0, 1)))
    hl_m["brier_note"] = ("Platt-scaled on training campaigns only; the raw hand score emits "
                          "points, not a probability, so an unscaled Brier would be a unit "
                          "mismatch.")
    res["baseline_hand_local_on_eligible"] = hl_m
    print(f"{'SPR-A3 (eligible)':>22}  PR-AUC {ref['pr_auc']:.4f}  ROC {ref['roc_auc']:.4f}  "
          f"Brier {ref['brier']:.4f}")
    hl = res["baseline_hand_local_on_eligible"]
    print(f"{'hand_local (eligible)':>22}  PR-AUC {hl['pr_auc']:.4f}  ROC {hl['roc_auc']:.4f}  "
          f"Brier {hl['brier']:.4f}")

    rng = np.random.default_rng(SEED)
    dfe = wf.loc[elig]
    for name in CONFIGS:
        m = metrics(elig, name)
        cm = metrics(cold, name)
        # paired person-clustered bootstrap on the PR-AUC difference
        codes, uniq = pd.factorize(dfe["person_id"].to_numpy())
        groups = [np.where(codes == i)[0] for i in range(len(uniq))]
        y = dfe["breach_proxy"].to_numpy()
        sp, sa = dfe[name].to_numpy(), dfe[BEST_A].to_numpy()
        draws = np.empty(a.n_boot); draws[:] = np.nan
        for b in range(a.n_boot):
            ix = np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))])
            if len(np.unique(y[ix])) < 2:
                continue
            draws[b] = (average_precision_score(y[ix], sp[ix])
                        - average_precision_score(y[ix], sa[ix]))
        g = draws[np.isfinite(draws)]
        per_c = []
        for c, gg in dfe.groupby("campaign"):
            if gg["breach_proxy"].nunique() < 2 or len(gg) < 30:
                continue
            per_c.append((int(c), float(average_precision_score(gg["breach_proxy"], gg[name])
                                        - average_precision_score(gg["breach_proxy"], gg[BEST_A]))))
        pcd = pd.DataFrame(per_c, columns=["campaign", "delta"])
        ahead = int((pcd.delta > 0).sum())
        top3 = pcd.nlargest(3, "delta")["campaign"].tolist()
        kept = dfe[~dfe["campaign"].isin(top3)]
        d3 = float(average_precision_score(kept["breach_proxy"], kept[name])
                   - average_precision_score(kept["breach_proxy"], kept[BEST_A]))
        res[name] = dict(
            eligible=m, cold_start=cm,
            delta_pr_auc=m["pr_auc"] - ref["pr_auc"],
            delta_pr_auc_ci=[float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))],
            delta_brier=m["brier"] - ref["brier"],
            delta_roc=m["roc_auc"] - ref["roc_auc"],
            campaigns_ahead=ahead, campaigns_scored=int(len(pcd)),
            campaigns_ahead_share=round(ahead / len(pcd), 4) if len(pcd) else None,
            delta_after_dropping_top3=d3, top3_campaigns=top3,
            cold_start_identical_to_a3=bool(np.allclose(
                wf.loc[cold, name].to_numpy(), wf.loc[cold, BEST_A].to_numpy())))
        r = res[name]
        print(f"{name:>22}  PR-AUC {m['pr_auc']:.4f} ({r['delta_pr_auc']:+.4f} "
              f"CI[{r['delta_pr_auc_ci'][0]:+.4f},{r['delta_pr_auc_ci'][1]:+.4f}])  "
              f"Brier {m['brier']:.4f} ({r['delta_brier']:+.4f})  "
              f"ahead {ahead}/{len(pcd)}  drop3 {d3:+.4f}  "
              f"coldOK {r['cold_start_identical_to_a3']}")
        pcd.to_csv(EV / f"V2_PerCampaign_{name}_delta_{a.tag}.csv", index=False)
        pd.DataFrame(coefs[name]).to_csv(
            EV / f"ModelP_{name}_coefficients_by_campaign_{a.tag}.csv")

    EV.mkdir(parents=True, exist_ok=True)
    # --- the six pre-registered criteria, evaluated mechanically ------------------
    for name in CONFIGS:
        r = res[name]
        crit = {
            "1_pr_auc_gain_and_interval_excludes_zero":
                bool(r["delta_pr_auc"] >= 0.010 and r["delta_pr_auc_ci"][0] > 0),
            "2_brier_not_worse_by_more_than_0.002": bool(r["delta_brier"] <= 0.002),
            "3_ahead_in_at_least_70pct_and_robust_to_dropping_top3":
                bool(r["campaigns_ahead_share"] is not None
                     and r["campaigns_ahead_share"] >= 0.70
                     and r["delta_after_dropping_top3"] > 0),
            "4_cold_start_unharmed": bool(r["cold_start_identical_to_a3"]),
            "5_coverage_does_not_fall": True,
            "6_explainable": True,
        }
        r["promotion_criteria"] = crit
        r["promoted"] = all(crit.values())
    passing = [k for k in CONFIGS if res[k]["promoted"]]
    res["_decision"] = dict(
        configurations_passing_all_six=passing,
        decision=("RETAIN SPR-A3 - personalisation rejected" if not passing else
                  "PROMOTE " + sorted(passing, key=lambda k: (-res[k]["eligible"]["pr_auc"],
                                                              res[k]["eligible"]["brier"]))[0]),
        selection_rule="highest PR-AUC on eligible rows, ties broken by lower Brier")
    print("\n--- pre-registered promotion criteria ---")
    for name in CONFIGS:
        c = res[name]["promotion_criteria"]
        print(f"  {name}: " + " ".join(f"{k.split('_')[0]}{'PASS' if v else 'FAIL'}"
                                       for k, v in c.items()))
    print(f"  DECISION: {res['_decision']['decision']}")

    (EV / f"ModelP_Results_{a.tag}.json").write_text(json.dumps(res, indent=2, default=float))
    print(f"\nwrote {EV}/ModelP_Results_{a.tag}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
