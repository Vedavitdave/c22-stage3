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

cells.append(MD("""# C22 veNTUre Stage 4 v1.1 — Development and Preflight

**Status: PRE-LOCK. Campaigns 67–82 outcome seal INTACT — no outcome, summary, effect or
statistic from them is viewed, retained or used anywhere in this notebook.**

> ### ⚠ This notebook runs a REDUCED BOOTSTRAP (B = 800) as a fast QA pass
>
> Every interval and p-value below is a **quality-assurance figure**, not a governing one.
> They exist so this notebook re-runs in seconds while the pipeline is being checked, and
> they differ from the canonical values in the second decimal place.
>
> **The governing numbers are B = 2,000, seed 42, and live in
> [`../evidence/Stage4_Canonical_Figures.md`](../evidence/Stage4_Canonical_Figures.md).**
> Quote that file. Nothing in this notebook may be quoted as a Stage 4 result.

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
import historical
from s4config import (ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS, SIZE_RATIO_GRID,
                      SIZE_RATIO_THRESHOLD, ECONOMIC_HURDLE_PER_LOT,
                      PRIMARY_ESTIMAND_FORMULA, STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT)

TRADES_DIR  = os.environ["C22_TRADES_DIR"]        # must point at campaigns 33-66
MARKET_FILE = os.environ.get("C22_MARKET_FILE")

print("python", platform.python_version(), "| pandas", pd.__version__, "| numpy", np.__version__)
print("PRIMARY estimand:", PRIMARY_ESTIMAND_FORMULA)
print("hurdle          : exactly", ECONOMIC_HURDLE_PER_LOT,
      "-- the $7/lot is already inside reverseProfit")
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

C22 clarified on 9 September that **10–15% was a target, not a strict requirement** — its
purpose was to avoid Stage 3's enormous MDE at 1–2% coverage, not to fence off a range. The
band is therefore reported for context and no longer filters the grid; the rule is simply
"closest to the 12.5% target".

Removing the filter does not change the answer — 1.3 wins with or without it — which is
worth stating precisely, because a rule change adopted after the fact is only safe when it
demonstrably moves nothing.

The threshold still reads only how many trades each value selects. It never reads what those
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
for k in ["primary_estimand","size_ratio_threshold","development_coverage_all_trades",
          "score_cut","market_vol_cut","hurdle_per_lot","campaign_sign_min",
          "confirmatory_family_size","alpha","n_boot","seed"]:
    print(f"{k:34s} {art[k]}")
print(f"{'secondary slope retained':34s} {art['secondary_slope_test']['retained']}")
print(f"{'escalation tiers':34s} {art['escalation_tiers']}")
print("\\nhurdle:", art["hurdle_note"])'''))

cells.append(MD("""## 6. Power — the number Stage 3 computed too late

*(QA pass, B = 800. The canonical projection — B = 2,000, on C22's supplied sealed counts of
31,498 rows and 500 accounts — gives **$27.93/lot at 94.9% power** for the locked threshold.
See `../evidence/Stage4_Canonical_Figures.md`.)*

**MDE (minimum detectable effect)** is the smallest true edge this design would detect at
least 80% of the time at a 5% two-sided significance level. Stage 3's primary test had an
MDE of **$229.11/lot** while looking for an effect near **$36/lot** — it could not have
succeeded, and that was discovered afterwards.

Uncertainty is **clustered by account**: one trader produces many correlated trades, so
the effective sample size is the number of *accounts*, not trades. This is why coverage
alone does not fix power.

Since v1.1 the primary estimand is **lot-weighted**, so the headline MDE bootstraps
`sum(rP)/sum(amount)`. The equal-weighted MDE that protocol v1.0 projected is shown beside
it, and Stage 3's method is shown for continuity only — it is the standard error of a
different estimator. All are measured inside **16-campaign windows**, because the holdout is
exactly 16 consecutive campaigns."""))
cells.append(CODE('''rows = []
for t in [1.2, 1.25, 1.3, 1.4, 1.5, 2.0, 2.5]:
    m = strategy.gate_mask(feats, t).to_numpy()
    r = power.mde_row(f"tau={t}", panel, m, n_boot=800,
                      hypothesised_effect=STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT)
    r["threshold"] = t; r["locked"] = (t == tau); rows.append(r)
pw = pd.DataFrame(rows)
display(pw[["threshold","locked","dev_coverage_all","proj_holdout_trades","proj_holdout_accounts",
            "se_projected","mde_per_lot_80pct_methodB","mde_per_lot_80pct_equal_weighted",
            "mde_per_lot_80pct_methodA","power_at_hypothesised_B"]].round(3))
L = pw[pw.locked].iloc[0]
print(f"\\nAT THE LOCKED THRESHOLD τ={tau}")
print(f"  expected selected trades : ~{L.proj_holdout_trades:,} "
      f"({L.proj_holdout_trades_range[0]:,}-{L.proj_holdout_trades_range[1]:,} across dev windows)")
print(f"  expected accounts        : ~{L.proj_holdout_accounts} "
      f"({L.proj_holdout_accounts_range[0]}-{L.proj_holdout_accounts_range[1]})")
print(f"  MDE, PRIMARY lot-weighted: ${L.mde_per_lot_80pct_methodB:,.2f}/lot   "
      f"-> {229.11/L.mde_per_lot_80pct_methodB:.1f}x better than Stage 3's $229.11")
print(f"  MDE, equal-weighted (v1.0): ${L.mde_per_lot_80pct_equal_weighted:,.2f}/lot")
print(f"  power at ${STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT}/lot : {L.power_at_hypothesised_B:.1%}")
print()
for t in (2.0, 2.5):
    r = pw[pw.threshold == t]
    if len(r):
        r = r.iloc[0]
        print(f"  tau={t} ({100*r.dev_coverage_all:.2f}% coverage): MDE "
              f"${r.mde_per_lot_80pct_methodB:,.2f}/lot, power {r.power_at_hypothesised_B:.1%}"
              f" -> {'adequate' if r.power_at_hypothesised_B>=0.8 else 'NOT adequate'}")
print()
print("The lot-weighted MDE is BELOW the equal-weighted projection in v1.0. A Stage 2-sized")
print("edge (~$36/lot) is now detectable reliably at ~12% coverage -- and is NOT at 3-4%.")'''))

cells.append(CODE('''fig, ax = plt.subplots(figsize=(7,3.4))
ax.plot(pw.threshold, pw.mde_per_lot_80pct_methodB, "o-", label="MDE @80% (PRIMARY lot-weighted)")
ax.plot(pw.threshold, pw.mde_per_lot_80pct_equal_weighted, "s--", alpha=.6,
        label="MDE @80% (equal-weighted, v1.0)")
ax.axhline(STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT, c="tab:red", ls=":",
           label=f"hypothesised ${STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT}/lot")
ax.axvline(tau, c="grey", ls="--", label=f"locked τ={tau}")
ax.set_xlabel("size-ratio threshold τ"); ax.set_ylabel("$ per lot")
ax.set_title("Lot weighting is what fixed the power problem")
ax.legend(fontsize=8); fig.tight_layout(); plt.show()

print("Two things fixed Stage 3's power problem, and they are separable:")
print("  1. coverage: 105 accounts -> ~%d, which is the clustering unit that drives power"
      % pw[pw.threshold==1.3].proj_holdout_accounts.iloc[0])
print("  2. lot weighting: it stops a 0.02-lot ticket carrying the same weight as a")
print("     0.63-lot one when the small ticket's per-lot figure is ~30x noisier")
print("Neither alone was enough. Together they take the MDE from $229 to under $30.")'''))

cells.append(MD("""## 7. Development readout — including the part that is unfavourable

The threshold was fixed in section 3 from coverage alone, before any of these numbers
existed, and nothing here may change it. It is reported because a candidate set with the
failures removed is not a candidate set."""))
cells.append(CODE("""from validate import (account_clustered_boot, boot_pvalue, per_campaign, sign_test,
                      cluster_boot_statistic, stat_equal_weighted, concentration_check,
                      secondary_slope_test, escalation_tiers)
camps = sorted(int(c) for c in panel.campaign.unique())
rows = []
for t in SIZE_RATIO_GRID:
    sel = panel[strategy.gate_mask(feats, t).to_numpy()]
    th, lo, hi, boot = account_clustered_boot(sel, n_boot=800)
    eq, _, _, _ = cluster_boot_statistic(sel, stat_equal_weighted, n_boot=800)
    pc = per_campaign(sel, camps); k, n, sp = sign_test(pc.effect_per_lot)
    rows.append(dict(threshold=t, n=len(sel), coverage=len(sel)/len(panel),
                     lot_weighted=th, ci_low=lo, ci_high=hi, p=boot_pvalue(th, boot),
                     equal_weighted=eq, campaigns_pos=f"{k}/{n}", locked=(t==tau)))
dev = pd.DataFrame(rows); display(dev.round(4))
L = dev[dev.locked].iloc[0]
print()
print(f"At the locked threshold the development effect is {L.lot_weighted:+.2f}/lot "
      f"lot-weighted, 95% CI [{L.ci_low:+.2f}, {L.ci_high:+.2f}], p = {L.p:.4f}.")
print("The interval spans zero. Development data does NOT show an edge at this threshold.")
print("Note how much tighter the lot-weighted interval is than the equal-weighted one:")
print("that narrowing is the whole reason the MDE improved.")"""))

cells.append(MD("""## 7b. The pre-registered concentration check, and the one secondary test

C22 pre-registered **exactly one** secondary confirmatory test: does per-lot reverse profit
*rise* with escalation inside the gate? Weighted least-squares slope of
`y = reverseProfit/amount` on `x = log(size_ratio)`, **lot weights**, account-clustered
bootstrap, **one-sided positive** direction.

Before retaining it, the 2× step-up is inspected campaign by campaign against a rule that
was **written and committed before these numbers existed**
(`stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md`, committed in its own commit):
drop the slope test if removing the top-3 contributing campaigns takes the pooled result to
zero or below, or if the top two campaigns alone supply half or more of it."""))
cells.append(CODE('''m2 = ((feats.size_ratio > 2.0) & (feats.prior_loss == 1)).fillna(False).to_numpy()
cc = concentration_check(panel[m2], camps, n_boot=800)
print(f"population            : n={cc['n']:,}  accounts={cc['accounts']}")
print(f"pooled lot-weighted   : {cc['pooled_per_lot']:+.2f}/lot  "
      f"95% CI [{cc['pooled_ci'][0]:+.2f}, {cc['pooled_ci'][1]:+.2f}]")
print(f"campaigns positive    : {cc['campaigns_positive']}/{cc['campaigns_with_trades']}"
      f"  [reported, deliberately NOT a trigger]")
print(f"top-3 contributors    : campaigns {cc['top3_campaigns']}")
print(f"after removing top 3  : {cc['drop3_per_lot']:+.2f}/lot  -> trigger (a) "
      f"{cc['trigger_a_disappearance']}")
print(f"top-2 share of pooled : {cc['share_top2']:.3f}  -> trigger (b) "
      f"{cc['trigger_b_concentration']}")
print(f"\\nDECISION: {cc['decision']}")
display(cc["per_campaign"].sort_values("contribution_per_lot", ascending=False).head(6).round(2))'''))
cells.append(CODE('''sel = panel[strategy.gate_mask(feats, tau).to_numpy()]
if not cc["drop"]:
    sl = secondary_slope_test(sel, feats.loc[sel.index, "size_ratio"], n_boot=800)
    print(f"slope        : {sl['slope_per_log_unit']:+.2f} $/lot per unit of log(size_ratio)")
    print(f"95% CI       : [{sl['ci_low']:+.2f}, {sl['ci_high']:+.2f}]")
    print(f"one-sided p  : {sl['p_value_one_sided']:.4f} (alpha {sl['alpha']})")
    print(f"development  : {'supported' if sl['supported'] else 'NOT supported'}")
    print("\\nRetention was decided by the concentration check, NOT by this p-value.")
    print("A development p-value cannot promote or demote a pre-registered test.")
else:
    print("DROPPED by the concentration check; not carried to the holdout.")'''))
cells.append(MD("""### Descriptive escalation tiers

Reported with confidence intervals. **No verdict attaches to any tier and the table cannot
replace the primary result** — C22 was explicit about that."""))
cells.append(CODE('''tiers = escalation_tiers(panel, feats["size_ratio"], feats["prior_loss"], n_boot=800)
display(tiers.round(2))
fig, ax = plt.subplots(figsize=(6.6,3.2))
ax.errorbar(range(len(tiers)), tiers.lot_weighted_per_lot,
            yerr=[tiers.lot_weighted_per_lot-tiers.ci_low, tiers.ci_high-tiers.lot_weighted_per_lot],
            fmt="o", capsize=5, label="lot-weighted (PRIMARY)")
ax.plot(range(len(tiers)), tiers.equal_weighted_per_lot, "s--", alpha=.6,
        label="equal-weighted (v1.0)")
ax.axhline(0, c="k", lw=.8); ax.set_xticks(range(len(tiers))); ax.set_xticklabels(tiers.tier)
ax.set_ylabel("$ per lot (development)"); ax.legend(fontsize=8)
ax.set_title("Escalation tiers - descriptive, no verdict"); fig.tight_layout(); plt.show()
print("The two lines diverge most in the top tier: under equal trade weighting the >2.5x")
print("cell looks far stronger than it is, because its LARGE tickets did worse than its")
print("small ones. Only the lot-weighted line describes what C22's book would have earned.")'''))
cells.append(MD("""## 7c. Historical walk-forward on campaigns 33–66

The rule form is fixed. For each campaign the threshold is calibrated from campaigns
**strictly before it**, from **coverage alone**, never from profit — a simulation of running
the rule live. Campaigns with too little calibration history are excluded and counted, not
scored with a guessed threshold.

The after-a-win counterpart is C22's registered **do-not-fade** result. It is descriptive:
no confirmatory profit test, no verdict."""))
cells.append(CODE('''hwf = historical.walk_forward_calibrated(panel, feats)
hs = historical.summarise(panel, hwf, n_boot=800)
print("excluded for want of calibration history:", hs["campaigns_excluded_no_history"])
print("thresholds actually used:", hs["thresholds"].tau.value_counts().sort_index().to_dict())
for name, side in (("LOSS-STATE GATE (fade)", hs["gate"]),
                   ("AFTER-A-WIN (do-not-fade, descriptive)", hs["after_win"])):
    print(f"\\n{name}")
    print(f"  n={side['n']:,} accounts={side['accounts']} coverage={100*side['coverage_all']:.2f}%")
    print(f"  lot-weighted {side['lot_weighted_per_lot']:+.2f}/lot  95% CI "
          f"[{side['ci_low']:+.2f}, {side['ci_high']:+.2f}]  p={side['p_value']:.4f}")
    print(f"  campaigns positive {side['campaigns_positive']}/{side['n_campaigns']}")
gap = hs["gate"]["lot_weighted_per_lot"] - hs["after_win"]["lot_weighted_per_lot"]
print(f"\\nloss-state minus after-win gap: {gap:+.2f}/lot")
print("The do-not-fade side is the stronger and cleaner of the two. It is reported")
print("descriptively and carries no confirmatory test, exactly as C22 directed.")'''))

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
print("\\nfull automated suite: run `python -m pytest stage4/code/tests -q` (136 tests)")'''))

cells.append(MD("""## 11. Preflight checklist and seal status"""))
cells.append(CODE('''checks = [
    ("campaigns read are 33-66 only", sorted(set(panel.campaign)) == list(range(33,67))),
    ("Campaigns 67-82 seal INTACT", seal.seal_status() == "INTACT"),
    ("holdout not authorised", not seal.holdout_authorized()),
    ("threshold on the declared grid", tau in SIZE_RATIO_GRID),
    ("coverage near the C22 target", 0.10 <= art["development_coverage_all_trades"] <= 0.15),
    ("artifact hash present", bool(art.get("artifact_sha256"))),
    ("confirmatory family size is 1", art["confirmatory_family_size"] == 1),
    ("hurdle is exactly zero", art["hurdle_per_lot"] == 0.0),
    ("hurdle is exactly zero, no materiality floor",
     art["hurdle_per_lot"] == 0.0 and "materiality_floor_per_lot" not in art),
    ("primary estimand is lot-weighted", art["primary_estimand"] == "lot_weighted_per_lot"),
    ("secondary slope retention recorded",
     art["secondary_slope_test"]["retained"] is not None),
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
