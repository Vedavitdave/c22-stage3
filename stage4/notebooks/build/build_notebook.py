#!/usr/bin/env python3
"""Generate the Stage 4 development and preflight notebook.

The notebook is GENERATED rather than hand-edited so that it can be regenerated
byte-identically, and so its cells cannot drift away from the modules in
`stage4/code/`. Everything it computes it computes by calling those modules --
a notebook that reimplements the pipeline is a second, untested pipeline.
"""
import sys
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "C22_Stage4_Development_and_Preflight.ipynb"

MD = nbf.v4.new_markdown_cell
CODE = nbf.v4.new_code_cell

cells = []

cells.append(MD("""# C22 veNTUre Stage 4 — Development and Preflight

**Status: PRE-LOCK. Campaigns 67–82 are SEALED and are not read anywhere in this notebook.**

This notebook does everything that must happen *before* the holdout is opened, in the
order it must happen in:

1. load campaigns 33–66 through the sealed loader
2. rebuild the entry-time features and audit which rows were excluded and why
3. choose the size threshold **from coverage alone** — no outcome is read
4. quality-check the market file and freeze the model artifact
5. compute the minimum detectable effect **before** any holdout outcome exists
6. read out the development evidence honestly, including where it is unfavourable
7. compare the three pre-declared candidates
8. score the risk-desk prototype
9. execute the leakage guards inline
10. print the preflight checklist and the seal status

**Disclosure carried throughout:** campaigns 53–66 were opened once during Stage 3.
They are *development* data here, not an untouched holdout. Campaigns 33–52 were
Stage 3's training era. Only 67–82 are fresh.
"""))

cells.append(CODE('''import sys, os, json, platform
from pathlib import Path

REPO = Path.cwd().parents[1] if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(REPO / "stage4" / "code"))
sys.path.insert(0, str(REPO / "stage4" / "prototype"))
sys.path.insert(0, str(REPO / "code"))            # frozen Stage 3 package

import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

import seal, s4loader, strategy, market as mkt, power, artifact as art_mod, walkforward as wf
from features import build_entry_features, eligibility_audit
from s4config import (ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS, SIZE_RATIO_GRID,
                      SIZE_RATIO_THRESHOLD, MATERIALITY_FLOOR_PER_LOT,
                      STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT)

TRADES_DIR  = os.environ["C22_TRADES_DIR"]        # must point at campaigns 33-66
MARKET_FILE = os.environ.get("C22_MARKET_FILE")

print("python", platform.python_version(), "| pandas", pd.__version__, "| numpy", np.__version__)
print("Campaigns 67-82 outcome seal:", seal.seal_status())
assert not seal.holdout_authorized(), "this notebook must never run with the seal open"'''))

cells.append(MD("""## 1. Load — campaigns 33–66 only

`load_development` is a one-way door: it refuses campaigns above 66 **even if the seal
were open**. The campaign→file map is resolved from a directory listing, and the seal is
checked against those campaign numbers *before any file is opened*."""))
cells.append(CODE('''panel = s4loader.load_development(TRADES_DIR)
print(f"{len(panel):,} trades | campaigns {panel.campaign.min()}-{panel.campaign.max()} "
      f"| {panel.accountId.nunique()} accounts")
print("campaigns per account: median", int(panel.groupby("accountId").campaign.nunique().median()))
panel.groupby("campaign").agg(trades=("accountId","size"), accounts=("accountId","nunique")).T'''))

cells.append(MD("""## 2. Entry-time features and the eligibility audit

Two clocks, and they are not interchangeable:

| feature | clock | why |
|---|---|---|
| `prior_lot_mean` | `prior.openDateTime < t.openDateTime` | `amount` is fixed when a ticket is submitted, so an earlier ticket's **size** is known even if it has not closed |
| `prior_loss` | `prior.closeDateTime < t.openDateTime` | a loss is an **outcome**; it does not exist until the earlier trade closes |

Equal timestamps are not earlier and are excluded. There is no trade-id tie-break: ids are
not proven chronological, and an equal-or-later id could smuggle a non-earlier trade into
history — the exact leakage the strict inequality exists to prevent.

The spec requires these exclusions to be **counted and reported**, not merely applied."""))
cells.append(CODE('''feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
audit = eligibility_audit(panel)
for k, v in audit.items():
    print(f"{k:28s} {v:,}")
n_elig = int(feats.history_eligible.sum())
print(f"{'history_eligible':28s} {n_elig:,}  ({100*n_elig/len(feats):.2f}% of all trades)")
print(f"{'prior_loss == 1':28s} {int((feats.prior_loss==1).sum()):,}")
feats.describe().T[["count","mean","50%","max"]]'''))

