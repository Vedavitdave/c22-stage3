#!/usr/bin/env python3
"""Emit the one canonical figures table every Stage 4 document must quote.

    python make_canonical_figures.py --evidence-dir ../evidence \
        --out ../evidence/Stage4_Canonical_Figures.md

WHY THIS FILE EXISTS
--------------------
Numbers drifted. Early drafts quoted an MDE of $27.81 while the full-bootstrap
evidence said $27.96; a slope p-value of 0.180 against a saved 0.1754; a slope
interval of [-13.37, +33.99] against a saved [-12.52, +33.04]. None of those gaps
was large, and that is exactly what makes them dangerous -- a reader cannot tell
a rounding slip from a different analysis, so every figure becomes a little less
trustworthy.

The cause was quoting from reduced-bootstrap runs (B = 800, used to keep the
notebook fast) alongside the full B = 2,000 evidence. The fix is this file: it
reads the SAVED CANONICAL EVIDENCE and prints the governing values. Every
stakeholder-facing document quotes these and nothing else, and this script can be
re-run to prove they still match.

CANONICAL means: B = 2,000, seed 42, the full run recorded under
stage4/evidence/, against the frozen model artifact. Reduced-bootstrap values may
appear ONLY inside the notebook, clearly labelled as a faster QA pass.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

STAGE3_MDE = 229.11
HYPOTHESISED = 35.83


def f(x, d=2, sign=True):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "undefined"
    return f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    E = Path(a.evidence_dir)

    pw = pd.read_csv(E / "Stage4_Power_and_Coverage.csv")
    dev = pd.read_csv(E / "Stage4_Development_Readout.csv")
    tiers = pd.read_csv(E / "Stage4_Escalation_Tiers.csv")
    cand = pd.read_csv(E / "Stage4_Development_Candidates.csv")
    slope = json.loads((E / "Stage4_Secondary_Slope.json").read_text())
    conc = json.loads((E / "Stage4_Concentration_Check.json").read_text())
    hist = json.loads((E / "Stage4_Historical_WalkForward.json").read_text())
    risk = json.loads((E / "Stage4_Engine_Risk_Evaluation.json").read_text())
    meta = json.loads((E / "Stage4_Calibration_Run_Metadata.json").read_text())
    sealed_path = E / "Stage4_Sealed_Counts.json"
    sealed = json.loads(sealed_path.read_text()) if sealed_path.exists() else None

    L = ["# Stage 4 canonical figures", "",
         f"Generated {datetime.now(timezone.utc).isoformat()} by "
         f"`stage4/code/make_canonical_figures.py` from the saved evidence.", "",
         "**These are the governing values. Every Stage 4 document quotes these and "
         "nothing else.** Any figure elsewhere that disagrees is wrong, not an "
         "alternative.", "",
         "| | |", "|---|---|",
         f"| bootstrap | **B = {meta.get('n_boot', 2000):,}, seed "
         f"{meta.get('seed', 42)}**, accounts resampled whole |",
         f"| model artifact | `{meta.get('artifact_sha256','')[:16]}…` |",
         f"| run | {meta.get('run_utc','')} |",
         f"| environment | python {meta.get('python','')}, pandas "
         f"{meta.get('pandas','')}, numpy {meta.get('numpy','')} |",
         f"| campaigns read | 33–66 only |", "",
         "Reduced-bootstrap values (B = 800) appear only inside the development "
         "notebook, labelled there as a faster QA pass. They are not governing and "
         "must not be quoted.", "",
         "---", "", "## 1. Power — the projected MDE", ""]

    if sealed:
        L += [f"**Projection basis: C22's supplied Campaign 67–82 counts** — "
              f"{sealed['holdout_trades']:,} trade rows across "
              f"{sealed['holdout_accounts']} unique accounts (metadata only; no "
              f"outcome was read). Selection rates and outcome variance still come "
              f"from campaigns 33–66.", "",
              "| τ | dev coverage | projected selected trades | projected selected accounts | **MDE @80%** | power at $35.83 |",
              "|---|---|---|---|---|---|"]
        for r in sealed["rows"]:
            mark = " **(locked)**" if r["threshold"] == sealed["locked_threshold"] else ""
            L.append(f"| {r['threshold']}{mark} | {100*r['dev_trade_coverage']:.2f}% | "
                     f"{r['proj_selected_trades']:,} | {r['proj_selected_accounts']:,} | "
                     f"**${r['mde_per_lot_80pct']:,.2f}** | "
                     f"{100*r['power_at_hypothesised']:.1f}% |")
        lk = [r for r in sealed["rows"] if r["threshold"] == sealed["locked_threshold"]][0]
        L += ["", f"**At the locked τ = {sealed['locked_threshold']}: MDE "
                  f"${lk['mde_per_lot_80pct']:,.2f}/lot, power "
                  f"{100*lk['power_at_hypothesised']:.1f}%** at the Stage 2-sized "
                  f"+${HYPOTHESISED}/lot. Against Stage 3's ${STAGE3_MDE} that is "
                  f"**{STAGE3_MDE/lk['mde_per_lot_80pct']:.1f}× better**.", "",
              "The standard error is rescaled by the ACCOUNT count alone. The holdout "
              "carries more trades per account than a development window does, which "
              "would shrink it a little further; that benefit is deliberately left on "
              "the table, so this errs pessimistic rather than flattering.", ""]

    L += ["### Pre-supply 16-campaign window projection (superseded, kept for audit)", "",
          "| τ | dev coverage | proj trades | proj accounts | MDE @80% | power at $35.83 |",
          "|---|---|---|---|---|---|"]
    for _, r in pw.iterrows():
        mark = " (locked)" if r["is_locked"] else ""
        L.append(f"| {r['threshold']}{mark} | {100*r['dev_coverage_all']:.2f}% | "
                 f"{int(r['proj_holdout_trades']):,} | {int(r['proj_holdout_accounts']):,} | "
                 f"${r['mde_per_lot_80pct_methodB']:,.2f} | "
                 f"{100*r['power_at_hypothesised_B']:.1f}% |")
    lk = pw[pw.is_locked].iloc[0]
    L += ["", f"Equal-weighted MDE at the locked threshold (the protocol v1.0 basis, "
              f"before C22's lot-weighting ruling): "
              f"**${lk['mde_per_lot_80pct_equal_weighted']:,.2f}/lot**. Stage 3's own "
              f"method: ${lk['mde_per_lot_80pct_methodA']:,.2f}/lot — the standard "
              f"error of a different estimator, quoted only for continuity.", "",
          "---", "", "## 2. Primary test — development values (NOT a validation)", ""]

    g = cand[cand.candidate == "P4_GATE"].iloc[0]
    L += ["| | |", "|---|---|",
          f"| n selected | {int(g['n_selected']):,} ({100*g['coverage_all']:.2f}% of all trades) |",
          f"| accounts / lots | {int(g['accounts'])} / {g['lots']:,.2f} |",
          f"| **lot-weighted per-lot** | **{f(g['effect_per_lot'])}** |",
          f"| 95% CI | [{f(g['ci_low'])}, {f(g['ci_high'])}] |",
          f"| two-sided p | {g['p_value']:.4f} |",
          f"| equal-weighted (comparability) | {f(g['equal_weighted_per_lot'])} |",
          f"| campaigns positive | {int(g['campaigns_positive'])}/34 |",
          f"| verdict | {g['verdict']} |", "",
          "### Threshold sweep (development, lot-weighted)", "",
          "| τ | n | coverage | lot-weighted | 95% CI | p | equal-weighted |",
          "|---|---|---|---|---|---|---|"]
    for _, r in dev.iterrows():
        mark = " **(locked)**" if r["is_locked"] else ""
        L.append(f"| {r['threshold']}{mark} | {int(r['n']):,} | {100*r['coverage']:.2f}% | "
                 f"{f(r['lot_weighted_per_lot'])} | [{f(r['ci_low'])}, {f(r['ci_high'])}] | "
                 f"{r['p_value']:.4f} | {f(r['equal_weighted_per_lot'])} |")

    L += ["", "---", "", "## 3. Secondary slope test — pre-registered supporting evidence", "",
          "| | |", "|---|---|",
          f"| statistic | {slope['statistic']} |",
          f"| **slope** | **{f(slope['slope_per_log_unit'])} $/lot per unit of log(size_ratio)** |",
          f"| 95% CI | [{f(slope['ci_low'])}, {f(slope['ci_high'])}] |",
          f"| one-sided 95% lower bound | {f(slope['one_sided_lower_95'])} |",
          f"| **one-sided p** | **{slope['p_value_one_sided']:.4f}** (α = {slope['alpha']}) |",
          f"| n / accounts | {slope['n']:,} / {slope['accounts']} |",
          f"| supported on development | {slope['supported']} |",
          f"| retained for the holdout | {not slope['dropped']} |", "",
          "---", "", "## 4. Concentration check — the gate that retained the slope test", "",
          "| | |", "|---|---|",
          f"| population | 2× step-up, n = {conc['n']:,}, {conc['accounts']} accounts |",
          f"| pooled lot-weighted | {f(conc['pooled_per_lot'])}, 95% CI "
          f"[{f(conc['pooled_ci'][0])}, {f(conc['pooled_ci'][1])}] |",
          f"| campaigns positive | {conc['campaigns_positive']}/{conc['campaigns_with_trades']} "
          f"(sign p = {conc['sign_test_p']:.4f}) — reported, not a trigger |",
          f"| top-3 contributors | campaigns {conc['top3_campaigns']} |",
          f"| **after removing top 3** | **{f(conc['drop3_per_lot'])}**, 95% CI "
          f"[{f(conc['drop3_ci'][0])}, {f(conc['drop3_ci'][1])}] |",
          f"| **top-2 share of pooled** | **{conc['share_top2']:.4f}** |",
          f"| trigger (a) disappearance | {conc['trigger_a_disappearance']} |",
          f"| trigger (b) concentration | {conc['trigger_b_concentration']} |",
          f"| **decision** | **{conc['decision']}** |", "",
          "---", "", "## 5. Descriptive escalation tiers — no verdict", "",
          "| tier | n | accounts | lot-weighted | 95% CI | equal-weighted |",
          "|---|---|---|---|---|---|"]
    for _, r in tiers.iterrows():
        L.append(f"| {r['tier']} | {int(r['n']):,} | {int(r['accounts'])} | "
                 f"{f(r['lot_weighted_per_lot'])} | [{f(r['ci_low'])}, {f(r['ci_high'])}] | "
                 f"{f(r['equal_weighted_per_lot'])} |")

    L += ["", "---", "", "## 6. Historical walk-forward 33–66 — supporting evidence", "",
          "| | n | accounts | coverage | lot-weighted | 95% CI | p | campaigns + |",
          "|---|---|---|---|---|---|---|---|"]
    for label, key in (("loss-state gate (fade)", "gate"),
                       ("after-a-win (do-not-fade, descriptive)", "after_win")):
        s = hist[key]
        L.append(f"| {label} | {s['n']:,} | {s['accounts']} | "
                 f"{100*s['coverage_all']:.2f}% | {f(s['lot_weighted_per_lot'])} | "
                 f"[{f(s['ci_low'])}, {f(s['ci_high'])}] | {s['p_value']:.4f} | "
                 f"{s['campaigns_positive']}/{s['n_campaigns']} |")
    gap = hist["gate"]["lot_weighted_per_lot"] - hist["after_win"]["lot_weighted_per_lot"]
    L += ["", f"Gap (loss-state minus after-win): **{f(gap)}/lot**. Campaigns "
              f"{hist['campaigns_excluded_no_history']} excluded for want of "
              f"calibration history; {hist['n_scoreable_trades']:,} scoreable trades.", "",
          "---", "", "## 7. Unified engine — development", "",
          f"Risk-tier ordering: **{risk['ordering']}** — " +
          " → ".join(f"{k} {v}%" for k, v in risk["live_tier_rates"].items()) + ".", "",
          f"Abstention rate **{100*risk['abstention_rate']:.2f}%**. Confidence: " +
          ", ".join(f"{k} {v:,}" for k, v in risk["confidence_distribution"].items()) + ".", "",
          "---", "",
          "**Campaigns 67–82 outcome seal: INTACT.** No outcome, summary, effect or "
          "statistic from those campaigns has been viewed, retained, or used in any "
          "design decision. The only Campaign 67–82 information anywhere in this "
          "project is the row and account COUNT metadata in §1, read under C22's "
          "explicit authorisation from the `accountId` column alone.",
          ]
    Path(a.out).write_text("\n".join(L) + "\n")
    print(f"wrote {a.out} ({len(L)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
