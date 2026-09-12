#!/usr/bin/env python3
"""Model B -- trader archetypes. Campaigns 33-66 only. Three declared fits: K = 3, 4, 5.

THE REDESIGN THE AUDIT FORCED, STATED PLAINLY
---------------------------------------------
The sprint plan asked for archetypes built from "behaviour observable before the campaign
being scored". The User Data audit then established that an accountId is a reused slot
rather than a person across campaigns: 488 of 501 accounts carry a different email in
every campaign they appear in. So there is no such thing as this trader's behaviour
before this campaign -- before it, the account was somebody else.

These are therefore **trader-STATE archetypes**, not persistent trader types: each trade
is assigned from how the person holding the account has behaved inside THIS campaign so
far. The scaler and the cluster centres are still fitted on earlier campaigns only, so
the segmentation itself is out-of-sample; only the behaviour being matched to it is
current. This is a weaker claim than "we found four kinds of trader", and it is the
strongest claim the data supports.

reverseProfit is not an input here, and the number and meaning of clusters are not
selected using it.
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
from sklearn.metrics import adjusted_rand_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
MIN_TRAIN_CAMPAIGNS = 5
SEED = 42
KS = [3, 4, 5]
PRIMARY_K = 4

ARCH_FEATURES = ["b_lot_mean", "b_lot_cv", "b_escalate_after_loss", "b_median_hold_sec",
                 "b_trades_per_hour", "b_mean_prior_vol", "p_sl", "ell_hat_sl",
                 "drawdown_used_frac", "prior_loss_streak"]

# declared stability rule -- fixed in the sprint plan, not relaxed here
ARI_MIN = 0.30
SHARE_MIN, SHARE_MAX = 0.05, 0.60


def prep(df: pd.DataFrame, habits: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    for c in ARCH_FEATURES:
        X[c] = habits[c] if c in habits.columns else df[c]
    X["b_median_hold_sec"] = np.log1p(X["b_median_hold_sec"])
    X["b_lot_mean"] = np.log1p(X["b_lot_mean"])
    return sf.assert_no_banned_column(X)


def fit_assign(tr, htr, te, hte, k, seed=SEED):
    Xtr, Xte = prep(tr, htr), prep(te, hte)
    med = Xtr.median()
    Xtr, Xte = Xtr.fillna(med), Xte.fillna(med)
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1.0)
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit((Xtr - mu) / sd)
    lab = km.predict((Xte - mu) / sd)
    # Order cluster ids by mean lot size so the numbering is stable across folds and
    # means something. Ordering by an INPUT, never by an outcome.
    centre_lot = ((pd.DataFrame(km.cluster_centers_, columns=Xtr.columns)["b_lot_mean"]))
    order = {old: new for new, old in enumerate(centre_lot.sort_values().index)}
    return np.array([order[x] for x in lab]), km, (mu, sd, med, order, Xtr.columns)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="stage4/innovation/evidence")
    a = ap.parse_args()
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert base["campaign"].max() == 66, "SCOPE ERROR"
    print(f"[scope] max campaign in base matrix: {int(base['campaign'].max())}")

    campaigns = sorted(base["campaign"].unique())
    scored = campaigns[MIN_TRAIN_CAMPAIGNS:]
    out_rows, ari = [], {k: [] for k in KS}
    for c in scored:
        tr = base[base["campaign"] < c]
        te = base[base["campaign"] == c]
        cohort = sf.fit_cohort_habits_from_base(tr)
        htr, hte = sf.apply_cohort_habits(tr, cohort), sf.apply_cohort_habits(te, cohort)
        row = te[["accountId", "campaign", "amount", "breach_proxy", "reverse_profit",
                  "prior_loss", "log_size_ratio", "n_prior_closed_campaign"]].copy()
        for k in KS:
            lab, _, _ = fit_assign(tr, htr, te, hte, k)
            row[f"arch_k{k}"] = lab
            # stability: the SAME campaign's rows, segmented by a model trained on one
            # campaign less. If the segmentation is real, growing the window by one
            # campaign should not reshuffle it.
            prev = base[base["campaign"] < campaigns[campaigns.index(c) - 1]]
            if prev["campaign"].nunique() >= MIN_TRAIN_CAMPAIGNS:
                ch = sf.fit_cohort_habits_from_base(prev)
                lab_prev, _, _ = fit_assign(prev, sf.apply_cohort_habits(prev, ch),
                                            te, sf.apply_cohort_habits(te, ch), k)
                ari[k].append(adjusted_rand_score(lab, lab_prev))
        out_rows.append(row)
    wf = pd.concat(out_rows)
    wf.to_pickle(CACHE / "model_b_wf_keyed.pkl")

    res = {"_meta": dict(scored_campaigns=[int(x) for x in scored], seed=SEED,
                         max_campaign=int(base["campaign"].max()),
                         features=ARCH_FEATURES,
                         design_note=("trader-STATE archetypes assigned from within-campaign "
                                      "behaviour; scaler and centres fitted on earlier "
                                      "campaigns only. See the module docstring for why "
                                      "persistent trader types are not identifiable here."))}
    for k in KS:
        col = f"arch_k{k}"
        shares = wf.groupby("campaign")[col].value_counts(normalize=True).unstack().fillna(0)
        med_share = shares.median()
        mean_ari = float(np.mean(ari[k]))
        usable = (mean_ari >= ARI_MIN and med_share.min() >= SHARE_MIN
                  and med_share.max() <= SHARE_MAX)
        # NOTE (identity correction, Phase 2): a cross-campaign transition table grouped by
        # accountId used to be computed here and never used. Under C22's confirmed ground
        # truth it was meaningless -- the "transition" was between two different people
        # sitting in the same seat -- and dead code that reads as evidence is worse than
        # wrong code that runs. Removed. The within-campaign state-change rate below is the
        # quantity that is actually defined.
        res[f"K{k}"] = dict(
            mean_ari_consecutive_windows=mean_ari,
            median_population_share=[float(x) for x in med_share],
            min_median_share=float(med_share.min()), max_median_share=float(med_share.max()),
            usable_by_declared_rule=bool(usable),
            breach_proxy_rate_by_archetype=[float(x) for x in
                                            wf.groupby(col)["breach_proxy"].mean()],
            rows_by_archetype=[int(x) for x in wf.groupby(col).size()],
        )
        print(f"K={k}  ARI {mean_ari:.3f}  shares {[round(float(x),3) for x in med_share]}  "
              f"usable={usable}")

    # profiles of the primary solution, from INPUTS only
    col = f"arch_k{PRIMARY_K}"
    prof_src = []
    for c in scored:
        tr = base[base["campaign"] < c]; te = base[base["campaign"] == c]
        ch = sf.fit_cohort_habits_from_base(tr)
        prof_src.append(prep(te, sf.apply_cohort_habits(te, ch)).assign(
            **{col: wf.loc[te.index, col].to_numpy()}))
    prof = pd.concat(prof_src).groupby(col).median()
    prof["n"] = pd.concat(prof_src).groupby(col).size()
    prof.to_csv(Path(a.out_dir) / "ModelB_Archetype_Profiles_K4.csv")
    print("\n-- K=4 archetype profiles (medians of INPUTS only) --")
    print(prof.to_string(float_format=lambda x: f"{x: .3f}"))

    # history coverage, and how often the state changes WITHIN a campaign.
    # Transitions ACROSS campaigns are deliberately not computed: the audit says the
    # account is a different person next campaign, so a "transition" there would be a
    # comparison between two strangers dressed up as a trader changing behaviour.
    hist = wf.groupby(col)["n_prior_closed_campaign"].agg(
        median="median", zero_history_share=lambda s: float((s == 0).mean()))
    res["history_coverage_by_archetype_K4"] = json.loads(hist.to_json(orient="index"))
    print("\n-- K=4 history coverage --")
    print(hist.to_string(float_format=lambda x: f"{x: .3f}"))
    w = wf.sort_values(["accountId", "campaign"])
    same = w.groupby(["accountId", "campaign"])[col]
    res["within_campaign_state_change_rate"] = float(
        same.apply(lambda s: float((s.diff().fillna(0) != 0).mean())).mean())
    print(f"within-campaign archetype change rate: "
          f"{res['within_campaign_state_change_rate']:.3f}")
    res["cross_campaign_transitions"] = ("not computed on purpose -- see the audit: the "
                                         "account is a different person next campaign")

    # exploratory only: fade-rule behaviour by archetype
    loss = wf[(wf["prior_loss"] == 1) & (wf["log_size_ratio"] > np.log(1.3))]
    ex = loss.groupby(col).apply(
        lambda g: pd.Series({"n": len(g), "accounts": g["accountId"].nunique(),
                             "lots": float(g["amount"].sum()),
                             "lot_weighted_per_lot": float(g["reverse_profit"].sum() /
                                                           g["amount"].sum())}),
        include_groups=False)
    res["exploratory_fade_by_archetype_K4"] = json.loads(ex.to_json(orient="index"))
    res["exploratory_fade_note"] = ("EXPLORATORY ONLY, no verdict attaches. Descriptive "
                                    "split of the locked rule's own selections by archetype.")
    print("\n-- EXPLORATORY: locked-rule selections split by archetype --")
    print(ex.to_string(float_format=lambda x: f"{x: .3f}"))

    Path(a.out_dir).mkdir(parents=True, exist_ok=True)
    (Path(a.out_dir) / "ModelB_Results.json").write_text(json.dumps(res, indent=2))
    print(f"\nwrote {Path(a.out_dir)/'ModelB_Results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
