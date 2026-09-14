#!/usr/bin/env python3
"""The combined Campaign 67-82 one-look runner. THREE CONCLUSIONS, KEPT APART.

    1. Sentinel  sentinel-risk-product-1.1.0 under the v2 holdout protocol -- a PREDICTION
    2. Fade      locked Stage 4 v1.3, unchanged, via stage4/code/run_holdout.py -- a
                 separate confirmatory test with its own verdict table
    3. Compliance the deterministic multiple-account rule -- a DIRECT DETECTION, not a
                 prediction, with no metric and no verdict

WHAT THIS RUNNER DOES NOT DO
----------------------------
It does not reimplement a single formula. The fade test is executed by the locked
`run_holdout.main()`; Sentinel by the frozen scorer and `onelook/sentinel_holdout.py`;
compliance by `compliance.py`. Nothing is refitted, no threshold moves, no metric is
redefined. A runner that retyped a formula would be a fourth implementation of it, and the
one that ran would not be the one that was reviewed.

NOTHING IS PRINTED UNTIL EVERYTHING IS COMPUTED
------------------------------------------------
Every stage writes into a buffer. Results reach a human only in `release()`, after all
three computations have finished. A partial run therefore produces no number at all --
which is the point: a half-finished one-look run that shows a fade result but not a
Sentinel result invites exactly the decision the pre-registration exists to prevent.

THE OLD RISK PROTOTYPE IS NOT A FOURTH HEADLINE
------------------------------------------------
`run_holdout.py` section 9 evaluates the superseded hand-built prototype. It is part of a
LOCKED file and is not edited. Its output is captured, filed under
`fade/historical_risk_prototype/`, and reported only under an explicit
HISTORICAL / DESCRIPTIVE heading. It carries no verdict and is not compared to Sentinel.

USAGE
-----
Rehearsal (seal closed, campaigns 51-66 through the same code path):
    python stage4/innovation/run_final_onelook.py --rehearse-dev \\
        --trades-dir "$DEV" --market-file "$M1" --user-data-dir "$UD" \\
        --out-dir stage4/innovation/onelook/rehearsal

The real run is documented in onelook/EXECUTION_COMMAND.md and requires BOTH
authorisation gates. This script refuses everything else.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import platform
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
for p in (HERE, HERE / "onelook", HERE / "sentinel", REPO / "stage4" / "code",
          REPO / "code"):
    sys.path.insert(0, str(p))

import compliance as CMP                   # noqa: E402
import identity as I                       # noqa: E402
import market as mkt                       # noqa: E402
import preflight as PF                     # noqa: E402
import s4loader                            # noqa: E402
import seal                                # noqa: E402
import sentinel as S                       # noqa: E402
import sentinel_holdout as SH               # noqa: E402
import sprint_features as sf               # noqa: E402
import run_holdout as FADE                 # noqa: E402  (LOCKED implementation, reused)

REHEARSAL_CAMPAIGNS = list(range(51, 67))
HOLDOUT_CAMPAIGNS = list(range(67, 83))
ARTEFACT = REPO / PF.SENTINEL_ARTEFACT
BASELINE = REPO / PF.BASELINE_CONSTANTS


class Buffered:
    """Collects everything, shows nothing until release()."""

    def __init__(self):
        self.lines: list[str] = []

    def __call__(self, *a):
        self.lines.append(" ".join(str(x) for x in a))

    def banner(self, t):
        self("\n" + "=" * 78); self(t); self("=" * 78)

    def release(self, fh=None):
        text = "\n".join(self.lines)
        print(text)
        if fh is not None:
            fh.write_text(text + "\n", encoding="utf-8")
        return text


def _identity_frame(panel: pd.DataFrame, user_data_dir: str, dev_user_data_dir: str | None,
                    dev_max: int) -> pd.DataFrame:
    """person_id / account_key aligned to `panel`, plus each person's first-seen campaign.

    `first_seen` spans development AND evaluation campaigns, because "returning" means
    seen in a strictly earlier campaign -- including one from 33-66.
    """
    ident = I.load_user_data(user_data_dir, dev_max=dev_max, verbose=False)
    joined = I.attach_person_id(panel[["campaign", "accountId"]], ident)
    first = ident[ident["person_id"].notna()].groupby("person_id")["campaign"].min()
    if dev_user_data_dir:
        dev = I.load_user_data(dev_user_data_dir, dev_max=66, verbose=False)
        dfirst = dev[dev["person_id"].notna()].groupby("person_id")["campaign"].min()
        first = pd.concat([first, dfirst]).groupby(level=0).min()
    out = joined[["person_id", "person_matched", "account_key"]].copy()
    out["first_seen"] = out["person_id"].map(first).fillna(10 ** 9).astype(int)
    return out, ident


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--user-data-dir", required=True)
    ap.add_argument("--market-file", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--dev-user-data-dir", default=None,
                    help="development User Data, for the returning/first-appearance split "
                         "and the hand score's Platt mapping")
    ap.add_argument("--rehearsal-allow-dirty", action="store_true",
                    help="REHEARSAL ONLY. Skips the clean-tree and local-equals-remote "
                         "checks, which cannot hold while the package is still being "
                         "built. Never honoured for the real run; the strict path is "
                         "exercised by the test suite.")
    ap.add_argument("--rehearse-dev", action="store_true",
                    help="REHEARSAL. Campaigns 51-66 through this exact code path with "
                         "BOTH authorisation gates CLOSED. Refuses to touch campaign 67+.")
    a = ap.parse_args(argv)

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log = Buffered()
    rehearsing = bool(a.rehearse_dev)
    started = datetime.now(timezone.utc)

    # ---------------------------------------------------------------- 0. PREFLIGHT
    # Runs before any data file is opened. Raises rather than returning on failure.
    try:
        if a.rehearsal_allow_dirty and not rehearsing:
            raise PF.PreflightError(
                "--rehearsal-allow-dirty is a rehearsal-only relaxation and can never "
                "apply to the real run")
        pre = PF.run(a.trades_dir, a.user_data_dir, rehearsing=rehearsing,
                     rehearsal_skip_provenance=bool(a.rehearsal_allow_dirty))
    except PF.PreflightError as e:
        # Refusal is the ONLY thing printed immediately, and no result file is written.
        print(f"\nREFUSED -- the one-look run did not start.\n  {e}\n")
        print(f"Campaigns 67-82 seal: {seal.seal_status()}")
        print("No sealed file was opened. No result file was written.")
        return 2

    eval_campaigns = REHEARSAL_CAMPAIGNS if rehearsing else HOLDOUT_CAMPAIGNS
    dev_max = 66 if rehearsing else 82
    log.banner("C22 STAGE 4 -- COMBINED ONE-LOOK RUN"
               + ("  *** REHEARSAL, SEAL CLOSED ***" if rehearsing else ""))
    log(f"started (UTC)   : {started.isoformat()}")
    log(f"python {platform.python_version()}  pandas {pd.__version__}  "
        f"numpy {np.__version__}")
    log(f"campaigns       : {eval_campaigns[0]}-{eval_campaigns[-1]}")
    log(f"seal            : {seal.seal_status()}")
    log(f"preflight       : {pre['report']['n_checks']} checks, all passed")
    if a.rehearsal_allow_dirty:
        log("\n*** PROVENANCE CHECKS SKIPPED (--rehearsal-allow-dirty). Clean-tree and")
        log("*** local-equals-remote were NOT verified. This is permitted for a rehearsal")
        log("*** only and is refused outright for the real run.")
    if rehearsing:
        log("\n*** THIS IS A REHEARSAL ON CAMPAIGNS 51-66. NOT THE OFFICIAL RUN. ***")
        log("*** No campaign above 66 is read. Every number below is development")
        log("*** data and carries no verdict weight whatsoever.")

    errors: list[dict] = []
    sent = fade_text = None
    comp = {}

    try:
        # ------------------------------------------------------ 1-2. LOAD, ONCE
        if rehearsing:
            panel = s4loader.load_development(a.trades_dir)
        else:
            panel = s4loader.load_upto(a.trades_dir, max_campaign=82)
        panel = panel[panel["campaign"].isin(eval_campaigns)].copy()
        present = sorted(int(c) for c in panel["campaign"].unique())
        if present != eval_campaigns:
            raise RuntimeError(f"EVALUATION SCOPE ERROR: {present} != {eval_campaigns}")
        bars = mkt.bar_features(mkt.load_m1(a.market_file))

        # ------------------------------------------------------ 3-4. IDENTITY, REPORTED FIRST
        ident_frame, roster = _identity_frame(panel, a.user_data_dir,
                                              a.dev_user_data_dir, dev_max)
        log.banner("IDENTITY COVERAGE -- reported before any outcome is read")
        log(f"  trade rows                : {len(panel):,}")
        log(f"  matched to a person       : {int(ident_frame['person_matched'].sum()):,} "
            f"({100*ident_frame['person_matched'].mean():.2f}%)")
        log(f"  distinct persons          : "
            f"{ident_frame.loc[ident_frame.person_matched,'person_id'].nunique():,}")
        log(f"  distinct campaign-accounts: {ident_frame['account_key'].nunique():,}")
        log(f"  User Data rows read       : {len(roster):,} "
            f"({roster['source_format'].value_counts().to_dict()})")
        log("  Coverage is unknown in advance and is not guessed; it is measured here and")
        log("  reported before a single metric is computed.")

        # ------------------------------------------------------ 5-6. SENTINEL
        art = S.load_artifact(ARTEFACT)
        baseline = json.loads(BASELINE.read_text())
        dev_hs, dev_y = _development_platt_inputs(a, baseline)
        sent = SH.evaluate(panel, bars, art, baseline, ident_frame, (dev_hs, dev_y))

        # ------------------------------------------------------ 7. FADE, locked code
        fade_dir = out / "fade"
        fade_dir.mkdir(parents=True, exist_ok=True)
        argv_fade = ["--trades-dir", a.trades_dir, "--market-file", a.market_file,
                     "--artifact", str(REPO / "stage4/model/stage4_model_artifact.json"),
                     "--out-dir", str(fade_dir)]
        if rehearsing:
            argv_fade.append("--rehearse-dev")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = FADE.main(argv_fade)
        fade_text = buf.getvalue()
        if rc != 0:
            raise RuntimeError(f"the locked fade runner exited {rc}")

        # ------------------------------------------------------ 8. COMPLIANCE, separate
        # Scoped to the evaluation campaigns so the headline counts and the per-campaign
        # breakdown describe the same thing. The rule is per (campaign, person), so
        # restricting the roster cannot change any individual campaign's answer.
        roster_eval = roster[roster["campaign"].isin(eval_campaigns)]
        per_person = CMP.detect(roster_eval)
        flagged = CMP.flag_accounts(roster_eval, per_person)
        comp = CMP.summarise(per_person, flagged, roster_eval)
        comp["scope"] = f"campaigns {eval_campaigns[0]}-{eval_campaigns[-1]}"
        traded = set(zip(panel["campaign"], panel["accountId"]))
        fl = flagged[flagged["multiple_account_compliance_breach"]]
        comp["flagged_accounts_that_traded"] = int(
            sum((c, x) in traded for c, x in zip(fl["campaign"], fl["accountId"])))
        assert sum(comp["breaches_by_campaign"].values()) == \
            comp["person_campaign_blocks_in_breach"], \
            "the per-campaign breakdown must sum to the headline block count"

    except Exception as e:                                     # noqa: BLE001
        errors.append({"stage": "computation", "error": repr(e),
                       "traceback": traceback.format_exc()})
        (out / "ONELOOK_FAILURE.txt").write_text(
            f"THE COMBINED ONE-LOOK RUN FAILED BEFORE COMPLETION.\n\n"
            f"started (UTC): {started.isoformat()}\n"
            f"failed  (UTC): {datetime.now(timezone.utc).isoformat()}\n"
            f"rehearsal    : {rehearsing}\n\n"
            f"{traceback.format_exc()}\n\n"
            f"NO RESULT IS REPORTED. A partial one-look run is not a result, and showing "
            f"one arm of it would invite exactly the decision the pre-registration exists "
            f"to prevent. Preserve this file, change nothing, and take it to Vedavit.\n",
            encoding="utf-8")
        print("\nTHE RUN FAILED BEFORE COMPLETION. No result is reported.")
        print(f"The complete error is preserved at {out/'ONELOOK_FAILURE.txt'}")
        print("Do not rerun. Do not edit anything. Take the file to Vedavit.")
        return 3

    # ================================================================= RELEASE
    # Everything is computed. Only now does a number become visible to a human.
    _compose(log, sent, fade_text, comp, rehearsing, eval_campaigns)

    post = PF.check_model_and_sources(PF.PreflightReport())
    log.banner("POST-RUN RE-VERIFICATION")
    log(f"  model_sha256    : {post['model_sha256']}")
    log(f"  artifact_sha256 : {post['artifact_sha256']}")
    log(f"  scorer_sha256   : {post['scorer_sha256']}")
    log(f"  identity loader : {post['identity_loader_sha256']}")
    log("  every pinned implementation file is unchanged since preflight")

    finished = datetime.now(timezone.utc)
    log(f"\nfinished (UTC): {finished.isoformat()}")
    text = log.release(out / ("REHEARSAL_LOG.txt" if rehearsing else "ONELOOK_LOG.txt"))

    record = {"run_utc_started": started.isoformat(),
              "run_utc_finished": finished.isoformat(),
              "rehearsal": rehearsing, "campaigns": eval_campaigns,
              "preflight": pre, "post_run_verification": {
                  k: v for k, v in post.items() if k != "pinned_sources"},
              "sentinel": sent, "compliance": comp,
              "fade_stdout_file": "fade/FADE_STDOUT.txt",
              "python": platform.python_version(), "pandas": pd.__version__,
              "numpy": np.__version__}
    (out / ("REHEARSAL_RESULT.json" if rehearsing else "ONELOOK_RESULT.json")).write_text(
        json.dumps(record, indent=2, default=str), encoding="utf-8")
    (out / "fade" / "FADE_STDOUT.txt").write_text(fade_text, encoding="utf-8")
    _write_manifest(out, record, text)
    return 0


def _development_platt_inputs(a, baseline):
    """Hand-score points and labels from campaigns 33-66, for the Brier mapping only.

    Read from the development cache when present. The mapping must never be fitted on the
    evaluation rows; without it the hand score's Brier would be computed on points/100,
    which is a unit mismatch that would flatter Sentinel for the wrong reason.
    """
    import os
    cache = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
    base = pd.read_pickle(cache / "sprint_base.pkl")
    if int(base["campaign"].max()) != 66:
        raise RuntimeError("the Platt mapping may only be fitted on campaigns 33-66")
    hab = sf.apply_cohort_habits(base, baseline["cohort_habit_constants"])
    import run_model_a as MA
    hs = MA.hand_score(base, hab, baseline["wide_stop_ell_cut"], baseline["vol_cut"])
    return hs.to_numpy(), base["breach_proxy"].to_numpy()


def _compose(log, sent, fade_text, comp, rehearsing, campaigns):
    tag = "REHEARSAL -- " if rehearsing else ""

    log.banner(f"{tag}1. SENTINEL -- PRIMARY RESULT (reported first, per the v2 protocol)")
    pr = sent["primary"]
    log(f"  PRIMARY PR-AUC            : {pr['value']:.4f}")
    log(f"  criterion                 : {pr['criterion']}")
    log(f"  >= 0.55                   : {pr['meets_threshold']}")
    log(f"  > corrected hand score    : {pr['beats_hand_score']} "
        f"(hand score {pr['hand_score_pr_auc']:.4f})")
    log(f"  SUCCESS                   : {pr['SUCCESS']}")
    a_, b_ = sent["arm_A_sentinel"], sent["arm_B_hand_score_corrected"]
    log(f"\n  arm A Sentinel   PR-AUC {a_['pr_auc']:.4f}  ROC {a_['roc_auc']:.4f}  "
        f"Brier {a_['brier']:.4f}  n {a_['n']:,}  base {a_['base_rate']:.4f}")
    log(f"  arm B hand score PR-AUC {b_['pr_auc']:.4f}  ROC {b_['roc_auc']:.4f}  "
        f"Brier {b_['brier']:.4f}")
    log(f"  arm C            {sent['arm_C_note']}")
    u = sent["uncertainty"]["primary_person_clustered"]
    s_ = sent["uncertainty"]["primary_account_clustered_sensitivity"]
    log(f"\n  PR-AUC difference A-B, person-clustered : {u['difference']:+.4f} "
        f"CI [{u['ci'][0]:+.4f}, {u['ci'][1]:+.4f}] over {u['n_clusters']:,} persons")
    log(f"  (campaign, accountId) sensitivity        : {s_['difference']:+.4f} "
        f"CI [{s_['ci'][0]:+.4f}, {s_['ci'][1]:+.4f}] over {s_['n_clusters']:,} accounts")
    log(f"  unmatched row share                      : "
        f"{sent['uncertainty']['unmatched_row_share']:.4f}")

    log("\n  BANDS (alerts, observed proxy rate, lift, alerts per campaign, false alerts "
        "per breach caught):")
    for b, row in sent["band_table"].items():
        log(f"    {b:<9} n={int(row['alerts']):>6,}  rate {row['observed_breach_proxy_rate']:.4f}  "
            f"lift {row['lift_vs_base']:.3f}  {row['alerts_per_campaign']:.1f}/campaign  "
            f"{row['false_alerts_per_breach_caught']:.2f} false per caught")
    log("\n  CALIBRATION (decile mean predicted -> observed):")
    cal = sent["calibration_deciles"]["sentinel"]
    for mp, ob, n in zip(cal["mean_predicted"], cal["observed_rate"], cal["n"]):
        log(f"    {mp:.3f} -> {ob:.3f}  (n={n:,})")
    log("\n  COHORTS:")
    for k, v in sent["cohorts"].items():
        if k.startswith("_"):
            continue
        if "pr_auc" in v:
            log(f"    {k:<20} n={v['n']:>6,}  PR-AUC {v['pr_auc']:.4f}  "
                f"ROC {v['roc_auc']:.4f}  Brier {v['brier']:.4f}")
        else:
            log(f"    {k:<20} {v}")
    log(f"    expectation: {sent['cohorts']['_expectation']}")
    log("\n  LEAD TIME BEFORE THE BREACH PROXY:")
    for k, v in sent["lead_time"].items():
        log(f"    {k:<38} {v}")
    log(f"\n  {sent['statements']['ranking_not_probability']}")
    log(f"  {sent['statements']['proxy_not_platform_event']}")

    log.banner(f"{tag}2. FADE -- LOCKED v1.3 CONFIRMATORY TEST (separate verdict)")
    log("  Produced by the LOCKED stage4/code/run_holdout.py, unchanged. Its verdict is")
    log("  its own and is not affected by anything in section 1.")
    keep, skipping = [], False
    for line in fade_text.splitlines():
        if line.strip().startswith("9. PRE-REGISTERED RISK-PROTOTYPE"):
            skipping = True
        if skipping and line.strip().startswith("11. RESULT RECORD"):
            skipping = False
        if not skipping:
            keep.append(line)
    log("\n".join(keep))

    log.banner(f"{tag}2b. HISTORICAL / DESCRIPTIVE ONLY -- the superseded risk prototype")
    log("  stage4/code/run_holdout.py section 9 evaluates the hand-built prototype that")
    log("  Sentinel replaced. It is part of a LOCKED file and was not edited, so its")
    log("  output is captured rather than suppressed. It is NOT a fourth headline, carries")
    log("  NO verdict, and is not compared with Sentinel. Full text:")
    log("      fade/FADE_STDOUT.txt  (section 9)")

    log.banner(f"{tag}3. COMPLIANCE -- DIRECT DETECTION, NOT A PREDICTION")
    log(f"  rule         : {comp['rule']}")
    log(f"  finding type : {comp['finding_type']}")
    log(f"  people with multiple accounts in one campaign : "
        f"{comp['distinct_people_in_breach']:,}")
    log(f"  person-campaign breach blocks                 : "
        f"{comp['person_campaign_blocks_in_breach']:,}")
    log(f"  campaign-accounts flagged                     : {comp['accounts_flagged']:,}")
    log(f"  maximum accounts held by one person           : "
        f"{comp['max_accounts_one_person_held_in_one_campaign']}")
    log(f"  flagged accounts that traded                  : "
        f"{comp['flagged_accounts_that_traded']:,}")
    log(f"  scope                                         : {comp.get('scope', 'n/a')}")
    log(f"  by campaign                                   : {comp['breaches_by_campaign']}")
    log("\n  No PR-AUC, probability, confidence interval or predictive verdict is assigned")
    log("  to compliance, and none can be: it reads a stated rule directly off the identity")
    log("  table. It is not a feature of any model and not an input to fade eligibility.")

    log.banner(f"{tag}ISOLATION, RESTATED")
    log("  The Sentinel result did not alter the fade verdict.")
    log("  Fade eligibility did not enter any Sentinel number.")
    log("  The compliance flag entered neither predictive metric.")


def _write_manifest(out: Path, record: dict, text: str) -> None:
    import hashlib
    files = sorted(p for p in out.rglob("*") if p.is_file())
    lines = ["# One-look result manifest", "",
             f"Run finished {record['run_utc_finished']}. "
             f"Rehearsal: {record['rehearsal']}.", "",
             "| file | bytes | sha256 |", "|---|---:|---|"]
    for p in files:
        lines.append(f"| `{p.relative_to(out)}` | {p.stat().st_size:,} | "
                     f"`{hashlib.sha256(p.read_bytes()).hexdigest()}` |")
    lines += ["", f"Log sha256: `{hashlib.sha256(text.encode()).hexdigest()}`", "",
              "These files are the immutable record of the run. Do not edit them; a "
              "correction is a new file beside them."]
    (out / "RESULT_MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
