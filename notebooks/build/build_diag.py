import json, hashlib
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()
CONF_SHA = sha("/tmp/C22_Stage3_Validation_PATCHED.ipynb")
EXEC_SHA = sha("/tmp/C22_Stage3_Validation_EXECUTED_RETRY.ipynb")

cells=[]
def md(t): cells.append(("md",t))
def code(t): cells.append(("code",t))

md(r"""# C22 Stage 3 — Post-Holdout Diagnostics (APPEND-ONLY)

**Status: NOT EXECUTED. Gated by `DIAG_APPROVED = False`.**

This notebook is **append-only** and **subordinate** to the confirmatory artefact. It exists solely to
report analyses **already pre-declared in `C22_Stage3_Validation_Spec_LOCKED_v1.9.md`**.

## Standing results — FINAL, not revisited by anything in this notebook

| Test | Standing result |
|---|---|
| **C2 (primary)** | **FAIL — final and locked.** Nothing here revisits, re-tests, re-tunes or reinterprets it. |
| **C1** | Reported on its own construct terms; no verdict, no economic floor. |
| **C3** | **Directionally positive but unsupported.** |
| **C4** | **Non-estimable (zero coverage); original X7 remains unsupported, not refuted.** |
| **P1** | **Training-only descriptive. Not validated. Cannot be described as validated.** |

## Hard constraints obeyed by this notebook

- **No new selector, threshold, outcome, subgroup, hypothesis or statistical test.**
- **No new confirmatory p-values.** Nothing here produces a p-value at all.
- No change to C2 / C1 / C3 / C4 or P1, or to any locked constant, history rule, Holm logic,
  bootstrap rule, verdict rule or reporting contract.
- All definitions are **executed from the confirmatory notebook itself** (hash-verified), not
  redefined here — so divergence is structurally impossible.
- Writes **no files** and mutates **no existing artefact**. Print-only.
- The executed retry notebook remains **the definitive confirmatory artefact**.

## Provenance

| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_Validation_PATCHED.ipynb` (definitions source) | `%s` |
| `C22_Stage3_Validation_EXECUTED_RETRY.ipynb` (definitive confirmatory) | `%s` |
""" % (CONF_SHA, EXEC_SHA))

md(r"""## D0. Gate, integrity check, and import of locked definitions → spec §6, §7

`DIAG_APPROVED` gates every cell that touches data. Definitions are executed **from the hash-verified
confirmatory notebook**; nothing is redefined here.""")
code('''DIAG_APPROVED = False   # <-- leave False. Set True only when the diagnostics plan is approved.

import json, hashlib, sys
from pathlib import Path
import numpy as np, pandas as pd

CONFIRMATORY_NB = Path.cwd() / "C22_Stage3_Validation_PATCHED.ipynb"
EXPECTED_SHA    = "%s"

def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

got = _sha(CONFIRMATORY_NB)
assert got == EXPECTED_SHA, (
    f"INTEGRITY FAILURE: confirmatory notebook hash {got} != expected {EXPECTED_SHA}. "
    "Diagnostics must not run against a modified confirmatory artefact.")
print("confirmatory notebook hash verified:", got[:16] + "...")

# Execute ONLY the definition cells of the confirmatory notebook (constants, helpers, predictor,
# C4 map, masks, estimand/bootstrap/Holm, audits, leakage tests) plus the load helper's def --
# never its data-loading statements, and never its 10c orchestration.
_nb = json.load(open(CONFIRMATORY_NB))
for _c in _nb["cells"]:
    if _c["cell_type"] != "code":
        continue
    _src = "".join(_c["source"])
    if "RUN = False" in _src or "def run_validation" in _src:
        continue                                   # 10c orchestration: never imported
    if "def load_campaigns_upto" in _src:          # take the function def only
        _src = _src[:_src.index("\\ntrain = add_history_labels")]
    exec(compile(_src, "<confirmatory-defs>", "exec"), globals())

for _k, _v in [("M_THRESHOLD", 1.5), ("M_MIN_SUPPORT", 50), ("FLOOR_PER_LOT", 26.00),
               ("CAMPAIGN_SIGN_MIN", 9), ("ALPHA", 0.05), ("N_BOOT", 2000), ("SEED", 42),
               ("K_SHRINK", 3), ("PRESENCE_CUT", 0.5), ("TRAIN_MAX_CAMPAIGN", 52)]:
    assert globals()[_k] == _v, f"locked constant drift: {_k}"
print("locked constants verified unchanged; definitions imported.")''' % CONF_SHA)

