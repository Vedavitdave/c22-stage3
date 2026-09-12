#!/usr/bin/env python3
"""Model A -- interpretable breach-risk model. Campaigns 33-66 only.

Four declared configurations, no more. Expanding campaign walk-forward: for campaign c,
everything -- imputation, scaling, cohort habit constants, the volatility cut, the model
itself -- is fitted on campaigns STRICTLY EARLIER than c, then c is predicted once.

The incumbent hand-built score is run on the SAME rows, two ways:
  H-matched  declared weights unchanged, on the sprint's within-campaign habit inputs,
             with its two distribution-dependent cuts re-fitted inside each training
             window. This is the like-for-like comparison.
  H-frozen   the same declared weights and inputs with the constants frozen at their
             deployed values, to show the re-fitting is not what moves the number.
Neither is a fitted candidate: the hand score's weights are declared, not learned, so
neither consumes a slot from the sprint's budget of 12.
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
sys.path.insert(0, str(HERE))
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
MIN_TRAIN_CAMPAIGNS = 5
SEED = 42

CORE = (["size_ratio", "log_size_ratio", "prior_loss", "prior_loss_streak", "trade_number",
         "n_prior_open_campaign", "n_prior_closed_campaign", "equity_at_open",
         "in_drawdown", "drawdown_used_frac", "history_eligible"]
        + ["p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp", "n_prior_stops_campaign"]
        + ["mkt_vol_30m", "mkt_bar_age_min"])

CONFIGS = {
    "SPR-A1": dict(penalty="l2", C=1.0, spline=False),
    "SPR-A2": dict(penalty="l2", C=0.1, spline=False),
    "SPR-A3": dict(penalty="l1", C=0.1, spline=False),
    "SPR-A4": dict(penalty="l2", C=1.0, spline=True),
}

# declared hand-score weights, copied unchanged from prototype/breach_score.py
POINTS = {"SIZE_ESCALATION": 25, "SIZE_ESCALATION_HIGH": 35, "LOSS_STATE": 15,
          "LOSS_STREAK": 10, "NO_STOP_HABIT": 15, "WIDE_STOP_HABIT": 10,
          "IN_DRAWDOWN": 15, "NEAR_BREACH": 25, "VOL_SPIKE": 10}
FROZEN = {"wide_stop_ell_cut": None, "vol_cut": None}     # filled from the frozen json


def spline_cols(df: pd.DataFrame) -> pd.DataFrame:
    """Discrete-time hazard: let the baseline vary with position in the campaign."""
    tn = df["trade_number"].clip(upper=40).to_numpy(float)
    out = pd.DataFrame(index=df.index)
    for knot in (3, 10, 20):
        out[f"tn_gt_{knot}"] = np.maximum(tn - knot, 0.0)
    out["log_trade_number"] = np.log1p(tn)
    return out


def design(base: pd.DataFrame, habits: pd.DataFrame, use_spline: bool) -> pd.DataFrame:
    X = pd.concat([base[[c for c in CORE if c in base.columns]],
                   habits[[c for c in CORE if c in habits.columns]]], axis=1)
    X = X[[c for c in CORE]]
    if use_spline:
        X = pd.concat([X, spline_cols(base)], axis=1)
    return sf.assert_no_banned_column(X)


def hand_score(base: pd.DataFrame, habits: pd.DataFrame, wide_cut: float,
               vol_cut: float) -> pd.Series:
    sr = base["size_ratio"]
    high = (sr > 2.5).fillna(False)
    mid = ((sr > 1.3) & ~high).fillna(False)
    pts = pd.Series(0.0, index=base.index)
    pts += mid * POINTS["SIZE_ESCALATION"] + high * POINTS["SIZE_ESCALATION_HIGH"]
    pts += (base["prior_loss"] == 1).fillna(False) * POINTS["LOSS_STATE"]
    pts += (base["prior_loss_streak"] >= 2) * POINTS["LOSS_STREAK"]
    pts += (habits["p_sl"] < 0.5).fillna(False) * POINTS["NO_STOP_HABIT"]
    pts += (habits["ell_hat_sl"] > wide_cut).fillna(False) * POINTS["WIDE_STOP_HABIT"]
    eq = base["equity_at_open"]
    near = (eq < 4900.0).fillna(False)
    dd = ((eq < 5000.0) & ~near).fillna(False)
    pts += dd * POINTS["IN_DRAWDOWN"] + near * POINTS["NEAR_BREACH"]
    pts += (base["mkt_vol_30m"] >= vol_cut).fillna(False) * POINTS["VOL_SPIKE"]
    return pts.clip(upper=100)


def fit_predict_fold(tr: pd.DataFrame, te: pd.DataFrame, cfg: dict,
                     habits_tr: pd.DataFrame, habits_te: pd.DataFrame,
                     perm_rng: np.random.Generator | None = None):
    Xtr = design(tr, habits_tr, cfg["spline"])
    Xte = design(te, habits_te, cfg["spline"])
    med = Xtr.median(numeric_only=True)                 # imputation fitted on TRAIN only
    Xtr = Xtr.fillna(med); Xte = Xte.fillna(med)
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1.0)      # scaling fitted on TRAIN only
    Ztr = (Xtr - mu) / sd
    Zte = (Xte - mu) / sd
    m = LogisticRegression(penalty=cfg["penalty"], C=cfg["C"], solver="liblinear",
                           class_weight="balanced", max_iter=2000, random_state=SEED)
    m.fit(Ztr, tr["breach_proxy"])
    p = m.predict_proba(Zte)[:, 1]
    perm = {}
    if perm_rng is not None and te["breach_proxy"].nunique() > 1:
        # Permutation importance: PR-AUC lost when one column is shuffled in the TEST
        # fold. No refit -- the model is the one already counted against the budget.
        baseline = average_precision_score(te["breach_proxy"], p)
        for col in Zte.columns:
            Z2 = Zte.copy()
            Z2[col] = perm_rng.permutation(Z2[col].to_numpy())
            perm[col] = baseline - average_precision_score(
                te["breach_proxy"], m.predict_proba(Z2)[:, 1])
    return p, dict(zip(Xtr.columns, m.coef_[0])), m.intercept_[0], perm


def platt(scores_tr, y_tr, scores_te):
    """Map the hand score's points onto a probability, fitted on TRAIN campaigns only.

    Not a candidate model -- it does not change what the hand score ranks, only the scale
    Brier is computed on. Without it a Brier comparison would be a unit mismatch.
    """
    m = LogisticRegression(C=1e6, solver="liblinear", max_iter=1000)
    m.fit(np.asarray(scores_tr).reshape(-1, 1), y_tr)
    return m.predict_proba(np.asarray(scores_te).reshape(-1, 1))[:, 1]


def walk_forward(base: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    campaigns = sorted(base["campaign"].unique())
    scored = campaigns[MIN_TRAIN_CAMPAIGNS:]
    print(f"[walk-forward] {len(campaigns)} campaigns; training window >= "
          f"{MIN_TRAIN_CAMPAIGNS}; scored: {scored[0]}-{scored[-1]} ({len(scored)})")
    out = []
    coefs = {k: [] for k in CONFIGS}
    perms = {k: [] for k in CONFIGS}
    rng = np.random.default_rng(SEED)
    for c in scored:
        tr = base[base["campaign"] < c]
        te = base[base["campaign"] == c]
        cohort = sf.fit_cohort_habits_from_base(tr)          # TRAIN only
        htr = sf.apply_cohort_habits(tr, cohort)
        hte = sf.apply_cohort_habits(te, cohort)
        wide_cut = float(np.nanquantile(htr["ell_hat_sl"], 0.75))
        vol_cut = float(np.nanquantile(tr["mkt_vol_30m"].dropna(), 0.80))

        row = te[["accountId", "campaign", "amount", "breach_proxy", "reverse_profit",
                  "prior_loss", "size_ratio", "log_size_ratio", "prior_loss_streak",
                  "in_drawdown", "drawdown_used_frac", "n_prior_closed_campaign",
                  "equity_at_open", "trade_number", "mkt_vol_30m"]].copy()
        for k in ("p_sl", "p_tp", "ell_hat_sl", "ell_hat_tp", "n_prior_stops_campaign"):
            row[k] = hte[k]
        row["h_matched"] = hand_score(te, hte, wide_cut, vol_cut)
        row["h_frozen"] = hand_score(te, hte, FROZEN["wide_stop_ell_cut"], FROZEN["vol_cut"])
        hs_tr = hand_score(tr, htr, wide_cut, vol_cut)
        row["h_matched_prob"] = platt(hs_tr, tr["breach_proxy"], row["h_matched"])
        row["abstain"] = (te["n_prior_closed_campaign"] == 0).to_numpy()

        for name, cfg in CONFIGS.items():
            p, coef, b0, perm = fit_predict_fold(tr, te, cfg, htr, hte, rng)
            row[name] = p
            coefs[name].append(pd.Series(coef, name=c))
            if perm:
                perms[name].append(pd.Series(perm, name=c))
        out.append(row)
    wf = pd.concat(out)
    return (wf, {k: pd.DataFrame(v) for k, v in coefs.items()},
            {k: pd.DataFrame(v) for k, v in perms.items()})


def band(p: pd.Series, q=(0.5, 0.75, 0.9)) -> pd.Series:
    cuts = p.quantile(list(q)).to_numpy()
    return pd.Series(np.digitize(p.to_numpy(), cuts), index=p.index)


def evaluate(wf: pd.DataFrame, col: str, prob_col: str | None = None) -> dict:
    m = ~wf["abstain"]
    y = wf.loc[m, "breach_proxy"].to_numpy()
    s = wf.loc[m, col].to_numpy()
    pr = float(average_precision_score(y, s))
    roc = float(roc_auc_score(y, s))
    p = wf.loc[m, prob_col or col].to_numpy()
    bri = float(brier_score_loss(y, np.clip(p, 0, 1)))
    b = band(wf.loc[m, col])
    rates = wf.loc[m].groupby(b.to_numpy())["breach_proxy"].mean()
    top = float(rates.iloc[-1] / y.mean())
    mono = bool(rates.is_monotonic_increasing)
    per_c = wf.loc[m].groupby("campaign").apply(
        lambda g: (float(average_precision_score(g["breach_proxy"], g[col]))
                   if g["breach_proxy"].nunique() > 1 else np.nan), include_groups=False)
    return dict(pr_auc=pr, roc_auc=roc, brier=bri, top_band_lift=top,
                band_rates=[float(x) for x in rates.to_numpy()],
                band_monotone=mono,
                campaign_pr_auc_min=float(per_c.min()), campaign_pr_auc_med=float(per_c.median()),
                campaign_pr_auc_iqr=float(per_c.quantile(.75) - per_c.quantile(.25)),
                campaigns_scored=int(per_c.notna().sum()),
                n_rows=int(m.sum()), abstention_rate=float(wf["abstain"].mean()),
                base_rate=float(y.mean()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="stage4/innovation/evidence")
    a = ap.parse_args()
    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert base["campaign"].max() == 66, "SCOPE ERROR"
    print(f"[scope] max campaign in base matrix: {int(base['campaign'].max())}")

    frozen = json.loads(Path("stage4/prototype/breach_score_constants.json").read_text())
    FROZEN["wide_stop_ell_cut"] = float(frozen["wide_stop_ell_cut"])
    FROZEN["vol_cut"] = float(frozen["vol_cut"])
    print(f"[frozen incumbent constants] wide_stop_ell_cut={FROZEN['wide_stop_ell_cut']:.5f} "
          f"vol_cut={FROZEN['vol_cut']:.6f}")

    wf, coefs, perms = walk_forward(base)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    wf.drop(columns=["accountId"]).to_pickle(CACHE / "model_a_wf.pkl")
    wf.to_pickle(CACHE / "model_a_wf_keyed.pkl")        # account-keyed: cache only

    res = {}
    for name in ["h_frozen", "h_matched"] + list(CONFIGS):
        prob = "h_matched_prob" if name == "h_matched" else None
        res[name] = evaluate(wf, name, prob)
        r = res[name]
        print(f"{name:>10}  PR-AUC {r['pr_auc']:.4f}  ROC {r['roc_auc']:.4f}  "
              f"Brier {r['brier']:.4f}  topLift {r['top_band_lift']:.3f}  "
              f"mono {str(r['band_monotone']):>5}  campMin {r['campaign_pr_auc_min']:.3f}")
    res["_meta"] = dict(scored_campaigns=sorted(int(c) for c in wf["campaign"].unique()),
                        n_scored=int(wf["campaign"].nunique()),
                        rows=int(len(wf)), max_campaign=int(base["campaign"].max()),
                        min_train_campaigns=MIN_TRAIN_CAMPAIGNS, seed=SEED,
                        note=("Brier for h_frozen is computed on points/100, which is a score "
                              "and not a probability; h_matched is Platt-scaled on training "
                              "campaigns only so the Brier comparison is like-for-like."))
    (out / "ModelA_Results.json").write_text(json.dumps(res, indent=2))
    for k, t in coefs.items():
        t.to_csv(out / f"ModelA_{k}_coefficients_by_campaign.csv")
    for k, t in perms.items():
        if len(t):
            t.to_csv(out / f"ModelA_{k}_permutation_importance_by_campaign.csv")

    # calibration, in deciles of predicted probability, on non-abstaining rows
    calib = {}
    m = ~wf["abstain"]
    for name in ["h_matched_prob"] + list(CONFIGS):
        q = pd.qcut(wf.loc[m, name], 10, labels=False, duplicates="drop")
        g = wf.loc[m].groupby(q)
        calib[name] = {"mean_predicted": [float(x) for x in g[name].mean()],
                       "observed_rate": [float(x) for x in g["breach_proxy"].mean()],
                       "n": [int(x) for x in g.size()]}
    (out / "ModelA_Calibration.json").write_text(json.dumps(calib, indent=2))
    print(f"\nwrote {out/'ModelA_Results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
