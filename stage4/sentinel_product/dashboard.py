#!/usr/bin/env python3
"""C22 Sentinel — Pre-Breach Early Warning and Campaign Intelligence. Local dashboard.

Two modes over one frozen model. LIVE SHADOW processes a running campaign and raises a
deduplicated alert when an account newly enters or re-enters Red or Critical. POST-CAMPAIGN
EVALUATION replays a closed campaign and asks whether those warnings actually warned.

C22's automatic max-drawdown enforcement remains the official source of truth. Sentinel
changes no account treatment: it terminates nothing, alters no leverage, and modifies no
routing.

Runs entirely on this machine. No campaign data leaves it: there is no network call in this
application, and a test asserts that. Calls the SAME `sentinel_desk.score_campaign` engine as
the API and the CLI -- the dashboard computes no model number of its own.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from sentinel_desk import (  # noqa: E402
    BANDS, DEV_BAND_REFERENCE, RECOMMENDED_ACTIONS, SentinelProductError, score_campaign,
    verify_model,
)
from sentinel_desk.charts import add_timestamp_vline  # noqa: E402
from sentinel_desk.engine import (  # noqa: E402
    INCOMPLETE_OUTCOMES, INTERVENTION_OPTIONS, NOT_AVAILABLE_LIVE, ONE_LOOK_EVIDENCE,
    ROLLOUT,
)

BAND_COLOUR = {"Critical": "#8E1B1B", "Red": "#C6452C", "Amber": "#C98A16",
               "Green": "#2F6B4F", "ABSTAIN": "#6B7280"}

st.set_page_config(page_title="C22 Sentinel — Pre-Breach Early Warning",
                   page_icon="🛡", layout="wide")

st.markdown("""
<style>
  .block-container {padding-top: 2.2rem; max-width: 1500px;}
  .localbar {background:#0f2e22;color:#d6f5e4;padding:.45rem .9rem;border-radius:6px;
             font-size:.82rem;display:inline-block;margin-bottom:.9rem;}
  /* an explicit foreground colour: the box has its own dark background, so inheriting the
     theme's text colour left it dark-on-dark and unreadable in a light browser. */
  .caveat {background:#2a2318;color:#f2e8d5;border-left:4px solid #C98A16;
           padding:.7rem .95rem;border-radius:4px;font-size:.86rem;margin:.5rem 0 1rem 0;}
  .caveat b {color:#ffd98a;}
  .caveat i {color:#f7efe0;}
  .hero {border:1px solid rgba(128,128,128,.28);border-radius:10px;padding:.85rem 1rem;}
  .hero .v {font-size:1.9rem;font-weight:650;line-height:1.1;}
  .hero .l {font-size:.78rem;opacity:.75;text-transform:uppercase;letter-spacing:.04em;}
</style>""", unsafe_allow_html=True)


def hero(col, label, value, tint=None):
    col.markdown(
        f"<div class='hero'><div class='l'>{label}</div>"
        f"<div class='v' style='color:{tint or 'inherit'}'>{value}</div></div>",
        unsafe_allow_html=True)


# ---------------------------------------------------------------- sidebar
st.sidebar.title("C22 Sentinel")
st.sidebar.caption("Pre-breach early warning · validated prototype")
st.sidebar.markdown("---")
mode = st.sidebar.radio(
    "Mode", ["Live shadow (campaign in progress)",
             "Post-campaign evaluation (closed campaign)"], index=1, key="mode")
trades = st.sidebar.text_input("User Trades file (one campaign)", "", key="trades")
market = st.sidebar.text_input("M1 XAUUSD market file", "", key="market")
udata = st.sidebar.text_input("User Data file (optional, identity review only)", "",
                              key="udata")
uhist = st.sidebar.text_input(
    "Historical User Data (optional): folder or one file per EARLIER campaign", "",
    key="uhist",
    help="Required for the returning / first-appearance cohort. Account IDs are reassigned "
         "each campaign, so participants are linked across campaigns by normalised email "
         "only. Without earlier campaigns the cohort is reported as unavailable, not "
         "guessed.")
as_of = st.sidebar.text_input(
    "as_of cutoff" + (" (required for live shadow)" if mode.startswith("Live") else
                      " (optional)"), "", placeholder="2026-09-16 14:00:00", key="as_of")
run = st.sidebar.button("Replay" if mode.startswith("Post") else "Shadow-score",
                        type="primary", use_container_width=True, key="run")
st.sidebar.markdown("---")
st.sidebar.caption("Scoring never requires User Data. Identity review is separate from the "
                   "model and is pending C22 policy interpretation.")

st.markdown("<div class='localbar'>🔒 Local processing — this application makes no network "
            "calls and no campaign data leaves this machine.</div>",
            unsafe_allow_html=True)
st.title("C22 Sentinel — Pre-Breach Early Warning")
st.caption("C22's existing system detects a breach **when it occurs**. Sentinel may identify "
           "elevated risk **before** it occurs. Automatic enforcement remains the official "
           "source of truth; Sentinel is shadow decision support and changes no account "
           "treatment.")

if "ack" not in st.session_state:
    st.session_state.ack = set()

if run and trades and market:
    try:
        st.session_state.result = score_campaign(
            trades_path=trades, market_path=market,
            user_data_path=(udata or None), as_of=(as_of or None),
            user_data_history=(uhist or None))
        st.session_state.error = None
    except SentinelProductError as e:
        st.session_state.result = None
        st.session_state.error = str(e)
    except Exception as e:                                       # noqa: BLE001
        st.session_state.result = None
        st.session_state.error = f"UNEXPECTED FAILURE: {type(e).__name__}: {e}"

if st.session_state.get("error"):
    st.error("**Sentinel refused to score this input — no partial scores were produced.**\n\n"
             f"```\n{st.session_state.error}\n```\n\n"
             "This is the fail-closed behaviour working. Fix the input and run again.")
    st.stop()

R = st.session_state.get("result")
if R is None:
    st.info("Choose a mode, enter a campaign's User Trades file and the M1 market file in "
            "the sidebar, then run. To try the product without real data: "
            "`python demo/run_demo.py`.")
    st.stop()

ev, q, s, h = R.events, R.queue, R.summary, R.health
rv, pw, ch, evl = R.review, R.pathways, R.cohorts, R.evaluation
LIVE = mode.startswith("Live")
INCOMPLETE = s["outcome_availability"] == INCOMPLETE_OUTCOMES
WITHHELD = LIVE or INCOMPLETE
st.markdown(
    f"<div class='caveat'><b>Mode: {'LIVE SHADOW' if LIVE else 'POST-CAMPAIGN EVALUATION'}"
    f"</b> — {s['mode']}. Sentinel runs <b>alongside</b> C22's automatic breach enforcement "
    f"and never replaces it. No account is terminated, no leverage is changed, no routing is "
    f"altered.</div>", unsafe_allow_html=True)
if INCOMPLETE:
    st.error(
        f"**Outcomes: {INCOMPLETE_OUTCOMES}.** "
        f"{s['unresolved_trades_in_file']} trade(s) in this file have no close time or no "
        f"realised profit, so the campaign has **not closed** — post-campaign evaluation "
        f"would be reporting a complete result over incomplete data. Scores, bands and "
        f"drivers below are unaffected; breach-proxy results, realised equity and "
        f"warning-quality metrics are withheld. Score it in **live shadow** mode with an "
        f"`as_of` cutoff while it is running, and replay it here once every trade has "
        f"closed.")
if LIVE:
    st.markdown(
        f"<div class='caveat'><b>Outcomes: {NOT_AVAILABLE_LIVE}.</b> Trades opened after the "
        f"cutoff are not scored, and every outcome field is blanked on the "
        f"{s['trades_still_open_at_as_of']} trade(s) that had not closed by it — so nothing "
        f"below can read a profit, close price or close time from the future. Breach-proxy "
        f"results, realised equity, warning lead times, breach rates and the evaluation "
        f"scorecard are <b>withheld, not zero</b>. Scores, bands, drivers, context flags and "
        f"transitions never depended on an outcome and are unaffected.</div>",
        unsafe_allow_html=True)
tabs = st.tabs(["Live Shadow Queue", "Account Risk Journey", "Campaign Evaluation",
                "Failure Pathways", "Cohort Comparison", "Model Health & Evidence",
                "Pilot & Intervention Framework"])

# ========================================================== 1. LIVE SHADOW QUEUE
with tabs[0]:
    st.subheader("Live shadow queue — one current row per account")
    c = st.columns(6)
    hero(c[0], "Accounts", f"{s['accounts']:,}")
    hero(c[1], "Coverage", f"{100*s['scoring_coverage']:.0f}%")
    hero(c[2], "Currently Red", f"{s['accounts_currently_red']:,}", BAND_COLOUR["Red"])
    hero(c[3], "Currently Critical", f"{s['accounts_currently_critical']:,}",
         BAND_COLOUR["Critical"])
    hero(c[4], "Accounts alerted", f"{s['unique_accounts_with_a_transition']:,}")
    hero(c[5], "Abstained", f"{s['accounts_abstained']:,}", BAND_COLOUR["ABSTAIN"])

    st.markdown("<div class='caveat'><b>The score is a RANKING, not a probability.</b> "
                "Bands are quantile-defined. The target is a realised-equity <i>proxy</i> "
                "(equity below $4,800 after a trade opens), not C22's official breach event. "
                "<b>ABSTAIN means unknown, not safe.</b> Alerts fire only on an upward "
                "crossing into Red or Critical — an account that stays Critical for forty "
                "trades is one alert, not forty.</div>", unsafe_allow_html=True)

    f = st.columns([1.1, 1, 1, 1.3])
    band_sel = f[0].multiselect("Risk band", BANDS + ["ABSTAIN"],
                                default=["Critical", "Red"])
    only_new = f[1].checkbox("Newly alerted only", value=False)
    scored_sel = f[2].selectbox("Coverage", ["All", "Scored only", "Abstained only"])
    driver_q = f[3].text_input("Driver / context contains", "")

    view = q.copy()
    if band_sel:
        view = view[view["risk_band"].isin(band_sel)]
    if only_new:
        view = view[view["new_alert_transition"]]
    if scored_sel == "Scored only":
        view = view[view["scored"]]
    elif scored_sel == "Abstained only":
        view = view[~view["scored"]]
    if driver_q:
        blob = (view["model_drivers_up"].fillna("") + " " + view["context_flags"].fillna(""))
        view = view[blob.str.contains(driver_q, case=False, na=False)]

    st.caption(f"**{len(view):,} account(s)** — Critical first, then Red, then largest score "
               f"increase. Trade-level history sits below, deduplicated out of the queue.")
    show = view[["campaign", "accountId", "openDateTime", "risk_band", "risk_score",
                 "risk_change_since_previous_trade", "new_alert_transition",
                 "model_drivers_up", "context_flags", "n_prior_closed_campaign",
                 "recommended_action"]].rename(columns={
                     "accountId": "account", "openDateTime": "latest entry",
                     "risk_band": "band", "risk_score": "ranking score (not a probability)",
                     "risk_change_since_previous_trade": "change vs previous trade",
                     "new_alert_transition": "new alert",
                     "model_drivers_up": "top model drivers",
                     "context_flags": "context flags",
                     "n_prior_closed_campaign": "history (closed trades)",
                     "recommended_action": "review note"})
    st.dataframe(show, use_container_width=True, hide_index=True, height=430,
                 column_config={
                     "ranking score (not a probability)": st.column_config.NumberColumn(
                         format="%.4f"),
                     "change vs previous trade": st.column_config.NumberColumn(
                         format="%+.4f")})
    st.download_button("Export this queue (CSV)", view.to_csv(index=False).encode(),
                       f"sentinel_shadow_queue_campaign_{s['campaign']}.csv", "text/csv")

    with st.expander("Alert acknowledgement (this local session only)"):
        newq = q[q["new_alert_transition"]]
        if newq.empty:
            st.caption("No new upward transitions into Red or Critical.")
        for _, row in newq.iterrows():
            k = f"{row['campaign']}|{row['accountId']}"
            cc = st.columns([3, 1])
            cc[0].write(f"**{row['accountId']}** → {row['risk_band']} · "
                        f"{row['context_flags']}")
            if k in st.session_state.ack:
                cc[1].success("acknowledged")
            elif cc[1].button("Acknowledge", key=f"ack{k}"):
                st.session_state.ack.add(k)
                st.rerun()

    with st.expander(f"Event history — {len(ev):,} trade-level rows (not the queue)"):
        st.dataframe(ev[["campaign", "accountId", "openDateTime", "trade_seq", "risk_band",
                         "risk_score", "risk_change_since_previous_trade",
                         "new_alert_transition", "context_flags"]],
                     use_container_width=True, hide_index=True, height=300)

# ========================================================== 2. ACCOUNT RISK JOURNEY
with tabs[1]:
    st.subheader("Account risk journey — what was knowable, and when")
    accts = sorted(ev["accountId"].unique())
    default = (rv.iloc[0]["accountId"] if len(rv) and rv.iloc[0]["accountId"] in accts
               else accts[0])
    pick = st.selectbox("Account", accts, index=accts.index(default))
    a = ev[ev["accountId"] == pick].sort_values("openDateTime")
    sel = rv[rv["accountId"] == pick]
    rrow = sel.iloc[0] if len(sel) else None

    k = st.columns(5)
    latest = a.iloc[-1]
    peak = rrow["peak_band"] if rrow is not None else latest["risk_band"]
    hero(k[0], "Peak band", peak, BAND_COLOUR.get(peak))
    hero(k[1], "Final band", latest["risk_band"], BAND_COLOUR.get(latest["risk_band"]))
    hero(k[2], "First high risk",
         "—" if rrow is None or pd.isna(rrow["first_high_risk_time"])
         else str(rrow["first_high_risk_time"])[11:16])
    if WITHHELD:
        hero(k[3], "Trades since alert",
             "—" if rrow is None or pd.isna(rrow["trades_since_first_high_risk"])
             else f"{int(rrow['trades_since_first_high_risk'])}")
    else:
        hero(k[3], "Trades of warning",
             "—" if rrow is None or pd.isna(rrow["trades_of_warning"])
             else f"{int(rrow['trades_of_warning'])}")
    hero(k[4], "Peak allowance used",
         "—" if rrow is None or pd.isna(rrow["max_drawdown_used_frac"])
         else f"{100*rrow['max_drawdown_used_frac']:.0f}%")

    fig = go.Figure()
    for b in BANDS:
        sub = a[a["risk_band"] == b]
        if len(sub):
            fig.add_trace(go.Scatter(
                x=sub["openDateTime"], y=sub["risk_score"], mode="markers", name=b,
                marker=dict(size=10, color=BAND_COLOUR[b], line=dict(width=0)),
                hovertemplate="%{x}<br>score %{y:.4f}<extra>" + b + "</extra>"))
    fig.add_trace(go.Scatter(x=a["openDateTime"], y=a["risk_score"], mode="lines",
                             line=dict(width=1.2, color="rgba(140,140,140,.55)"),
                             showlegend=False))
    for name, yv in h["band_thresholds"].items():
        fig.add_hline(y=yv, line_dash="dot", line_color=BAND_COLOUR[name], opacity=.55,
                      annotation_text=name, annotation_position="right")
    trans = a[a["new_alert_transition"]]
    if len(trans):
        fig.add_trace(go.Scatter(
            x=trans["openDateTime"], y=trans["risk_score"], mode="markers", name="alert",
            marker=dict(size=17, symbol="circle-open", color="#111", line=dict(width=2.4))))
    if rrow is not None and pd.notna(rrow["breach_proxy_time"]):
        # NOT add_vline: on Plotly 5.x that does integer arithmetic on the Timestamp and
        # raises. See sentinel_desk/charts.py.
        add_timestamp_vline(fig, rrow["breach_proxy_time"], label="breach proxy")
    # r=78: the band-threshold labels sit outside the plotting area on the right and were
    # being clipped by the default margin
    fig.update_layout(height=390, margin=dict(l=10, r=78, t=30, b=10),
                      yaxis_title="ranking score (not a probability)",
                      xaxis_title="trade opening time",
                      legend=dict(orientation="h", y=1.14),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Each point is the score that WOULD HAVE BEEN AVAILABLE at that trade's "
               "opening time — prior closed trades only. Market bars are anchored to the "
               "newest bar stamped strictly before the trade, which can be the candle "
               "containing it; see the known live-time timing limitation in the Model Health "
               "tab. Where a dashed line appears, the gap between the first open circle and "
               "that line is the warning time this product exists to create.")

    g = st.columns(2)
    f2 = px.line(a, x="openDateTime", y="drawdown_used_frac", markers=True)
    f2.update_traces(line_color="#C6452C")
    f2.update_layout(height=250, margin=dict(l=10, r=10, t=34, b=10),
                     title="Drawdown allowance used (proxy)", yaxis_tickformat=".0%",
                     plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    g[0].plotly_chart(f2, use_container_width=True)
    f3 = px.bar(a, x="openDateTime", y="amount")
    f3.update_traces(marker_color="#3F6C8F")
    f3.update_layout(height=250, margin=dict(l=10, r=10, t=34, b=10),
                     title="Position size (lots)",
                     plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    g[1].plotly_chart(f3, use_container_width=True)

    st.dataframe(a[["openDateTime", "trade_seq", "side", "amount", "risk_band",
                    "risk_score", "risk_change_since_previous_trade",
                    "new_alert_transition", "model_drivers_up", "model_drivers_down",
                    "context_flags", "coverage_flag", "recommended_action"]],
                 use_container_width=True, hide_index=True, height=280)
    st.caption("**Model drivers** are the actual arithmetic — standardised feature value × "
               "frozen coefficient — and sum with the intercept to the model logit. "
               "**Context flags** are human-readable behavioural conditions. Different "
               "things; the product never mixes them.")

# ========================================================== 3. CAMPAIGN EVALUATION
with tabs[2]:
    st.subheader("Campaign evaluation — did the warnings actually warn?")
    st.caption("Mode 2. Measured in ACCOUNTS, never in repeated trade-level alert rows, and "
               "measured against the realised-equity **proxy** — the only outcome "
               "reconstructible from trade data. The shadow pilot repeats this comparison "
               "against C22's official automatic breach record, which is the source of truth.")
    if WITHHELD:
        st.warning(
            f"**{NOT_AVAILABLE_LIVE if LIVE else INCOMPLETE_OUTCOMES}.**\n\n"
            "Whether a warning warned can only be answered against what actually happened, "
            "and at the cutoff it has not happened yet. Warning coverage, late alerts, false "
            "alerts per proxy caught and median lead time are therefore withheld — **not "
            "shown as zero, and not estimated from the trades that happen to have closed "
            "so far.**\n\n"
            "Re-run this campaign in post-campaign evaluation mode, with no `as_of` cutoff, "
            "once it has closed.")
        st.caption("The account review below the fold carries the same rule: its "
                   "`outcome_status` column says so on every row, and its breach-proxy "
                   "columns are explicitly unknown rather than false.")
    elif not evl:
        st.info("No accounts to evaluate in this replay.")
    else:
        c = st.columns(6)
        wc = evl.get("warning_coverage")
        hero(c[0], "Accounts", f"{evl['accounts']:,}")
        hero(c[1], "Hit proxy", f"{evl['accounts_hitting_proxy']:,}")
        hero(c[2], "Warned first", f"{evl['warned_before_proxy']:,}", "#2F6B4F")
        hero(c[3], "Warning coverage", "—" if wc != wc else f"{100*wc:.0f}%")
        hero(c[4], "Late alerts", f"{evl['late_alerts']:,}", BAND_COLOUR["Amber"])
        hero(c[5], "Median warning",
             "—" if evl["median_trades_of_warning"] != evl["median_trades_of_warning"]
             else f"{evl['median_trades_of_warning']:.0f} trades")

        c = st.columns(2)
        fa = evl.get("false_alerts_per_proxy_caught")
        c[0].markdown(f"""
| measure | value |
|---|---|
| accounts alerted | {evl['accounts_alerted']:,} of {evl['accounts']:,} ({100*evl['alert_rate']:.1f}%) |
| accounts hitting the proxy | {evl['accounts_hitting_proxy']:,} |
| **warned before the proxy** | **{evl['warned_before_proxy']:,}** |
| warning coverage | {'—' if wc != wc else f'{100*wc:.1f}%'} |
| late alerts | {evl['late_alerts']:,} ({'—' if evl['late_alert_rate'] != evl['late_alert_rate'] else f"{100*evl['late_alert_rate']:.1f}%"} of alerts) |
| alerted, no proxy hit | {evl['false_alert_accounts']:,} |
| false alerts per proxy caught | {'—' if fa != fa else f'{fa:.2f}'} |
| basis | {evl['basis']} |
""")
        out = pd.DataFrame({
            "outcome": ["warned before proxy", "alerted late", "alerted, no proxy hit",
                        "proxy hit, never alerted", "quiet, no proxy hit"],
            "accounts": [
                evl["warned_before_proxy"], evl["late_alerts"],
                evl["false_alert_accounts"],
                int(rv["breach_proxy_hit"].sum()
                    - rv[rv["breach_proxy_hit"]]["first_high_risk_time"].notna().sum()),
                int((~rv["breach_proxy_hit"] & rv["first_high_risk_time"].isna()).sum())]})
        f8 = px.bar(out, x="accounts", y="outcome", orientation="h", text="accounts",
                    color="outcome",
                    color_discrete_sequence=["#2F6B4F", "#C98A16", "#9AA4AE", "#8E1B1B",
                                             "#4A5568"])
        f8.update_layout(height=320, showlegend=False, margin=dict(l=10, r=10, t=40, b=10),
                         title="Every account, by what actually happened",
                         yaxis=dict(autorange="reversed"),
                         plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        c[1].plotly_chart(f8, use_container_width=True)

        st.markdown("#### Review table — one row per account")
        cols = ["campaign", "accountId", "trades", "peak_band", "final_band", "peak_score",
                "first_high_risk_time", "trades_of_warning", "breach_proxy_hit",
                "flagged_before_proxy", "max_drawdown_used_frac", "principal_drivers",
                "context_flags"]
        st.dataframe(rv[cols].rename(columns={
            "accountId": "account", "peak_band": "peak", "final_band": "final",
            "peak_score": "peak score", "first_high_risk_time": "first Red/Critical",
            "trades_of_warning": "trades of warning", "breach_proxy_hit": "proxy hit",
            "flagged_before_proxy": "warned first",
            "max_drawdown_used_frac": "peak allowance used",
            "principal_drivers": "principal model drivers"}),
            use_container_width=True, hide_index=True, height=340,
            column_config={"peak score": st.column_config.NumberColumn(format="%.4f"),
                           "peak allowance used": st.column_config.NumberColumn(
                               format="%.1%%")})
        st.download_button("Export the review table (CSV)", rv.to_csv(index=False).encode(),
                           f"sentinel_campaign_review_{s['campaign']}.csv", "text/csv")

    if WITHHELD:
        st.markdown("#### Account review — score-only columns")
        st.caption("Everything here is knowable at the cutoff. The outcome columns are "
                   "omitted rather than filled in.")
        live_cols = ["campaign", "accountId", "trades", "peak_band", "final_band",
                     "peak_score", "first_high_risk_time", "trades_since_first_high_risk",
                     "max_drawdown_used_frac", "principal_drivers", "context_flags",
                     "outcome_status"]
        st.dataframe(rv[live_cols].rename(columns={
            "accountId": "account", "peak_band": "peak", "final_band": "final",
            "peak_score": "peak score", "first_high_risk_time": "first Red/Critical",
            "trades_since_first_high_risk": "trades since alert",
            "max_drawdown_used_frac": "peak allowance used",
            "principal_drivers": "principal model drivers",
            "outcome_status": "outcome"}),
            use_container_width=True, hide_index=True, height=340,
            column_config={"peak score": st.column_config.NumberColumn(format="%.4f")})
        st.download_button("Export the review table (CSV)",
                           rv[live_cols].to_csv(index=False).encode(),
                           f"sentinel_live_review_{s['campaign']}.csv", "text/csv")

# ========================================================== 4. FAILURE PATHWAYS
with tabs[3]:
    st.subheader("Failure pathways — what high-risk accounts were doing when risk turned")
    st.caption("The declared behavioural conditions evaluated at each account's FIRST "
               "Red/Critical trade. Descriptive and not causal: these describe what the "
               "population did, which is what campaign and rule design needs.")
    if pw.empty:
        st.info("No account reached Red or Critical in this replay, so there is no pathway "
                "to describe.")
    else:
        c = st.columns([1.4, 1])
        top = pw.head(10).copy()
        f9 = px.bar(top, x="accounts", y="pathway", orientation="h", text="accounts")
        f9.update_traces(marker_color="#3F6C8F")
        f9.update_layout(height=400, margin=dict(l=10, r=10, t=40, b=10),
                         title="Most common conditions at the first high-risk trade",
                         yaxis=dict(autorange="reversed"),
                         plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        c[0].plotly_chart(f9, use_container_width=True)
        pw_show = pw.drop(columns=["breach_proxy_rate"]) if WITHHELD else pw
        c[1].dataframe(pw_show.rename(columns={"share_of_high_risk": "share of high-risk",
                                               "breach_proxy_rate": "proxy rate",
                                               "outcome_basis": "outcome"}),
                       use_container_width=True, hide_index=True, height=400,
                       column_config={
                           "share of high-risk": st.column_config.NumberColumn(format="%.1%%"),
                           "proxy rate": st.column_config.NumberColumn(format="%.1%%")})
        if WITHHELD:
            st.info(f"The conditions and account counts above are knowable at the cutoff and "
                    f"are shown. The **proxy rate per pathway is {NOT_AVAILABLE_LIVE}** — "
                    f"which pathways end badly is an outcome, and the campaign has not "
                    f"finished.")
        st.caption("Pairs matter more than singles for design work: a condition that appears "
                   "everywhere discriminates nothing, while a *combination* concentrated in "
                   "accounts that went on to hit the proxy is where a rule change or an "
                   "education prompt has something to bite on.")

# ========================================================== 5. COHORT COMPARISON
with tabs[4]:
    st.subheader("Cohort comparison")
    st.caption("Predeclared cohorts only. The returning versus first-appearance split is the "
               "one the frozen model was validated on — no cohort is invented from the data "
               "in front of us, which is how a subgroup search starts.")
    cstat = s.get("cohort_identity_status") or {}
    if cstat.get("validated_cohort_available"):
        st.success(
            f"**Validated cohort available.** Complete observable history supplied — every "
            f"campaign from {cstat['observable_history_starts_at']} through "
            f"{s['campaign'] - 1}. Participants are linked by "
            f"**{cstat.get('linked_on', 'normalised email')}**. "
            f"{cstat.get('accounts_labelled', 0)} account(s) labelled from "
            f"{cstat.get('identity_rows_read', 0)} identity row(s), "
            f"{cstat.get('duplicate_identity_rows_collapsed', 0)} identical duplicate(s) "
            f"collapsed.")
    elif cstat.get("supplied_campaigns"):
        miss = cstat.get("missing_campaigns") or []
        st.warning(
            f"**History incomplete — the validated cohort is withheld.** "
            f"Supplied: {cstat['supplied_campaigns']}. "
            f"**Missing {len(miss)} campaign(s): {miss}.**\n\n"
            f"The validated *returning participant* / *first appearance* split is defined "
            f"against C22's complete observable history (campaign "
            f"{cstat['observable_history_starts_at']} through {s['campaign'] - 1}). Absence "
            f"from a partial window does not establish a first appearance — if a participant "
            f"traded in one of the missing campaigns, that label would simply be wrong.\n\n"
            f"The weaker labels below say only what the supplied files support, and the "
            f"validated 0.6170 / 0.5628 cohort evidence **does not apply to them**. "
            f"Participants are linked by normalised email only — account IDs are reassigned "
            f"each campaign, so an ID cannot carry identity across one.")
    else:
        st.warning(
            f"**Returning / first appearance is unavailable.** {cstat.get('reason', '')}. "
            "C22 reassigns account IDs every campaign, so a participant can only be "
            "recognised across campaigns by email — and one current-campaign file contains "
            "no earlier campaign to recognise them from. The validated split needs every "
            f"campaign from {cstat.get('observable_history_starts_at', 33)} through "
            f"{s['campaign'] - 1}. It is **not** guessed from the current file.")
    if ch.empty:
        st.info("No cohort rows for this replay.")
    else:
        c = st.columns([1.3, 1])
        if WITHHELD:
            f10 = px.bar(ch, x="cohort", y="accounts", text_auto=True, color="cohort",
                         color_discrete_sequence=px.colors.qualitative.Safe)
            f10.update_layout(height=340, showlegend=False,
                              margin=dict(l=10, r=10, t=40, b=10),
                              title="Accounts by cohort (outcome rates unavailable)",
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        else:
            f10 = px.bar(ch, x="cohort", y="breach_proxy_rate", text_auto=".0%",
                         color="cohort", color_discrete_sequence=px.colors.qualitative.Safe)
            f10.update_layout(height=340, showlegend=False, yaxis_tickformat=".0%",
                              margin=dict(l=10, r=10, t=40, b=10),
                              title="Realised-equity proxy rate by cohort",
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        c[0].plotly_chart(f10, use_container_width=True)
        ch_show = (ch.drop(columns=["breach_proxy_rate", "median_trades_of_warning"])
                   if WITHHELD else ch)
        c[1].dataframe(ch_show, use_container_width=True, hide_index=True, height=340)
        if WITHHELD:
            st.info(f"Cohort **labels and account counts** are shown; cohort **outcome "
                    f"rates and lead times are {NOT_AVAILABLE_LIVE}**. Which cohort fares "
                    f"worse is a result, and results need a finished campaign.")
        if not cstat.get("validated_cohort_available"):
            st.caption("The validated cohort evidence is deliberately not shown here: with "
                       "an incomplete history there is no validated cohort for it to "
                       "describe.")
        else:
            st.markdown(f"""
**Validated cohort evidence** (Campaigns 67–82, immutable): returning participants
**{ONE_LOOK_EVIDENCE['cohorts']['returning_person_pr_auc']:.4f}** PR-AUC, first appearance
**{ONE_LOOK_EVIDENCE['cohorts']['first_appearance_pr_auc']:.4f}** — against a development
expectation of 0.6141 and 0.5493. The ordering replicated on unseen data, which is the
strongest single indication that the model is reading something real rather than fitting
noise. The returning/first-appearance split requires the CURRENT campaign's User Data **and**
earlier campaigns' User Data — account IDs are reassigned each campaign, so the link is the
normalised email and nothing else. Without a complete history, only the band and coverage
cohorts above are available, and the split is reported as unavailable rather than guessed.
""")

# ================================================== 6. MODEL HEALTH & EVIDENCE
with tabs[5]:
    E = ONE_LOOK_EVIDENCE
    st.subheader("Model health")
    ok = all(v.startswith("PASS") for v in h["guards"].values())
    (st.success if ok else st.error)(
        "All guards passed — scoring through the validated frozen model."
        if ok else "A GUARD FAILED. No scores are shown.")
    c = st.columns(2)
    c[0].markdown(f"""
| | |
|---|---|
| model version | `{h['model_version']}` |
| product version | `{h['product_version']}` |
| **model_sha256** | `{h['model_sha256']}` |
| **artifact_sha256** | `{h['artifact_sha256']}` |
| scorer file sha256 | `{h['scorer_file_sha256']}` |
| artefact file sha256 | `{h['artefact_file_sha256']}` |
| features | {h['n_features']} |
| abstention rule | `{h['abstention_rule']}` |
| last successful run | {R.audit['run_finished_utc']} |
| files processed | `{R.audit['trades_file']}`, `{R.audit['market_file']}` |
| trades file sha256 | `{R.audit['trades_file_sha256'][:32]}…` |
| schema status | OK |
| explanation reconciliation | max error {R.audit['explanation_reconciliation_max_error']:.2e} |
""")
    c[1].markdown("**Guard outcomes**")
    for g_, v in h["guards"].items():
        c[1].write(f"- `{g_}` → **{v}**")
    c[1].markdown(f"**Coverage** — scored share **{100*h['scored_share']:.1f}%**")
    c[1].markdown("**Band mix vs development design**")
    for b, v in h["band_mix_vs_development"].items():
        c[1].write(f"- {b}: observed {100*v['observed']:.1f}% · design "
                   f"{100*v['development']:.0f}%")
    c[1].caption("A drifted mix is a finding about the population, **not** a reason to move "
                 "a threshold. The bands are frozen.")

    st.markdown(
        "<div class='caveat'><b>Known live-time timing limitation.</b> The frozen market join "
        "takes the newest bar stamped <i>strictly earlier</i> than the trade; it does not "
        "enforce <i>t_bar + 1min &le; t_trade</i>. The frozen evaluation and this product may "
        "therefore attach the final OHLC values of the candle <i>containing</i> the trade when "
        "the trade occurs after that candle's timestamp but before the minute closes. Affected "
        "frozen features: <b>mkt_vol_30m</b> and <b>mkt_bar_age_min</b>. Both carry small "
        "frozen weights, but <b>the effect on the validated PR-AUC has not been "
        "quantified</b>. Before operational shadow use, C22 should either provide only fully "
        "closed candles at each scoring instant, or the integration should enforce a "
        "completed-candle cutoff — followed by appropriate revalidation.</div>",
        unsafe_allow_html=True)

    with st.expander("Feature missingness (imputed with the frozen medians — never refitted)"):
        miss = pd.DataFrame({"feature": list(h["feature_missingness"]),
                             "missing share": list(h["feature_missingness"].values())})
        st.dataframe(miss, use_container_width=True, hide_index=True, height=260,
                     column_config={"missing share": st.column_config.NumberColumn(
                         format="%.3f")})

    st.divider()
    st.subheader("Validation evidence — Campaigns 67–82, one authorised evaluation")
    st.success(f"**{E['status']}**")
    st.caption("FIXED facts from an immutable, already-spent one-look run. They are not "
               "recomputed by this product and do not change when you replay a campaign.")
    c = st.columns(4)
    p_ = E["primary"]
    hero(c[0], "Sentinel PR-AUC", f"{p_['sentinel_pr_auc']:.4f}")
    hero(c[1], "Hand score PR-AUC", f"{p_['corrected_hand_score_pr_auc']:.4f}")
    hero(c[2], "Difference", f"+{p_['difference']:.4f}")
    hero(c[3], "Result", p_["result"], "#2F6B4F")
    st.caption(f"Criterion: {p_['criterion']}. Person-clustered 95% CI for the difference "
               f"**[+{p_['difference_ci_person_clustered'][0]:.4f}, "
               f"+{p_['difference_ci_person_clustered'][1]:.4f}]** — excludes zero.")

    c = st.columns(2)
    bands_df = pd.DataFrame({"band": BANDS,
                             "observed proxy rate": [E["band_observed_proxy_rate"][b]
                                                     for b in BANDS]})
    f7 = px.bar(bands_df, x="band", y="observed proxy rate", color="band",
                color_discrete_map=BAND_COLOUR, text_auto=".1%")
    f7.update_layout(height=320, showlegend=False, yaxis_tickformat=".0%",
                     margin=dict(l=10, r=10, t=40, b=10),
                     title="Observed breach-proxy rate by band, Campaigns 67–82",
                     plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    c[0].plotly_chart(f7, use_container_width=True)
    c[0].caption(f"Critical-to-Green separation: **{E['critical_to_green_separation']}** — "
                 f"Critical accounts hit the proxy at "
                 f"{100*E['band_observed_proxy_rate']['Critical']:.1f}% against "
                 f"{100*E['band_observed_proxy_rate']['Green']:.1f}% in Green.")
    lt = E["lead_time"]
    c[1].markdown(f"""
**Lead time before the breach proxy**

| | Red | Critical |
|---|---|---|
| recall before proxy | {100*lt['red_recall_before_proxy']:.1f}% | {100*lt['critical_recall_before_proxy']:.1f}% |
| median warning | {lt['red_median_warning']} | {lt['critical_median_warning']} |

**Cohorts** — returning {E['cohorts']['returning_person_pr_auc']:.4f} ·
first appearance {E['cohorts']['first_appearance_pr_auc']:.4f}
(development predicted 0.6141 / 0.5493 — the ordering replicated).

⚠️ {lt['late_alert_rate']}.
""")

    st.markdown("### Limitations — read these before acting on any score")
    for cav in E["caveats"]:
        st.markdown(f"<div class='caveat'>{cav}</div>", unsafe_allow_html=True)

    st.markdown("### Fade research — an honest negative result")
    fr = E["fade_research"]
    st.warning(f"**Locked P4 gate:** {fr['locked_p4_gate']}\n\n"
               f"**Direction-aware sprint:** {fr['direction_aware_sprint']}\n\n"
               f"**{fr['product_position']}**")

    if len(R.identity_review):
        with st.expander(f"Identity review — {len(R.identity_review)} flag(s) · "
                         "PENDING C22 POLICY INTERPRETATION"):
            st.info(R.identity_review.iloc[0]["wording"])
            st.dataframe(R.identity_review, use_container_width=True, hide_index=True)
            st.caption("Entirely separate from the model. It cannot change any score, band "
                       "or validation metric.")

# ============================================ 7. PILOT & INTERVENTION FRAMEWORK
with tabs[6]:
    st.subheader("Pilot and intervention framework")
    st.markdown("""
**The proposition.** C22's existing system detects a breach **when it occurs** — enforcement
is automatic and remains the official source of truth. The trade information Sentinel needs
is available **during** a campaign. Sentinel may therefore identify elevated risk **before**
a breach occurs. That gap is the opportunity; everything below is how to find out whether it
is real and useful, in that order.
""")
    st.markdown("#### Recommended rollout")
    for i, step in enumerate(ROLLOUT, 1):
        st.markdown(f"**{i}.** {step}")
    st.info("No intervention is proposed before step 4, and step 4 is contingent on steps "
            "1–3 showing operational usefulness.")

    st.markdown("#### Possible future interventions — **pilot options only**")
    st.warning("None of these is proven effective, currently used by C22, or shown to be "
               "causally useful. They are listed so the pilot has something concrete to "
               "evaluate, under separate governance, after shadow evidence exists.")
    for name, desc in INTERVENTION_OPTIONS:
        st.markdown(f"- **{name}** — {desc}")

    st.markdown("#### Pilot KPIs")
    st.markdown("""
Two weeks of shadow scoring, changing nothing about account treatment. C22 supplies the
official automatic breach record and timestamp so Sentinel's ranking can be compared with the
real label rather than the realised-equity proxy it was validated against.

| KPI | why it matters |
|---|---|
| official breach recall before the event | does the warning arrive at all? |
| unique Red/Critical accounts per campaign | is the volume workable, measured in accounts? |
| unique transition alerts per campaign | how much work the queue creates — **never measured**; the band counts in the validation evidence are trade rows, not alerts |
| false alerts per breach caught | what does a warning cost, counted on deduplicated alerts? |
| median lead time | is there time to do anything? |
| late-alert rate | validation showed ~30–38% arriving too late |
| scoring coverage and abstention rate | how much of the book can be ranked at all? |
| schema / processing failure rate | is the input pipeline stable? |
| acknowledgement time | would a desk actually work the queue? |
| distribution drift | has the population moved away from the frozen design? |
| returning vs first-appearance performance | does the validated cohort ordering hold? |

**No financial ROI is claimed.** `docs/C22_Sentinel_Shadow_Pilot.md` sets out a configurable
framework C22 can populate with its own exposure, review-cost and retention figures — the
structure is ours, the numbers must be C22's.
""")
    st.caption("Sentinel explains and anticipates risk. It does not determine whether a "
               "breach occurred, and it does not replace automatic enforcement.")
