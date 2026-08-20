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

md(r"""# C22 Stage 3 — Post-Holdout Diagnostics (APPEND-ONLY) — FINAL

**Status: NOT EXECUTED. Gated by `DIAG_APPROVED = False`.**

Append-only and subordinate to the confirmatory artefact. Reports only analyses **already
pre-declared in `C22_Stage3_Validation_Spec_LOCKED_v1.9.md`**.

## Standing results — FINAL, unaffected by anything here

| Test | Standing result |
|---|---|
| **C2 (primary)** | **FAIL — final and locked.** Never revisited, re-tested, re-tuned or reinterpreted. |
| **C1** | Reported on its own construct terms; no verdict, no economic floor. |
| **C3** | **Directionally positive but unsupported.** |
| **C4** | **Non-estimable; original X7 unsupported, not refuted.** |
| **P1** | **Training-only descriptive; NOT validated.** |

## Constraints

- No new selector, threshold, outcome, subgroup or hypothesis.
- The only test present is the **pre-declared per-campaign two-sided binomial sign test** (§8), which
  is **NON-CONFIRMATORY, excluded from Holm, and cannot change C2's locked verdict**. C2's `≥9/14`
  verdict axis is unchanged.
- Definitions are executed from the **hash-verified** confirmatory notebook via an **explicit
  code-cell index whitelist** — never redefined, never substring-matched.
- Writes no files; mutates no artefact. The executed retry notebook stays **the definitive
  confirmatory artefact**.

## Revision history

1. **D0** now uses an explicit hash-bound cell-index whitelist and positively asserts that the
   leakage-runner cell (26) and orchestration cell (28) are excluded — fixing a `NameError` that the
   previous broad substring logic would have caused.
2. **D1/prepare()** reproduces the confirmatory source-scope and evaluation-scope guards **before any
   data file is read**.
3. **D3** adds the pre-declared exact two-sided binomial sign test, labelled non-confirmatory.
4. **D5** wording corrected.
5. **D9** computes over **all** evaluation rows and reports **both** `w_campaign` and `w_account`.
6. **D10** no longer asserts unverified P1 exclusion; it identifies the affected targets and checks
   them, and separates *prior-row ineligibility* from *current-target eligibility*.
7. **D11** adds the missing §6 disclosure (absent runtime column-allowlist assertion).

## Provenance

| Artefact | SHA-256 |
|---|---|
| `C22_Stage3_Validation_PATCHED.ipynb` (definitions source) | `%s` |
| `C22_Stage3_Validation_EXECUTED_RETRY.ipynb` (definitive confirmatory) | `%s` |
""" % (CONF_SHA, EXEC_SHA))

