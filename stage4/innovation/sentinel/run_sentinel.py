#!/usr/bin/env python3
"""C22 Sentinel prototype runner -- campaigns 33-66 development demonstration.

Produces one reason-coded decision row per eligible trade. Account-keyed output is written
ONLY to a path outside version control, and only when asked for; what lands in the repository
is an aggregate summary and a synthetic-reference sample.

This runner CANNOT reach campaigns 67-82: it loads through the sealed development loader.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / "code"))

import compliance as CMP                  # noqa: E402
import identity as I                      # noqa: E402
import run_model_a as MA                  # noqa: E402
import sentinel as S                      # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))


def anonymous_ref(person_id: str, salt_free_index: dict) -> str:
    """A stable, short, non-reversible display reference. Never an email, never an
    account id, never the person_id itself."""
    return salt_free_index.setdefault(person_id, f"REF-{len(salt_free_index) + 1:05d}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact",
                    default="stage4/innovation/sentinel/sentinel_model_v1_1.json")
    ap.add_argument("--out-dir", default="stage4/innovation/evidence")
    ap.add_argument("--user-data-dir", required=True,
                    help="the compliance rule is evaluated on the FULL identity roster, not "
                         "on the trade panel: a person's second account counts even if it "
                         "never placed a trade")
    ap.add_argument("--full-output-path", default=None,
                    help="OPTIONAL path OUTSIDE the repository for the account-keyed rows")
    a = ap.parse_args()

    art = S.load_artifact(a.artifact)
    print(f"[sentinel] product {art.get('product_version', art['version'])} | "
          f"model {art.get('model_version', 'n/a')}")
    print(f"[sentinel] model_sha256 {art.get('model_sha256','n/a')[:16]}… | "
          f"artifact_sha256 {art['artifact_sha256'][:16]}… | {art['features']['n']} features")

    base = pd.read_pickle(CACHE / "sprint_base.pkl")
    assert int(base["campaign"].max()) == 66, "SCOPE ERROR"
    print(f"[scope] campaigns {int(base.campaign.min())}-{int(base.campaign.max())}, "
          f"{len(base):,} trades")

    hab = sf.apply_cohort_habits(base, art["cohort_habit_constants"])
    feats = MA.design(base, hab, use_spline=False)
    I.assert_no_email_derived_column(feats)

    abstain = (base["n_prior_closed_campaign"] == 0).to_numpy()
    fade = ((base["prior_loss"] == 1) & (base["size_ratio"] > 1.3)).fillna(False).to_numpy()

    idx: dict = {}
    refs = pd.Series([anonymous_ref(p, idx) for p in base["person_id"]], index=base.index)

    # Compliance is evaluated on the FULL identity roster and only then joined onto trades.
    # Deriving it from the trade panel undercounts: a person whose second account never
    # placed a trade would look compliant, which is precisely the case the rule is about.
    roster = I.load_user_data(a.user_data_dir, verbose=False)
    per_person = CMP.detect(roster)
    key = per_person.set_index(["campaign", "person_id"])
    pid = base["person_id"].where(base["person_matched"])
    breach = np.array([bool(key["multiple_account_compliance_breach"].get((c, p), False))
                       for c, p in zip(base["campaign"], pid)])
    linked = np.array([int(key["linked_account_count"].get((c, p), 1))
                       for c, p in zip(base["campaign"], pid)])
    roster_flagged = CMP.flag_accounts(roster, per_person)
    n_roster_flagged = int(roster_flagged["multiple_account_compliance_breach"].sum())
    CMP.assert_not_a_feature(feats)          # runtime, before scoring

    dec = S.score(feats, art, abstain, fade_eligible=fade, person_ref=refs,
                  compliance_breach=breach, linked_account_count=linked)
    dec.insert(0, "campaign", base["campaign"].to_numpy())

    # risk change since that ACCOUNT's previous trade in the same campaign
    order = base.sort_values(["campaign", "accountId", "openDateTime"], kind="mergesort").index
    prev = dec.loc[order, "risk_score"].groupby(
        [base.loc[order, "campaign"], base.loc[order, "accountId"]]).shift(1)
    dec["risk_change_since_previous_trade"] = (dec["risk_score"] - prev.reindex(dec.index))

    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    band_summary = (dec[dec.scored].groupby("risk_band")
                    .agg(trades=("risk_score", "size"),
                         mean_score=("risk_score", "mean"),
                         fade_eligible_share=("fade_eligible", "mean"))
                    .reindex(["Green", "Amber", "Red", "Critical"]))
    band_summary["share_of_scored"] = band_summary.trades / band_summary.trades.sum()
    band_summary["observed_breach_proxy_rate"] = (
        dec[dec.scored].assign(y=base.loc[dec[dec.scored].index, "breach_proxy"])
        .groupby("risk_band")["y"].mean().reindex(band_summary.index))
    band_summary.round(6).to_csv(out / "Sentinel_Band_Summary_v1_1.csv")

    reason_counts = (pd.Series([c for s in dec.loc[dec.scored, "reason_codes"]
                                for c in s.split("|") if c]).value_counts()
                     .rename("trades").to_frame())
    reason_counts["share_of_scored"] = (reason_counts.trades / int(dec.scored.sum())).round(4)
    reason_counts.to_csv(out / "Sentinel_Reason_Code_Frequency_v1_1.csv",
                         index_label="reason_code")

    # a committed SAMPLE carrying synthetic references only -- never a real account id
    sample = dec[dec.scored].sort_values("risk_score", ascending=False).head(25).copy()
    sample["person_ref"] = [f"SAMPLE-{i+1:03d}" for i in range(len(sample))]
    sample[["campaign", "person_ref", "risk_score", "risk_band",
            "risk_change_since_previous_trade", "coverage_flag", "fade_eligible",
            "multiple_account_compliance_breach", "linked_account_count",
            "compliance_status", "reason_codes", "reasons",
            "recommended_action"]].round(6).to_csv(
        out / "Sentinel_Sample_Rows_v1_1.csv", index=False)

    summary = dict(
        product_version=art.get("product_version", art["version"]),
        model_version=art.get("model_version"),
        model_sha256=art.get("model_sha256"),
        compliance_breach_rows=int(breach.sum()),
        compliance_breach_accounts_trading=int(
            pd.Series(base.loc[breach, "account_key"]).nunique()) if breach.any() else 0,
        compliance_breach_accounts_in_roster=n_roster_flagged,
        compliance_breach_people=int(per_person.loc[
            per_person["multiple_account_compliance_breach"], "person_id"].nunique()),
        compliance_note=("deterministic rule finding, isolated from the ML score and from "
                         "fade eligibility"),
        artifact_sha256=art["artifact_sha256"],
        scorer_sha256=hashlib.sha256(Path(HERE / "sentinel.py").read_bytes()).hexdigest(),
        campaigns=[int(base.campaign.min()), int(base.campaign.max())],
        trades=int(len(dec)), scored=int(dec.scored.sum()),
        abstained=int((~dec.scored).sum()),
        abstention_rate=round(float((~dec.scored).mean()), 4),
        distinct_anonymous_refs=int(len(idx)),
        fade_eligible_rows=int(fade.sum()),
        fade_and_critical=int(((dec.risk_band == "Critical") & dec.fade_eligible).sum()),
        band_shares={k: round(float(v), 4) for k, v in
                     band_summary["share_of_scored"].dropna().items()},
        note=("risk_score is a RANKING over a realised-equity breach PROXY, not a breach "
              "probability. Fade eligibility is reported beside the risk band and is never "
              "an input to it."))
    (out / "Sentinel_Run_Summary_v1_1.json").write_text(json.dumps(summary, indent=2))

    print("\n[bands]"); print(band_summary.round(4).to_string())
    print(f"\nscored {summary['scored']:,} of {summary['trades']:,} "
          f"(abstained {summary['abstention_rate']:.1%})")
    print(f"fade-eligible rows {summary['fade_eligible_rows']:,}; of those, "
          f"{summary['fade_and_critical']:,} are also Critical on breach risk")
    print(f"compliance: {summary['compliance_breach_people']:,} people breach the "
          f"one-account rule across {summary['compliance_breach_accounts_in_roster']:,} "
          f"campaign-accounts in the roster; "
          f"{summary['compliance_breach_accounts_trading']:,} of those accounts placed "
          f"XAUUSD trades, covering {summary['compliance_breach_rows']:,} trade rows "
          f"(deterministic rule finding, not a prediction)")

    if a.full_output_path:
        p = Path(a.full_output_path).expanduser().resolve()
        repo = Path(__file__).resolve().parents[3]
        if repo in p.parents or p == repo:
            raise SystemExit(
                f"REFUSED: --full-output-path {p} is inside the repository. Account-keyed "
                f"Sentinel output is never committed.")
        full = dec.copy()
        full.insert(1, "accountId", base["accountId"].to_numpy())
        full.to_csv(p, index=False)
        print(f"account-keyed rows written OUTSIDE the repository: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