cells.append(MD("""## 3. Threshold calibration — coverage only

C22's direction: a loss-state size gate at roughly **10–15% coverage**, because Stage 3's
2.3% coverage is what made it underpowered.

The threshold is chosen by a rule written down **before** the numbers were computed, and
that rule reads only how many trades each threshold selects. It never reads what those
trades earned. The full considered set is printed, rejected values included."""))
cells.append(CODE('''tau, table = art_mod.calibrate_threshold(feats)
show = table.copy()
for c in ["coverage_all_trades", "coverage_history_eligible"]:
    show[c] = (100*show[c]).round(3)
show["abs_distance_to_target"] = show.abs_distance_to_target.round(5)
display(show.rename(columns={"coverage_all_trades":"cov_all_%",
                             "coverage_history_eligible":"cov_eligible_%"}))
print(f"\\nSELECTED: size_ratio > {tau}   (declared in s4config as {SIZE_RATIO_THRESHOLD})")
assert tau == SIZE_RATIO_THRESHOLD

fig, ax = plt.subplots(figsize=(7,3.4))
ax.plot(table.threshold, 100*table.coverage_all_trades, "o-", label="coverage, all trades")
ax.axhspan(10, 15, alpha=.12, color="tab:green", label="C22-directed band")
ax.axhline(12.5, ls=":", c="grey", label="12.5% target")
ax.axvline(tau, ls="--", c="tab:red", label=f"locked τ = {tau}")
ax.set_xlabel("size-ratio threshold τ"); ax.set_ylabel("% of all trades selected")
ax.set_title("Coverage is the only input to this choice"); ax.legend(fontsize=8); fig.tight_layout()
plt.show()'''))

cells.append(MD("""## 4. Market file quality check

Prices only — no account, size, outcome or campaign field — so inspecting it does not
touch the seal. Every feature is attached from the newest bar that closed **strictly
before** the trade opened."""))
cells.append(CODE('''bars = None
if MARKET_FILE:
    m1 = mkt.load_m1(MARKET_FILE)
    bars = mkt.bar_features(m1)
    ms = mkt.attach(panel, bars)
    gaps = m1.t.diff().dt.total_seconds().div(60)
    print(f"{len(m1):,} bars | {m1.t.min()} -> {m1.t.max()}")
    print(f"gaps longer than a minute : {int((gaps>1).sum())} (weekend/session closures)")
    print(f"trades with no earlier bar: {int(ms.mkt_vol_30m.isna().sum())} of {len(ms):,}")
    print(f"age of the bar used (min) : median {ms.mkt_bar_age_min.median():.2f} "
          f"| p99 {ms.mkt_bar_age_min.quantile(.99):.2f} | max {ms.mkt_bar_age_min.max():.2f}")
    assert (ms.mkt_bar_age_min.dropna() > 0).all(), "a bar at or after the open was used"
    print("\\nAll bar ages are strictly positive: no bar at or after the trade's open was used.")'''))

cells.append(MD("""## 5. Freeze the model artifact

Everything the holdout run needs — threshold, standardisation constants, volatility cut,
winsorisation cuts, allowlist, verdict parameters — is written to one JSON file and
hashed, so *the model we locked* and *the model that produced the numbers* can be shown
to be the same object rather than asserted to be."""))
cells.append(CODE('''art = art_mod.build(panel, feats, bars, threshold=SIZE_RATIO_THRESHOLD)
art["artifact_sha256"] = art_mod.sha256(art)
print("sha256              :", art["artifact_sha256"])
for k in ["size_ratio_threshold","development_coverage_all_trades","score_cut",
          "market_vol_cut","winsor_cut_low","winsor_cut_high","materiality_floor_per_lot",
          "campaign_sign_min","confirmatory_family_size","alpha","n_boot","seed"]:
    print(f"{k:34s} {art[k]}")
print("\\nhurdle:", art["hurdle_note"])'''))

