#!/usr/bin/env python3
"""Direction-aware selective fade sprint — the single execution runner.

Campaigns 33-66 ONLY. Executed once, top to bottom, after the protocol and code are
committed. No result-dependent edit is permitted afterwards.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SPRINT = HERE.parent
REPO = SPRINT.parent.parent
for p in (HERE, REPO / "stage4" / "innovation", REPO / "stage4" / "code", REPO / "code"):
    sys.path.insert(0, str(p))

import df_features as F                                # noqa: E402
import df_models as M                                  # noqa: E402
import identity as I                                   # noqa: E402
import market as mkt                                   # noqa: E402

EV = SPRINT / "evidence"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--user-data-dir", required=True)
    ap.add_argument("--market-file", required=True)
    ap.add_argument("--sentinel-wf", required=True,
                    help="existing outer-walk-forward Sentinel/SPR-A3 predictions")
    ap.add_argument("--cache", default=None,
                    help="OUTSIDE the repo. Feature-construction checkpoint so the run can "
                         "be resumed across the execution shell's time limit. Infrastructure "
                         "only: the cached frames are the same deterministic features.")
    ap.add_argument("--only", default=None, choices=["F1", "F2"],
                    help="run one model; results are combined by --report")
    ap.add_argument("--report", action="store_true",
                    help="combine cached per-model results and emit every deliverable")
    a = ap.parse_args(argv)
    EV.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)

    def say(*x):
        line = " ".join(str(v) for v in x)
        print(line, flush=True)
        _LOG.append(line)

    cache = Path(a.cache) if a.cache else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)

    say("=" * 78)
    say("C22 STAGE 4 -- DIRECTION-AWARE SELECTIVE FADE SPRINT (DEVELOPMENT ONLY)")
    say("=" * 78)
    say(f"started (UTC): {started.isoformat()}")

    # ------------------------------------------------------------------ 1. LOAD
    built = cache / "df_built.pkl" if cache else None
    if built and built.exists():
        say(f"[cache] reusing deterministic feature build from {built}")
        blob = pd.read_pickle(built)
        panel, frame, beh_base, habit_stats, side_audit, n_sent = (
            blob["panel"], blob["frame"], blob["beh_base"], blob["habit_stats"],
            blob["side_audit"], blob["n_sent"])
        F.assert_dev_scope(panel["campaign"].unique(), "cached panel")
        say(f"campaigns {int(panel.campaign.min())}-{int(panel.campaign.max())}, "
            f"{len(panel):,} rows, {n_sent:,} rows carry an out-of-sample Sentinel score")
        return _stage2(say, a, panel, frame, beh_base, habit_stats, side_audit, n_sent,
                       started, cache)
    panel = F.load_dev_panel(a.trades_dir)
    say(f"\ncampaigns loaded : {int(panel.campaign.min())}-{int(panel.campaign.max())}")
    say(f"maximum campaign : {int(panel.campaign.max())}  (must be <= {F.DEV_MAX})")
    say(f"rows             : {len(panel):,}   accounts {panel.accountId.nunique():,}")
    assert int(panel.campaign.max()) <= F.DEV_MAX

    side_audit = F.audit_side_values(panel)
    say(f"side audit       : {side_audit['counts']}  -> BUY=+1, SELL=-1")

    m1 = mkt.load_m1(a.market_file)
    tmax = panel["openDateTime"].max()
    m1 = m1[m1["t"] <= tmax].copy()
    say(f"M1 bars          : {len(m1):,} restricted to <= {tmax} (campaigns 33-66 range)")

    roster = I.load_user_data(a.user_data_dir, dev_max=F.DEV_MAX, verbose=False)
    F.assert_dev_scope(roster["campaign"].unique(), "User Data roster")
    ident = I.attach_person_id(panel[["campaign", "accountId"]], roster)
    cluster = np.where(ident["person_matched"].to_numpy(),
                       ident["person_id"].to_numpy(), ident["account_key"].to_numpy())
    say(f"identity         : {int(ident.person_matched.sum()):,}/{len(panel):,} matched "
        f"({100*ident.person_matched.mean():.2f}%), "
        f"{len(np.unique(cluster)):,} clusters")

    # ------------------------------------------------------------- 2. FEATURES
    market_dir = F.build_market_direction(panel, m1)
    beh_base, habit_stats = F.build_behaviour_fold_independent(panel)
    say("\nbehavioural block : within-campaign statistics computed once (fold-independent);")
    say("                    the cohort habit fallback is re-fitted inside EVERY fold on")
    say("                    that fold's training campaigns only.")
    say(f"\nfeatures         : {len(F.FROZEN_FEATURES)} frozen "
        f"({len(F.MARKET_DIR_FEATURES)} directional + {len(F.BEHAVIOUR_FEATURES)} "
        f"behavioural)")
    say(f"anchor bar age   : median {np.nanmedian(market_dir['_anchor_age_min']):.2f} min "
        f"(>= 1.0 by construction: only fully completed bars)")

    frame = pd.DataFrame(index=panel.index)
    for c in F.MARKET_DIR_FEATURES:
        frame[c] = market_dir[c]
    frame["campaign"] = panel["campaign"].to_numpy()
    frame["amount"] = panel["amount"].to_numpy()
    frame["reverseProfit"] = panel["reverseProfit"].to_numpy()
    frame["target"] = F.target_fade_value_per_lot(panel).to_numpy()
    frame["cluster"] = cluster
    frame["account_key"] = ident["account_key"].to_numpy()

    # --------------------------------------------- 3. OUT-OF-SAMPLE SENTINEL
    wf = pd.read_pickle(a.sentinel_wf)
    F.assert_dev_scope(wf["campaign"].unique(), "sentinel walk-forward predictions")
    common = frame.index.intersection(wf.index)
    chk = np.allclose(frame.loc[common, "amount"], wf.loc[common, "amount"]) and \
        np.allclose(frame.loc[common, "reverseProfit"], wf.loc[common, "reverseProfit"])
    if not chk:
        raise AssertionError(
            "SENTINEL JOIN: the walk-forward predictions do not align row-for-row with the "
            "panel (amount / reverseProfit disagree). Refusing to attach a score to the "
            "wrong trade.")
    say(f"sentinel OOS     : {len(common):,} rows aligned and verified "
        f"(amount and reverseProfit match row-for-row)")
    frame["sentinel_oos"] = np.nan
    frame.loc[common, "sentinel_oos"] = wf.loc[common, "SPR-A3"].to_numpy()
    # RUNTIME BUG 2, repaired before any result existed. The two predeclared interactions
    # multiply the Sentinel score by one market-direction column and one BEHAVIOURAL column,
    # and the behavioural block is joined per fold -- so they cannot be computed here.
    # They are now built inside the per-fold builder, which is also where they belong: the
    # behavioural half is fold-dependent, so the interaction is too.
    n_sent = int(frame["sentinel_oos"].notna().sum())
    say(f"                   {n_sent:,} rows carry a usable score; F2's universe is "
        f"restricted to these (declared in the protocol)")
    if built:
        pd.to_pickle({"panel": panel, "frame": frame, "beh_base": beh_base,
                      "habit_stats": habit_stats, "side_audit": side_audit,
                      "n_sent": n_sent}, built)
        say(f"[cache] feature build checkpointed to {built}")
    return _stage2(say, a, panel, frame, beh_base, habit_stats, side_audit, n_sent,
                   started, cache)


def _stage2(say, a, panel, frame, beh_base, habit_stats, side_audit, n_sent, started,
            cache):
    import df_features as F
    import df_models as M

    def make_builder(row_mask):
        def build(train_campaigns):
            beh, _ = F.attach_fold_habits(beh_base, habit_stats, panel, train_campaigns)
            out = frame.join(beh)
            F.assert_allowed_inputs(out[F.FROZEN_FEATURES], F.FROZEN_FEATURES,
                                    "per-fold frozen matrix")
            out["sent_x_extension"] = out["sentinel_oos"] * out["extension_15m"]
            out["sent_x_loss_escalation"] = (out["sentinel_oos"]
                                             * out["prior_loss_x_log_size_ratio"])
            return out[row_mask]
        return build

    results, selections, feats_by_name = {}, {}, {}
    all_campaigns = sorted(frame["campaign"].unique())
    todo = [("F1", F.FROZEN_FEATURES, pd.Series(True, index=frame.index)),
            ("F2", F.FROZEN_FEATURES + F.SENTINEL_FEATURES,
             frame["sentinel_oos"].notna())]
    if a.only:
        todo = [t for t in todo if t[0] == a.only]
    for name, feats, mask in todo:
        cached = cache / f"df_wf_{name}.pkl" if cache else None
        if cached and cached.exists() and not a.only:
            wfres = pd.read_pickle(cached)
            say(f"[cache] reusing {name} walk-forward from {cached}")
        else:
            wfres = M.walk_forward(make_builder(mask), all_campaigns, feats, name,
                                   progress=say, cache_dir=cache)
            if cached:
                pd.to_pickle(wfres, cached)
                say(f"[cache] {name} walk-forward checkpointed")
        sel = pd.Series(False, index=frame.index)
        sel.loc[wfres.index] = wfres["selected"].to_numpy()
        selections[name] = sel
        results[name] = wfres
        feats_by_name[name] = feats
        avail = sorted(wfres.loc[wfres["available"], "campaign"].unique().tolist())
        unavail = sorted(set(wfres["campaign"].unique()) - set(avail))
        say(f"\n{name}: scored {len(wfres):,} rows over campaigns "
            f"{min(avail) if avail else '-'}-{max(avail) if avail else '-'}; "
            f"selected {int(sel.sum()):,}")
        if unavail:
            say(f"    UNAVAILABLE folds (insufficient inner history): {unavail}")

    if a.only:
        say(f"\n[stage] {a.only} complete and checkpointed. Re-invoke without --only to "
            f"combine both models and emit the deliverables.")
        return 0

    # --------------------------------------------------------------- 5. COMPARATORS
    scored_mask = pd.Series(False, index=frame.index)
    for name in ("F1", "F2"):
        scored_mask.loc[results[name].index] = True
    scored = frame[scored_mask]
    beh_p4, _ = F.attach_fold_habits(beh_base, habit_stats, panel, all_campaigns)
    p4 = (beh_p4["prior_loss"].fillna(0).astype(bool)
          & (np.exp(beh_p4["log_size_ratio"]) > 1.3)) & scored_mask
    comparators = {"fade_nothing": pd.Series(False, index=frame.index),
                   "fade_everything": scored_mask,
                   "P4_gate": p4}

    beh_final, cohort_final = F.attach_fold_habits(beh_base, habit_stats, panel,
                                                   all_campaigns)
    frame_full = frame.join(beh_final)
    frame_full["sent_x_extension"] = frame_full["sentinel_oos"] * frame_full["extension_15m"]
    frame_full["sent_x_loss_escalation"] = (frame_full["sentinel_oos"]
                                            * frame_full["prior_loss_x_log_size_ratio"])
    _write(say, frame_full, scored, selections, comparators, results, side_audit, started,
           n_sent, panel, feats_by_name, beh_base, habit_stats, all_campaigns)
    return 0


def _stats(frame, mask, label):
    sub = frame[mask]
    if len(sub) == 0:
        return {"candidate": label, "n_selected": 0, "note": "no trades selected"}
    rp = sub["reverseProfit"].to_numpy(float)
    amt = sub["amount"].to_numpy(float)
    cl = sub["cluster"].to_numpy()
    lot = M.cluster_boot(rp, amt, cl)
    eq = M.cluster_boot(rp, amt, cl, equal_weight=True)
    per_c = (sub.groupby("campaign")
             .apply(lambda g: pd.Series({
                 "n": len(g), "lots": g["amount"].sum(),
                 "effect_per_lot": g["reverseProfit"].sum() / g["amount"].sum(),
                 "contribution": g["reverseProfit"].sum()}), include_groups=False))
    contrib = per_c["contribution"].sort_values(ascending=False)
    total = float(sub["reverseProfit"].sum())
    drop3 = sub[~sub["campaign"].isin(contrib.head(3).index)]
    drop3_eff = (float(drop3["reverseProfit"].sum() / drop3["amount"].sum())
                 if len(drop3) and drop3["amount"].sum() > 0 else np.nan)
    pos = contrib[contrib > 0]
    top2_share = float(pos.head(2).sum() / pos.sum()) if pos.sum() > 0 else np.nan
    return {"candidate": label, "n_selected": int(len(sub)),
            "n_people": int(pd.Series(cl).nunique()),
            "n_campaign_accounts": int(sub["account_key"].nunique()),
            "lots": float(amt.sum()),
            "lot_weighted": lot["point"], "lot_ci": lot["ci"], "lot_p": lot["p_value"],
            "mde_80": lot["mde_80"], "n_clusters": lot["n_clusters"],
            "equal_weighted": eq["point"], "equal_ci": eq["ci"],
            "campaigns_estimable": int(len(per_c)),
            "campaigns_positive": int((per_c["effect_per_lot"] > 0).sum()),
            "effect_drop_top3": drop3_eff, "top2_profit_share": top2_share,
            "per_campaign": per_c.reset_index().to_dict(orient="records"),
            "total_reverse_profit": total}


def _write(say, frame, scored, selections, comparators, results, side_audit, started,
           n_sent, panel, feats_by_name, beh_base, habit_stats, all_campaigns):
    rows = {}
    for name, sel in selections.items():
        rows[name] = _stats(frame, sel, name)
    for name, sel in comparators.items():
        if sel.any():
            rows[name] = _stats(frame, sel, name)
        else:
            rows[name] = {"candidate": name, "n_selected": 0, "lot_weighted": 0.0,
                          "note": "fade nothing: $0 by construction"}

    raw_p = {k: rows[k]["lot_p"] for k in ("F1", "F2") if "lot_p" in rows[k]}
    adj = M.holm(raw_p) if raw_p else {}
    for k, v in adj.items():
        rows[k]["holm_p"] = v

    n_scored = int(len(scored))
    say("\n" + "=" * 78)
    say("RESULTS -- development walk-forward, campaigns 43-66")
    say("=" * 78)
    say(f"{'candidate':<16}{'n':>7}{'cov%':>8}{'lots':>10}{'$/lot':>10}"
        f"{'95% CI':>22}{'raw p':>9}{'Holm p':>9}{'+camp':>8}")
    for k in ("F1", "F2", "fade_everything", "P4_gate", "fade_nothing"):
        r = rows[k]
        if r.get("n_selected", 0) == 0:
            say(f"{k:<16}{0:>7}{0.0:>8.2f}{0.0:>10.1f}{0.0:>10.2f}{'--':>22}{'--':>9}"
                f"{'--':>9}{'--':>8}")
            continue
        ci = f"[{r['lot_ci'][0]:+.2f}, {r['lot_ci'][1]:+.2f}]"
        hp = f"{r['holm_p']:.4f}" if "holm_p" in r else "--"
        say(f"{k:<16}{r['n_selected']:>7,}{100*r['n_selected']/n_scored:>8.2f}"
            f"{r['lots']:>10.1f}{r['lot_weighted']:>+10.2f}{ci:>22}{r['lot_p']:>9.4f}"
            f"{hp:>9}{r['campaigns_positive']:>4}/{r['campaigns_estimable']:<3}")

    say(f"\nscored universe  : {n_scored:,} trades")
    for k in ("F1", "F2"):
        r = rows[k]
        if r.get("n_selected", 0) == 0:
            continue
        say(f"\n{k}: equal-weighted {r['equal_weighted']:+.2f}/lot "
            f"[{r['equal_ci'][0]:+.2f}, {r['equal_ci'][1]:+.2f}] | "
            f"MDE(80%) {r['mde_80']:.2f}/lot | clusters {r['n_clusters']:,} | "
            f"drop-top-3 {r['effect_drop_top3']:+.2f}/lot | "
            f"top-2 profit share {r['top2_profit_share']:.3f}")

    # paired difference vs P4
    for k in ("F1", "F2"):
        if rows[k].get("n_selected", 0) == 0 or rows["P4_gate"].get("n_selected", 0) == 0:
            continue
        A = frame[selections[k]]
        B = frame[comparators["P4_gate"]]
        d = M.paired_diff_boot(A["reverseProfit"].to_numpy(float),
                               A["amount"].to_numpy(float), A["cluster"].to_numpy(),
                               B["reverseProfit"].to_numpy(float),
                               B["amount"].to_numpy(float), B["cluster"].to_numpy())
        rows[k]["paired_vs_p4"] = d
        say(f"{k} vs P4 paired difference: {d['difference']:+.2f}/lot "
            f"[{d['ci'][0]:+.2f}, {d['ci'][1]:+.2f}]  p={d['p_value']:.4f}")

    # overlap
    say("\nSELECTION OVERLAP")
    sets = {"F1": selections["F1"], "F2": selections["F2"], "P4": comparators["P4_gate"]}
    ov = []
    for a in sets:
        for b in sets:
            inter = int((sets[a] & sets[b]).sum())
            ov.append({"a": a, "b": b, "intersection": inter,
                       "jaccard": inter / max(1, int((sets[a] | sets[b]).sum()))})
            if a != b:
                say(f"  {a} & {b}: {inter:,} trades  jaccard "
                    f"{inter / max(1, int((sets[a] | sets[b]).sum())):.4f}")

    finished = datetime.now(timezone.utc)
    record = {"started_utc": started.isoformat(), "finished_utc": finished.isoformat(),
              "campaigns": sorted(int(c) for c in frame["campaign"].unique()),
              "max_campaign": int(frame["campaign"].max()),
              "side_audit": side_audit, "n_scored": n_scored,
              "n_rows_with_sentinel": n_sent,
              "frozen_features": F.FROZEN_FEATURES,
              "sentinel_features": F.SENTINEL_FEATURES,
              "results": rows, "overlap": ov,
              "f1_params": M.F1_PARAMS, "f2_params": M.F2_PARAMS,
              "n_boot": M.N_BOOT, "seed": M.SEED,
              "inner_percentile": M.INNER_PERCENTILE}
    (EV / "DF_RESULTS.json").write_text(json.dumps(record, indent=2, default=str))

    per = []
    for k in ("F1", "F2", "P4_gate", "fade_everything"):
        for r in rows[k].get("per_campaign", []):
            per.append({"candidate": k, **r})
    pd.DataFrame(per).to_csv(EV / "DF_PerCampaign.csv", index=False)
    pd.DataFrame(ov).to_csv(EV / "DF_SelectionOverlap.csv", index=False)
    (EV / "DF_EXECUTION_LOG.txt").write_text("\n".join(map(str, _LOG)) + "\n")
    say(f"\nfinished (UTC): {finished.isoformat()}")


_LOG = []


if __name__ == "__main__":
    raise SystemExit(main())
