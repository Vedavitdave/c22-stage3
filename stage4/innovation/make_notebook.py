#!/usr/bin/env python3
"""Generate the sprint's development-only notebook, then execute it.

The notebook is a READER'S PATH through work the scripts already did, not a second
implementation. It imports the same modules and quotes the same saved evidence, so it
cannot drift into showing different numbers from the committed artefacts.
"""
from __future__ import annotations
import sys
from pathlib import Path
import nbformat as nbf

OUT = Path("stage4/innovation/notebooks")
MD, CODE = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
MD("""# C22 Stage 4 — innovation sprint, development notebook

**Campaigns 33–66 only. Campaigns 67–82 are sealed and are not opened anywhere in this notebook.**

This is a reader's path through the sprint. It imports the same modules the scripts use and
quotes the same saved evidence, so it cannot show different numbers from the committed
artefacts. Nothing is re-fitted here.

Order: scope check → what the User Data actually contains → Model A → Model B → Model C →
the promotion criteria → the decision."""),

CODE("""import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd

REPO = Path.cwd()
while not (REPO / "stage4" / "innovation").exists() and REPO != REPO.parent:
    REPO = REPO.parent
sys.path.insert(0, str(REPO / "stage4" / "innovation"))
sys.path.insert(0, str(REPO / "stage4" / "code"))
EV = REPO / "stage4" / "innovation" / "evidence"
CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))

import seal, sprint_features as sf
print("seal flag STAGE4_HOLDOUT_AUTHORIZED :", seal.STAGE4_HOLDOUT_AUTHORIZED)
print("holdout_authorized()               :", seal.holdout_authorized())"""),

MD("""## 1. Scope, asserted rather than asserted-to

The loader resolves campaign → file and applies the seal **before opening any file**. The
assertion below is the one every sprint script runs on startup."""),

CODE("""base = pd.read_pickle(CACHE / "sprint_base.pkl")
mx = int(base["campaign"].max())
assert mx == 66, f"SCOPE ERROR: max campaign is {mx}"
print(f"campaigns {int(base.campaign.min())}-{mx}  |  {len(base):,} trades  |  "
      f"{base.campaign.nunique()} campaigns")
print(f"breach-proxy positive rate: {base.breach_proxy.mean():.4f}")
print(f"loss-state rows: {int((base.prior_loss == 1).sum()):,}")"""),

MD("""## 2. What the User Data actually contains

The expectation going in was a trader-profile table. It is an identity table: `ACCOUNT`,
`EMAIL`, `IP ADDRESS`, and nothing else. No timestamps, so nothing establishes as-of
semantics, so nothing in it is provably known before a trade opens.

The finding that mattered more than the verdict is in the last two rows."""),

CODE("""u = json.loads((EV / "UserData_Audit_Facts.json").read_text())
for k in ["columns_present", "campaigns_with_a_file", "campaigns_in_33_66_without_a_file",
          "distinct_accounts", "distinct_emails",
          "accounts_in_more_than_one_campaign",
          "accounts_with_a_new_email_in_every_campaign",
          "median_campaigns_per_account", "median_distinct_emails_per_account"]:
    print(f"{k:<46} {u[k]}")"""),

MD("""**488 of 501 accounts carry a different email in every campaign they appear in.** Within a
campaign an account is one trader; across campaigns it is a reused slot.

Locked v1.3 is same-campaign on both clocks, so it is unaffected — and is not changed on the
strength of this. What it changes is the sprint: every cross-campaign account aggregate is
banned, `n_prior_stops_account` included, and Model B becomes trader-**state** archetypes
rather than persistent trader types."""),

MD("""## 3. Model A — the trained breach-risk model

Four declared configurations. Expanding campaign walk-forward: for campaign *c*, every
constant — imputation, scaling, cohort habit constants, the volatility cut, the model — is
fitted on campaigns strictly earlier than *c*.

Higher PR-AUC / ROC / lift is better; **lower Brier is better**."""),