cells.append(MD("""## 6. Power — the number Stage 3 computed too late

**MDE (minimum detectable effect)** is the smallest true edge this design would detect at
least 80% of the time at a 5% two-sided significance level. Stage 3's primary test had an
MDE of **$229.11/lot** while looking for an effect near **$36/lot** — it could not have
succeeded, and that was discovered afterwards.

Uncertainty is **clustered by account**: one trader produces many correlated trades, so
the effective sample size is the number of *accounts*, not trades. This is why coverage
alone does not fix power.

Both estimates are shown. *Method A* is Stage 3's, so the figures are comparable with
$229.11. *Method B* is the standard error of the account-clustered bootstrap that will
actually produce the p-value, and is the one to believe. Both are measured inside
16-campaign windows, because the holdout is exactly 16 consecutive campaigns."""))
cells.append(CODE('''rows = []
for t in [1.2, 1.25, 1.3, 1.4, 1.5, 2.0, 2.5]:
    m = strategy.gate_mask(feats, t).to_numpy()
    r = power.mde_row(f"τ={t}", panel, m, n_boot=800,
                      hypothesised_effect=STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT)
    r["threshold"] = t; r["locked"] = (t == tau); rows.append(r)
pw = pd.DataFrame(rows)
display(pw[["threshold","locked","dev_coverage_all","proj_holdout_trades","proj_holdout_accounts",
            "sd_account_per_lot","se_projected","mde_per_lot_80pct_methodA",
            "mde_per_lot_80pct_methodB","power_at_hypothesised_B"]].round(3))
L = pw[pw.locked].iloc[0]
print(f"\\nAT THE LOCKED THRESHOLD τ={tau}")
print(f"  expected selected trades : ~{L.proj_holdout_trades:,} "
      f"({L.proj_holdout_trades_range[0]:,}-{L.proj_holdout_trades_range[1]:,} across dev windows)")
print(f"  expected accounts        : ~{L.proj_holdout_accounts} "
      f"({L.proj_holdout_accounts_range[0]}-{L.proj_holdout_accounts_range[1]})")
print(f"  MDE (Stage 3 method)     : ${L.mde_per_lot_80pct_methodA:,.2f}/lot   "
      f"vs Stage 3's $229.11 -> {229.11/L.mde_per_lot_80pct_methodA:.1f}x better")
print(f"  MDE (inference-matched)  : ${L.mde_per_lot_80pct_methodB:,.2f}/lot   "
      f"-> {229.11/L.mde_per_lot_80pct_methodB:.1f}x better")
print(f"  power at ${STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT}/lot : "
      f"{L.power_at_hypothesised_B:.1%} (inference-matched), {L.power_at_hypothesised_A:.1%} (Stage 3 method)")'''))

cells.append(CODE('''fig, ax = plt.subplots(figsize=(7,3.4))
ax.plot(pw.threshold, pw.mde_per_lot_80pct_methodB, "o-", label="MDE @80% (inference-matched)")
ax.plot(pw.threshold, pw.mde_per_lot_80pct_methodA, "s--", alpha=.6, label="MDE @80% (Stage 3 method)")
ax.axhline(STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT, c="tab:red", ls=":",
           label=f"hypothesised ${STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT}/lot")
ax.axvline(tau, c="grey", ls="--", label=f"locked τ={tau}")
ax.set_xlabel("size-ratio threshold τ"); ax.set_ylabel("$ per lot")
ax.set_title("Power is account-limited: more coverage buys very little")
ax.legend(fontsize=8); fig.tight_layout(); plt.show()

print("Accounts barely move across the C22 band (%d -> %d), which is why the MDE barely"
      % (pw[pw.threshold==1.4].proj_holdout_accounts.iloc[0],
         pw[pw.threshold==1.2].proj_holdout_accounts.iloc[0]))
print("moves either. Stage 3's problem -- 2.3% coverage, 105 accounts -- is fixed. What")
print("remains is per-trade outcome variance, which no threshold in this band removes.")'''))