md(r"""## D0. Gate, integrity check, whitelist import of locked definitions → spec §6, §7

Definitions are imported by **explicit code-cell index**, bound to the verified hash. Cells 26
(leakage-test runner) and 28 (orchestration) are excluded by index and the exclusion is positively
asserted — importing 26 would raise `NameError`, since `train` / `COHORT` / `MMAP` are created only
by cell 24's load statements, which are deliberately not executed.""")
code('''DIAG_APPROVED = False   # <-- leave False. Set True only when the diagnostics plan is approved.

import json, hashlib, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import binomtest          # D3 pre-declared sign test only (non-confirmatory)

CONFIRMATORY_NB = Path.cwd() / "C22_Stage3_Validation_PATCHED.ipynb"
EXPECTED_SHA    = "%s"

# --- explicit, hash-bound whitelist of CODE-CELL INDICES (no substring selection) --------
DEF_CELL_INDICES = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22]   # pure definitions
LOADER_DEF_CELL  = 24        # 10a: import ONLY the load_campaigns_upto() def, not its loads
EXCLUDED_CELLS   = {26, 28}  # 26 = leakage-test runner (needs train/COHORT/MMAP); 28 = 10c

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

_nb = json.load(open(CONFIRMATORY_NB))

# Positive confirmation that the index map is what the whitelist assumes.
assert "_tr = stage3_truncation_test" in "".join(_nb["cells"][26]["source"]), \\
    "cell 26 is not the leakage-test runner -- index map changed; do not proceed"
assert "def run_validation" in "".join(_nb["cells"][28]["source"]), \\
    "cell 28 is not the 10c orchestration -- index map changed; do not proceed"
assert EXCLUDED_CELLS.isdisjoint(DEF_CELL_INDICES) and LOADER_DEF_CELL not in EXCLUDED_CELLS

for _i in DEF_CELL_INDICES:
    assert _nb["cells"][_i]["cell_type"] == "code", f"cell {_i} is not code"
    exec(compile("".join(_nb["cells"][_i]["source"]), f"<conf-def-cell-{_i}>", "exec"), globals())

_src = "".join(_nb["cells"][LOADER_DEF_CELL]["source"])
_cut = _src.index("\\ntrain = add_history_labels")      # keep the def, drop every load statement
exec(compile(_src[:_cut], f"<conf-def-cell-{LOADER_DEF_CELL}>", "exec"), globals())

assert "train" not in globals() and "COHORT" not in globals() and "MMAP" not in globals(), \\
    "confirmatory data objects must NOT be imported; only definitions"

for _k, _v in [("M_THRESHOLD", 1.5), ("M_MIN_SUPPORT", 50), ("FLOOR_PER_LOT", 26.00),
               ("CAMPAIGN_SIGN_MIN", 9), ("ALPHA", 0.05), ("N_BOOT", 2000), ("SEED", 42),
               ("K_SHRINK", 3), ("PRESENCE_CUT", 0.5), ("TRAIN_MAX_CAMPAIGN", 52)]:
    assert globals()[_k] == _v, f"locked constant drift: {_k}"
print(f"imported definition cells {DEF_CELL_INDICES} + loader def from cell {LOADER_DEF_CELL}; "
      f"excluded {sorted(EXCLUDED_CELLS)}; locked constants verified.")''' % CONF_SHA)

md(r"""## D1. Scope guards, then re-derivation of the locked pipeline → spec §4, §5, §7

`prepare()` reproduces the confirmatory **source-scope guards before any data file is read**
(resolved campaigns exactly 33–66; no missing or unexpected; 41 and 66 must be `.xlsx`), then the
**evaluation-scope guards after loading** (non-empty; exactly campaigns 53–66; every campaign ≥1
row). Only then does it re-derive predictions at the locked `k = 3`.""")
code('''def _assert_source_scope():
    """Confirmatory source-scope guards. Runs BEFORE any file is read (directory map only)."""
    resolved   = loader._resolve_source_files()
    EXPECTED   = set(range(33, 67))
    got        = set(resolved)
    missing    = sorted(EXPECTED - got)
    unexpected = sorted(got - EXPECTED)
    if missing or unexpected:
        raise RuntimeError(
            "SOURCE SCOPE ERROR - authorised scope is campaigns 33-66 (34 files).\\n"
            f"  missing campaigns    : {missing}\\n"
            f"  unexpected campaigns : {unexpected}\\n"
            f"  resolved campaigns   : {sorted(got)}\\n"
            "  resolved filenames   :\\n"
            + "".join(f"      {c}: {resolved[c].name}\\n" for c in sorted(resolved)))
    for c in (41, 66):
        if resolved[c].suffix.lower() != ".xlsx":
            raise RuntimeError(
                f"SOURCE SCOPE ERROR - campaign {c} must resolve to the re-issued .xlsx; "
                f"resolved to: {resolved[c].name}")
    print(f"  source scope OK: campaigns 33-66, {len(got)} files | "
          f"41 -> {resolved[41].name} | 66 -> {resolved[66].name}")

def _assert_eval_scope(ev):
    """Confirmatory evaluation-scope guards. Hard-fail before any prediction."""
    if len(ev) == 0:
        raise RuntimeError("EVALUATION SCOPE ERROR - zero evaluation rows loaded for 53-66.")
    present = sorted(int(c) for c in ev["campaign"].unique())
    if present != sorted(EVAL_CAMPAIGNS):
        raise RuntimeError(
            "EVALUATION SCOPE ERROR - evaluation campaigns are not exactly 53-66.\\n"
            f"  present : {present}\\n"
            f"  missing : {sorted(set(EVAL_CAMPAIGNS) - set(present))}\\n"
            f"  extra   : {sorted(set(present) - set(EVAL_CAMPAIGNS))}")
    per = ev.groupby("campaign").size()
    empty = [c for c in EVAL_CAMPAIGNS if int(per.get(c, 0)) == 0]
    if empty:
        raise RuntimeError(f"EVALUATION SCOPE ERROR - campaigns with zero rows: {empty}")
    print(f"  eval scope OK: {len(ev):,} rows, campaigns {present[0]}-{present[-1]}, "
          f"{ev['accountId'].nunique()} accounts, min rows/campaign={int(per.min())}")

def prepare():
    """Re-derive train/eval predictions and masks with the locked definitions (k = 3)."""
    _assert_source_scope()                                   # BEFORE any file is read
    train = add_history_labels(load_campaigns_upto(TRAIN_MAX_CAMPAIGN))
    cohort = fit_cohort(train)
    tr_pred = predict_all(train, train, cohort, mmap=None)
    mmap = fit_state_multiplier(tr_pred, train)
    tr_pred["m_hat"] = [apply_state_multiplier(mmap, pl, dd, tn) for pl, dd, tn in
                        zip(tr_pred.prior_loss, tr_pred.in_drawdown, tr_pred.trade_number)]
    tr_masks = build_masks(tr_pred)

    panel = add_history_labels(loader.load_panel())
    ev = panel[panel["campaign"].isin(EVAL_CAMPAIGNS)].copy()
    _assert_eval_scope(ev)                                   # BEFORE any prediction
    ev_pred = predict_all(ev[["accountId","campaign","openDateTime","amount","side"]], panel,
                          cohort, mmap=mmap)
    ev_masks = build_masks(ev_pred)
    return dict(train=train, cohort=cohort, tr_pred=tr_pred, tr_masks=tr_masks, mmap=mmap,
                panel=panel, ev=ev, ev_pred=ev_pred, ev_masks=ev_masks)

SEL3 = ["C2_X1both", "C1_X1all", "C3_X5"]        # C4 is non-estimable; not re-derived here''')