md(r"""## D1. Rebuild the locked pipeline (no new definitions) → spec §4, §5, §7

Re-derives exactly the quantities the confirmatory run produced, using the imported functions at the
locked `k = 3`. This is a **re-derivation, not a re-test** — no selector, threshold or statistic is
touched, and no p-value is computed anywhere in this notebook.""")
code('''def prepare():
    """Re-derive train/eval predictions and masks with the locked definitions (k = 3)."""
    train = add_history_labels(load_campaigns_upto(TRAIN_MAX_CAMPAIGN))
    cohort = fit_cohort(train)
    tr_pred = predict_all(train, train, cohort, mmap=None)
    mmap = fit_state_multiplier(tr_pred, train)
    tr_pred["m_hat"] = [apply_state_multiplier(mmap, pl, dd, tn) for pl, dd, tn in
                        zip(tr_pred.prior_loss, tr_pred.in_drawdown, tr_pred.trade_number)]
    tr_masks = build_masks(tr_pred)

    panel = add_history_labels(loader.load_panel())
    ev = panel[panel["campaign"].isin(EVAL_CAMPAIGNS)].copy()
    ev_pred = predict_all(ev[["accountId","campaign","openDateTime","amount","side"]], panel,
                          cohort, mmap=mmap)
    ev_masks = build_masks(ev_pred)
    return dict(train=train, cohort=cohort, tr_pred=tr_pred, tr_masks=tr_masks, mmap=mmap,
                panel=panel, ev=ev, ev_pred=ev_pred, ev_masks=ev_masks)

SEL3 = ["C2_X1both", "C1_X1all", "C3_X5"]        # C4 is non-estimable; not re-derived here''')

md(r"""## D2. Descriptive baselines: do-nothing and fade-everything → spec §8 ("Baselines are descriptive context only")

§8 states baselines are **descriptive context only**: no baseline-beating decision rule is part of
this validation and no baseline comparison joins the confirmatory family. Do-nothing is exactly
`0` by construction (no trade faded, no cost incurred).""")
code('''def d2_baselines(S):
    ev = S["ev"]; train = S["train"]
    print("D2. DESCRIPTIVE BASELINES (spec 8 -- context only, no decision rule, no test)")
    print(f"  do-nothing            : 0.00/lot by construction (hurdle is exactly zero)")
    print(f"  fade-everything EVAL  : {theta(ev):+.2f}/lot  (n={len(ev):,})")
    print(f"  fade-everything TRAIN : {theta(train):+.2f}/lot  (n={len(train):,})")
    for name in SEL3:
        sel = ev[S["ev_masks"][name].values]
        print(f"  {name:11s} eval effect {theta(sel):+8.2f}/lot | "
              f"vs fade-all {theta(sel)-theta(ev):+8.2f}/lot (descriptive difference, not a test)")''')

md(r"""## D3. Per-campaign effect table for C2, C1, C3 → spec §8 ("per-campaign breakdown across the 14 test campaigns")

Effects and counts per campaign, plus the **sign count** already reported by the confirmatory run.

**Deliberate omission for your review:** §8 also pre-declares "*plus a sign test*". A sign test would
produce a **new p-value**, which your constraints forbid. Sign **counts** are reported; the sign
**test** is omitted. Flagged rather than silently resolved.""")
code('''def d3_per_campaign(S):
    ev = S["ev"]; masks = S["ev_masks"]
    print("D3. PER-CAMPAIGN EFFECTS (spec 8) -- counts and effects only; NO sign-test p-value")
    hdr = f"  {'camp':>4} " + "".join(f"{n[:9]:>22}" for n in SEL3)
    print(hdr); print("  " + "-"*(len(hdr)-2))
    tally = {n: [0, 0] for n in SEL3}
    for c in EVAL_CAMPAIGNS:
        row = f"  {c:>4} "
        for n in SEL3:
            m = (ev["campaign"] == c).values & masks[n].values
            sub = ev[m]; t = theta(sub)
            row += f"{('n/a' if np.isnan(t) else f'{t:+8.2f}/lot'):>13}({int(m.sum()):>4})"
            if not np.isnan(t):
                tally[n][1] += 1; tally[n][0] += int(t > 0)
        print(row)
    print()
    for n in SEL3:
        print(f"  {n:11s} campaigns positive: {tally[n][0]}/{tally[n][1]} "
              f"(count only; pre-declared threshold for C2 was {CAMPAIGN_SIGN_MIN}/14)")''')