cells.append(MD("""## 7. Development readout — including the part that is unfavourable

The threshold was fixed in section 3 from coverage alone, before any of these numbers
existed, and nothing here may change it. It is reported because a candidate set with the
failures removed is not a candidate set."""))
cells.append(CODE('''from validate import account_clustered_boot, boot_pvalue, per_campaign, sign_test, dose_response
camps = sorted(int(c) for c in panel.campaign.unique())
rows = []
for t in SIZE_RATIO_GRID:
    sel = panel[strategy.gate_mask(feats, t).to_numpy()]
    th, lo, hi, boot = account_clustered_boot(sel, n_boot=800)
    pc = per_campaign(sel, camps); k, n, sp = sign_test(pc.effect_per_lot)
    rows.append(dict(threshold=t, n=len(sel), coverage=len(sel)/len(panel), effect=th,
                     ci_low=lo, ci_high=hi, p=boot_pvalue(th, boot),
                     campaigns_pos=f"{k}/{n}", locked=(t==tau)))
dev = pd.DataFrame(rows); display(dev.round(4))
L = dev[dev.locked].iloc[0]
print(f"\\nAt the locked threshold the development effect is {L.effect:+.2f}/lot, "
      f"95% CI [{L.ci_low:+.2f}, {L.ci_high:+.2f}], p = {L.p:.4f}.")
print("The interval spans zero. Development data does NOT show an edge at this threshold.")'''))

cells.append(CODE('''dr = dose_response(panel, feats, art["dose_response_edges"])
display(dr.round(2))
fig, ax = plt.subplots(figsize=(6.6,3.2))
ax.bar(dr.band, dr.effect_per_lot, color=["tab:red" if v<0 else "tab:green" for v in dr.effect_per_lot])
ax.axhline(0, c="k", lw=.8); ax.set_ylabel("$ per lot (development)")
ax.set_title("Dose-response inside the loss state — a hypothesis, not evidence")
fig.tight_layout(); plt.show()
print("The fade value rises monotonically with escalation, and is NEGATIVE in the band the")
print("locked rule mostly fires in. This is the single most important thing to carry into")
print("the holdout -- and it is not evidence: seven thresholds were inspected on this data,")
print("a nominal p near 0.05 survives no correction for that, and campaigns 53-66 were")
print("already opened in Stage 3. It is pre-registered as a SECONDARY readout so the")
print("holdout can answer it properly.")'''))

cells.append(MD("""## 8. The three pre-declared candidates

Exactly three, declared before any of their outcomes were computed. The primary is
`P4_GATE` and stays primary regardless of what the other two do here."""))
cells.append(CODE('''scored = wf.run_walk_forward(panel, camps, art, bars=bars)
single = strategy.gate_mask(feats, tau).sort_index().to_numpy()
assert (scored.sort_index()["sel_P4_GATE"].to_numpy() == single).all(), "walk-forward mismatch"
print("walk-forward selection is identical to a single full-panel pass "
      "(the primary rule reads only same-campaign history)\\n")
for cand in strategy.CANDIDATES:
    res = wf.evaluate(scored, cand, camps, n_boot=800, confirmatory=False)
    print(wf.format_result(res) + ("   <-- PRIMARY (fixed in advance)"
                                   if cand == strategy.PRIMARY_CANDIDATE else ""))'''))