md(r"""## D2. Descriptive baselines → spec §8 ("Baselines are descriptive context only")

No baseline-beating decision rule is part of this validation and no baseline comparison joins the
confirmatory family. Do-nothing is exactly `0` by construction.""")
code('''def d2_baselines(S):
    ev = S["ev"]; train = S["train"]
    print("D2. DESCRIPTIVE BASELINES with account-clustered percentile intervals (spec 8)")
    print(f"    Locked bootstrap implementation, B={N_BOOT}, seed={SEED}.")
    print("    DESCRIPTIVE UNCERTAINTY ONLY -- no baseline p-value, nothing added to Holm,")
    print("    no decision rule. Baselines remain context, not a test.")
    print(f"  {'baseline':24s}{'effect':>12}{'CI low':>12}{'CI high':>12}{'coverage n':>12}{'% era':>9}")
    print(f"  {'do-nothing':24s}{0.00:>+12.2f}{0.00:>+12.2f}{0.00:>+12.2f}{0:>12}{0.00:>9.2f}"
          "   <- acts on zero trades by construction")
    for lbl, df, era in (("fade-everything TRAIN", train, "<=52"),
                         ("fade-everything EVAL", ev, "53-66")):
        th, lo, hi, _ = account_clustered_boot(df, n_boot=N_BOOT, seed=SEED)
        print(f"  {lbl:24s}{th:>+12.2f}{lo:>+12.2f}{hi:>+12.2f}{len(df):>12,}{100.0:>9.2f}"
              f"   [{era}]")
    for name in SEL3:
        sel = ev[S["ev_masks"][name].values]
        print(f"  {name:11s} eval effect {theta(sel):+8.2f}/lot | "
              f"vs fade-all {theta(sel)-theta(ev):+8.2f}/lot (descriptive difference, not a test)")''')