md(r"""## D4. Effect and coverage by `geometry_source` → spec §5 ("Required diagnostic: results reported broken down by geometry_source") and §8

§5 requires this explicitly: *"If the signal lives only in the `cohort` tier, it is a cohort-level
artefact rather than a trader-level behaviour, and must be reported as such."*""")
code('''def d4_by_source(S):
    ev = S["ev"]; masks = S["ev_masks"]; src = S["ev_pred"]["geometry_source"]
    print("D4. EFFECT AND COVERAGE BY geometry_source (spec 5 required diagnostic)")
    tiers = ["same_campaign", "blended", "account", "cohort", "unavailable"]
    print(f"  panel tiers: {src.value_counts().to_dict()}")
    for n in SEL3:
        print(f"\\n  {n}:")
        for t in tiers:
            m = masks[n].values & (src == t).values
            if int(m.sum()) == 0:
                print(f"    {t:14s} n=   0   (no coverage)"); continue
            sub = ev[m]
            print(f"    {t:14s} n={int(m.sum()):>4}   effect {theta(sub):+8.2f}/lot   "
                  f"{100*int(m.sum())/max(int(masks[n].sum()),1):5.1f}% of selector")''')

md(r"""## D5. Shrinkage sensitivity k ∈ {1, 3, 10} → spec §5 and §8 ("reported as robustness, never as selection")

§5: *"`k` is fixed at 3 by declaration. It is not tuned. Sensitivity to `k ∈ {1,3,10}` is reported as
robustness, never as selection."* **k = 3 remains the locked confirmatory value.** k = 1 and k = 10
are **NON-CONFIRMATORY** and cannot change any verdict. C4 is excluded (non-estimable at the locked
k; `m̂` does not depend on k).""")
code('''def d5_k_sensitivity(S):
    print("D5. SHRINKAGE SENSITIVITY k in {1,3,10} -- NON-CONFIRMATORY ROBUSTNESS ONLY (spec 5, 8)")
    print("    k = 3 is the locked confirmatory value. k = 1 and k = 10 change nothing.")
    panel, ev, cohort, mmap = S["panel"], S["ev"], S["cohort"], S["mmap"]
    tgt = ev[["accountId","campaign","openDateTime","amount","side"]]
    for k in K_ROBUST:
        pred_k = predict_all(tgt, panel, cohort, mmap=mmap, k=k)
        masks_k = build_masks(pred_k)
        tag = "LOCKED" if k == K_SHRINK else "non-confirmatory"
        line = f"  k={k:>2} [{tag:>16}] "
        for n in SEL3:
            sub = ev[masks_k[n].values]
            line += f"{n[:9]}: {theta(sub):+7.2f}/lot (n={int(masks_k[n].sum()):>4})  "
        print(line)''')

