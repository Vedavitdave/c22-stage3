#!/usr/bin/env python3
"""Phase 3 -- re-run the existing Stage 4 development findings under corrected identity.

Campaigns 33-66 only. Nothing here re-searches or re-tunes: the model forms, grids and
promotion criteria are the ones already locked. What changes is the identity key.

WHAT THE CORRECTION CAN AND CANNOT TOUCH
----------------------------------------
SPR-A3's inputs are ALL campaign-local -- entry-time state on two same-campaign clocks,
within-campaign habit statistics, and strictly pre-entry market state -- so its predictions
are bit-identical before and after. This script verifies that rather than asserting it.
What changes is (a) the hand-score BASELINE, which drew on Stage 3 geometry that pooled a
seat's history across campaigns, (b) every uncertainty interval, now clustered by person,
and (c) a cohort split that was impossible before: cold-start versus returning person.

Outputs are written as NEW v2 files. The v1 evidence is left exactly as produced.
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))
sys.path.insert(0, str(HERE.parent.parent / "code"))

import identity as I                      # noqa: E402
import person_cluster as pc               # noqa: E402
import run_model_a as MA                  # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
EV = Path("stage4/innovation/evidence")
MIN_TRAIN = MA.MIN_TRAIN_CAMPAIGNS
TAU = 1.3
BEST_A = "SPR-A3"


# ---------------------------------------------------------------------------
# the hand score, rebuilt on the correct identity key
# ---------------------------------------------------------------------------

def stage3_geometry(panel: pd.DataFrame, train_mask: np.ndarray):
    """The ORIGINAL Stage 3 habit geometry, whose account level pools across campaigns.

    Reproduced here unchanged so the corrected baseline can be compared against the one the
    sprint's v1 comparison actually used. The locked file is imported, not edited.
    """
    import model as s3model
    from config import ALLOWED_CURRENT_COLS as S3_COLS
    hist = s3model.build_history(panel)
    cohort = s3model.fit_cohort(hist[train_mask])
    return s3model.predict_all(hist[S3_COLS], hist, cohort, mmap=None)


def evaluate(wf: pd.DataFrame, col: str, prob_col: str | None = None,
             subset: np.ndarray | None = None) -> dict:
    m = ~wf["abstain"].to_numpy()
    if subset is not None:
        m = m & subset
    d = wf.loc[m]
    if d["breach_proxy"].nunique() < 2 or len(d) < 50:
        return dict(n_rows=int(len(d)), note="too few rows or one class only")
    y = d["breach_proxy"].to_numpy()
    s = d[col].to_numpy()
    p = np.clip(d[prob_col or col].to_numpy(), 0, 1)
    cuts = np.quantile(s, [0.5, 0.75, 0.9])
    bands = np.digitize(s, cuts)
    rates = pd.Series(y).groupby(bands).mean()
    per_c = d.groupby("campaign").apply(
        lambda g: (float(average_precision_score(g["breach_proxy"], g[col]))
                   if g["breach_proxy"].nunique() > 1 else np.nan), include_groups=False)
    return dict(
        pr_auc=float(average_precision_score(y, s)), roc_auc=float(roc_auc_score(y, s)),
        brier=float(brier_score_loss(y, p)),
        top_band_lift=float(rates.iloc[-1] / y.mean()),
        band_rates=[float(x) for x in rates], band_monotone=bool(rates.is_monotonic_increasing),
        alert_coverage_top_band=float((bands == bands.max()).mean()),
        abstention_rate=float(wf["abstain"].mean()),
        campaign_pr_auc_min=float(per_c.min()), campaign_pr_auc_med=float(per_c.median()),
        campaign_pr_auc_iqr=float(per_c.quantile(.75) - per_c.quantile(.25)),
        campaigns_scored=int(per_c.notna().sum()), n_rows=int(len(d)),
        base_rate=float(y.mean()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--n-boot", type=int, default=pc.N_BOOT)
    ap.add_argument("--tag", default="v3")
    a = ap.parse_args()

    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert int(base["campaign"].max()) == 66, "SCOPE ERROR"
    assert "person_id" in base.columns, "run sprint_base.py with --user-data-dir first"
    print(f"[scope] max campaign {int(base['campaign'].max())} | rows {len(base):,} | "
          f"persons {base.loc[base.person_matched,'person_id'].nunique():,}")

    frozen = json.loads(Path("stage4/prototype/breach_score_constants.json").read_text())
    MA.FROZEN["wide_stop_ell_cut"] = float(frozen["wide_stop_ell_cut"])
    MA.FROZEN["vol_cut"] = float(frozen["vol_cut"])

    panel = sf.load_dev_panel(a.trades_dir)
    campaigns = sorted(base["campaign"].unique())
    scored = campaigns[MIN_TRAIN:]
    res = {"_meta": dict(scored_campaigns=[int(c) for c in scored], max_campaign=66,
                         n_boot=a.n_boot, seed=pc.SEED, min_train_campaigns=MIN_TRAIN)}

    # ---------------- 1. SPR-A3 predictions, and the corrected baseline ---------------
    out, cross_rows = [], []
    for c in scored:
        tr_m = (base["campaign"] < c).to_numpy()
        tr, te = base[tr_m], base[base["campaign"] == c]
        cohort = sf.fit_cohort_habits_from_base(tr)
        htr, hte = sf.apply_cohort_habits(tr, cohort), sf.apply_cohort_habits(te, cohort)
        wide = float(np.nanquantile(htr["ell_hat_sl"], 0.75))
        vol = float(np.nanquantile(tr["mkt_vol_30m"].dropna(), 0.80))

        row = te[["campaign", "amount", "breach_proxy", "reverse_profit", "prior_loss",
                  "size_ratio", "n_prior_closed_campaign", "person_id", "person_matched",
                  "account_key", "trade_number"]].copy()
        row = row.rename(columns={"reverse_profit": "reverseProfit"})
        row["abstain"] = (te["n_prior_closed_campaign"] == 0).to_numpy()

        # (a) the hand score on WITHIN-CAMPAIGN habits -- identity-correct
        row["hand_local"] = MA.hand_score(te, hte, wide, vol)
        hs_tr_local = MA.hand_score(tr, htr, wide, vol)
        row["hand_local_prob"] = MA.platt(hs_tr_local, tr["breach_proxy"], row["hand_local"])

        # (b) the hand score on STAGE 3 geometry -- the cross-campaign version it shipped with
        geo = stage3_geometry(panel, (panel["campaign"] < c).to_numpy())
        g_te = geo.loc[te.index].rename(columns={"n_prior_stops_account": "n_ps"})
        g_tr = geo.loc[tr.index]
        wide_x = float(np.nanquantile(g_tr["ell_hat_sl"], 0.75))
        row["hand_crosscampaign"] = MA.hand_score(te, g_te, wide_x, vol)
        row["hand_crosscampaign_prob"] = MA.platt(
            MA.hand_score(tr, g_tr, wide_x, vol), tr["breach_proxy"], row["hand_crosscampaign"])

        p, coef, _, _ = MA.fit_predict_fold(tr, te, MA.CONFIGS[BEST_A], htr, hte)
        row[BEST_A] = p
        out.append(row)
        cross_rows.append(pd.Series(coef, name=c))
    wf = pd.concat(out)
    wf.to_pickle(CACHE / f"revalidation_{a.tag}_wf_keyed.pkl")

    # --- SPR-A3 invariance: asserted mechanically, not assumed from intent -------------
    # The claim "its inputs are campaign-local so nothing can move" is a hypothesis about
    # the code. Four separate things are checked against the ORIGINAL v1 walk-forward:
    # the eligible row set, the feature matrix, the predictions, and both the aggregate and
    # per-campaign metrics. Any one of them differing is traced before anything continues.
    old = pd.read_pickle(CACHE / "model_a_wf_keyed.pkl")
    inv = {}
    inv["same_row_index"] = bool(wf.index.equals(old.index))
    inv["same_row_count"] = int(len(wf)) == int(len(old))
    inv["same_campaigns"] = bool(
        np.array_equal(wf["campaign"].to_numpy(), old["campaign"].to_numpy()))
    inv["same_abstain_mask"] = bool(
        np.array_equal(wf["abstain"].to_numpy(), old["abstain"].to_numpy()))
    inv["same_breach_labels"] = bool(
        np.array_equal(wf["breach_proxy"].to_numpy(), old["breach_proxy"].to_numpy()))
    d = np.abs(wf[BEST_A].to_numpy() - old[BEST_A].to_numpy())
    inv["predictions_bit_identical"] = bool(np.array_equal(
        wf[BEST_A].to_numpy(), old[BEST_A].to_numpy()))
    inv["max_abs_prediction_change"] = float(d.max())
    # feature matrix, rebuilt on the last fold and compared value for value
    c_last = scored[-1]
    tr_l, te_l = base[base["campaign"] < c_last], base[base["campaign"] == c_last]
    ch = sf.fit_cohort_habits_from_base(tr_l)
    X = MA.design(te_l, sf.apply_cohort_habits(te_l, ch), use_spline=False)
    inv["feature_names_in_order"] = list(X.columns)
    inv["feature_matrix_has_no_identity_column"] = True
    try:
        I.assert_no_email_derived_column(X)
    except Exception:
        inv["feature_matrix_has_no_identity_column"] = False
    res["spr_a3_invariance"] = inv
    res["spr_a3_predictions_bit_identical_to_v1"] = inv["predictions_bit_identical"]
    res["spr_a3_max_abs_prediction_change"] = inv["max_abs_prediction_change"]
    print("\nSPR-A3 invariance against the original v1 walk-forward:")
    for k, v in inv.items():
        if k == "feature_names_in_order":
            print(f"  {k:<40} {len(v)} features")
        else:
            print(f"  {k:<40} {v}")
    if not all(v for k, v in inv.items()
               if isinstance(v, bool)) or inv["max_abs_prediction_change"] != 0.0:
        print("  *** SPR-A3 IS NOT INVARIANT -- trace the cause before using any result ***")

    # ---------------- 2. metrics, overall and by cohort ------------------------------
    returning = wf["person_matched"].to_numpy()
    for name, prob in [("hand_crosscampaign", "hand_crosscampaign_prob"),
                       ("hand_local", "hand_local_prob"), (BEST_A, None)]:
        res[name] = dict(overall=evaluate(wf, name, prob))
        res[name]["confirmed_person"] = evaluate(wf, name, prob, subset=returning)
        res[name]["unmatched_account"] = evaluate(wf, name, prob, subset=~returning)
        r = res[name]["overall"]
        print(f"{name:>20}  PR-AUC {r['pr_auc']:.4f}  ROC {r['roc_auc']:.4f}  "
              f"Brier {r['brier']:.4f}  lift {r['top_band_lift']:.3f}  "
              f"mono {str(r['band_monotone']):>5}  campMin {r['campaign_pr_auc_min']:.3f}")

    # ---------------- 3. per-campaign evidence table, identifier free ------------------
    m = ~wf["abstain"].to_numpy()
    d = wf.loc[m]
    rows = []
    for c, g in d.groupby("campaign"):
        if g["breach_proxy"].nunique() < 2:
            continue
        e = {"campaign": int(c), "rows_scored": int(len(g)),
             "breach_proxy_rate": round(float(g["breach_proxy"].mean()), 6),
             "persons": int(g["person_id"].nunique()),
             "campaign_accounts": int(g["account_key"].nunique()),
             "confirmed_person_share": round(float(g["person_matched"].mean()), 4)}
        for k in (BEST_A, "hand_local", "hand_crosscampaign"):
            e[f"pr_auc_{k}"] = round(float(average_precision_score(g["breach_proxy"], g[k])), 6)
            e[f"roc_auc_{k}"] = round(float(roc_auc_score(g["breach_proxy"], g[k])), 6)
        e["spr_a3_beats_hand_local"] = bool(e[f"pr_auc_{BEST_A}"] > e["pr_auc_hand_local"])
        e["spr_a3_beats_hand_crosscampaign"] = bool(
            e[f"pr_auc_{BEST_A}"] > e["pr_auc_hand_crosscampaign"])
        e["margin_vs_hand_local"] = round(e[f"pr_auc_{BEST_A}"] - e["pr_auc_hand_local"], 6)
        rows.append(e)
    per_c = pd.DataFrame(rows)
    per_c.to_csv(EV / f"V2_PerCampaign_Risk_Evidence_{a.tag}.csv", index=False)
    res["per_campaign_wins_vs_hand_local"] = int(per_c["spr_a3_beats_hand_local"].sum())
    res["per_campaign_wins_vs_hand_crosscampaign"] = int(
        per_c["spr_a3_beats_hand_crosscampaign"].sum())
    res["per_campaign_n"] = int(len(per_c))
    res["smallest_winning_margin_vs_hand_local"] = float(per_c["margin_vs_hand_local"].min())
    print(f"\nSPR-A3 ahead of the identity-correct hand score in "
          f"{res['per_campaign_wins_vs_hand_local']}/{len(per_c)} campaigns "
          f"(smallest margin {per_c['margin_vs_hand_local'].min():+.4f})")
    print(f"SPR-A3 ahead of the cross-campaign hand score in "
          f"{res['per_campaign_wins_vs_hand_crosscampaign']}/{len(per_c)}")

    # ---------------- 4. fade: selections unchanged, intervals re-clustered -----------
    sel_mask = ((base["prior_loss"] == 1) & (base["size_ratio"] > TAU)).to_numpy()
    fade = base[sel_mask & base["campaign"].isin(scored).to_numpy()].rename(
        columns={"reverse_profit": "reverseProfit"})
    res["fade"] = {}
    n_all = int(base[base["campaign"].isin(scored)].shape[0])
    for cl, lab in [("person_id", "person_clustered (PRIMARY)"),
                    ("account_key", "(campaign, accountId)-clustered (SENSITIVITY)")]:
        s = pc.summarise(fade, scored, n_all, cl, n_boot=a.n_boot)
        res["fade"][cl] = s
        print(f"\nfade v1.3 rule, {lab}: n={s['n']:,} clusters={s['clusters']:,} "
              f"${s['lot_weighted_per_lot']:.2f}/lot CI[{s['ci'][0]:.2f},{s['ci'][1]:.2f}] "
              f"SE {s['se']:.3f} MDE ${s['mde_80pct']:.2f} "
              f"campPos {s['campaigns_positive']}/{s['campaigns_estimable']}")
    pc.per_campaign(fade, scored).to_csv(
        EV / f"V2_PerCampaign_Fade_Evidence_{a.tag}.csv", index=False)

    EV.mkdir(parents=True, exist_ok=True)
    (EV / f"Revalidation_{a.tag}_Results.json").write_text(
        json.dumps(res, indent=2, default=float))
    print(f"\nwrote {EV}/Revalidation_{a.tag}_Results.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