md(r"""## D3. Per-campaign effects + pre-declared sign test → spec §8 ("per-campaign breakdown … plus a sign test")

The exact **two-sided binomial sign test** (H₀: p = 0.5) pre-declared in §8 is reported here.

> **It is NON-CONFIRMATORY. It is excluded from the Holm family (which remains four members:
> C2, C1, C3, C4). It cannot change C2's locked FAIL. C2's verdict axis remains the pre-declared
> `≥ 9 / 14` campaign-sign condition, which this test does not alter or replace.**""")
code('''def d3_per_campaign(S):
    ev = S["ev"]; masks = S["ev_masks"]
    print("D3. PER-CAMPAIGN EFFECTS + PRE-DECLARED SIGN TEST (spec 8)")
    print("    Sign test is NON-CONFIRMATORY, excluded from Holm, and cannot change C2's FAIL.")
    hdr = f"  {'camp':>4} " + "".join(f"{n[:9]:>22}" for n in SEL3)
    print(hdr); print("  " + "-" * (len(hdr) - 2))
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
        pos, tot = tally[n]
        bt = binomtest(pos, tot, 0.5, alternative="two-sided") if tot > 0 else None
        p = "n/a" if bt is None else f"{bt.pvalue:.4f}"
        print(f"  {n:11s} campaigns positive: {pos}/{tot}  "
              f"| exact two-sided binomial p = {p}  [NON-CONFIRMATORY; not in Holm]")
    print(f"\\n  C2 verdict axis is UNCHANGED: the pre-declared condition remains "
          f">= {CAMPAIGN_SIGN_MIN}/14 campaigns positive. C2 = FAIL (locked).")''')

md(r"""## D4. Effect and coverage by `geometry_source` → spec §5 (required diagnostic) and §8

§5: *"If the signal lives only in the `cohort` tier, it is a cohort-level artefact rather than a
trader-level behaviour, and must be reported as such."*""")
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

md(r"""## D5. Shrinkage sensitivity k ∈ {1, 3, 10} → spec §5, §8 ("reported as robustness, never as selection")

`k = 3` remains the locked confirmatory value. C4 is excluded (non-estimable at the locked `k`;
`m̂` does not depend on `k`).""")
code('''def d5_k_sensitivity(S):
    print("D5. SHRINKAGE SENSITIVITY k in {1,3,10} -- NON-CONFIRMATORY ROBUSTNESS ONLY (spec 5, 8)")
    print("    k = 3 is the locked confirmatory value. k = 1 and k = 10 may change diagnostic")
    print("    effects/coverage but cannot change the locked specification or verdict.")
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

md(r"""## D6. Training versus holdout effect comparison → spec §8; §2b for P1

P1 appears **training-only**, makes **no holdout claim**, and is **not validated**.""")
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

md(r"""## D7. Per-selector coverage and MDE → spec §8 (coverage; Power / MDE)

MDE uses only ≤52 account-level variance and eval **coverage counts** — no test-period outcome.""")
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
        print(f"  {n:12}{ne:>8}{100*ne/len(ev):>8.2f}{acc:>7}"
              f"{mde_preflight(tr_sel, acc):>11.2f}")''')

md(r"""## D8. Historical cross-check — refit ≤49, evaluate 50–66 → spec §7

§7 requires every parameter refit on ≤49 before evaluating 50–66, and the result is **forbidden from
affecting the locked verdict**.""")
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