md(r"""## D6. Training versus holdout effect comparison → spec §8 ("in-sample (≤52) versus out-of-sample (53–66) gap reported explicitly")

Descriptive comparison of the same locked selectors on the two eras. P1 appears **training-only**, as
§2b requires; it makes **no holdout claim** and is **not validated**.""")
code('''def d6_train_vs_holdout(S):
    train, ev = S["train"], S["ev"]; trm, evm = S["tr_masks"], S["ev_masks"]
    print("D6. TRAIN (<=52) vs HOLDOUT (53-66) -- descriptive gap (spec 8)")
    print(f"  {'selector':12}{'train n':>9}{'train eff':>13}{'eval n':>9}{'eval eff':>13}{'gap':>13}")
    for n in SEL3:
        a = train[trm[n].reindex(train.index).fillna(False).values]
        b = ev[evm[n].values]
        ta, tb = theta(a), theta(b)
        gap = "n/a" if (np.isnan(ta) or np.isnan(tb)) else f"{tb-ta:+.2f}/lot"
        print(f"  {n:12}{len(a):>9}{ta:>+12.2f} {len(b):>9}{tb:>+12.2f} {gap:>13}")
    p1 = train[trm["P1"].reindex(train.index).fillna(False).values]
    print(f"\\n  P1 (TRAINING-ONLY DESCRIPTIVE; NOT VALIDATED; no holdout claim -- spec 2b): "
          f"n={len(p1)}  effect {theta(p1):+.2f}/lot")
    print(f"  C4_X7: non-estimable (zero coverage); X7 unsupported, not refuted -- no comparison.")''')

md(r"""## D7. Per-selector coverage and MDE → spec §8 ("coverage reported alongside edge" · "Power / MDE")

MDE uses **only** ≤52 account-level variance and eval **coverage counts** — no test-period outcome
enters it, exactly as §8 requires.""")
code('''def d7_coverage_mde(S):
    train, ev = S["train"], S["ev"]; trm, evm = S["tr_masks"], S["ev_masks"]
    print("D7. COVERAGE AND MDE (spec 8) -- MDE from <=52 variance + eval coverage only")
    print(f"  {'selector':12}{'eval n':>8}{'% eval':>8}{'accts':>7}{'MDE@80%':>12}")
    for n in SEL3 + ["C4_X7"]:
        ne = int(evm[n].sum())
        if ne == 0:
            print(f"  {n:12}{0:>8}{0.0:>8.2f}{0:>7}{'undefined':>12}   "
                  f"<- NON-ESTIMABLE (not zero effect)")
            continue
        acc = ev.loc[evm[n].values, "accountId"].nunique()
        tr_sel = train[trm[n].reindex(train.index).fillna(False).values]
        mde = mde_preflight(tr_sel, acc)
        print(f"  {n:12}{ne:>8}{100*ne/len(ev):>8.2f}{acc:>7}{mde:>11.2f}")''')

md(r"""## D8. Historical cross-check — refit ≤49, evaluate 50–66 → spec §7 ("labelled historical/non-confirmatory and cannot affect the locked verdict")

§7 requires that this split **refit every parameter on ≤49** before evaluating 50–66, and that the
result is **forbidden from affecting the locked verdict**.""")
code('''def d8_historical_crosscheck(S):
    print("D8. HISTORICAL CROSS-CHECK: refit <=49, evaluate 50-66 (spec 7)")
    print("    *** NON-CONFIRMATORY. Cannot and does not affect the locked C2 FAIL. ***")
    tr49 = add_history_labels(load_campaigns_upto(49))
    coh49 = fit_cohort(tr49)
    pr49 = predict_all(tr49, tr49, coh49, mmap=None)
    mmap49 = fit_state_multiplier(pr49, tr49)
    panel = S["panel"]
    ev2 = panel[panel["campaign"].between(50, 66)].copy()
    pred2 = predict_all(ev2[["accountId","campaign","openDateTime","amount","side"]], panel,
                        coh49, mmap=mmap49)
    m2 = build_masks(pred2)
    print(f"    refit on <=49: {len(tr49):,} rows | historical eval 50-66: {len(ev2):,} rows")
    for n in SEL3:
        sub = ev2[m2[n].values]
        print(f"    {n:12} n={int(m2[n].sum()):>5}  effect {theta(sub):+8.2f}/lot   "
              f"[historical / non-confirmatory]")''')