CODE("""A = json.loads((EV / "ModelA_Results.json").read_text())
rows = [(k, A[k]["pr_auc"], A[k]["roc_auc"], A[k]["brier"], A[k]["top_band_lift"],
         A[k]["band_monotone"], A[k]["campaign_pr_auc_min"])
        for k in ["h_frozen", "h_matched", "SPR-A1", "SPR-A2", "SPR-A3", "SPR-A4"]]
t = pd.DataFrame(rows, columns=["model", "PR-AUC", "ROC-AUC", "Brier", "top-band lift",
                                "bands monotone", "worst campaign PR-AUC"]).set_index("model")
display(t.round(4))
print(f"base rate {A['h_matched']['base_rate']:.4f}  |  "
      f"scored campaigns {A['_meta']['n_scored']}  |  rows {A['_meta']['rows']:,}")"""),

MD("""All four trained configurations beat the incumbent on **both** PR-AUC and Brier, which was
the bar fixed in advance. `SPR-A3` (L1, C = 0.1) is best on both and is the sparsest.

Now the part that changes what we are allowed to claim about it."""),

CODE("""p = pd.read_csv(EV / "ModelA_SPR-A3_permutation_importance_by_campaign.csv", index_col=0)
c = pd.read_csv(EV / "ModelA_SPR-A3_coefficients_by_campaign.csv", index_col=0)
imp = pd.DataFrame({"median PR-AUC drop when shuffled": p.median(),
                    "median coefficient": c.median(),
                    "% folds zeroed by L1": (c == 0).mean().mul(100).round(0)})
display(imp.sort_values("median PR-AUC drop when shuffled", ascending=False).round(4))"""),

MD("""`drawdown_used_frac` loses **0.076** PR-AUC when shuffled; nothing else loses more than
**0.015**. The trained model beats the scorecard mainly by treating how much of the 4%
allowance is already spent as a continuous quantity instead of two coarse steps. That is a
genuine improvement and it is **not** a discovery of hidden behavioural structure.

![campaign stability](../figures/ModelA_Campaign_Stability.png)
![permutation importance](../figures/ModelA_Permutation_Importance.png)"""),

CODE("""cal = json.loads((EV / "ModelA_Calibration.json").read_text())
display(pd.DataFrame({"predicted (SPR-A3)": cal["SPR-A3"]["mean_predicted"],
                      "observed": cal["SPR-A3"]["observed_rate"],
                      "predicted (hand, Platt)": cal["h_matched_prob"]["mean_predicted"],
                      "observed ": cal["h_matched_prob"]["observed_rate"]}).round(3))"""),

MD("""The trained model's probabilities **run high in the middle deciles** — predicted 0.53,
observed 0.42 — because `class_weight="balanced"` was declared up front. Its ordering is what
a desk uses and the ordering is better; a calibration step fitted on training campaigns only
would fix the scale if C22 wants numbers that read as probabilities.

![calibration](../figures/ModelA_Calibration.png)"""),

MD("""## 4. Model B — trader-state archetypes

K = 4 primary, declared in advance; K = 3 and K = 5 are stability comparators and cannot be
promoted on the basis of results. The rule fixed before the numbers existed: ARI ≥ 0.30, no
cluster below 5% or above 60% of the median campaign."""),

CODE("""B = json.loads((EV / "ModelB_Results.json").read_text())
display(pd.DataFrame([(k, B[k]["mean_ari_consecutive_windows"], B[k]["min_median_share"],
                       B[k]["max_median_share"], B[k]["usable_by_declared_rule"])
                      for k in ("K3", "K4", "K5")],
                     columns=["K", "mean ARI", "smallest share", "largest share",
                              "usable by the declared rule"]).set_index("K").round(3))
display(pd.read_csv(EV / "ModelB_Archetype_Profiles_K4.csv", index_col=0).round(3))"""),

MD("""Named from **inputs only**: 0 steady-small, 1 escalating-after-loss, 2 fast-with-stops,
3 large-unstopped. Nothing is named from profitability.

![archetype profiles](../figures/ModelB_Archetype_Profiles.png)

Now the descriptive table that looks like a finding."""),