md(r"""## D9. Prior-history counts and shrinkage weights → spec §5 ("Published alongside every prediction: `n_prior_stops_campaign`, `n_prior_stops_account`, `geometry_source`, `w`")

**Compliance finding — diagnosed, NOT cured.** The confirmatory predictor emits `geometry_source` but
**not** `n_prior_stops_campaign`, `n_prior_stops_account` or the shrinkage weight `w`. That is a §5
publication gap in the frozen confirmatory artefact.

**This cell diagnoses that gap; it does not retroactively cure it.** The confirmatory artefact remains
frozen and non-compliant on this point; the recomputation below has no effect on any prediction,
selector or result, and does not make the confirmatory run compliant after the fact.

The estimator is a **nested** shrinkage (same-campaign → account → cohort), so a single `w` is not
well defined. Both weights are reported: `w_campaign = n_sc/(n_sc+k)` and
`w_account = n_acc/(n_acc+k)`. Computed over **all** evaluation rows.""")
code('''def d9_history_diagnostics(S):
    """Diagnostic RECOMPUTATION of the spec-5 publication quantities, over ALL eval rows.
    Diagnoses the gap; does NOT cure it. Alters no prediction, selector or result."""
    print("D9. PRIOR-HISTORY COUNTS AND SHRINKAGE WEIGHTS (spec 5 publication requirement)")
    print("    The confirmatory predictor does NOT emit these. This cell DIAGNOSES that gap;")
    print("    it does NOT retroactively cure it. The confirmatory artefact remains frozen")
    print("    and non-compliant on this point.")
    panel, ev = S["panel"], S["ev"]
    hist_by = {a: _account_arrays(g) for a, g in panel.groupby("accountId", sort=False)}
    n_sc_l, n_acc_l = [], []
    for a, g in ev.groupby("accountId", sort=False):
        H = hist_by[a]
        to = g["openDateTime"].to_numpy(); cp = g["campaign"].to_numpy()
        for i in range(len(g)):
            elig = H["tc"] < to[i]                       # strict close clock (spec 1)
            sc = elig & (H["cp"] == cp[i])
            n_sc_l.append(int((sc & H["hsl"]).sum()))
            n_acc_l.append(int((elig & H["hsl"]).sum()))
    d = pd.DataFrame({"n_prior_stops_campaign": n_sc_l, "n_prior_stops_account": n_acc_l})
    d["w_campaign"] = d.n_prior_stops_campaign / (d.n_prior_stops_campaign + K_SHRINK)
    d["w_account"]  = d.n_prior_stops_account  / (d.n_prior_stops_account  + K_SHRINK)
    print(f"    computed over ALL {len(d):,} evaluation rows (no sampling), k = {K_SHRINK}")
    for c in d.columns:
        q = d[c].quantile([.1, .25, .5, .75, .9]).round(3).tolist()
        print(f"    {c:24s} mean={d[c].mean():8.3f}  q10/25/50/75/90={q}")
    print(f"    rows with zero same-campaign prior stops: "
          f"{int((d.n_prior_stops_campaign == 0).sum()):,} "
          f"({100*(d.n_prior_stops_campaign == 0).mean():.1f}%)")
    print(f"    rows with zero account prior stops      : "
          f"{int((d.n_prior_stops_account == 0).sum()):,} "
          f"({100*(d.n_prior_stops_account == 0).mean():.1f}%)")
    print("    geometry_source is emitted by the predictor and is reported in D4.")''')