md(r"""## D9. Prior-history counts and shrinkage-weight diagnostics → spec §5 ("Published alongside every prediction: `n_prior_stops_campaign`, `n_prior_stops_account`, `geometry_source`, `w`")

**Compliance finding (reported, not fixed).** The confirmatory predictor emits `geometry_source` but
**does not emit `n_prior_stops_campaign`, `n_prior_stops_account` or the per-trade shrinkage weight
`w`**, which §5 requires be published alongside every prediction. That is a **§5 reporting-compliance
gap in the confirmatory artefact**.

It is **not** retro-fixed here: the confirmatory artefact stays frozen. The counts are instead
**recomputed diagnostically below**, using the identical close-clock eligibility rule and the same
`_account_arrays` helper. This recomputation **does not alter any prediction, selector or result**.""")
code('''def d9_history_diagnostics(S, sample=4000):
    """Diagnostic RECOMPUTATION of the spec-5 publication quantities. Alters nothing."""
    print("D9. PRIOR-HISTORY COUNTS AND SHRINKAGE WEIGHTS (spec 5 publication requirement)")
    print("    NOTE: recomputed here because the confirmatory predictor does not emit them.")
    print("    This is a reporting-compliance gap in the confirmatory artefact, reported not fixed.")
    panel, ev = S["panel"], S["ev"]
    hist_by = {a: _account_arrays(g) for a, g in panel.groupby("accountId", sort=False)}
    rng = np.random.default_rng(SEED)
    idx = ev.index.to_numpy()
    take = rng.choice(idx, size=min(sample, len(idx)), replace=False)
    rows = []
    for ix in take:
        t = ev.loc[ix]; H = hist_by[t["accountId"]]
        elig = H["tc"] < t["openDateTime"]                 # strict close clock (spec 1)
        sc = elig & (H["cp"] == t["campaign"])
        n_sc = int((sc & H["hsl"]).sum()); n_acc = int((elig & H["hsl"]).sum())
        rows.append((n_sc, n_acc, n_sc / (n_sc + K_SHRINK)))
    d = pd.DataFrame(rows, columns=["n_prior_stops_campaign", "n_prior_stops_account", "w"])
    print(f"    sampled {len(d):,} of {len(ev):,} eval rows (seed {SEED})")
    for c in d.columns:
        q = d[c].quantile([.1, .25, .5, .75, .9]).round(3).to_dict()
        print(f"    {c:24s} mean={d[c].mean():7.3f}  quantiles(10/25/50/75/90)="
              f"{[q[k] for k in (.1,.25,.5,.75,.9)]}")
    print(f"    rows with zero same-campaign prior stops: "
          f"{int((d.n_prior_stops_campaign == 0).sum()):,} "
          f"({100*(d.n_prior_stops_campaign == 0).mean():.1f}%)")''')

md(r"""## D10. Compliance note — truncation test coverage of P1's `openDateTime` clock → spec §1, §2c (two clocks) and §6 (enforcement)

**Statement of the limitation (no code change, no re-test).**

Spec §2c fixes **two clocks**: everything uses the strict prior `closeDateTime < t.openDateTime` rule
**except** P1's `prior_lot_mean`, which uses `openDateTime < t.openDateTime` because `amount` is known
at ticket entry. **The implemented P1 calculation uses the correct clock** — this is verified by
reading the predictor, and is not in question.

The limitation is in the **test**, not the feature: `stage3_truncation_test` truncates history by the
**close** clock (it deletes every row with `closeDateTime >= t.openDateTime`). A trade that opened
before *t* but had not yet closed is therefore removed from the truncated history — even though P1's
open clock legitimately includes it. Consequently:

1. the truncation test **does not exercise** the open-clock path for the affected rows; and
2. for such a row it would report a *mismatch* for a **correctly** implemented open-clock feature —
   i.e. it is not a valid test of that path, rather than a stricter one.

**Why it passed anyway:** only **2** rows in the training era have an earlier trade still open at *t*
(and those rows are excluded from P1 selection and counted), so the 200-row sample almost certainly
contained no affected target. The pass is therefore **real but not informative** about the open clock.

**Disposition:** reported as a test-coverage limitation. **No change** is made to P1, to the truncation
test, or to any result. The self-row mutation guard is unaffected and does cover P1's inputs.""")
code('''def d10_compliance_note(S):
    print("D10. COMPLIANCE NOTE -- truncation-test coverage of P1's openDateTime clock")
    print("   * P1 prior_lot_mean correctly uses the OPEN clock (spec 2c). Not in question.")
    print("   * stage3_truncation_test truncates by the CLOSE clock, so it does not exercise")
    print("     the open-clock path for rows with an earlier trade still open at t.")
    print("   * Such rows are excluded from P1 selection and counted (spec 1).")
    a = eligibility_audit(S["train"])
    print(f"   * training era: prior_still_open_at_t = {a['prior_still_open_at_t']}, "
          f"equal_timestamp_excluded = {a['equal_timestamp_excluded']}")
    print("   * Therefore the 200/200 truncation pass is real but UNINFORMATIVE about the open clock.")
    print("   * Reported as a test-coverage limitation. No change to P1, to the test, or to results.")''')