CODE("""ex = pd.DataFrame(B["exploratory_fade_by_archetype_K4"]).T
ex.index = ["0 steady-small", "1 escalating-after-loss", "2 fast-with-stops",
            "3 large-unstopped"]
display(ex.round(2))
print(B["exploratory_fade_note"])
print("\\nhistory coverage:")
display(pd.DataFrame(B["history_coverage_by_archetype_K4"]).T.round(3))"""),

MD("""**+$21.6 and +$23.1 per lot against −$9.5 and −$12.5.** That is the kind of table that goes
on a slide. Section 5 tests it properly.

Note also that archetype 0 holds 43% of rows and **34% of it has no closed history at all** —
a large part of the primary cluster is "we do not know this trader yet", not a behaviour type."""),

MD("""## 5. Model C — combined fade prioritisation

Four declared configurations, one unused contingency slot. The window is campaigns 43–66
rather than 38–66 because Model C's inputs must themselves be out-of-sample; paying five
campaigns for that guarantee is the correct trade."""),

CODE("""C = json.loads((EV / "ModelC_Results.json").read_text())
rows = []
for k in ["v13_baseline", "SPR-C1", "SPR-C2", "SPR-C3", "SPR-C4"]:
    r = C[k]
    rows.append((k, r["n"], 100 * r["coverage"], r["lot_weighted_per_lot"],
                 f"[{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]", r["mde_80pct"],
                 f"{r['campaigns_positive']}/{r['campaigns_estimable']}",
                 r["drop3_per_lot"], 100 * r["share_top2"],
                 r.get("paired_diff_vs_v13", float("nan"))))
display(pd.DataFrame(rows, columns=["rule", "trades", "coverage %", "$/lot", "95% CI",
                                    "MDE", "campaigns +", "drop top 3", "top-2 %",
                                    "diff vs v1.3"]).set_index("rule").round(2))
print("campaigns positive required:", C["v13_baseline"]["campaigns_required"], "of 24")"""),

MD("""`SPR-C3` — the archetype model — is the **worst** of the four. The striking descriptive split
in section 4 did not survive being asked to make a decision in advance. That is the sprint's
most useful negative result: found after the fact, it would have been written up as a finding.

`SPR-C2` adds the out-of-sample breach risk to `SPR-C1` and moves the economics by **26 cents
per lot**. Risk and fade answer different questions.

![per campaign](../figures/ModelC_Per_Campaign.png)
![concentration](../figures/ModelC_Concentration.png)

The concentration chart is the one to look at: both rules peak far above where they finish.
Most of what the good campaigns earn, the rest give back."""),

MD("""## 6. The twelve criteria, fixed before any of this existed"""),

CODE("""print((REPO / "stage4" / "innovation" /
       "C22_Stage4_Innovation_Model_Comparison.md").read_text().split(
       "## The twelve promotion criteria")[1])"""),

MD("""## 7. The decision

**Keep locked v1.3 as the fade rule.** Nothing cleared the bar; the best candidate fails four
criteria, and its claimed $9.49/lot is less than half the $19.43 this design can reliably
detect.

**Promote the trained risk model.** It passes its own pre-registered bar, and the source of
its lift is identified honestly.

**Report the account-identity finding to C22.** An accountId is a slot, not a person, across
campaigns — and it should be confirmed with them before anyone relies on it.

Campaigns 67–82 outcome seal: **INTACT**."""),
]

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3",
                             "language": "python"}
OUT.mkdir(parents=True, exist_ok=True)
clean = OUT / "C22_Stage4_Innovation_Sprint.ipynb"
nbf.write(nb, clean)
print("wrote", clean)

if "--execute" in sys.argv:
    from nbclient import NotebookClient
    nb2 = nbf.read(clean, as_version=4)
    NotebookClient(nb2, timeout=900, kernel_name="python3",
                   resources={"metadata": {"path": str(Path.cwd())}}).execute()
    ex = OUT / "C22_Stage4_Innovation_Sprint_EXECUTED.ipynb"
    nbf.write(nb2, ex)
    print("executed ->", ex)
