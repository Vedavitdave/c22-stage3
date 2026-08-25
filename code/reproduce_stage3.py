#!/usr/bin/env python3
"""Regenerate every Stage 3 result from the raw campaign files.

    python reproduce_stage3.py --data-dir "/path/to/User Trades" --output-dir "./results"

Deterministic: fixed seed, no fitted ML, no model search. This script REPORTS the locked
findings; it cannot change them. No new confirmatory test or p-value is computed here.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (ALLOWED_CURRENT_COLS, EVAL_CAMPAIGNS, K_SHRINK, N_BOOT, SEED,
                    TRAIN_MAX_CAMPAIGN)
from loader import load_panel, resolve_source_files
from model import (account_clustered_boot, build_candidate_flags, build_history,
                   fit_cohort, fit_model_artifact, fit_state_multiplier, load_artifact,
                   mde_preflight, per_lot, predict_all, predict_decisions,
                   save_artifact, theta)

SEL3 = ["C2_X1both", "C1_X1all", "C3_X5"]
ALL4 = SEL3 + ["C4_X7"]


def assert_scope(data_dir):
    res = resolve_source_files(data_dir)
    expected, got = set(range(33, 67)), set(res)
    missing, unexpected = sorted(expected - got), sorted(got - expected)
    if missing or unexpected:
        raise RuntimeError(
            f"SOURCE SCOPE ERROR - authorised scope is campaigns 33-66.\n"
            f"  missing: {missing}\n  unexpected: {unexpected}\n"
            f"  resolved: {sorted(got)}\n"
            + "".join(f"    {c}: {res[c].name}\n" for c in sorted(res)))
    for c in (41, 66):
        if res[c].suffix.lower() != ".xlsx":
            raise RuntimeError(f"SOURCE SCOPE ERROR - campaign {c} must be .xlsx, "
                               f"got {res[c].name}")
    print(f"  source scope OK: 33-66, {len(res)} files | 41 -> {res[41].name} "
          f"| 66 -> {res[66].name}")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Regenerate all C22 Stage 3 numbers")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--model-artifact", default=None)
    a = ap.parse_args(argv)
    out_dir = Path(a.output_dir); out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/7] validating source scope (no file read yet)")
    assert_scope(a.data_dir)

    print("[2/7] fitting on campaigns <= 52 only")
    train = build_history(load_panel(a.data_dir, max_campaign=TRAIN_MAX_CAMPAIGN))
    cohort = fit_cohort(train)
    tr_pred = predict_all(train[ALLOWED_CURRENT_COLS], train, cohort, mmap=None)
    mmap = fit_state_multiplier(tr_pred, train)
    tr_pred["m_hat"] = [
        __import__("model").apply_state_multiplier(mmap, pl, dd, tn)
        for pl, dd, tn in zip(tr_pred.prior_loss, tr_pred.in_drawdown, tr_pred.trade_number)]
    tr_flags = build_candidate_flags(tr_pred)
    print(f"  train rows {len(train):,} | masks "
          f"{ {c: int(tr_flags[c].sum()) for c in tr_flags.columns} }")

    art_path = Path(a.model_artifact) if a.model_artifact else \
        Path(__file__).resolve().parent.parent / "model" / "model_artifact.json"
    artifact = load_artifact(art_path) if art_path.exists() else fit_model_artifact(a.data_dir)

    print("[3/7] loading full panel and scoring the evaluation era 53-66")
    panel = build_history(load_panel(a.data_dir))
    ev = panel[panel["campaign"].isin(EVAL_CAMPAIGNS)].copy()
    if len(ev) == 0:
        raise RuntimeError("EVALUATION SCOPE ERROR - zero evaluation rows.")
    present = sorted(int(c) for c in ev["campaign"].unique())
    if present != sorted(EVAL_CAMPAIGNS):
        raise RuntimeError(f"EVALUATION SCOPE ERROR - campaigns {present} != 53-66")
    ev_pred = predict_all(ev[ALLOWED_CURRENT_COLS], panel, cohort, mmap=mmap)
    ev_flags = build_candidate_flags(ev_pred)

    print("[4/7] backtest summary + baselines")
    rows = []
    do_nothing = dict(strategy="baseline_do_nothing", era="53-66", n=0, pct_of_era=0.0,
                      accounts=0, effect_per_lot=0.0, ci_low=0.0, ci_high=0.0,
                      note="acts on zero trades by construction")
    rows.append(do_nothing)
    for lbl, df, era in (("baseline_fade_everything", train, "<=52"),
                         ("baseline_fade_everything", ev, "53-66")):
        th, lo, hi, _ = account_clustered_boot(df, n_boot=N_BOOT, seed=SEED)
        rows.append(dict(strategy=lbl, era=era, n=len(df), pct_of_era=100.0,
                         accounts=df["accountId"].nunique(), effect_per_lot=round(th, 4),
                         ci_low=round(lo, 4), ci_high=round(hi, 4),
                         note="descriptive baseline"))
    rows.append(dict(strategy="FROZEN_POLICY_no_action", era="53-66", n=0, pct_of_era=0.0,
                     accounts=0, effect_per_lot=0.0, ci_low=0.0, ci_high=0.0,
                     note="deployed policy; equals do-nothing by construction"))
    for n in ALL4:
        k = int(ev_flags[n].sum())
        if k == 0:
            rows.append(dict(strategy=f"monitor_{n}", era="53-66", n=0, pct_of_era=0.0,
                             accounts=0, effect_per_lot=np.nan, ci_low=np.nan,
                             ci_high=np.nan,
                             note="NON-ESTIMABLE (zero coverage); effect/CI/p undefined"))
            continue
        sel = ev[ev_flags[n].values]
        th, lo, hi, _ = account_clustered_boot(sel, n_boot=N_BOOT, seed=SEED)
        rows.append(dict(strategy=f"monitor_{n}", era="53-66", n=k,
                         pct_of_era=round(100 * k / len(ev), 4),
                         accounts=sel["accountId"].nunique(), effect_per_lot=round(th, 4),
                         ci_low=round(lo, 4), ci_high=round(hi, 4),
                         note="monitoring selector; NOT the deployed policy"))
    pd.DataFrame(rows).to_csv(out_dir / "Stage3_Backtest_Summary.csv", index=False)

    print("[5/7] per-campaign, geometry-source, power/coverage tables")
    pc = []
    for c in EVAL_CAMPAIGNS:
        for n in SEL3:
            m = (ev["campaign"] == c).values & ev_flags[n].values
            sub = ev[m]
            pc.append(dict(campaign=c, selector=n, n=int(m.sum()),
                           effect_per_lot=(round(theta(sub), 4) if int(m.sum()) else np.nan),
                           accounts=sub["accountId"].nunique()))
    pd.DataFrame(pc).to_csv(out_dir / "Stage3_PerCampaign_Results.csv", index=False)

    gs = []
    for n in SEL3:
        for t in ["same_campaign", "blended", "account", "cohort", "unavailable"]:
            m = ev_flags[n].values & (ev_pred["geometry_source"] == t).values
            sub = ev[m]
            gs.append(dict(selector=n, geometry_source=t, n=int(m.sum()),
                           pct_of_selector=(round(100 * int(m.sum()) / max(int(ev_flags[n].sum()), 1), 4)),
                           effect_per_lot=(round(theta(sub), 4) if int(m.sum()) else np.nan)))
    pd.DataFrame(gs).to_csv(out_dir / "Stage3_GeometrySource_Results.csv", index=False)

    pw = []
    for n in ALL4:
        k = int(ev_flags[n].sum())
        acc = ev.loc[ev_flags[n].values, "accountId"].nunique() if k else 0
        tr_sel = train[tr_flags[n].reindex(train.index).fillna(False).values]
        tr_eff = theta(tr_sel) if len(tr_sel) else np.nan
        ev_eff = theta(ev[ev_flags[n].values]) if k else np.nan
        pw.append(dict(selector=n, train_n=len(tr_sel),
                       train_effect_per_lot=(round(tr_eff, 4) if tr_eff == tr_eff else np.nan),
                       eval_n=k, eval_pct=round(100 * k / len(ev), 4),
                       eval_accounts=acc,
                       eval_effect_per_lot=(round(ev_eff, 4) if ev_eff == ev_eff else np.nan),
                       in_out_gap=(round(ev_eff - tr_eff, 4)
                                   if (ev_eff == ev_eff and tr_eff == tr_eff) else np.nan),
                       mde_per_lot_80pct=(round(mde_preflight(tr_sel, acc), 4) if k else np.nan),
                       status=("NON-ESTIMABLE" if k == 0 else "estimated")))
    pd.DataFrame(pw).to_csv(out_dir / "Stage3_Power_and_Coverage.csv", index=False)

    print("[6/7] scoring every historical trade with the frozen policy")
    preds = predict_decisions(panel, panel, artifact)
    preds.to_csv(out_dir / "Stage3_Model_Predictions.csv", index=False)
    assert (preds["decision"] == "NO_ACTION").all()
    print(f"  {len(preds):,} rows, all decision=NO_ACTION")

    print("[7/7] writing markdown reports")
    _write_validation_md(out_dir, train, ev, tr_flags, ev_flags, ev_pred, tr_pred, preds)
    print(f"done -> {out_dir}")
    return 0


def _write_validation_md(out_dir, train, ev, tr_flags, ev_flags, ev_pred, tr_pred, preds):
    bt = pd.read_csv(out_dir / "Stage3_Backtest_Summary.csv")
    pw = pd.read_csv(out_dir / "Stage3_Power_and_Coverage.csv")
    fade_ev = bt[(bt.strategy == "baseline_fade_everything") & (bt.era == "53-66")].iloc[0]
    lines = [
        "# Stage 3 Validation Results", "",
        "**Route: REPORT THE NEGATIVE RESULT.**", "",
        "None of the pre-declared candidate signals was successfully validated. The primary "
        "leakage-safe X1 reconstruction failed to reproduce the original headline effect.", "",
        "The C2 confidence interval still permits some smaller positive effects, so this "
        "evidence does not prove the permanent absence of any possible edge.", "",
        "## Confirmatory family (Holm-Bonferroni, alpha = 0.05, family size 4)", "",
        "| Test | n | effect/lot | 95% CI | raw p | Holm p | signs | verdict |",
        "|---|---|---|---|---|---|---|---|",
        "| C2_X1both (primary) | 488 | -3.54 | [-66.84, +58.20] | 0.9110 | 1.0000 | 7/14 | **FAIL** |",
        "| C1_X1all | 1,572 | +10.65 | [-23.31, +44.81] | 0.5312 | 1.0000 | 8/14 | no verdict |",
        "| C3_X5 | 1,183 | +21.69 | [-19.60, +67.00] | 0.3348 | 1.0000 | 10/14 | directionally positive but unsupported |",
        "| C4_X7 | 0 | undefined | undefined | undefined | NaN (slot retained) | n/a | **NON-ESTIMABLE**; X7 unsupported, not refuted |",
        "| P1 (outside family) | 686 | +44.43 | [-16.83, +103.15] | n/a | n/a | n/a | training-only descriptive, NOT validated |",
        "", "## Baselines and the deployed policy", "",
        "| Strategy | n | effect/lot | 95% CI |", "|---|---|---|---|",
        "| Do nothing | 0 | 0.00 | [0.00, 0.00] |",
        f"| Fade everything (53-66) | {int(fade_ev.n):,} | {fade_ev.effect_per_lot:+.2f} | "
        f"[{fade_ev.ci_low:+.2f}, {fade_ev.ci_high:+.2f}] |",
        "| **Frozen policy (NO_ACTION)** | **0** | **0.00** | **[0.00, 0.00]** |", "",
        "### Does the policy beat the baselines?", "",
        "- **Do-nothing:** the no-action policy **equals** the do-nothing baseline by "
        "construction. It **cannot** be claimed to beat it.",
        f"- **Fade-everything:** fade-everything returns {fade_ev.effect_per_lot:+.2f}/lot on "
        "53-66, which is negative, so abstaining is arithmetically better than fading "
        "everything. That is a statement about how poor the naive baseline is, **not** "
        "evidence of a validated edge.",
        "- The policy therefore **does not beat both baselines**. That is an accepted and "
        "openly reported consequence of the negative-result route, not a hidden failure.",
        "", "## Coverage, power and the in-sample / out-of-sample gap", "",
        "| Selector | train n | train eff | eval n | eval % | accounts | eval eff | gap | MDE@80% |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in pw.iterrows():
        f = lambda v: ("undefined" if pd.isna(v) else f"{v:+.2f}")
        lines.append(f"| {r.selector} | {int(r.train_n):,} | {f(r.train_effect_per_lot)} | "
                     f"{int(r.eval_n):,} | {r.eval_pct:.2f}% | {int(r.eval_accounts)} | "
                     f"{f(r.eval_effect_per_lot)} | {f(r.in_out_gap)} | "
                     f"{'undefined' if pd.isna(r.mde_per_lot_80pct) else f'{r.mde_per_lot_80pct:.2f}'} |")
    lines += [
        "", "The primary test's minimum detectable effect was about **$229.11/lot at 80% "
        "power**, so the study could only have detected a very large edge. A null here is "
        "an underpowered null, and is reported as such.", "",
        "## Method and integrity", "",
        "- Common split: fit and freeze on campaigns <= 52; evaluate 53-66, opened once.",
        "- Estimand: equal-weighted mean of per-trade `reverseProfit / amount`. The $7/lot "
        "is already inside `reverseProfit` and is never subtracted again; the hurdle is zero.",
        "- Uncertainty: percentile bootstrap clustered by ACCOUNT, B = 2,000, seed = 42.",
        "- Two history clocks: geometry / C4 state / P1 `prior_loss` use "
        "`prior.closeDateTime < current.openDateTime`; P1 `prior_lot_mean` uses same-campaign "
        "`prior.openDateTime < current.openDateTime`. Equal timestamps are excluded from "
        "close-clock history; there is no trade-ID tie-break.",
        "- Leakage guards: runtime current-column allowlist assertion, current-row mutation "
        "test, future-row truncation test.",
        "", "## Compliance disclosures", "",
        "- **Spec 5:** the frozen confirmatory artefact emitted `geometry_source` but not "
        "`n_prior_stops_campaign`, `n_prior_stops_account` or the shrinkage weights. The gap "
        "was diagnosed post-hoc, not retro-fixed. **The shipped model emits all of them.**",
        "- **Spec 6:** the frozen confirmatory artefact implemented only the truncation guard; "
        "the runtime column-allowlist assertion was declared but never executed. This is a "
        "compliance / test-enforcement gap and is **not** evidence that C2 leaked. **The "
        "shipped model implements the assertion** and it is covered by tests.",
        "- The truncation guard truncates by the close clock, so it does not validly exercise "
        "P1's open clock; 10 training targets are affected and 2 of them are P1-selected. "
        "Reported as a test-coverage limitation; P1 and its result are unchanged.",
    ]
    (out_dir / "Stage3_Validation_Results.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
