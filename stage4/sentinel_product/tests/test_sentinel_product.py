"""C22 Sentinel product tests — the fifteen the brief requires, and the guards behind them.

Everything here runs on SYNTHETIC data. No real user or trading record is touched, and no
campaign 67-82 file is opened, read, hashed or counted.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
PRODUCT = REPO / "stage4" / "sentinel_product"
for p in (PRODUCT, PRODUCT / "demo", REPO / "stage4" / "innovation",
          REPO / "stage4" / "innovation" / "sentinel", REPO / "stage4" / "code",
          REPO / "code"):
    sys.path.insert(0, str(p))

import sentinel_desk.engine as E                        # noqa: E402
from sentinel_desk import SentinelProductError, score_campaign, verify_model  # noqa: E402
import sentinel_desk.canonical as CANON                # noqa: E402
from sentinel_desk.canonical import canonical_digest   # noqa: E402

DATA = PRODUCT / "demo" / "synthetic_campaign"
TRADES = DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
BROKEN = DATA / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
MARKET = DATA / "M1_XAUUSD_synthetic.csv"
UDATA = DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"


@pytest.fixture(scope="module")
def result():
    if not TRADES.exists():
        import make_synthetic
        make_synthetic.main()
    return score_campaign(trades_path=TRADES, market_path=MARKET)


# --- 2. the product model hash equals the validated model hash ---------------------

def test_the_product_model_hash_equals_the_validated_model_hash():
    h = verify_model()
    assert h["model_sha256"] == E.VALIDATED_MODEL_SHA
    assert h["artifact_sha256"] == E.VALIDATED_ARTIFACT_SHA
    assert h["artefact_file_sha256"] == E.VALIDATED_ARTEFACT_FILE_SHA
    assert h["scorer_file_sha256"] == E.VALIDATED_SCORER_FILE_SHA
    assert h["model_version"] == "sentinel-risk-model-1.0.0"
    assert h["product_version"] == "sentinel-risk-product-1.1.0"
    assert h["ok"]


def test_an_altered_artefact_refuses_before_any_score_is_produced(tmp_path):
    art = json.loads(E.ARTEFACT_PATH.read_text())
    art["model"]["intercept"] += 0.5
    backup = tmp_path / "real.json"
    shutil.copy2(E.ARTEFACT_PATH, backup)
    try:
        E.ARTEFACT_PATH.write_text(json.dumps(art, indent=2))
        with pytest.raises(Exception, match="(?i)integrity|hash|sha"):
            score_campaign(trades_path=TRADES, market_path=MARKET)
    finally:
        shutil.copy2(backup, E.ARTEFACT_PATH)
    assert E.sha_file(E.ARTEFACT_PATH) == E.VALIDATED_ARTEFACT_FILE_SHA


# --- 1. API, CLI and dashboard wrapper produce identical scores ---------------------

def test_api_and_cli_produce_identical_model_scores(tmp_path, result):
    out = tmp_path / "cli"
    rc = subprocess.run(
        [sys.executable, str(PRODUCT / "score_campaign.py"),
         "--trades", str(TRADES), "--market", str(MARKET), "--output-dir", str(out)],
        capture_output=True, text=True).returncode
    assert rc == 0
    cli = pd.read_csv(out / "sentinel_event_scores.csv")
    a = result.events["risk_score"].fillna(-1).to_numpy()
    b = cli["risk_score"].fillna(-1).to_numpy()
    # CSV round-trips float64 through text, so compare at float precision rather than
    # bit-identity. A real disagreement between surfaces would be orders of magnitude larger.
    assert np.allclose(a, b, rtol=0, atol=1e-12), "API and CLI disagree on a model score"
    assert list(result.events["risk_band"]) == list(cli["risk_band"])


def test_the_dashboard_calls_the_shared_engine_and_reimplements_no_model():
    src = (PRODUCT / "dashboard.py").read_text()
    assert "score_campaign" in src
    for forbidden in ("LogisticRegression", "coefficients", "intercept +", ".fit(",
                      "np.exp(-", "1.0 / (1.0 +"):
        assert forbidden not in src, (
            f"dashboard.py contains {forbidden!r} -- it must not compute a model number; "
            f"a second implementation is how two surfaces come to disagree")


# --- 3. contributions reconstruct the logit exactly --------------------------------

def test_model_contributions_reconstruct_the_logit_exactly(result):
    assert result.audit["explanation_reconciliation_max_error"] < 1e-9


def test_reconciliation_guard_catches_a_broken_explanation():
    art = json.loads(E.ARTEFACT_PATH.read_text())
    order = art["features"]["order"]
    contrib = pd.DataFrame(np.ones((5, len(order))) * 0.1, columns=order)
    logit = pd.Series(np.zeros(5))                      # deliberately wrong
    with pytest.raises(SentinelProductError, match="RECONCILIATION"):
        E.assert_contributions_reconcile(contrib, logit, art, pd.Series(np.full(5, 0.5)))


# --- 4. bands match the frozen scorer ----------------------------------------------

def test_risk_bands_match_the_frozen_thresholds(result):
    cuts = json.loads(E.ARTEFACT_PATH.read_text())["bands"]["thresholds"]
    ev = result.events[result.events["scored"]]
    for _, r in ev.iterrows():
        p = r["risk_score"]
        expect = ("Critical" if p >= cuts["Critical"] else
                  "Red" if p >= cuts["Red"] else
                  "Amber" if p >= cuts["Amber"] else "Green")
        assert r["risk_band"] == expect, f"{p} banded {r['risk_band']}, expected {expect}"


# --- 5. the queue uses the latest eligible event ------------------------------------

def test_the_account_queue_uses_the_latest_event_per_account(result):
    assert len(result.queue) == result.events["accountId"].nunique()
    assert result.queue["accountId"].is_unique
    for _, r in result.queue.iterrows():
        a = result.events[result.events["accountId"] == r["accountId"]]
        assert r["openDateTime"] == a["openDateTime"].max()


def test_the_queue_sorts_critical_first(result):
    ranks = result.queue["risk_band"].map(E.BAND_RANK).to_numpy()
    assert (np.diff(ranks) <= 0).all(), "queue is not ordered worst-first"


# --- 6. transition alerts deduplicate ----------------------------------------------

def test_transition_alerts_fire_on_the_upward_crossing_only(result):
    ev = result.events.sort_values(["accountId", "openDateTime"])
    for acct, g in ev.groupby("accountId"):
        bands, flags = list(g["risk_band"]), list(g["new_alert_transition"])
        prev = None
        for b, f in zip(bands, flags):
            in_alert = b in E.ALERT_BANDS
            was_alert = prev in E.ALERT_BANDS if prev is not None else False
            escalated = in_alert and was_alert and E.BAND_RANK[b] > E.BAND_RANK[prev]
            assert f == bool(in_alert and (not was_alert or escalated)), (
                f"{acct}: band {prev}->{b} flagged {f}")
            prev = b


def test_a_long_run_in_critical_is_one_alert_not_many(result):
    ev = result.events
    high = int(ev["risk_band"].isin(E.ALERT_BANDS).sum())
    alerts = int(ev["new_alert_transition"].sum())
    assert alerts < high, "alerts did not deduplicate below high-risk trade rows"


# --- 7. ABSTAIN is never presented as Green or safe ---------------------------------

def test_abstain_is_never_green_and_never_safe(result):
    ab = result.events[result.events["risk_band"] == "ABSTAIN"]
    assert len(ab) > 0, "the synthetic demo must exercise ABSTAIN"
    assert ab["risk_score"].isna().all(), "an abstained row carries no score"
    assert (~ab["scored"]).all()
    for txt in ab["recommended_action"]:
        assert "UNKNOWN" in txt and "not safe" in txt
        assert "No action" not in txt
    assert "Green" not in set(ab["risk_band"])


# --- 8. banned current-outcome fields cannot enter the model ------------------------

@pytest.mark.parametrize("col", ["profit", "netProfit", "reverseProfit", "closePrice",
                                 "closeDateTime", "durationSec", "slPrice", "tpPrice"])
def test_banned_current_outcome_fields_cannot_enter_the_model(col):
    art = json.loads(E.ARTEFACT_PATH.read_text())
    X = pd.DataFrame({c: [0.0] for c in art["features"]["order"]})
    with pytest.raises(SentinelProductError, match="BANNED"):
        E.assert_no_banned_at_boundary(X.assign(**{col: 1.0}))


@pytest.mark.parametrize("col", ["accountId", "person_id", "account_key", "email",
                                 "ip_address", "device_id", "telegram_username"])
def test_identity_fields_cannot_enter_the_model(col):
    art = json.loads(E.ARTEFACT_PATH.read_text())
    X = pd.DataFrame({c: [0.0] for c in art["features"]["order"]})
    with pytest.raises(SentinelProductError, match="BANNED"):
        E.assert_no_banned_at_boundary(X.assign(**{col: 1.0}))


def test_no_banned_field_is_in_the_frozen_feature_order():
    order = json.loads(E.ARTEFACT_PATH.read_text())["features"]["order"]
    for c in order:
        assert c not in E.BANNED_AT_FEATURE_BOUNDARY
        assert "email" not in c.lower()


# --- 9. future trades and future bars cannot alter past scores ----------------------

def test_future_trades_cannot_alter_a_past_score(tmp_path):
    """Score the first half of the campaign, then the whole file, and compare the rows
    they share. A score that moves when later trades arrive was never a replay."""
    full = score_campaign(trades_path=TRADES, market_path=MARKET)
    cut = full.events["openDateTime"].quantile(0.6)
    early = score_campaign(trades_path=TRADES, market_path=MARKET, as_of=cut)
    key = ["accountId", "trade_seq"]
    a = early.events.set_index(key)["risk_score"]
    b = full.events.set_index(key)["risk_score"].reindex(a.index)
    assert np.allclose(a.fillna(-1), b.fillna(-1), rtol=0, atol=0), (
        "a past score changed when later trades were added")


def test_future_market_bars_cannot_alter_a_past_score(tmp_path):
    bars = pd.read_csv(MARKET)
    bars["t"] = pd.to_datetime(bars["t"], utc=True)
    base = score_campaign(trades_path=TRADES, market_path=MARKET)
    cut = base.events["openDateTime"].max()
    m = bars.copy()
    after = m["t"] > cut
    assert after.any(), "the fixture needs bars after the last trade"
    m.loc[after, ["Open", "High", "Low", "Close"]] *= 3.0
    p = tmp_path / "mutated.csv"
    m.to_csv(p, index=False)
    mut = score_campaign(trades_path=TRADES, market_path=str(p))
    assert np.allclose(base.events["risk_score"].fillna(-1),
                       mut.events["risk_score"].fillna(-1), rtol=0, atol=0)


# --- 10/12. no PII, and the demo has no real identifiers ---------------------------

ACCOUNT_RE = re.compile(r"D#\d{5,}")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
DOC_DOMAINS = ("example.com", "example.org", "example.net")


def _committed_product_files():
    out = subprocess.run(["git", "ls-files", "stage4/sentinel_product"], cwd=REPO,
                         capture_output=True, text=True).stdout.split("\n")
    return [REPO / f for f in out if f.strip() and (REPO / f).exists()]


def test_no_email_or_real_account_id_appears_in_any_committed_product_file():
    bad = []
    for f in _committed_product_files():
        if f.suffix.lower() not in (".py", ".md", ".csv", ".json", ".txt", ".sh", ".toml"):
            continue
        txt = f.read_text(errors="replace")
        for m in EMAIL_RE.findall(txt):
            if not any(d in m.lower() for d in DOC_DOMAINS) and "noreply@anthropic" not in m:
                bad.append((f.name, "email", m))
        for m in ACCOUNT_RE.findall(txt):
            bad.append((f.name, "account id", m))
    assert not bad, f"PII or a real account id reached a committed product file: {bad[:5]}"


def test_the_synthetic_demo_contains_no_real_identifier():
    for f in DATA.glob("*.csv"):
        txt = f.read_text(errors="replace")
        assert not ACCOUNT_RE.search(txt), f"{f.name} carries a D#-shaped account id"
        for m in EMAIL_RE.findall(txt):
            assert any(d in m.lower() for d in DOC_DOMAINS), f"{f.name}: {m}"
    df = pd.read_csv(TRADES, dtype=str)
    assert df["accountId"].str.startswith("SYNTH-").all()


def test_the_identity_review_never_returns_a_raw_email(result):
    r = score_campaign(trades_path=TRADES, market_path=MARKET, user_data_path=UDATA)
    blob = r.identity_review.to_csv(index=False)
    assert "@" not in blob, "a raw email reached the identity review output"
    assert len(r.identity_review) >= 1


# --- 11. review flags cannot affect the model --------------------------------------

def test_identity_review_cannot_change_any_score_or_band(result):
    with_ud = score_campaign(trades_path=TRADES, market_path=MARKET, user_data_path=UDATA)
    assert np.allclose(result.events["risk_score"].fillna(-1),
                       with_ud.events["risk_score"].fillna(-1), rtol=0, atol=0)
    assert list(result.events["risk_band"]) == list(with_ud.events["risk_band"])
    assert len(with_ud.identity_review) > 0, "the fixture must produce a flag to be a test"


def test_the_identity_review_wording_is_policy_safe(result):
    r = score_campaign(trades_path=TRADES, market_path=MARKET, user_data_path=UDATA)
    blob = " ".join(r.identity_review.astype(str).to_numpy().ravel()).lower()
    for forbidden in ("compliance breach", "held accounts at once", "simultaneous",
                      "at once", "confirmed breach"):
        assert forbidden not in blob, f"identity review claims {forbidden!r}"
    assert "pending c22 policy interpretation" in blob
    assert "operational review is required" in blob


# --- 13. the exported queue reconciles with the dashboard view ----------------------

def test_the_exported_queue_reconciles_with_the_in_memory_queue(tmp_path, result):
    out = tmp_path / "cli"
    subprocess.run([sys.executable, str(PRODUCT / "score_campaign.py"),
                    "--trades", str(TRADES), "--market", str(MARKET),
                    "--output-dir", str(out)], capture_output=True, text=True)
    q = pd.read_csv(out / "sentinel_account_queue.csv")
    assert len(q) == len(result.queue)
    assert list(q["accountId"]) == list(result.queue["accountId"])
    assert list(q["risk_band"]) == list(result.queue["risk_band"])
    s = json.loads((out / "sentinel_campaign_summary.json").read_text())
    assert s["accounts_currently_critical"] == int(
        (result.queue["risk_band"] == "Critical").sum())


# --- 14. headless smoke test --------------------------------------------------------

def test_the_dashboard_starts_in_a_headless_smoke_test(tmp_path):
    r = subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, r'%s');"
         "import streamlit, plotly;"
         "src=open(r'%s').read();"
         "compile(src, 'dashboard.py', 'exec');"
         "print('IMPORTABLE')" % (PRODUCT, PRODUCT / "dashboard.py")],
        capture_output=True, text=True, timeout=120)
    assert "IMPORTABLE" in r.stdout, r.stderr[-800:]


# --- 15. no network calls -----------------------------------------------------------

def test_the_product_makes_no_network_calls():
    import tokenize
    banned = {"requests", "urllib", "urllib3", "httpx", "aiohttp", "socket", "ftplib",
              "telnetlib", "smtplib", "boto3", "paramiko"}
    for f in list((PRODUCT / "sentinel_desk").glob("*.py")) + \
            [PRODUCT / "score_campaign.py", PRODUCT / "dashboard.py"]:
        with f.open("rb") as fh:
            toks = [t.string for t in tokenize.tokenize(fh.readline)
                    if t.type not in (tokenize.STRING, tokenize.COMMENT)]
        for i, t in enumerate(toks):
            if t in ("import", "from") and i + 1 < len(toks):
                assert toks[i + 1].split(".")[0] not in banned, (
                    f"{f.name} imports {toks[i+1]} -- the product runs entirely locally")


def test_the_audit_record_declares_local_processing(result):
    assert result.audit["local_processing"] is True
    assert result.audit["network_calls"] == 0


# --- fail-closed behaviour ----------------------------------------------------------

def test_a_missing_required_column_refuses():
    with pytest.raises(SentinelProductError, match="SCHEMA ERROR"):
        score_campaign(trades_path=BROKEN, market_path=MARKET)


def test_an_unrecognised_side_value_refuses(tmp_path):
    df = pd.read_csv(TRADES)
    df.loc[0, "side"] = "LONG"
    p = tmp_path / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
    df.to_csv(p, index=False)
    with pytest.raises(SentinelProductError, match="UNRECOGNISED SIDE"):
        score_campaign(trades_path=str(p), market_path=MARKET)


def test_an_invalid_timestamp_refuses(tmp_path):
    df = pd.read_csv(TRADES)
    df.loc[0, "openDateTime"] = "not a date"
    p = tmp_path / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
    df.to_csv(p, index=False)
    with pytest.raises(SentinelProductError, match="INVALID TIMESTAMPS"):
        score_campaign(trades_path=str(p), market_path=MARKET)


def test_campaign_ambiguity_refuses(tmp_path):
    df = pd.read_csv(TRADES)
    df["campaign"] = [70, 71] * (len(df) // 2) + [70] * (len(df) % 2)
    p = tmp_path / "no_campaign_in_the_name.csv"
    df.to_csv(p, index=False)
    with pytest.raises(SentinelProductError, match="CAMPAIGN AMBIGUITY"):
        score_campaign(trades_path=str(p), market_path=MARKET)


# --- the product never claims more than the evidence --------------------------------

def test_the_product_never_claims_production_deployment():
    """Scans the SHIPPED product, line by line.

    Two exemptions, both deliberate and both narrow. `engine.py` holds the canonical list of
    forbidden phrases, and the tests directory has to name them in order to look for them: a
    scanner that trips on its own vocabulary is a scanner nobody keeps. Everywhere else, a
    line may contain a forbidden phrase ONLY if that same line also prohibits it -- so
    documentation can tell a reader what not to say, while an affirmative claim anywhere
    still fails.
    """
    for f in list(PRODUCT.rglob("*.py")) + list(PRODUCT.rglob("*.md")):
        if ("synthetic_campaign" in str(f) or "tests" in f.parts
                or f.name == "engine.py"):
            continue
        for i, line in enumerate(f.read_text(errors="replace").lower().splitlines(), 1):
            for claim in E.FORBIDDEN_CLAIMS:
                if claim not in line:
                    continue
                assert any(tok in line for tok in E.PROHIBITION_TOKENS), (
                    f"{f.name}:{i} claims {claim!r} without prohibiting it")


def test_the_claim_scanner_would_actually_catch_a_claim(tmp_path):
    """The scanner above is only worth having if it fails on a real overclaim."""
    bad = "C22 Sentinel is production deployed and ranking live accounts today."
    assert any(c in bad.lower() for c in E.FORBIDDEN_CLAIMS)
    assert not any(tok in bad.lower() for tok in E.PROHIBITION_TOKENS), (
        "this line would have been waved through as a prohibition")


def test_fade_is_not_an_active_strategy_anywhere_in_the_product():
    for f in list((PRODUCT / "sentinel_desk").glob("*.py")) + \
            [PRODUCT / "score_campaign.py", PRODUCT / "dashboard.py"]:
        src = f.read_text()
        assert "fade_eligible=True" not in src
        assert "recommended_fade" not in src


def test_the_validation_evidence_matches_the_immutable_one_look_result():
    """The product's displayed validation numbers must equal the recorded ones.

    Two authoritative sources, checked in order of authority. Inside the research repository
    the original `ONELOOK_RESULT.json` is present and is used. Inside the shipped prototype
    package it deliberately is not -- it is private research evidence -- so the package
    carries a privacy-safe aggregate derivative instead, whose header records the source
    file's SHA-256. Either way the figures the product displays are checked against a file it
    did not write, which is the point of the test.
    """
    e = E.ONE_LOOK_EVIDENCE
    original = REPO / "stage4/innovation/onelook/onelook_run/ONELOOK_RESULT.json"
    derivative = REPO / "validation_evidence/ONE_LOOK_AGGREGATE_EVIDENCE.json"

    if original.is_file():
        one = json.loads(original.read_text())["sentinel"]
        sentinel_pr_auc = one["primary"]["value"]
        hand_pr_auc = one["primary"]["hand_score_pr_auc"]
        assert one["primary"]["SUCCESS"] is True
        bands = {b: v["observed_breach_proxy_rate"] for b, v in one["band_table"].items()}
        source = "immutable one-look result"
    elif derivative.is_file():
        d = json.loads(derivative.read_text())
        sentinel_pr_auc = d["primary"]["sentinel_pr_auc"]
        hand_pr_auc = d["primary"]["corrected_hand_score_pr_auc"]
        assert d["primary"]["result"] == "PASSED"
        bands = {b: v["observed_breach_proxy_rate"] for b, v in d["band_table"].items()}
        source = "packaged aggregate derivative"
    else:
        pytest.skip("neither the one-look result nor its packaged derivative is present")

    assert abs(e["primary"]["sentinel_pr_auc"] - sentinel_pr_auc) < 5e-5, source
    assert abs(e["primary"]["corrected_hand_score_pr_auc"] - hand_pr_auc) < 5e-5, source
    for b, v in e["band_observed_proxy_rate"].items():
        assert abs(v - bands[b]) < 1e-3, f"{b} via {source}"


# =============================================================================
# The two-mode reframe: live shadow and post-campaign evaluation, one frozen model.
# =============================================================================

def test_the_summary_declares_which_mode_produced_it(result):
    assert result.summary["mode"] == "post-campaign evaluation (full file)"
    cut = str(sorted(result.events["openDateTime"])[len(result.events) // 2])
    live = score_campaign(trades_path=TRADES, market_path=MARKET, as_of=cut)
    assert live.summary["mode"] == "live shadow (campaign in progress)"


def test_live_shadow_mode_sees_no_trade_after_the_cutoff():
    cut = pd.Timestamp("2026-04-06 12:00:00", tz="UTC")
    live = score_campaign(trades_path=TRADES, market_path=MARKET,
                          as_of=str(cut.tz_localize(None)))
    assert len(live.events), "the cutoff left nothing to score -- pick a later one"
    assert pd.to_datetime(live.events["openDateTime"]).max() <= cut


def test_a_live_shadow_score_equals_the_post_campaign_score_for_the_same_trade():
    """The mode must never change a model number — only how much of the file is visible."""
    full = score_campaign(trades_path=TRADES, market_path=MARKET)
    cut = pd.to_datetime(full.events["openDateTime"]).quantile(0.6)
    live = score_campaign(trades_path=TRADES, market_path=MARKET, as_of=str(cut))
    key = ["accountId", "openDateTime", "trade_seq"]
    merged = live.events.merge(full.events, on=key, suffixes=("_live", "_full"))
    assert len(merged) == len(live.events), "live shadow invented or lost a trade"
    assert np.allclose(merged["risk_score_live"], merged["risk_score_full"],
                       rtol=0, atol=1e-12, equal_nan=True)
    assert (merged["risk_band_live"] == merged["risk_band_full"]).all()


# --- evaluation layer ------------------------------------------------------------

def test_the_evaluation_counts_accounts_and_not_trade_level_alert_rows(result):
    evl, rv = result.evaluation, result.review
    assert evl["accounts"] == len(rv) == rv["accountId"].nunique()
    assert evl["accounts_alerted"] <= evl["accounts"]
    assert evl["accounts_alerted"] <= int(result.events["new_alert_transition"].sum()) \
        or int(result.events["new_alert_transition"].sum()) == 0


def test_the_evaluation_partitions_every_account_exactly_once(result):
    evl, rv = result.evaluation, result.review
    alerted = rv["first_high_risk_time"].notna()
    hit = rv["breach_proxy_hit"].astype(bool)
    missed = int((hit & ~alerted).sum())
    quiet = int((~hit & ~alerted).sum())
    total = (evl["warned_before_proxy"] + evl["late_alerts"]
             + evl["false_alert_accounts"] + missed + quiet)
    assert total == evl["accounts"], "the outcome partition does not cover every account"


def test_warning_coverage_is_over_accounts_that_hit_the_proxy(result):
    evl = result.evaluation
    if evl["accounts_hitting_proxy"]:
        assert abs(evl["warning_coverage"]
                   - evl["warned_before_proxy"] / evl["accounts_hitting_proxy"]) < 1e-12
        assert 0.0 <= evl["warning_coverage"] <= 1.0


def test_a_late_alert_is_never_counted_as_a_warning(result):
    rv = result.review
    late = rv[rv["breach_proxy_hit"].astype(bool)
              & rv["first_high_risk_time"].notna()
              & ~rv["flagged_before_proxy"].astype(bool)]
    assert result.evaluation["late_alerts"] == len(late)
    for _, r in late.iterrows():
        assert pd.Timestamp(r["first_high_risk_time"]) >= pd.Timestamp(r["breach_proxy_time"])


def test_the_evaluation_states_it_is_measured_against_the_proxy(result):
    basis = result.evaluation["basis"]
    assert "PROXY" in basis
    assert "not C22's official automatic breach record" in basis


def test_the_evaluation_is_empty_rather_than_invented_when_there_is_nothing_to_review():
    assert E.evaluate_warnings(pd.DataFrame(), pd.DataFrame()) == {}


def test_the_evaluation_never_changes_a_score_or_a_band(result):
    before = result.events[["risk_score", "risk_band"]].copy()
    E.evaluate_warnings(result.review, result.events)
    assert result.events["risk_score"].equals(before["risk_score"])
    assert result.events["risk_band"].equals(before["risk_band"])


# --- pilot framework -------------------------------------------------------------

def test_the_rollout_puts_shadow_mode_first_and_intervention_last():
    assert len(E.ROLLOUT) == 4
    assert E.ROLLOUT[0].startswith("Shadow-score during campaigns")
    assert "changing nothing about account treatment" in E.ROLLOUT[0]
    assert E.ROLLOUT[-1].startswith("Only then test a single intervention")


def test_no_intervention_option_is_a_forbidden_action():
    blob = " ".join(f"{n} {d}" for n, d in E.INTERVENTION_OPTIONS).lower()
    for forbidden in ("terminat", "b-book", "trade against", "leverage", "sanction"):
        assert forbidden not in blob, f"intervention framework proposes {forbidden!r}"


def test_the_intervention_options_are_labelled_as_unproven_pilot_options():
    src = (PRODUCT / "dashboard.py").read_text()
    assert "pilot options only" in src
    assert "None of these is proven effective" in src
    assert len(E.INTERVENTION_OPTIONS) == 6


# =============================================================================
# Wording: the frozen Platt mapping belongs to the hand-score baseline, not Sentinel.
# =============================================================================

def test_no_product_text_attributes_platt_calibration_to_sentinel():
    """Sentinel is an uncalibrated logistic model used directly.

    The frozen Platt mapping in the Stage 4 evidence scales the CORRECTED HAND SCORE so it
    can be compared with Sentinel on a probability and Brier footing. Product text that
    attributes it to Sentinel describes a model that does not exist -- and would imply the
    score is calibrated, which is the single most consequential thing to get wrong about it.
    """
    targets = list((PRODUCT / "docs").glob("*.md")) + [PRODUCT / "README.md"] + \
        list((PRODUCT / "sentinel_desk").glob("*.py")) + \
        [PRODUCT / "dashboard.py", PRODUCT / "score_campaign.py",
         REPO / "stage4/report/C22_Stage4_Report_Section_Sentinel_Product.md"]
    # checked per PARAGRAPH, because prose wraps and the attribution often sits on the
    # sentence after the word itself
    ok_tokens = ("hand score", "hand-score", "baseline", "belongs to", "misattribut",
                 "no platt", "not calibrated", "uncalibrated", "no calibration")
    for f in targets:
        if not f.is_file():
            continue
        for para in f.read_text(errors="replace").split("\n\n"):
            low = para.lower()
            if "platt" not in low:
                continue
            assert any(tok in low for tok in ok_tokens), (
                f"{f.name} mentions Platt without attributing it to the hand-score "
                f"baseline:\n{para.strip()[:400]}")
        # and it must never be described as part of the Sentinel scoring path
        text = " ".join(f.read_text(errors="replace").lower().split())
        assert "frozen platt calibration applied" not in text, (
            f"{f.name} still describes Sentinel as applying a Platt calibration")


def test_the_artefact_itself_confirms_sentinel_has_no_calibration_layer():
    art = json.loads(E.ARTEFACT_PATH.read_text())
    assert "platt" not in json.dumps(art.get("model", {})).lower(), (
        "the frozen Sentinel model block carries a calibration mapping after all")


# =============================================================================
# The scores themselves must not move. Pinned canonically, so a change is loud -- and a
# different runtime is not mistaken for one.
# =============================================================================

# Established by exporting commit 9cb18ec -- the state BEFORE the 1.1.1 and 1.1.2 correctness
# passes -- into an isolated directory, scoring its synthetic campaign with THIS serialiser,
# and hashing the result. Not by reading today's output and writing it down.
CANONICAL_BASELINE_9CB18EC = \
    "a8a2741aad055ef3b0ea3eddd9b37e8cf03a707d5ed9b1f3c65f9933bd849f1b"


def test_the_frozen_model_output_digest_is_unchanged(result):
    """Every score, band, driver, context flag, coverage flag and transition.

    The digest is canonical: fixed row and column order, an explicit null token, stable
    booleans, floats quantised to 12 decimals and rendered with a fixed format, serialised as
    sorted-key JSON. It therefore compares the MODEL's output rather than the runtime's float
    formatting.

    The previous version of this test hashed `to_csv` output, whose float rendering depends
    on the Python build. That digest could differ between two runs that were numerically
    identical -- a failure with nothing to do with the model, reported as a changed model. The
    conclusion it was reaching for still holds under the canonical comparison; the method did
    not.
    """
    assert canonical_digest(result.events) == CANONICAL_BASELINE_9CB18EC, (
        "the frozen model's output on the synthetic campaign has changed")


def test_the_canonical_digest_is_not_sensitive_to_float_formatting():
    """A quantisation-sized perturbation must not change the digest; a real one must."""
    import numpy as _np
    df = pd.DataFrame({
        "accountId": ["A", "A"], "trade_seq": [0, 1],
        "risk_score": [0.5, 0.61234567890123],
        "risk_band": ["Green", "Red"], "scored": [True, True],
        "coverage_flag": ["SCORED", "SCORED"],
        "model_drivers_up": ["x", "y"], "model_drivers_down": ["", ""],
        "context_flags": ["", ""], "new_alert_transition": [False, True],
        "risk_change_since_previous_trade": [_np.nan, 0.11234567890123],
    })
    base = canonical_digest(df)
    below = df.copy()
    below.loc[1, "risk_score"] += 1e-15            # far below the declared precision
    assert canonical_digest(below) == base
    real = df.copy()
    real.loc[1, "risk_score"] += 1e-6              # a change a band decision could see
    assert canonical_digest(real) != base


def test_the_canonical_digest_distinguishes_null_from_zero_and_from_the_string_nan():
    import numpy as _np

    def frame(v):
        return pd.DataFrame({
            "accountId": ["A"], "trade_seq": [0], "risk_score": [0.5],
            "risk_band": ["Green"], "scored": [True], "coverage_flag": ["SCORED"],
            "model_drivers_up": [""], "model_drivers_down": [""], "context_flags": [""],
            "new_alert_transition": [False], "risk_change_since_previous_trade": [v]})
    null, zero = canonical_digest(frame(_np.nan)), canonical_digest(frame(0.0))
    assert null != zero, "a missing value hashed the same as a zero"
    assert CANON.NA_TOKEN in CANON.canonical_json(frame(_np.nan))
    assert "nan" not in CANON.canonical_json(frame(_np.nan)).lower().replace("__na__", "")


def test_the_canonical_digest_is_row_order_independent(result):
    shuffled = result.events.sample(frac=1.0, random_state=7)
    assert canonical_digest(shuffled) == canonical_digest(result.events)


def test_the_canonical_comparison_reports_where_a_difference_is(result):
    changed = result.events.copy()
    idx = changed.index[changed["risk_score"].notna()][0]
    changed.loc[idx, "risk_score"] = float(changed.loc[idx, "risk_score"]) + 0.01
    cmp = CANON.compare(result.events, changed)
    assert cmp["equal"] is False
    assert cmp["mismatched_cells"]["risk_score"] == 1
    assert cmp["max_abs_diff"]["risk_score"] == pytest.approx(0.01, abs=1e-9)
    assert CANON.compare(result.events, result.events)["equal"] is True
