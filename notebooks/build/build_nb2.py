"""Assemble the v2 notebook from the SMOKE-TESTED s3core.py (no validation run)."""
import json, re

core = open("/tmp/s3core.py").read()
# split into (before-first-marker header) + sections keyed by marker
parts = re.split(r"^# === CELL: (.+?) =+\n", core, flags=re.M)
header = parts[0]                                   # module docstring + imports
sections = list(zip(parts[1::2], parts[2::2]))     # [(name, body), ...]

# strip the module docstring + future import from the header; keep the import lines
imports = "\n".join(l for l in header.splitlines()
                    if l.startswith(("import ", "from ")) and "__future__" not in l)

cells = []
def md(t): cells.append(("md", t))
def code(t): cells.append(("code", t))

TITLES = {
 "constants": ("1. Locked constants",
   "Declarations copied from spec v1.7. `FLOOR_PER_LOT = 26.00` **exactly** (spec §9), not 0.25×104.17."),
 "history labels": ("2. Historical habit-label store (kept separate from features)",
   "`has_sl/ell_*/d_*` are derived from `slPrice`/`tpPrice`. They are valid **prior-history** labels "
   "but are **never** read for the current trade — enforced structurally by the predictor, and "
   "checked by the self-row test in §11."),
 "helpers": ("3. Shrinkage + small helpers", "`w = n/(n+k)`, robust mean/median, source labelling."),
 "cohort": ("4. Frozen cohort prior (≤52)", "The cold-start fallback, fit once on training history."),
 "point predictor": ("5. The two-clock predictor (the core leakage guarantee)",
   "`_predict_point` reads **only** the target's order-time fields (`openDateTime`, `campaign`, "
   "`amount`) plus **eligible prior history**. Two clocks: everything uses strict prior "
   "`closeDateTime < t.openDateTime` **except** P1 `prior_lot_mean`, which uses prior `openDateTime` "
   "(amount is known at entry). A trade can never see itself (its own close is after its own open). "
   "`predict_all` runs it per account; `predict_one` powers the leakage tests."),
 "C4 state multiplier": ("6. C4 / X7′ state multiplier m̂(state)",
   "Pooled median stop-widening ratio in 12 pre-trade state cells, ≥50 support, collapse fallback, "
   "**fit on ≤52 only**."),
 "masks": ("7. The four test masks (+ P1)", "C2 primary; C1/C3/C4 on their own terms; P1 separate."),
 "estimand + bootstrap + holm": ("8. Estimand, account-clustered null-centred bootstrap, Holm, verdict, MDE",
   "Equal-weighted per-trade `reverseProfit/amount`; resample **accounts**; two-sided null-centred "
   "p; Holm across four; C2 verdict table; **MDE preflight** uses train variance + eval coverage only."),
 "eligibility audit": ("8b. Eligibility exclusion counters",
   "Spec §1/§5 requires equal-timestamp rows be excluded **and counted**. This surfaces both "
   "counters: exact prior-close == this-open ties, and earlier trades still open at *t*."),
 "stage-3 leakage self-tests": ("9. Stage 3 leakage self-tests (these test the NEW features)",
   "**Truncation:** drop every row with `closeDateTime >= t.openDateTime`, recompute — predictions "
   "must be identical. **Self-row mutation:** corrupt the trade's own `has_sl/ell/d` labels — its own "
   "prediction must not move. Both cover geometry, C4 m̂, prior_loss, size_ratio, trade_number."),
}