md(r"""## D10. Truncation-test coverage of P1's `openDateTime` clock → spec §1, §2c, §6

**What is established:** §2c fixes two clocks — everything uses strict prior `closeDateTime <
t.openDateTime` **except** P1's `prior_lot_mean`, which uses `openDateTime < t.openDateTime`. Reading
the predictor confirms P1 uses the correct (open) clock. That is not in question.

**The limitation is in the test.** `stage3_truncation_test` truncates history by the **close** clock,
deleting every row with `closeDateTime >= t.openDateTime`. A prior row that opened before *t* but had
not yet closed is therefore removed from the truncated history — although P1's open clock legitimately
includes it. So for an affected target the test would report a mismatch for a **correctly**
implemented open-clock feature: it is not a valid probe of that path.

**Two distinct things, previously conflated and now separated:**

- **The unresolved PRIOR ROW** is ineligible for every close-clock quantity (`prior_loss`, equity,
  geometry) — it is excluded *as a prior*, and counted by `prior_still_open_at_t`.
- **The CURRENT TARGET** is *not* thereby excluded. It remains fully eligible and **may still be
  selected by P1** via its other, resolved priors. No prior claim of automatic exclusion is asserted.

The cell below identifies the affected targets in the training era and **reports** whether P1 selects
any of them. Nothing is fixed, re-tested or changed.""")
code('''def d10_compliance_note(S):
    train, trm = S["train"], S["tr_masks"]
    print("D10. TRUNCATION-TEST COVERAGE OF P1'S openDateTime CLOCK (spec 1, 2c, 6)")
    print("   * P1 prior_lot_mean uses the OPEN clock, per spec 2c. Correct; not in question.")
    print("   * stage3_truncation_test truncates by the CLOSE clock, so it does not validly")
    print("     exercise the open-clock path for targets with an unresolved prior row.")
    a = eligibility_audit(train)
    print(f"   * training era pair counts: prior_still_open_at_t={a['prior_still_open_at_t']}, "
          f"equal_timestamp_excluded={a['equal_timestamp_excluded']}")

    # Identify affected TARGETS (distinct rows, not pairs), scoped to P1's actual history:
    # same account AND SAME CAMPAIGN (prior_lot_mean is same-campaign only), a prior row that
    # opened strictly before the target and closed at-or-after it. ">=" is required: an equal
    # close/open timestamp is ALSO removed by close-clock truncation, yet its entry-time amount
    # is legitimately part of P1's open-clock history.
    eq_targets, gt_targets = [], []
    for (acct, camp), g in train.groupby(["accountId", "campaign"], sort=False):
        to = g["openDateTime"].to_numpy(); tc = g["closeDateTime"].to_numpy()
        idx = g.index.to_numpy(); n = len(g)
        for i in range(n):
            other = np.ones(n, dtype=bool); other[i] = False      # prior row is not the target
            opened_before = (to < to[i]) & other
            if np.any(opened_before & (tc == to[i])): eq_targets.append(idx[i])
            if np.any(opened_before & (tc >  to[i])): gt_targets.append(idx[i])
    union = sorted(set(eq_targets) | set(gt_targets))
    p1_mask = trm["P1"].reindex(train.index).fillna(False)
    sel = [ix for ix in union if bool(p1_mask.loc[ix])]
    print(f"   * affected targets, prior closeDateTime == target openDateTime : {len(set(eq_targets))}")
    print(f"   * affected targets, prior closeDateTime >  target openDateTime : {len(set(gt_targets))}")
    print(f"   * UNION of distinct affected targets (same-account, same-campaign): {len(union)}")
    for ix in union:
        r = train.loc[ix]
        kinds = ("==" if ix in eq_targets else "") + ("&" if ix in eq_targets and ix in gt_targets else "") \
                + (">" if ix in gt_targets else "")
        print(f"       target idx={ix} account={r['accountId']} campaign={int(r['campaign'])} "
              f"open={r['openDateTime']} kind={kinds}  selected_by_P1={bool(p1_mask.loc[ix])}")
    print(f"   * affected targets SELECTED by P1: {len(sel)}  -> "
          + ("none; the untested open-clock path touches no P1-selected training trade."
             if not sel else f"{sel} -- P1 selection overlaps the untested path; reported as such."))
    print("   * P1 and its result are UNCHANGED by this diagnostic.")
    print("   * DISTINCTION: the unresolved PRIOR ROW is ineligible for close-clock quantities;")
    print("     the CURRENT TARGET is NOT automatically excluded and may still be P1-selected.")
    print("   * Disposition: test-coverage limitation only. No change to P1, the test, or results.")''')

md(r"""## D11. §6 disclosure — the frozen confirmatory artefact lacks the runtime column-allowlist assertion → spec §6

§6 requires **two** independent guards, *"both required, neither sufficient alone"*: (1) the
truncation test, and (2) a **runtime column-allowlist assertion** — the feature-construction function
must receive only the explicitly permitted §1a columns and raise on anything else.

**Gap:** the frozen confirmatory artefact implements **only guard (1)**. `BANNED_CURRENT` is declared
but never enforced at runtime; no allowlist assertion executes. **The confirmatory run is therefore
non-compliant with §6's two-guard requirement.**

**What this is, and is not.** It is a **compliance / test-enforcement gap**. It is **not** evidence
that C2 leaked, and it does not qualify or reopen C2's locked FAIL. The current-row label boundary in
the v2 predictor is enforced *structurally* — a trade's prediction is computed only from its
order-time fields plus eligible prior history, so its own labels cannot enter — and the **self-row
mutation guard** (200/200) directly probes that boundary by corrupting a target's own labels and
requiring its prediction to be unchanged. Structural enforcement plus the mutation guard is
**not a substitute** for the declared assertion; it is why the gap is a compliance defect rather than
a leakage finding.

**Requirement carried forward:** the final Stage 3 **runnable model must implement the §6 runtime
column-allowlist assertion**. This is recorded as an outstanding obligation, not retro-fitted here.""")
code('''def d11_section6_disclosure(S):
    print("D11. \u00a76 DISCLOSURE -- \u00a76 runtime column-allowlist assertion ABSENT (compliance gap)")
    print("   * \u00a76 requires TWO guards: truncation test AND a \u00a76 runtime column-allowlist")
    print("     assertion. The frozen confirmatory artefact implements only the first.")
    print("   * BANNED_CURRENT is declared but never enforced at runtime.")
    print(f"     declared banned current-trade fields: {BANNED_CURRENT}")
    print("   * STATUS: compliance / test-enforcement gap. NOT evidence that C2 leaked.")
    print("     C2's locked FAIL is neither qualified nor reopened by this.")
    print("   * Mitigating (not substituting): the current-row boundary is enforced structurally,")
    print("     and the self-row mutation guard (200/200) probes it directly.")
    print("   * REQUIRED: the final Stage 3 runnable model MUST implement the \u00a76 runtime")
    print("     column-allowlist assertion. Recorded as an outstanding obligation.")''')

