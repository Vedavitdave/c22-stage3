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
compliance by `compliance.py`. Nothing is refitted -- not the model, not the cohort
constants, and since the calibration freeze, not the hand score's Platt mapping either:
there is no `.fit()` call anywhere on this path. No threshold moves, no metric is
redefined. A runner that retyped a formula would be a fourth implementation of it, and the
one that ran would not be the one that was reviewed.

WHAT "ONE LOOK" MEANS HERE -- STATED EXACTLY
--------------------------------------------
This runner reads the sealed files, and then calls the LOCKED fade runner, which reads them
again for itself. An earlier version of this file claimed the data was loaded once. That
was false, and the honest correction is not to edit the locked runner into taking a frame
-- that would modify a locked implementation to make a sentence true, which is the wrong
way round. So the claim is restated to what is actually guaranteed:

  * The sealed files are read by TWO fixed, pre-registered code paths -- this runner's
    staged read and the locked fade runner's own loader -- inside ONE uninterrupted
    execution of one process.
  * NO HUMAN RECEIVES ANY RESULT BETWEEN THE TWO READS. Nothing is printed, written to a
    final location, or otherwise made visible until every computation has finished.
  * NO MODEL, THRESHOLD, FEATURE, ESTIMAND OR DECISION CHANGES BETWEEN THE READS. Both
    paths run against artefacts hashed before the first read and re-verified after the
    last, and nothing is fitted at any point.
  * "One look" therefore means ONE NON-ADAPTIVE ANALYTICAL EVALUATION. It does not mean one
    physical file read, and this package does not claim that it does. What a one-look test
    protects against is the analysis adapting to what the analyst saw; two mechanical reads
    by two frozen code paths, with no human in between, cannot adapt to anything.

IDENTITY COVERAGE IS COMPUTED BEFORE ANY OUTCOME COLUMN IS OPENED
-----------------------------------------------------------------
Stage A reads `accountId` out of the trade files and `account`/`email` out of User Data,
and nothing else, then computes coverage. Stage B loads the full panel. The order is
recorded in a column ledger that is written into the result JSON, so the claim can be
checked afterwards by someone who was not in the room. See `onelook/staged_identity.py`.

NOTHING IS PRINTED, AND NOTHING IS PUBLISHED, UNTIL EVERYTHING SUCCEEDS
-----------------------------------------------------------------------
Every stage writes into a buffer and every file is written into a private staging
directory. The results acquire their final name in a single atomic directory rename, after
Sentinel, fade, compliance AND post-run verification have all passed. On any failure the
staging directory is destroyed and the only file that survives is `ONELOOK_FAILURE.txt`.
A half-finished one-look run that shows a fade result but not a Sentinel result invites
exactly the decision the pre-registration exists to prevent, so it is not merely unreported
-- it is not left on disk.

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
import os
import platform
import shutil
import sys
import tempfile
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
import sentinel_holdout as SH              # noqa: E402
import staged_identity as SI               # noqa: E402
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


def _identity_frame(keys: pd.DataFrame, roster: pd.DataFrame,
                    dev_user_data_dir: str | None) -> pd.DataFrame:
    """person_id / account_key aligned to `keys`, plus each person's first-seen campaign.

    `keys` is a frame of exactly [campaign, accountId] -- the staged pre-outcome read in
    stage A, the full panel's two identity columns in stage B. Nothing else is touched, so
    the same function serves both and the two cannot drift apart.

    `first_seen` spans development AND evaluation campaigns, because "returning" means seen
    in a strictly earlier campaign -- including one from 33-66.
    """
    joined = I.attach_person_id(keys[["campaign", "accountId"]], roster)
    first = roster[roster["person_id"].notna()].groupby("person_id")["campaign"].min()
    if dev_user_data_dir:
        dev = I.load_user_data(dev_user_data_dir, dev_max=66, verbose=False)
        dfirst = dev[dev["person_id"].notna()].groupby("person_id")["campaign"].min()
        first = pd.concat([first, dfirst]).groupby(level=0).min()
    out = joined[["person_id", "person_matched", "account_key"]].copy()
    out["first_seen"] = out["person_id"].map(first).fillna(10 ** 9).astype(int)
    return out