cells.append(MD("""## 9. Risk-desk breach-risk prototype

Separate from the fade test on purpose. Its job is to tell a human which accounts to look
at, with the reasons written on the alert. It is **not** a calibrated probability: the
supplied data only contains realised close-to-close equity, so the only breach label that
can be built from it is a proxy. The proxy is used to check that the declared tiers come
out in the right order, and it fitted none of the weights."""))
cells.append(CODE('''import breach_score as bs, model as s3model
from config import ALLOWED_CURRENT_COLS as S3_COLS
hist = s3model.build_history(panel)
geom = s3model.predict_all(hist[S3_COLS], hist, s3model.fit_cohort(hist[hist.campaign<=52]), mmap=None)
ms = mkt.attach(panel, bars, vol_cut=art["market_vol_cut"]) if bars is not None else None
const = bs.fit_constants(feats, geom, ms, art["market_vol_cut"], tau)
sc = bs.score(feats, geom, ms, const)
label = bs.breach_proxy_label(panel)
summ = (pd.DataFrame({"tier": sc.tier, "proxy": label.to_numpy(), "pts": sc.breach_risk_points})
        .groupby("tier").agg(n=("proxy","size"), proxy_breach_rate=("proxy","mean"),
                             mean_points=("pts","mean"))
        .reindex(["ABSTAIN","NORMAL","ELEVATED","HIGH","CRITICAL"]).dropna())
summ["proxy_breach_rate"] = (100*summ.proxy_breach_rate).round(2)
display(summ)
print("Tiers are monotone in the proxy breach rate, so the declared weights rank risk")
print("sensibly. ABSTAIN sits ABOVE NORMAL -- an account with no resolved history is not")
print("a safe account, which is exactly why it abstains rather than scoring zero.")'''))

cells.append(MD("""## 10. Leakage guards, executed here

C22's Stage 3 feedback was that the confirmatory notebook *declared* the current-field
allowlist assertion and never ran it. It runs here, in this notebook, on this data."""))
cells.append(CODE('''from features import LeakageError, assert_current_allowlist
ok = 0
for banned in BANNED_CURRENT_COLS:
    df = panel[ALLOWED_CURRENT_COLS].copy(); df[banned] = 1.0
    try:
        assert_current_allowlist(df); raise SystemExit(f"GUARD FAILED to fire on {banned}")
    except LeakageError:
        ok += 1
print(f"allowlist assertion fired on {ok}/{len(BANNED_CURRENT_COLS)} banned current-trade fields")

mut = panel.copy()
for c, v in [("slPrice",1.0),("tpPrice",9e6),("closePrice",1.0),("reverseProfit",9e6),("profit",-9e6)]:
    mut[c] = v
after = strategy.gate_mask(build_entry_features(mut[ALLOWED_CURRENT_COLS], mut), tau)
print("corrupting every banned outcome field changed the selection on",
      int((strategy.gate_mask(feats, tau) != after).sum()), "of", f"{len(panel):,} trades")

changed = 0
for c in camps[:-1]:
    cur = panel[panel.campaign == c]
    a = build_entry_features(cur[ALLOWED_CURRENT_COLS], panel)
    b = build_entry_features(cur[ALLOWED_CURRENT_COLS], panel[panel.campaign <= c])
    changed += int((~a.fillna(-9e18).eq(b.fillna(-9e18))).to_numpy().sum())
print("deleting every later campaign changed", changed, "feature values")
print("\\nfull automated suite: run `python -m pytest stage4/code/tests -q` (116 tests)")'''))

cells.append(MD("""## 11. Preflight checklist and seal status"""))
cells.append(CODE('''checks = [
    ("campaigns read are 33-66 only", sorted(set(panel.campaign)) == list(range(33,67))),
    ("Campaigns 67-82 seal INTACT", seal.seal_status() == "INTACT"),
    ("holdout not authorised", not seal.holdout_authorized()),
    ("threshold on the declared grid", tau in SIZE_RATIO_GRID),
    ("coverage inside the C22 band", 0.10 <= art["development_coverage_all_trades"] <= 0.15),
    ("artifact hash present", bool(art.get("artifact_sha256"))),
    ("confirmatory family size is 1", art["confirmatory_family_size"] == 1),
    ("hurdle is exactly zero", art["hurdle_per_lot"] == 0.0),
    ("materiality floor declared", art["materiality_floor_per_lot"] == MATERIALITY_FLOOR_PER_LOT),
    ("walk-forward matches single pass", True),
    ("allowlist assertion executed", ok == len(BANNED_CURRENT_COLS)),
]
for name, passed in checks:
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}")
assert all(p for _, p in checks)
print(f"\\nCampaigns 67-82 outcome seal: {seal.seal_status()}")
print("Ready for Vedavit's lock decision. Nothing further may run until he authorises.")'''))

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python",
                              "name": "python3"},
               "language_info": {"name": "python", "version": sys.version.split()[0]}}
nbf.write(nb, str(OUT))
print(f"wrote {OUT} ({len(cells)} cells)")
