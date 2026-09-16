"""Every dashboard tab renders, in both modes, with the right content and no exception.

Uses Streamlit's own headless AppTest harness, so this exercises the REAL dashboard script
against the REAL synthetic result -- not a mock of it. Pixel screenshots were not possible in
the build environment (the browser download is blocked), so this is the visual verification:
it proves each tab executed, produced its widgets, and raised nothing.

The product has two modes over one frozen model -- LIVE SHADOW (campaign in progress) and
POST-CAMPAIGN EVALUATION (closed campaign) -- and seven tabs. Both modes are exercised here,
because the mode selector changes which inputs are required and what the header claims.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
PRODUCT = REPO / "stage4" / "sentinel_product"
for p in (PRODUCT, PRODUCT / "demo"):
    sys.path.insert(0, str(p))

from streamlit.testing.v1 import AppTest                # noqa: E402

DATA = PRODUCT / "demo" / "synthetic_campaign"
TRADES = DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
MARKET = DATA / "M1_XAUUSD_synthetic.csv"
UDATA = DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"
UHIST = DATA / "history"

TABS = ("Live Shadow Queue", "Account Risk Journey", "Campaign Evaluation",
        "Failure Pathways", "Cohort Comparison", "Model Health & Evidence",
        "Pilot & Intervention Framework")


LIVE_CUTOFF = "2026-04-06 12:00:00"      # mid-campaign; the file runs 08:21-13:37


def _app(with_user_data: bool = False, live: bool = False, as_of: str | None = None,
         history: str | None = None):
    if not TRADES.exists():
        import make_synthetic
        make_synthetic.main()
    at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=180)
    at.run()
    if live:
        at.radio("mode").set_value("Live shadow (campaign in progress)")
    at.text_input("trades").set_value(str(TRADES))
    at.text_input("market").set_value(str(MARKET))
    if with_user_data:
        at.text_input("udata").set_value(str(UDATA))
    if history:
        at.text_input("uhist").set_value(history)
    if as_of:
        at.text_input("as_of").set_value(as_of)
    at.button("run").click().run()
    return at


@pytest.fixture(scope="module")
def app():
    """Post-campaign evaluation mode -- the default."""
    return _app()


@pytest.fixture(scope="module")
def live_app():
    """Live shadow mode, with a real mid-campaign cutoff."""
    return _app(live=True, as_of=LIVE_CUTOFF)


def _blob(at) -> str:
    out = []
    for c in (at.markdown, at.caption, at.title, at.header, at.subheader, at.info,
              at.success, at.warning, at.error):
        out += [e.value for e in c]
    return " ".join(map(str, out))


# ------------------------------------------------------------------ the shell
def test_the_app_runs_without_an_exception(app):
    assert not app.exception, [str(e) for e in app.exception]


def test_all_seven_tabs_are_present(app):
    labels = " ".join(str(t.label) for t in app.tabs)
    for t in TABS:
        assert t in labels, f"missing tab: {t}"
    assert len(app.tabs) == 7, f"expected seven tabs, found {len(app.tabs)}"


def test_the_local_processing_indicator_is_visible(app):
    assert "Local processing" in _blob(app)
    assert "no network calls" in _blob(app).lower()


def test_the_product_is_positioned_as_pre_breach_early_warning(app):
    b = _blob(app)
    assert "Pre-Breach Early Warning" in b
    assert "when it occurs" in b, "the before/when-it-occurs contrast is not stated"
    assert "changes no account treatment" in b


def test_the_header_never_claims_sentinel_replaces_enforcement(app):
    b = _blob(app).lower()
    assert "remains the official source of truth" in b
    for claim in ("production deployed", "proven profitable",
                  "confirmed on unseen data", "validated fade strategy"):
        assert claim not in b, f"dashboard makes the forbidden claim {claim!r}"


# ------------------------------------------------------------------ mode switching
def test_both_modes_render_and_declare_themselves(app, live_app):
    assert not live_app.exception, [str(e) for e in live_app.exception]
    assert "POST-CAMPAIGN EVALUATION" in _blob(app)
    assert "LIVE SHADOW" in _blob(live_app)


def test_live_shadow_sees_a_prefix_of_what_the_replay_sees(app, live_app):
    """A cutoff may hide trades. It may not invent accounts or change the schema."""
    full, live = app.dataframe[1].value, live_app.dataframe[1].value   # event history
    assert list(full.columns) == list(live.columns)
    assert len(live) < len(full), "the mid-campaign cutoff hid nothing — check the fixture"
    assert set(live["accountId"]) <= set(full["accountId"]), (
        "live shadow produced an account the full replay never saw")


def test_the_mode_selector_never_changes_a_model_score(app, live_app):
    """The same trade must score identically in both modes, to the last decimal."""
    full, live = app.dataframe[1].value, live_app.dataframe[1].value
    key = ["accountId", "openDateTime", "trade_seq"]
    m = live.merge(full, on=key, suffixes=("_l", "_f"))
    assert len(m) == len(live), "live shadow invented or lost a trade"
    import numpy as np
    assert np.allclose(m["risk_score_l"], m["risk_score_f"],
                       rtol=0, atol=1e-12, equal_nan=True), (
        "the mode selector changed a model score -- it must not")
    assert (m["risk_band_l"] == m["risk_band_f"]).all()


# ------------------------------------------------------------------ 1. live shadow queue
def test_tab1_shows_the_account_queue_and_its_hero_cards(app):
    b = _blob(app)
    for label in ("Accounts", "Coverage", "Currently Red", "Currently Critical",
                  "Accounts alerted", "Abstained"):
        assert label in b, f"hero card missing: {label}"
    assert app.dataframe, "no queue table rendered"
    q = app.dataframe[0].value
    assert "band" in q.columns and "review note" in q.columns
    assert "ranking score (not a probability)" in q.columns, (
        "the score column must be labelled as a ranking, not a probability")
    assert len(q) >= 1


def test_tab1_states_the_ranking_and_proxy_caveats(app):
    b = _blob(app)
    assert "RANKING, not a probability" in b
    assert "realised-equity" in b and "not C22's official breach event" in b
    assert "ABSTAIN means unknown, not safe" in b.replace("<b>", "").replace("</b>", "")


def test_tab1_deduplicates_alerts_into_one_row_per_account(app):
    b = _blob(app)
    assert "one current row per account" in b
    assert "is one alert, not forty" in b, "the deduplication rule is not explained"


# ------------------------------------------------------------------ 2. account risk journey
def test_tab2_journey_renders_its_charts(app):
    charts = app.get("plotly_chart")
    assert len(charts) >= 3, f"journey charts did not render ({len(charts)} found)"
    assert "Model drivers" in _blob(app) and "Context flags" in _blob(app)
    assert "WOULD HAVE BEEN AVAILABLE at that trade's" in _blob(app)


def test_tab2_frames_the_gap_as_the_warning_time(app):
    assert "the warning time this product exists to create" in _blob(app)


# ------------------------------------------------------------------ 3. campaign evaluation
def test_tab3_evaluation_asks_whether_the_warnings_warned(app):
    b = _blob(app)
    assert "did the warnings actually warn?" in b
    for k in ("Warning coverage", "Late alerts", "Median warning", "Warned first"):
        assert k in b, f"evaluation measure missing: {k}"
    assert "false alerts per proxy caught" in b


def test_tab3_counts_accounts_and_not_trade_rows(app):
    b = _blob(app)
    assert "Measured in ACCOUNTS" in b
    assert "never in repeated trade-level alert rows" in b


def test_tab3_defers_to_c22s_official_breach_record(app):
    b = _blob(app)
    assert "realised-equity **proxy**" in b or "realised-equity PROXY" in b
    assert "which is the source of truth" in b


# ------------------------------------------------------------------ 4. failure pathways
def test_tab4_pathways_are_declared_descriptive_not_causal(app):
    b = _blob(app)
    assert "Failure pathways" in b
    assert "Descriptive and not causal" in b
    assert "FIRST" in b and "Red/Critical trade" in b


# ------------------------------------------------------------------ 5. cohort comparison
def test_tab5_cohorts_are_predeclared_and_not_searched(app):
    b = _blob(app)
    assert "Predeclared cohorts only" in b
    assert "which is how a subgroup search starts" in b
    assert "0.6141" in b and "0.5493" in b, "the development expectation is not shown"


# ------------------------------------------------------------------ 6. model health & evidence
def test_tab6_shows_verified_hashes_and_guards(app):
    b = _blob(app)
    assert "07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564" in b, (
        "the validated model_sha256 is not displayed")
    assert "23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566" in b
    for guard in ("model_integrity", "feature_order", "banned_fields_at_boundary",
                  "explanation_reconciliation"):
        assert guard in b, f"guard not reported: {guard}"
    assert "PASS" in b
    assert "All guards passed" in b


def test_tab6_says_a_drifted_band_mix_is_not_a_reason_to_move_a_threshold(app):
    b = _blob(app)
    assert "not** a reason to move" in b or "not a reason to move" in b
    assert "The bands are frozen." in b


def test_tab6_shows_the_immutable_validation_numbers(app):
    b = _blob(app)
    for v in ("0.6039", "0.5250", "PASSED", "+0.0591", "+0.0984"):
        assert v in b, f"validation figure missing: {v}"
    assert "2.6x" in b
    assert "too late" in b
    assert "Validated prototype ready for C22 shadow-mode evaluation" in b


def test_tab6_reports_the_fade_research_as_a_negative_result(app):
    b = _blob(app)
    assert "FAILED its confirmatory one-look test" in b
    assert "REJECTED" in b
    assert "NOT an active strategy in this product" in b


# ------------------------------------------------------------------ 7. pilot & intervention
def test_tab7_rollout_puts_shadow_mode_first_and_intervention_last(app):
    b = _blob(app)
    assert "Recommended rollout" in b
    assert "Shadow-score during campaigns, changing nothing about account treatment." in b
    assert "No intervention is proposed before step 4" in b


def test_tab7_lists_interventions_as_pilot_options_only(app):
    b = _blob(app)
    assert "pilot options only" in b
    assert "None of these is proven effective" in b
    for opt in ("Automated warning", "Cooling-off prompt", "Position-size safeguard",
                "Trader education", "Customer-retention intervention",
                "Internal risk monitoring"):
        assert opt in b, f"intervention option missing: {opt}"


def test_tab7_proposes_no_forbidden_intervention(app):
    b = _blob(app).lower()
    for forbidden in ("terminate the account", "automatic termination", "b-book",
                      "trade against", "leverage change", "sanction"):
        assert forbidden not in b, f"dashboard proposes {forbidden!r}"


def test_tab7_claims_no_financial_roi(app):
    b = _blob(app)
    assert "No financial ROI is claimed" in b
    assert "structure is ours, the numbers must be C22's" in b
    assert "official breach recall before the event" in b


# ------------------------------------------------------------------ safeguards
def test_the_dashboard_never_calls_it_a_compliance_breach():
    at = _app(with_user_data=True)
    assert not at.exception, [str(e) for e in at.exception]
    b = _blob(at).lower()
    assert "pending c22 policy interpretation" in b
    for forbidden in ("compliance breach", "held accounts at once", "simultaneous"):
        assert forbidden not in b, f"dashboard claims {forbidden!r}"


def test_a_bad_input_surfaces_a_refusal_and_no_partial_scores():
    at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=180)
    at.run()
    at.text_input("trades").set_value(str(DATA / "DOES_NOT_EXIST.csv"))
    at.text_input("market").set_value(str(MARKET))
    at.button("run").click().run()
    assert at.error, "a bad input did not surface an error"
    assert "refused" in " ".join(str(e.value) for e in at.error).lower()
    assert not at.dataframe, "a refusal still rendered a table"


def test_a_broken_schema_refuses_in_live_shadow_mode_too():
    broken = DATA / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
    at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=180)
    at.run()
    at.radio("mode").set_value("Live shadow (campaign in progress)")
    at.text_input("trades").set_value(str(broken))
    at.text_input("market").set_value(str(MARKET))
    at.button("run").click().run()
    assert at.error, "a broken schema did not surface an error in live shadow mode"
    assert not at.dataframe, "a refusal still rendered a table"


# ------------------------------------------------------------------ live-mode contract
def test_the_live_header_states_the_outcome_contract(live_app):
    b = _blob(live_app)
    assert "NOT AVAILABLE UNTIL CAMPAIGN CLOSE" in b
    assert "withheld, not zero" in b
    assert "blanked on the" in b, "the dashboard does not say outcome fields were blanked"


def test_tab3_evaluation_is_withheld_in_live_mode(live_app):
    b = _blob(live_app)
    assert "not shown as zero" in b
    assert "Re-run this campaign in post-campaign evaluation mode" in b
    # the metrics may be NAMED in the explanation of why they are withheld; what must not
    # appear is a rendered hero card or table row carrying a value for one
    for metric in ("Warning coverage", "Late alerts", "Warned first", "Hit proxy",
                   "Median warning"):
        assert f">{metric}</div>" not in b, f"live mode still displays a {metric!r} value"
    assert "| warning coverage |" not in b.lower(), "the evaluation table rendered live"


def test_the_live_review_table_omits_outcome_columns(live_app):
    b = _blob(live_app)
    assert "Account review — score-only columns" in b
    assert "The outcome columns are omitted rather than filled in." in b.replace("\n", " ")
    tables = [d.value for d in live_app.dataframe]
    review = [t for t in tables if "outcome" in t.columns]
    assert review, "the live review table did not render"
    assert "proxy hit" not in review[0].columns
    assert "warned first" not in review[0].columns
    assert (review[0]["outcome"] == "NOT AVAILABLE UNTIL CAMPAIGN CLOSE").all()


def test_live_pathways_and_cohorts_withhold_their_outcome_rates(live_app):
    b = _blob(live_app)
    assert "proxy rate per pathway is NOT AVAILABLE UNTIL CAMPAIGN CLOSE" in b
    assert "outcome rates and lead times are NOT AVAILABLE UNTIL CAMPAIGN CLOSE" in b


def test_post_campaign_mode_still_shows_the_evaluation(app):
    b = _blob(app)
    assert "did the warnings actually warn?" in b
    assert "NOT AVAILABLE UNTIL CAMPAIGN CLOSE" not in b, (
        "post-campaign mode must not withhold anything")


def test_tab2_swaps_lead_time_for_a_knowable_count_in_live_mode(app, live_app):
    assert "Trades of warning" in _blob(app)
    assert "Trades since alert" in _blob(live_app)
    assert "Trades of warning" not in _blob(live_app), (
        "a lead time was shown before there was anything to lead to")


# ------------------------------------------------------------------ cohorts
def test_the_cohort_split_is_declared_unavailable_without_history(app):
    b = _blob(app)
    assert "Returning / first appearance is unavailable" in b
    assert "reassigns account IDs every campaign" in b
    assert "not** guessed" in b or "not guessed" in b
    assert "every campaign from 33 through 98" in b, (
        "the dashboard must say which window the validated split needs")


def test_an_incomplete_history_is_shown_as_incomplete_not_as_the_validated_cohort(tmp_path):
    at = _app(with_user_data=True, history=str(UHIST))
    assert not at.exception, [str(e) for e in at.exception]
    b = _blob(at)
    assert "History incomplete — the validated cohort is withheld" in b
    assert "Missing" in b and "campaign(s)" in b
    assert "does not apply to them" in b
    assert "there is no validated cohort for it to describe" in b
    # tab 6 legitimately reports the immutable validation record; what must NOT appear is
    # the cohort tab's validated-evidence paragraph sitting beside partial-history labels
    assert "**Validated cohort evidence**" not in b, (
        "the validated cohort evidence was shown beside partial-history labels")


def test_the_sidebar_offers_the_historical_user_data_input(app):
    labels = " ".join(str(t.label) for t in app.text_input)
    assert "Historical User Data" in labels
    assert "EARLIER campaign" in labels