def _coverage(ident_frame: pd.DataFrame, roster: pd.DataFrame, n_rows: int) -> dict:
    """The coverage numbers. Order-invariant by construction, which is what lets the
    pre-outcome computation and the post-load recomputation be compared for equality."""
    return {
        "trade_rows": int(n_rows),
        "rows_matched_to_a_person": int(ident_frame["person_matched"].sum()),
        "match_rate": float(ident_frame["person_matched"].mean()),
        "distinct_persons": int(ident_frame.loc[ident_frame.person_matched,
                                                "person_id"].nunique()),
        "distinct_campaign_accounts": int(ident_frame["account_key"].nunique()),
        "user_data_rows": int(len(roster)),
    }


# ---------------------------------------------------------------------------
# atomic staging: nothing is published until everything has succeeded
# ---------------------------------------------------------------------------

def _make_staging(out: Path) -> Path:
    """A validated, empty, private staging directory beside the final output directory.

    Every computation writes here -- including the locked fade runner, which writes files
    of its own as it goes and would otherwise leave a fade result behind when a later stage
    failed. A sibling of the destination, so publication is a rename on one filesystem.
    """
    parent = out.parent
    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{out.name}-staging-", dir=parent))
    r_stage, r_out = staging.resolve(), out.resolve()
    if r_stage == r_out or r_out in r_stage.parents or r_stage in r_out.parents:
        shutil.rmtree(staging, ignore_errors=True)
        raise RuntimeError(f"STAGING ERROR: {staging} overlaps the output directory {out}")
    if not staging.is_dir() or any(staging.iterdir()):
        raise RuntimeError(f"STAGING ERROR: {staging} is not a fresh empty directory")
    probe = staging / ".writable"
    probe.write_text("x", encoding="utf-8")
    probe.unlink()
    return staging


def _publish(staging: Path, out: Path, *, rehearsing: bool) -> list[str]:
    """Move the staged results into place as ONE atomic rename, or not at all.

    A per-file copy loop can be interrupted halfway and leave exactly the partial result
    this package exists to prevent. Renaming the directory cannot: either the destination
    name points at the finished staging directory or it does not.
    """
    if out.exists() and any(out.iterdir()):
        if not rehearsing:
            raise RuntimeError(
                f"REFUSING TO PUBLISH: {out} already contains files. A one-look result is "
                f"written once; overwriting a previous one is not a thing this runner will "
                f"do. Move the existing directory aside and take it to Vedavit.")
        superseded = out.parent / f".{out.name}-superseded-{os.getpid()}"
        shutil.rmtree(superseded, ignore_errors=True)
        os.replace(out, superseded)
    else:
        superseded = None
        if out.exists():
            out.rmdir()
    os.replace(staging, out)
    if superseded is not None:
        shutil.rmtree(superseded, ignore_errors=True)
    return sorted(str(q.relative_to(out)) for q in out.rglob("*") if q.is_file())