md(r"""## D12. Orchestration — gated. Nothing runs while `DIAG_APPROVED = False`.

Print-only. Writes no file, mutates no artefact, and cannot alter the locked C2 FAIL.""")
code('''def run_diagnostics():
    S = prepare()
    for fn in (d2_baselines, d3_per_campaign, d4_by_source, d5_k_sensitivity,
               d6_train_vs_holdout, d7_coverage_mde, d8_historical_crosscheck,
               d9_history_diagnostics, d10_compliance_note, d11_section6_disclosure):
        print("\\n" + "=" * 78)
        fn(S)
    print("\\n" + "=" * 78)
    print("STANDING RESULTS -- UNCHANGED BY ANYTHING ABOVE")
    print("  C2 : FAIL (final, locked)")
    print("  C1 : reported on its own construct terms; no verdict")
    print("  C3 : directionally positive but unsupported")
    print("  C4 : non-estimable; original X7 unsupported, not refuted")
    print("  P1 : training-only descriptive; NOT validated")
    print("  Holm family remains four members; the D3 sign test is excluded from it.")

if DIAG_APPROVED:
    run_diagnostics()
else:
    print("DIAG_APPROVED is False -> nothing executed. Holdout not accessed by this notebook.")''')

md(r"""## Cell → spec v1.9 mapping (authoritative)

| Cell | Diagnostic | Spec v1.9 authority | Confirmatory? |
|---|---|---|---|
| D0 | Gate, hash integrity, whitelist import of locked definitions | §6, §7 | No |
| D1 | Source-scope + eval-scope guards, then re-derivation at k=3 | §4, §5, §7 | No |
| D2 | Do-nothing and fade-everything baselines | §8 — "descriptive context only" | No |
| D3 | Per-campaign effects + exact two-sided binomial sign test | §8 — "per-campaign breakdown … plus a sign test" | No — non-confirmatory, excluded from Holm |
| D4 | Effect and coverage by `geometry_source` | §5 required diagnostic; §8 | No |
| D5 | k ∈ {1,3,10} sensitivity | §5 — "robustness, never selection"; §8 | No — non-confirmatory |
| D6 | Train ≤52 vs holdout 53–66 gap | §8; §2b for P1 | No |
| D7 | Per-selector coverage and MDE | §8 coverage; §8 Power / MDE | No |
| D8 | Refit ≤49, evaluate 50–66 | §7 — historical / non-confirmatory | No — non-confirmatory |
| D9 | `n_prior_stops_*`, `w_campaign`, `w_account` | §5 — "Published alongside every prediction" | No — diagnoses, does not cure |
| D10 | Truncation-test coverage of P1's open clock | §1, §2c, §6 | No — statement + targeted check |
| D11 | §6 runtime column-allowlist assertion absent | §6 — two-guard requirement | No — compliance disclosure |
| D12 | Gated orchestration + standing results | §2a, §2b, §9 | No |

**Nothing here is confirmatory. The only p-value is D3's pre-declared sign test, which is excluded
from Holm and cannot alter the locked C2 FAIL.**""")

def to_cell(kind, src):
    b={"metadata":{}, "source":src.splitlines(keepends=True)}
    if kind=="md": b["cell_type"]="markdown"
    else: b["cell_type"]="code"; b["outputs"]=[]; b["execution_count"]=None
    return b
nb={"cells":[to_cell(k,s) for k,s in cells],
    "metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
                "language_info":{"name":"python","version":"3.11"}},
    "nbformat":4,"nbformat_minor":5}
json.dump(nb, open("/tmp/C22_Stage3_PostHoldout_Diagnostics_FINAL.ipynb","w"), indent=1)
print("wrote FINAL diagnostics notebook:", len(cells), "cells")
