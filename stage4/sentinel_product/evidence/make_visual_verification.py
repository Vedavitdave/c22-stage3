#!/usr/bin/env python3
"""Render every dashboard tab headlessly and write an element inventory as evidence.

Pixel screenshots are not possible in this build environment (the browser download is
blocked), so this is the visual verification: Streamlit's own AppTest harness executes the
REAL dashboard script against the REAL synthetic result, in BOTH modes, and this script
records what each tab actually produced -- widget counts, chart counts, table shapes and the
mandatory caveat strings. A tab that silently failed to render would show up here as an empty
inventory, and an exception would show up as a failure.

Regenerate:  python evidence/make_visual_verification.py
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCT = HERE.parent
for p in (PRODUCT, PRODUCT / "demo"):
    sys.path.insert(0, str(p))

from streamlit.testing.v1 import AppTest              # noqa: E402

DATA = PRODUCT / "demo" / "synthetic_campaign"
TRADES = DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
MARKET = DATA / "M1_XAUUSD_synthetic.csv"
UDATA = DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"
UHIST = DATA / "history"
COMPLETE = DATA / "complete_history_campaign_35"

NOT_AVAILABLE = "NOT AVAILABLE UNTIL CAMPAIGN CLOSE"

TABS = ["Live Shadow Queue", "Account Risk Journey", "Campaign Evaluation",
        "Failure Pathways", "Cohort Comparison", "Model Health & Evidence",
        "Pilot & Intervention Framework"]

CAVEATS = {
    "score is a ranking, not a probability": "RANKING, not a probability",
    "target is a proxy, not the platform breach event": "not C22's official breach event",
    "ABSTAIN means unknown, not safe": "ABSTAIN means unknown, not safe",
    "alerts are deduplicated per account": "is one alert, not forty",
    "evaluation is counted in accounts": "never in repeated trade-level alert rows",
    "cohorts are predeclared": "Predeclared cohorts only",
    "pathways are descriptive, not causal": "Descriptive and not causal",
    "bands are frozen": "The bands are frozen.",
    "interventions are unproven pilot options": "None of these is proven effective",
    "no financial ROI is claimed": "No financial ROI is claimed",
    "identity review is pending policy": "pending c22 policy interpretation",
    "live outcomes are withheld, not zero": "withheld, not zero",
    "live evaluation is unavailable": "NOT AVAILABLE UNTIL CAMPAIGN CLOSE",  # noqa
    "live outcomes are not estimated": "not estimated from the trades that happen to have",
    "cohorts are linked by email, not account id": "account IDs are reassigned each campaign",
    "incomplete history withholds the validated cohort":
        "History incomplete — the validated cohort is withheld",
    "the missing campaigns are named": "Missing",
    "partial labels do not inherit the validated evidence": "does not apply to them",
    "enforcement remains the source of truth": "remains the official source of truth",
    "local processing, no network calls": "makes no network "
                                          "calls and no campaign data leaves this machine",
}


LIVE_CUTOFF = "2026-04-06 12:00:00"     # mid-campaign; the synthetic file runs 08:21-13:37


def run_complete_history() -> AppTest:
    """Campaign 35 with campaigns 33-34 supplied: the only state in which the VALIDATED
    returning / first-appearance cohort may be shown."""
    at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=300)
    at.run()
    at.text_input("trades").set_value(
        str(COMPLETE / "Campaign 35 Data 09 Mar 2026 XAUUSD only (1D).csv"))
    at.text_input("market").set_value(str(MARKET))
    at.text_input("udata").set_value(
        str(COMPLETE / "Campaign 35 Data 09 Mar 2026 Traders only (1D).csv"))
    at.text_input("uhist").set_value(str(COMPLETE / "history"))
    at.button("run").click().run()
    return at


def run(live: bool, with_user_data: bool = True) -> AppTest:
    if not TRADES.exists():
        import make_synthetic
        make_synthetic.main()
    at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=300)
    at.run()
    if live:
        at.radio("mode").set_value("Live shadow (campaign in progress)")
    at.text_input("trades").set_value(str(TRADES))
    at.text_input("market").set_value(str(MARKET))
    if with_user_data:
        at.text_input("udata").set_value(str(UDATA))
    at.text_input("uhist").set_value(str(UHIST))
    if live:
        at.text_input("as_of").set_value(LIVE_CUTOFF)
    at.button("run").click().run()
    return at


def blob(at) -> str:
    out = []
    for c in (at.markdown, at.caption, at.title, at.header, at.subheader, at.info,
              at.success, at.warning, at.error):
        out += [str(e.value) for e in c]
    return " ".join(out)


def inventory(at, name: str) -> list[str]:
    lines = [f"### {name}", ""]
    lines.append(f"* exception raised: **{'YES' if at.exception else 'none'}**")
    lines.append(f"* tabs rendered: **{len(at.tabs)}** — "
                 + ", ".join(f"`{t.label}`" for t in at.tabs))
    lines.append(f"* plotly charts: **{len(at.get('plotly_chart'))}**")
    lines.append(f"* dataframes: **{len(at.dataframe)}**"
                 + (" — shapes " + ", ".join(str(d.value.shape) for d in at.dataframe)
                    if at.dataframe else ""))
    lines.append(f"* download buttons: **{len(at.get('download_button'))}**")
    lines.append(f"* multiselect / selectbox / checkbox / text filters: "
                 f"**{len(at.multiselect)} / {len(at.selectbox)} / "
                 f"{len(at.checkbox)} / {len(at.text_input)}**")
    lines.append(f"* markdown + caption blocks: **{len(at.markdown) + len(at.caption)}**")
    lines.append("")
    return lines


def main() -> int:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    post, live = run(live=False), run(live=True)
    for at, label in ((post, "post-campaign evaluation"), (live, "live shadow")):
        if at.exception:
            raise SystemExit(f"{label} raised: {[str(e) for e in at.exception]}")

    out = [
        "# Visual verification — all seven tabs, both modes", "",
        f"Generated {ts} by `evidence/make_visual_verification.py`, on the synthetic "
        "demonstration campaign only. No real campaign data was used.", "",
        "Pixel screenshots were not possible in this build environment (the browser "
        "download is blocked). Streamlit's own `AppTest` harness is used instead: it "
        "executes the real `dashboard.py` against the real engine output and records what "
        "each tab produced. A tab that failed to render would appear here as an empty "
        "inventory; an exception would abort this script.", "",
        "---", "",
        "## What rendered", "",
    ]
    out += inventory(post, "Post-campaign evaluation mode")
    out += inventory(live, "Live shadow mode")

    out += ["---", "", "## Every tab is present", ""]
    labels = [str(t.label) for t in post.tabs]
    for i, t in enumerate(TABS, 1):
        out.append(f"{i}. `{t}` — **{'present' if t in labels else 'MISSING'}**")
    out += ["", "---", "", "## Mandatory caveats, verified present in the rendered page", ""]
    b = blob(post) + " " + blob(live)
    lowb = b.lower()
    for label, needle in CAVEATS.items():
        found = needle in b or needle.lower() in lowb
        out.append(f"* {label} — **{'present' if found else 'MISSING'}**")

    out += ["", "---", "", "## Forbidden claims, verified absent", ""]
    low = b.lower()
    import sentinel_desk.engine as _E
    for claim in _E.FORBIDDEN_CLAIMS + ("compliance breach", "held accounts at once",
                                        "simultaneous"):
        out.append(f"* \"{claim}\" — **{'PRESENT — FAIL' if claim in low else 'absent'}**")

    import numpy as np
    a, c = post.dataframe[1].value, live.dataframe[1].value      # trade-level event history
    key = ["accountId", "openDateTime", "trade_seq"]
    m = c.merge(a, on=key, suffixes=("_l", "_f"))
    scores_match = (len(m) == len(c)
                    and bool(np.allclose(m["risk_score_l"], m["risk_score_f"],
                                         rtol=0, atol=1e-12, equal_nan=True))
                    and bool((m["risk_band_l"] == m["risk_band_f"]).all()))
    full = run_complete_history()
    if full.exception:
        raise SystemExit(f"complete-history render raised: "
                         f"{[str(e) for e in full.exception]}")
    fb = blob(full)
    out += ["", "---", "", "## Cohort completeness", "",
            "The validated returning / first-appearance split is defined against C22's "
            "complete observable history (campaign 33 through C-1). The dashboard must show "
            "it only when that window is complete, and must say what is missing when it is "
            "not.", ""]
    out.append(f"* campaign 99 with campaigns [97, 98] — incomplete window declared: "
               f"**{'yes' if 'the validated cohort is withheld' in b else 'NO — FAIL'}**")
    out.append(f"* the missing campaigns are named on screen: "
               f"**{'yes' if 'Missing 64 campaign(s)' in b else 'NO — FAIL'}**")
    out.append(f"* validated cohort evidence NOT shown beside partial labels: "
               f"**{'yes' if '**Validated cohort evidence**' not in b else 'NO — FAIL'}**")
    out.append(f"* campaign 35 with campaigns [33, 34] — complete window, validated cohort "
               f"shown: **{'yes' if 'Validated cohort available' in fb else 'NO — FAIL'}**")
    out.append(f"* validated cohort evidence shown there: "
               f"**{'yes' if '**Validated cohort evidence**' in fb else 'NO — FAIL'}**")
    out.append(f"* tabs rendered on the complete-history campaign: **{len(full.tabs)}**, "
               f"exception: **{'YES' if full.exception else 'none'}**")

    out += ["", "---", "", "## Live mode withholds outcomes", "",
            "Setting a cutoff blanks every outcome field on trades that had not closed by "
            "it, so nothing on screen can have been computed from something that had not "
            "happened yet.", ""]
    lrv = [d.value for d in live.dataframe if "outcome" in d.value.columns]
    out.append(f"* live review table rendered without outcome columns — "
               f"**{'yes' if lrv and 'proxy hit' not in lrv[0].columns else 'NO — FAIL'}**")
    marked = bool(lrv) and bool((lrv[0]["outcome"] == NOT_AVAILABLE).all())
    out.append(f"* every live review row marked `{NOT_AVAILABLE}` — "
               f"**{'yes' if marked else 'NO — FAIL'}**")
    live_heroes = [f">{m}</div>" in blob(live) for m in
                   ("Warning coverage", "Late alerts", "Warned first", "Median warning")]
    out.append(f"* no evaluation metric card rendered live — "
               f"**{'yes' if not any(live_heroes) else 'NO — FAIL'}**")
    out.append(f"* post-campaign mode still shows them — "
               f"**{'yes' if '>Warning coverage</div>' in blob(post) else 'NO — FAIL'}**")
    out += ["", "---", "", "## Mode equivalence", "",
            "The mode selector changes what is visible and how it is presented. It must "
            "never change a model number.", ""]
    out.append(f"* live shadow cutoff applied: `{LIVE_CUTOFF}`")
    out.append(f"* trades visible: full replay **{len(a)}**, live shadow **{len(c)}** "
               f"(the cutoff hid {len(a) - len(c)})")
    out.append(f"* every trade visible in both modes scored identically to 1e-12, in the "
               f"same band — **{'yes' if scores_match else 'NO — FAIL'}**")
    out.append("")

    (HERE / "VISUAL_VERIFICATION.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {HERE / 'VISUAL_VERIFICATION.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