# ---- front matter -----------------------------------------------------------
md(r"""# C22 Stage 3 — Leakage-Safe Validation of the Stage 2 Signals  (build v2)

**Implements** `C22_Stage3_Validation_Spec_LOCKED_v1.8.md`. **Status: training-only real-data dry run
PASSED (20 Aug, campaigns 33–52); §10c remains UNEXECUTED and the holdout is untouched.** Three
runtime faults were found and fixed during that dry run, and both Stage 3 leakage guards passed
200/200 on real training data. Campaigns 53–66 have never been loaded, read or scored.

### What changed from build v1 (the six review findings, all addressed)

1. **No `build_features` reuse.** Fresh two-clock builders (§5): geometry, C4 state, and `prior_loss`
   use strict prior `closeDateTime`; P1 `prior_lot_mean` uses prior `openDateTime`. The old
   sequence-`shift()` path (which could include an unresolved prior outcome) is gone.
2. **Leakage self-tests cover the NEW features** (§9): truncation **and** self-row mutation over
   geometry / C4 / P1 — not the legacy Stage 2 features.
3. **The current-row label boundary is structural, not name-based.** The predictor reads only the
   target's order-time fields; its own `slPrice/tpPrice`-derived labels physically cannot enter its
   own prediction. The self-row mutation test proves it.
4. **The `RUN` gate actually protects the holdout.** The default path loads and processes **only
   campaigns ≤52**. All access to 53–66 lives inside `run_validation` (§10).
5. **`FLOOR_PER_LOT = 26.00`** exactly (§1).
6. **MDE is a preflight** (§10): computed from training variance + eval *coverage counts* **before**
   any 53–66 `reverseProfit` is read.

Run order: §1–§9 define + fit on ≤52; **run §9 leakage tests and require PASS**; then, only when you
choose, set `RUN = True` in §10.
""")

md(r"""## 0. Reproducibility & imports

Deterministic (`SEED = 42`), no fitted ML. Deps: `python>=3.10, pandas>=2.0, numpy>=1.24,
scipy>=1.10, openpyxl>=3.1`. Reuses **one** audited Stage 2 module — `loader.py` — for data loading
only (campaign 41/66 `.xlsx`, string IDs, decision-order sort). Everything else is defined here.""")
code(f"""import sys
from pathlib import Path
C22_ROOT   = Path.cwd()                 # run the notebook from inside Documents/C22/
STAGE2_DIR = C22_ROOT / "c22_stage2"
assert STAGE2_DIR.exists(), f"Set C22_ROOT to your C22 folder (looked in {{STAGE2_DIR}})."
sys.path.insert(0, str(STAGE2_DIR))
import loader                            # data loading ONLY (audited). No build_features reuse.
{imports}
print("imports OK")""")

# ---- embed the tested core sections ----------------------------------------
for name, body in sections:
    title, blurb = TITLES.get(name, (name, ""))
    md(f"## §{title}\n\n{blurb}")
    code(body.rstrip("\n"))