def _discard(staging: Path) -> None:
    """Remove every staged numerical output. Called on any failure, before anything else."""
    shutil.rmtree(staging, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--user-data-dir", required=True)
    ap.add_argument("--market-file", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--dev-user-data-dir", default=None,
                    help="development User Data, for the returning/first-appearance split")
    ap.add_argument("--rehearsal-allow-dirty", action="store_true",
                    help="REHEARSAL ONLY. Skips the clean-tree, local-equals-remote, "
                         "authorised-commit and implementation-freeze checks, which cannot "
                         "hold while the package is still being built. Never honoured for "
                         "the real run; the strict path is exercised by the test suite.")
    ap.add_argument("--rehearse-dev", action="store_true",
                    help="REHEARSAL. Campaigns 51-66 through this exact code path with "
                         "BOTH authorisation gates CLOSED. Refuses to touch campaign 67+.")
    a = ap.parse_args(argv)

    out = Path(a.out_dir)          # NOT created yet: preflight must pass first
    log = Buffered()
    ledger = SI.ColumnLedger()
    rehearsing = bool(a.rehearse_dev)
    started = datetime.now(timezone.utc)

    # ---------------------------------------------------------------- 0. PREFLIGHT
    # Runs before any data file is opened, and before the output directory exists.
    try:
        if a.rehearsal_allow_dirty and not rehearsing:
            raise PF.PreflightError(
                "--rehearsal-allow-dirty is a rehearsal-only relaxation and can never "
                "apply to the real run")
        pre = PF.run(a.trades_dir, a.user_data_dir, rehearsing=rehearsing,
                     rehearsal_skip_provenance=bool(a.rehearsal_allow_dirty),
                     out_dir=a.out_dir)
    except PF.PreflightError as e:
        # Refusal is the ONLY thing printed immediately. No output directory is created,
        # no staging directory exists, and no file of any kind is written.
        print(f"\nREFUSED -- the one-look run did not start.\n  {e}\n")
        print(f"Campaigns 67-82 seal: {seal.seal_status()}")
        print("No sealed file was opened. No result file was written.")
        return 2

    pre_existing = sorted(str(q.relative_to(out)) for q in out.rglob("*")) \
        if out.exists() else []
    staging = _make_staging(out)

    eval_campaigns = REHEARSAL_CAMPAIGNS if rehearsing else HOLDOUT_CAMPAIGNS
    dev_max = 66 if rehearsing else 82
    allow_holdout = None if not rehearsing else False
    log.banner("C22 STAGE 4 -- COMBINED ONE-LOOK RUN"
               + ("  *** REHEARSAL, SEAL CLOSED ***" if rehearsing else ""))
    log(f"started (UTC)   : {started.isoformat()}")
    log(f"python {platform.python_version()}  pandas {pd.__version__}  "
        f"numpy {np.__version__}")
    log(f"campaigns       : {eval_campaigns[0]}-{eval_campaigns[-1]}")
    log(f"seal            : {seal.seal_status()}")
    log(f"preflight       : {pre['report']['n_checks']} checks, all passed")
    log(f"seal.py source  : {pre['seal_source']['working_tree_state']} "
        f"({pre['seal_source']['detail']})")
    if a.rehearsal_allow_dirty:
        log("\n*** PROVENANCE CHECKS SKIPPED (--rehearsal-allow-dirty). Clean-tree,")
        log("*** local-equals-remote, authorised-commit and implementation-freeze were NOT")
        log("*** verified. Permitted for a rehearsal only; refused for the real run.")
    if rehearsing:
        log("\n*** THIS IS A REHEARSAL ON CAMPAIGNS 51-66. NOT THE OFFICIAL RUN. ***")
        log("*** No campaign above 66 is read. Every number below is development")
        log("*** data and carries no verdict weight whatsoever.")

    sent = fade_text = None
    comp: dict = {}
    coverage_a: dict = {}

    try:
        # ------------------------------------- 1. STAGE A: IDENTITY, PRE-OUTCOME
        # Exactly two columns of the trade files (accountId, plus the campaign taken from
        # the filename) and exactly two of the User Data files (account, email). No outcome
        # column exists in this process yet, which is what makes the coverage statement
        # below a fact about what has been read rather than about what is printed first.
        staged_ids = SI.read_identity_only(
            a.trades_dir, max_campaign=dev_max, allow_holdout=allow_holdout,
            campaigns=eval_campaigns, ledger=ledger)
        roster = I.load_user_data(a.user_data_dir, dev_max=dev_max, verbose=False)
        ledger.record("user_data_read", roster.columns, rows=int(len(roster)))
        ident_a = _identity_frame(staged_ids, roster, a.dev_user_data_dir)
        coverage_a = _coverage(ident_a, roster, len(staged_ids))
        ledger.mark("coverage_computed")

        leaked = ledger.outcome_columns_before("coverage_computed")
        if leaked:
            raise RuntimeError(
                f"PRE-OUTCOME GUARANTEE BROKEN: outcome column(s) {leaked} were "
                f"materialised before identity coverage was computed.")

        log.banner("IDENTITY COVERAGE -- computed before any outcome column was opened")
        log(f"  trade rows                : {coverage_a['trade_rows']:,}")
        log(f"  matched to a person       : "
            f"{coverage_a['rows_matched_to_a_person']:,} "
            f"({100 * coverage_a['match_rate']:.2f}%)")
        log(f"  distinct persons          : {coverage_a['distinct_persons']:,}")
        log(f"  distinct campaign-accounts: "
            f"{coverage_a['distinct_campaign_accounts']:,}")
        log(f"  User Data rows read       : {coverage_a['user_data_rows']:,} "
            f"({roster['source_format'].value_counts().to_dict()})")
        log("  Columns in memory at this point: accountId and campaign from the trade")
        log("  files, account and email from User Data. No price, no P&L, no timestamp,")
        log("  no label. Coverage is measured here, not guessed, and the column ledger in")
        log("  the result JSON records the order so the claim is checkable afterwards.")

        # ------------------------------------- 2. STAGE B: THE FULL PANEL
        if rehearsing:
            panel = s4loader.load_development(a.trades_dir)
        else:
            panel = s4loader.load_upto(a.trades_dir, max_campaign=82)
        panel = panel[panel["campaign"].isin(eval_campaigns)].copy()
        ledger.record("full_panel_load", panel.columns, rows=int(len(panel)))
        present = sorted(int(c) for c in panel["campaign"].unique())
        if present != eval_campaigns:
            raise RuntimeError(f"EVALUATION SCOPE ERROR: {present} != {eval_campaigns}")

        same = SI.assert_same_population(staged_ids, panel[["campaign", "accountId"]])
        ident_frame = _identity_frame(panel[["campaign", "accountId"]], roster,
                                      a.dev_user_data_dir)
        coverage_b = _coverage(ident_frame, roster, len(panel))
        if coverage_a != coverage_b:
            raise RuntimeError(
                f"COVERAGE MISMATCH between the pre-outcome read and the full panel:\n"
                f"  pre-outcome : {coverage_a}\n  full panel  : {coverage_b}\n"
                f"The coverage reported above would not describe the rows the metrics run "
                f"on. Refusing.")
        log(f"\n  Re-measured on the full panel after loading: identical "
            f"({same['pairs']:,} (campaign, account) pairs, {same['rows']:,} rows).")

        bars = mkt.bar_features(mkt.load_m1(a.market_file))

        # ------------------------------------- 3. SENTINEL
        art = S.load_artifact(ARTEFACT)
        baseline = json.loads(BASELINE.read_text())
        sent = SH.evaluate(panel, bars, art, baseline, ident_frame)

        # ------------------------------------- 4. FADE, locked code, into STAGING
        fade_dir = staging / "fade"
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

        # ------------------------------------- 5. COMPLIANCE, separate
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

        # ------------------------------------- 6. COMPOSE AND RE-VERIFY, still staged
        _compose(log, sent, fade_text, comp, rehearsing, eval_campaigns)

        post_rep = PF.PreflightReport()
        post = PF.verify_integrity(post_rep, authorised_run=not rehearsing,
                                   canonical=not a.rehearsal_allow_dirty)
        log.banner("POST-RUN RE-VERIFICATION")
        log(f"  model_sha256    : {post['models']['model_sha256']}")
        log(f"  artifact_sha256 : {post['models']['artifact_sha256']}")
        log(f"  scorer_sha256   : {post['models']['scorer_sha256']}")
        log(f"  identity loader : {post['models']['identity_loader_sha256']}")
        log(f"  seal.py source  : {post['seal_source']['working_tree_state']} "
            f"({post['seal_source']['detail']})")
        log(f"  {post_rep.as_dict()['n_checks']} integrity checks re-run after the "
            f"computation, by the same code that ran before it")
        log("  every pinned implementation file is unchanged since preflight")

        finished = datetime.now(timezone.utc)
        log(f"\nfinished (UTC): {finished.isoformat()}")
        text = "\n".join(log.lines)
        (staging / ("REHEARSAL_LOG.txt" if rehearsing else "ONELOOK_LOG.txt")).write_text(
            text + "\n", encoding="utf-8")

        record = {"run_utc_started": started.isoformat(),
                  "run_utc_finished": finished.isoformat(),
                  "rehearsal": rehearsing, "campaigns": eval_campaigns,
                  "preflight": pre,
                  "post_run_verification": {
                      "seal_source": post["seal_source"],
                      "locked": post["locked"],
                      "models": {k: v for k, v in post["models"].items()
                                 if k != "pinned_sources"},
                      "checks": post_rep.as_dict()},
                  "identity_coverage_pre_outcome": coverage_a,
                  "column_ledger": ledger.as_list(),
                  "staged_vs_panel": same,
                  "sentinel": sent, "compliance": comp,
                  "fade_stdout_file": "fade/FADE_STDOUT.txt",
                  "python": platform.python_version(), "pandas": pd.__version__,
                  "numpy": np.__version__}
        (staging / ("REHEARSAL_RESULT.json" if rehearsing
                    else "ONELOOK_RESULT.json")).write_text(
            json.dumps(record, indent=2, default=str), encoding="utf-8")
        (staging / "fade" / "FADE_STDOUT.txt").write_text(fade_text, encoding="utf-8")
        _write_manifest(staging, record, text)

    except BaseException:                                      # noqa: BLE001
        return _record_failure(out, staging, started, rehearsing, pre_existing)

    # ================================================================= PUBLISH
    # Everything succeeded, including post-run verification. Only now do the results
    # acquire their final name, and only now does a number become visible to a human.
    #
    # Publication is inside the same failure contract as everything before it. An earlier
    # version of this runner put it outside, so an OSError from the rename escaped
    # uncaught and left the staging directory on disk -- a complete, correct, invisible
    # result that no procedure accounted for. The injected-failure test for this point is
    # what found that, which is the reason it exists.
    try:
        published = _publish(staging, out, rehearsing=rehearsing)
    except BaseException:                                      # noqa: BLE001
        return _record_failure(out, staging, started, rehearsing, pre_existing)

    log.release(None)
    print(f"\n[published {len(published)} file(s) to {out}]")
    return 0


def _record_failure(out: Path, staging: Path, started, rehearsing: bool,
                    pre_existing: list) -> int:
    """Destroy every staged number, then write the ONE file a failed run may leave.

    Used by BOTH failure paths -- during computation and during publication -- so the two
    cannot drift apart and leave one of them without the guarantee.
    """
    _discard(staging)
    out.mkdir(parents=True, exist_ok=True)
    (out / "ONELOOK_FAILURE.txt").write_text(
        f"THE COMBINED ONE-LOOK RUN FAILED BEFORE COMPLETION.\n\n"
        f"started (UTC): {started.isoformat()}\n"
        f"failed  (UTC): {datetime.now(timezone.utc).isoformat()}\n"
        f"rehearsal    : {rehearsing}\n\n"
        f"{traceback.format_exc()}\n\n"
        f"NO RESULT IS REPORTED AND NO PARTIAL OUTPUT SURVIVES. Every number this run "
        f"produced -- Sentinel, fade, compliance, logs, JSON, CSV and manifest alike -- "
        f"was computed inside a private staging directory that has been deleted. A "
        f"partial one-look run is not a result, and showing one arm of it would invite "
        f"exactly the decision the pre-registration exists to prevent. Preserve this "
        f"file, change nothing, and take it to Vedavit.\n",
        encoding="utf-8")
    survivors = sorted(str(q.relative_to(out)) for q in out.rglob("*")
                       if str(q.relative_to(out)) not in set(pre_existing)
                       and q.name != "ONELOOK_FAILURE.txt")
    if survivors:
        with (out / "ONELOOK_FAILURE.txt").open("a", encoding="utf-8") as fh:
            fh.write(f"\nWARNING: unexpected surviving file(s): {survivors}\n")
    print("\nTHE RUN FAILED BEFORE COMPLETION. No result is reported.")
    print(f"The complete error is preserved at {out / 'ONELOOK_FAILURE.txt'}")
    print("No partial result survives. Do not rerun. Take the file to Vedavit.")
    return 3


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