md(r"""## D11. Orchestration — gated. Nothing runs while `DIAG_APPROVED = False`.

Print-only. Writes no file, mutates no artefact, produces no p-value, and cannot alter the locked
C2 FAIL.""")
code('''def run_diagnostics():
    S = prepare()
    for fn in (d2_baselines, d3_per_campaign, d4_by_source, d5_k_sensitivity,
               d6_train_vs_holdout, d7_coverage_mde, d8_historical_crosscheck,
               d9_history_diagnostics, d10_compliance_note):
        print("\\n" + "=" * 78)
        fn(S)
    print("\\n" + "=" * 78)
    print("STANDING RESULTS -- UNCHANGED BY ANYTHING ABOVE")
    print("  C2 : FAIL (final, locked)")
    print("  C1 : reported on its own construct terms; no verdict")
    print("  C3 : directionally positive but unsupported")
    print("  C4 : non-estimable; original X7 unsupported, not refuted")
    print("  P1 : training-only descriptive; NOT validated")

if DIAG_APPROVED:
    run_diagnostics()
else:
    print("DIAG_APPROVED is False -> nothing executed. Holdout not accessed by this notebook.")''')

md(r"""## Cell → spec v1.9 mapping (authoritative)

| Cell | Diagnostic | Spec v1.9 authority | Confirmatory? |
|---|---|---|---|
| D0 | Gate, hash integrity, import of locked definitions | §6 (enforcement), §7 (boundary) | No |
| D1 | Re-derivation of locked pipeline at k=3 | §4 (window/estimator), §5 (shrinkage/cold start), §7 | No |
| D2 | Do-nothing and fade-everything baselines | §8 — "Baselines are descriptive context only" | No |
| D3 | Per-campaign effects, C2/C1/C3 | §8 — "per-campaign breakdown across the 14 test campaigns" | No |
| D4 | Effect and coverage by `geometry_source` | §5 — "Required diagnostic … broken down by `geometry_source`"; §8 | No |
| D5 | k ∈ {1,3,10} sensitivity | §5 — "reported as robustness, never as selection"; §8 | No — explicitly non-confirmatory |
| D6 | Train (≤52) vs holdout (53–66) gap | §8 — "in-sample versus out-of-sample gap reported explicitly"; §2b for P1 | No |
| D7 | Per-selector coverage and MDE | §8 — "coverage reported alongside edge"; §8 "Power / MDE" | No |
| D8 | Refit ≤49, evaluate 50–66 | §7 — "labelled historical/non-confirmatory … cannot affect the locked verdict" | No — explicitly non-confirmatory |
| D9 | `n_prior_stops_campaign`, `n_prior_stops_account`, `w` | §5 — "Published alongside every prediction" | No — includes a compliance finding |
| D10 | Truncation-test coverage of P1's open clock | §1, §2c (two clocks), §6 (enforcement) | No — statement only |
| D11 | Gated orchestration + restatement of standing results | §2a, §2b, §9 (reporting contract) | No |

**Nothing in this notebook is confirmatory. No cell computes a p-value. No cell can alter the locked
C2 FAIL.**""")

def to_cell(kind, src):
    b={"metadata":{}, "source":src.splitlines(keepends=True)}
    if kind=="md": b["cell_type"]="markdown"
    else: b["cell_type"]="code"; b["outputs"]=[]; b["execution_count"]=None
    return b
nb={"cells":[to_cell(k,s) for k,s in cells],
    "metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
                "language_info":{"name":"python","version":"3.11"}},
    "nbformat":4,"nbformat_minor":5}
json.dump(nb, open("/tmp/C22_Stage3_PostHoldout_Diagnostics.ipynb","w"), indent=1)
print("wrote diagnostics notebook:", len(cells), "cells")