# ---- real-data loading: TRAIN ONLY (default path) --------------------------
md(r"""## 10a. Load & fit on campaigns ≤ 52 only (default path never touches the holdout)

**File-level selection.** `load_campaigns_upto()` resolves the campaign→file map with the audited
`loader._resolve_source_files()` and then **discards every file above the cutoff before reading any
of them**. Loading the full panel and filtering afterwards is not sufficient — it would read the
holdout rows into memory. The eval era is only ever loaded inside `run_validation` (§10c), behind the
`RUN` gate. The assertion at the end is the hard stop.""")
code(r"""def load_campaigns_upto(max_campaign):
    '''Load ONLY the campaign files at or below the cutoff. Mirrors loader.load_panel()
    (string ID cols, 41/66 .xlsx preference, decision-order sort, trade_seq) but selects
    files BEFORE reading, so holdout rows are never read into memory.'''
    files = {c: p for c, p in loader._resolve_source_files().items() if c <= max_campaign}
    dropped = sorted(c for c in loader._resolve_source_files() if c > max_campaign)
    frames = []
    for c, path in sorted(files.items()):
        dtype = {col: str for col in loader.ID_COLS}
        df = (pd.read_excel(path, dtype=dtype) if path.suffix.lower() == ".xlsx"
              else pd.read_csv(path, dtype=dtype))
        df["campaign"] = c; df["source_file"] = path.name
        frames.append(df)
    panel = pd.concat(frames, ignore_index=True)
    for col in ("openDateTime", "closeDateTime"):
        panel[col] = pd.to_datetime(panel[col], utc=True, format="mixed")
    panel = panel.sort_values(["accountId", "campaign", "openDateTime", "closeDateTime"],
                              kind="mergesort").reset_index(drop=True)
    panel["trade_seq"] = panel.groupby(["accountId", "campaign"]).cumcount()
    print(f"loaded {len(files)} campaign files <= {max_campaign}; "
          f"NOT read: {dropped}")
    assert panel["campaign"].max() <= max_campaign, "holdout campaign leaked into the train load"
    return panel

train = add_history_labels(load_campaigns_upto(TRAIN_MAX_CAMPAIGN))
print(f"TRAIN rows (<=52): {len(train):,} | accounts: {train['accountId'].nunique()}")

# Spec 1/5: equal-timestamp exclusions and still-open priors are counted and reported.
AUDIT = eligibility_audit(train)
print("eligibility exclusions:", AUDIT)

COHORT = fit_cohort(train)
print("frozen cohort:", {k: round(v, 4) for k, v in COHORT.items()})

# Predict on train (history pool = train), then fit the C4 map, then masks.
train_pred = predict_all(train, train, COHORT, mmap=None)
MMAP = fit_state_multiplier(train_pred, train)             # min_support=50 (spec); frozen on <=52
train_pred["m_hat"] = [apply_state_multiplier(MMAP, pl, dd, tn) for pl, dd, tn in
                       zip(train_pred.prior_loss, train_pred.in_drawdown, train_pred.trade_number)]
train_masks = build_masks(train_pred)
print("train mask counts:", {c: int(train_masks[c].sum()) for c in train_masks.columns})""")

# ---- leakage self-tests -----------------------------------------------------
md(r"""## 10b. RUN THE LEAKAGE SELF-TESTS FIRST — require PASS before anything else

These touch no holdout outcome. If either fails, stop and investigate; do not set `RUN = True`.""")
code(r"""_tr = stage3_truncation_test(train, COHORT, MMAP, n_samples=200)
_sr = stage3_selfrow_test(train, COHORT, MMAP, n_samples=200)
print("Stage 3 TRUNCATION test:", _tr)
print("Stage 3 SELF-ROW  test:", _sr)
assert _tr["passed"] and _sr["passed"], "LEAKAGE DETECTED — stop; do not run the validation."
print("\nBoth Stage 3 leakage self-tests PASSED on the training features.")""")

