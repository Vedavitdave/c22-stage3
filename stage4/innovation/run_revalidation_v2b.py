#!/usr/bin/env python3
"""Phase 3 part 2 -- fade selections, true cold-start split, calibration, Model C, archetypes.

Campaigns 33-66 only. No model form, grid or criterion is changed; only the identity key.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.linear_model import Ridge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "code"))

import identity as I                      # noqa: E402
import person_cluster as pc               # noqa: E402
import run_model_b as MB                  # noqa: E402
import run_model_c as MC                  # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
EV = Path("stage4/innovation/evidence")
MIN_TRAIN, TAU, BEST_A = 5, 1.3, "SPR-A3"


def first_seen(base: pd.DataFrame) -> pd.Series:
    """The earliest campaign in which each confirmed person appears. Used ONLY to label
    cohorts after the fact -- never as a feature, and never looking forward: a row is
    'returning' if that person appears in a campaign STRICTLY EARLIER than this one."""
    real = base[base["person_matched"]]
    return real.groupby("person_id")["campaign"].min()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-boot", type=int, default=pc.N_BOOT)
    ap.add_argument("--tag", default="v3")
    a = ap.parse_args()
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert int(base["campaign"].max()) == 66, "SCOPE ERROR"
    wf = pd.read_pickle(CACHE / f"revalidation_{a.tag}_wf_keyed.pkl")
    campaigns = sorted(base["campaign"].unique())
    scored = campaigns[MIN_TRAIN:]
    n_all = int(base[base["campaign"].isin(scored)].shape[0])
    res = {"_meta": dict(scored_campaigns=[int(c) for c in scored], n_boot=a.n_boot,
                         seed=pc.SEED, max_campaign=66)}

    # ---- 1. fade selections mechanically unchanged ---------------------------------
    sel_now = ((base["prior_loss"] == 1) & (base["size_ratio"] > TAU)).to_numpy()
    # compare against the ORIGINAL pre-identity base: the fade selection is a pure
    # function of campaign-local features and must not have moved through two
    # identity changes in a row.
    v1 = pd.read_pickle(CACHE / "sprint_base_v1_historical.pkl")
    sel_v1 = ((v1["prior_loss"] == 1) & (v1["size_ratio"] > TAU)).to_numpy()
    identical = bool(np.array_equal(sel_now, sel_v1))
    res["fade_selection_identical_to_pre_identity_base"] = identical
    res["fade_selection_n"] = int(sel_now.sum())
    res["fade_selection_differences"] = int((sel_now != sel_v1).sum())
    print(f"[fade] selection identical to the pre-identity base: {identical} "
          f"({int(sel_now.sum()):,} selected, {int((sel_now != sel_v1).sum())} differences)")

    # ---- 2. the TRUE cold-start split ----------------------------------------------
    fs = first_seen(base)
    seen_before = np.zeros(len(wf), bool)
    pid = wf["person_id"].to_numpy()
    camp = wf["campaign"].to_numpy()
    matched = wf["person_matched"].to_numpy()
    fsd = fs.to_dict()
    for i in range(len(wf)):
        if matched[i] and fsd.get(pid[i], 10**9) < camp[i]:
            seen_before[i] = True
    wf["returning_person"] = seen_before
    res["cohorts"] = dict(
        rows=int(len(wf)),
        confirmed_person_rows=int(matched.sum()),
        returning_person_rows=int(seen_before.sum()),
        first_appearance_rows=int((matched & ~seen_before).sum()),
        unmatched_rows=int((~matched).sum()),
        returning_share_of_confirmed=round(float(seen_before.sum() / matched.sum()), 4))
    print(f"[cohorts] returning {int(seen_before.sum()):,} | first appearance "
          f"{int((matched & ~seen_before).sum()):,} | unmatched {int((~matched).sum()):,}")

    def ev(col, prob, sub):
        m = (~wf["abstain"].to_numpy()) & sub
        d = wf.loc[m]
        if len(d) < 50 or d["breach_proxy"].nunique() < 2:
            return dict(n_rows=int(len(d)), note="too few rows")
        y = d["breach_proxy"].to_numpy()
        return dict(n_rows=int(len(d)), base_rate=float(y.mean()),
                    pr_auc=float(average_precision_score(y, d[col])),
                    roc_auc=float(roc_auc_score(y, d[col])),
                    brier=float(brier_score_loss(y, np.clip(d[prob or col], 0, 1))))

    for name, prob in [(BEST_A, None), ("hand_local", "hand_local_prob")]:
        res.setdefault("by_cohort", {})[name] = dict(
            returning_person=ev(name, prob, seen_before),
            first_appearance=ev(name, prob, matched & ~seen_before),
            unmatched_account=ev(name, prob, ~matched))
        for k, v in res["by_cohort"][name].items():
            if "pr_auc" in v:
                print(f"  {name:>8} {k:<20} n={v['n_rows']:>6,} PR-AUC {v['pr_auc']:.4f} "
                      f"ROC {v['roc_auc']:.4f} Brier {v['brier']:.4f}")

    # ---- 3. calibration by decile and by band, v2 ----------------------------------
    m = ~wf["abstain"].to_numpy()
    d = wf.loc[m]
    cal = {}
    for name, col in [("SPR-A3", BEST_A), ("hand_local", "hand_local_prob")]:
        q = pd.qcut(d[col], 10, labels=False, duplicates="drop")
        g = d.groupby(q)
        cal[name] = dict(mean_predicted=[float(x) for x in g[col].mean()],
                         observed_rate=[float(x) for x in g["breach_proxy"].mean()],
                         n=[int(x) for x in g.size()])
    cuts = np.quantile(d[BEST_A], [0.5, 0.75, 0.9])
    bands = np.digitize(d[BEST_A].to_numpy(), cuts)
    bt = pd.DataFrame({"band": ["Green", "Amber", "Red", "Critical"],
                       "n": [int((bands == i).sum()) for i in range(4)],
                       "share": [float((bands == i).mean()) for i in range(4)],
                       "observed_breach_proxy_rate":
                           [float(d["breach_proxy"].to_numpy()[bands == i].mean()) for i in range(4)],
                       "mean_predicted":
                           [float(d[BEST_A].to_numpy()[bands == i].mean()) for i in range(4)]})
    bt["lift_vs_base"] = (bt.observed_breach_proxy_rate / d["breach_proxy"].mean()).round(4)
    bt.to_csv(EV / f"V2_RiskBand_Calibration_{a.tag}.csv", index=False)
    cal["band_table"] = json.loads(bt.to_json(orient="records"))
    cal["band_cuts_quantiles"] = [0.50, 0.75, 0.90]
    (EV / f"V2_Calibration_{a.tag}.json").write_text(json.dumps(cal, indent=2))
    print("\n[bands]"); print(bt.to_string(index=False))

    # ---- 4. Model C, person-clustered ----------------------------------------------
    cwf = pd.read_pickle(CACHE / "model_c_wf_keyed.pkl")
    key = base[["campaign", "person_id", "person_matched", "account_key"]]
    cwf = cwf.join(key.drop(columns=["campaign"]), how="left")
    c_scored = sorted(cwf["campaign"].unique())
    n_all_c = int(base[base["campaign"].isin(c_scored)].shape[0])
    res["model_c_v2"] = {}
    v13m = cwf["v13_selected"].to_numpy()
    for name in ["v13_baseline"] + list(MC.CONFIGS):
        mask = v13m if name == "v13_baseline" else (cwf[name] > cwf[f"{name}_cut"]).to_numpy()
        entry = {}
        for cl in ("person_id", "account_key"):
            entry[cl] = pc.summarise(cwf[mask], c_scored, n_all_c, cl, n_boot=a.n_boot)
        if name != "v13_baseline":
            for cl in ("person_id", "account_key"):
                pt, lo, hi, _ = pc.paired_diff_boot(cwf, mask, v13m, cl, n_boot=a.n_boot)
                entry[cl]["paired_diff_vs_v13"] = pt
                entry[cl]["paired_diff_ci"] = [lo, hi]
        res["model_c_v2"][name] = entry
        p_ = entry["person_id"]
        extra = (f" diff {p_['paired_diff_vs_v13']:+.2f} "
                 f"[{p_['paired_diff_ci'][0]:+.2f},{p_['paired_diff_ci'][1]:+.2f}]"
                 if "paired_diff_vs_v13" in p_ else "")
        print(f"{name:>14}: ${p_['lot_weighted_per_lot']:.2f} "
              f"CI[{p_['ci'][0]:.2f},{p_['ci'][1]:.2f}] MDE ${p_['mde_80pct']:.2f} "
              f"campPos {p_['campaigns_positive']}/{p_['campaigns_estimable']} "
              f"drop3 ${p_['drop3_per_lot']:.2f}{extra}")

    # ---- 5. archetypes: assignments unchanged? negative conclusion unchanged? -------
    bwf = pd.read_pickle(CACHE / "model_b_wf_keyed.pkl")
    res["archetype_assignments_unchanged"] = None
    res["archetype_note"] = (
        "Every archetype input is campaign-local (within-campaign behaviour summaries plus "
        "within-campaign habit statistics), so the identity correction cannot move an "
        "assignment. What it does move is the label: these were already published as "
        "trader-STATE archetypes rather than persistent types, which is now confirmed ground "
        "truth rather than an inference from the email pattern.")
    c3 = res["model_c_v2"]["SPR-C3"]["person_id"]
    res["archetype_predictive_conclusion_unchanged"] = bool(
        c3["lot_weighted_per_lot"] < res["model_c_v2"]["SPR-C1"]["person_id"]["lot_weighted_per_lot"]
        and c3["campaigns_positive"] < c3["campaigns_required"])
    print(f"\n[archetypes] negative predictive conclusion still holds: "
          f"{res['archetype_predictive_conclusion_unchanged']}")

    (EV / f"Revalidation_{a.tag}b_Results.json").write_text(
        json.dumps(res, indent=2, default=float))
    print(f"\nwrote {EV}/Revalidation_{a.tag}b_Results.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