# ---- gated orchestration ----------------------------------------------------
md(r"""## 10c. Orchestration — GATED. `RUN = False` by default.

This is the only place campaigns 53–66 are loaded and processed. It computes eval predictions and
coverage, prints the **preflight MDE** (train variance + eval coverage, **no** eval outcomes), and
*only then* reads eval `reverseProfit` to score the four tests, apply Holm, and print the C2 verdict.
P1 is re-estimated on ≤52 (descriptive, outside the family).""")
code(r"""RUN = False   # <-- leave False. Set True ONLY when you have decided to score the holdout.

def run_validation():
    # ---- 0. SOURCE-SCOPE PRECONDITIONS -- resolved BEFORE any file is read ----------
    # _resolve_source_files() only maps campaign -> path (directory listing); it reads no
    # file contents. Scope is verified before loader.load_panel() opens anything.
    resolved  = loader._resolve_source_files()
    EXPECTED  = set(range(33, 67))                       # authorised source scope: 33-66
    got       = set(resolved)
    missing   = sorted(EXPECTED - got)
    unexpected= sorted(got - EXPECTED)
    if missing or unexpected:
        raise RuntimeError(
            "SOURCE SCOPE ERROR - authorised scope is campaigns 33-66 (34 files).\n"
            f"  missing campaigns    : {missing}\n"
            f"  unexpected campaigns : {unexpected}\n"
            f"  resolved campaigns   : {sorted(got)}\n"
            "  resolved filenames   :\n"
            + "".join(f"      {c}: {resolved[c].name}\n" for c in sorted(resolved)))
    for c in (41, 66):
        if resolved[c].suffix.lower() != ".xlsx":
            raise RuntimeError(
                f"SOURCE SCOPE ERROR - campaign {c} must resolve to the re-issued .xlsx "
                f"(corrupt .csv must not be used); resolved to: {resolved[c].name}")
    print(f"source scope OK: campaigns 33-66, {len(got)} files resolved | "
          f"41 -> {resolved[41].name} | 66 -> {resolved[66].name}")

    panel = add_history_labels(loader.load_panel())        # full timeline (history pool)
    ev = panel[panel["campaign"].isin(EVAL_CAMPAIGNS)].copy()

    # ---- 0b. EVALUATION-SCOPE PRECONDITIONS -- hard-fail BEFORE any prediction ------
    if len(ev) == 0:
        raise RuntimeError(
            "EVALUATION SCOPE ERROR - zero evaluation rows loaded for campaigns 53-66. "
            "This is an environment/input fault, NOT zero selector coverage.")
    ev_present = sorted(int(c) for c in ev["campaign"].unique())
    if ev_present != sorted(EVAL_CAMPAIGNS):
        raise RuntimeError(
            "EVALUATION SCOPE ERROR - evaluation campaigns are not exactly 53-66.\n"
            f"  present : {ev_present}\n"
            f"  missing : {sorted(set(EVAL_CAMPAIGNS) - set(ev_present))}\n"
            f"  extra   : {sorted(set(ev_present) - set(EVAL_CAMPAIGNS))}")
    per_campaign = ev.groupby("campaign").size()
    empty = [c for c in EVAL_CAMPAIGNS if int(per_campaign.get(c, 0)) == 0]
    if empty:
        raise RuntimeError(f"EVALUATION SCOPE ERROR - campaigns with zero rows: {empty}")
    print(f"eval scope OK: {len(ev):,} rows, campaigns {ev_present[0]}-{ev_present[-1]}, "
          f"{ev['accountId'].nunique()} accounts, min rows/campaign="
          f"{int(per_campaign.min())}")

    # --- predictions + masks on eval (history pool = full timeline) -----------
    eval_pred  = predict_all(ev[["accountId","campaign","openDateTime","amount","side"]], panel,
                             COHORT, mmap=MMAP)
    eval_masks = build_masks(eval_pred)
    coverage = {c: int(eval_masks[c].sum()) for c in eval_masks.columns}

    # --- PREFLIGHT MDE (train variance + eval coverage; NO eval reverseProfit) -
    c2_train = train[train_masks["C2_X1both"].reindex(train.index).fillna(False)]
    n_eval_acc = ev.loc[eval_masks["C2_X1both"].values, "accountId"].nunique()
    mde = mde_preflight(c2_train, n_eval_acc)
    print(f"PREFLIGHT (before any holdout outcome): C2 coverage={coverage['C2_X1both']} "
          f"({n_eval_acc} accts) | MDE~${mde:.2f}/lot @80% power\n")

    # --- now open the holdout outcomes and score -----------------------------
    # `ev` is a slice of `panel` and already carries reverseProfit — no join.
    # THIS is the first point eval outcomes are used, and only below this line.
    order = ["C2_X1both", "C1_X1all", "C3_X5", "C4_X7"]
    res, pvals = {}, []
    for name in order:
        sel = ev[eval_masks[name].values]
        th, lo, hi, boot = account_clustered_boot(sel)
        p = null_centred_p(th, boot)
        pos = sum(theta(ev[(ev.campaign == c).values & eval_masks[name].values]) > 0
                  for c in EVAL_CAMPAIGNS
                  if not np.isnan(theta(ev[(ev.campaign == c).values & eval_masks[name].values])))
        tot = sum(not np.isnan(theta(ev[(ev.campaign == c).values & eval_masks[name].values]))
                  for c in EVAL_CAMPAIGNS)
        res[name] = dict(n=int(eval_masks[name].sum()), theta=th, ci=(lo, hi), p=p,
                         signs=(pos, tot), cov=coverage[name])
        pvals.append(p)
    for name, a in zip(order, holm(pvals)):
        res[name]["holm_p"] = a

    c2 = res["C2_X1both"]
    if c2["n"] == 0:
        # Zero coverage -> NON-ESTIMABLE. c2_verdict() is deliberately NOT called: with
        # undefined effect/p its axes would collapse to (False, False, S) and misreport FAIL.
        verdict = "NON-ESTIMABLE"
    else:
        H = (not np.isnan(c2["holm_p"])) and c2["holm_p"] < ALPHA
        M = (not np.isnan(c2["theta"])) and c2["theta"] >= FLOOR_PER_LOT
        S = c2["signs"][0] >= CAMPAIGN_SIGN_MIN
        verdict = c2_verdict(H, M, S)

    p1_sel = train[train_masks["P1"].reindex(train.index).fillna(False)]
    p1 = account_clustered_boot(p1_sel)

    for name in order:
        res[name]["status"] = "NON-ESTIMABLE" if res[name]["n"] == 0 else "estimated"

    print("="*74)
    for name in order:
        print(format_result_row(name, res[name]))
    if res["C4_X7"]["status"] == "NON-ESTIMABLE":
        print("  C4_X7 selected zero evaluation trades. "
              "Original X7 remains unsupported, not refuted.")
    print("-"*74)
    if verdict == "NON-ESTIMABLE":
        print("PRIMARY C2 verdict: NON-ESTIMABLE  "
              "(zero coverage; effect, CI and p-value undefined — not a FAIL)")
    else:
        print(f"PRIMARY C2 verdict: {verdict}  (floor ${FLOOR_PER_LOT}/lot)")
    print(f"P1 (<=52, descriptive, OUTSIDE family): n={len(p1_sel)} "
          f"theta={p1[0]:+.2f}/lot CI[{p1[1]:+.2f},{p1[2]:+.2f}]")
    print(f"eval geometry_source: {eval_pred['geometry_source'].value_counts().to_dict()}")
    return res

if RUN:
    _results = run_validation()
else:
    print("RUN is False -> holdout untouched. Set RUN=True only when you decide to score it.")""")

md(r"""## 11. Notes for the run

- These functions passed a **training-only real-data dry run** on campaigns 33–52 (20 Aug): all
  permitted pre-holdout cells execute, both leakage guards pass 200/200. **§10c was intentionally
  skipped** and campaigns 53–66 were never loaded. See `C22_Stage3_DryRun_Log_2026-08-20.md`.
- `predict_all` ran 25,165 rows in ~8s — the per-account loop is fast enough as written, so **no
  vectorisation is needed**; the auditable implementation stands.
- **C4/X7′ selected 0 of 25,165 training trades** (all 12 frozen cells lie in m̂ ∈ [0.7910, 0.9642]).
  Threshold and statistic remain locked. If evaluation coverage is also zero, C4 reports as
  NON-ESTIMABLE with effect/CI/p undefined, its NaN p is retained in the Holm input, the family size
  stays four, and original X7 remains unsupported — not refuted.
- Nothing here optimises or combines features. That is Phase 2/3, out of scope until this validation
  has a verdict.
""")

def to_cell(kind, src):
    base = {"metadata": {}, "source": src.splitlines(keepends=True)}
    if kind == "md":
        base["cell_type"] = "markdown"
    else:
        base["cell_type"] = "code"; base["outputs"] = []; base["execution_count"] = None
    return base

nb = {"cells": [to_cell(k, s) for k, s in cells],
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python", "version": "3.11"}},
      "nbformat": 4, "nbformat_minor": 5}
with open("/tmp/C22_Stage3_Validation.ipynb", "w") as f:
    json.dump(nb, f, indent=1)
print("wrote notebook with", len(cells), "cells")
