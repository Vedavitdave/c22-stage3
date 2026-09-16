#!/usr/bin/env python3
"""Prove the product works in an environment built from the committed requirement files only.

    uv venv --python 3.10.12 /tmp/fresh
    uv pip install --python /tmp/fresh/bin/python -r requirements.txt -r requirements-dev.txt
    /tmp/fresh/bin/python evidence/fresh_env_proof.py

Writes evidence/FRESH_ENV_PROOF.md. Every check below is run by THIS interpreter, so the
report describes the environment it was produced in rather than the one that happened to be
on the developer's PATH. That distinction is the whole point: the Plotly 5.x dashboard crash
survived precisely because the tests only ever ran under a newer Plotly than the requirements
permitted.
"""
from __future__ import annotations

import importlib.metadata as md
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCT = HERE.parent
for p in (PRODUCT, PRODUCT / "demo"):
    sys.path.insert(0, str(p))

DATA = PRODUCT / "demo" / "synthetic_campaign"
TRADES = DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
MARKET = DATA / "M1_XAUUSD_synthetic.csv"
UDATA = DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"
UHIST = DATA / "history"
BROKEN = DATA / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
LIVE_CUTOFF = "2026-04-06 12:00:00"

TABS = ["Live Shadow Queue", "Account Risk Journey", "Campaign Evaluation",
        "Failure Pathways", "Cohort Comparison", "Model Health & Evidence",
        "Pilot & Intervention Framework"]

DECLARED = ["pandas", "numpy", "scikit-learn", "scipy", "openpyxl", "streamlit", "plotly"]

results: list[tuple[str, bool, str]] = []


def check(name: str):
    def deco(fn):
        try:
            detail = fn() or ""
            results.append((name, True, str(detail)))
        except Exception as e:                                   # noqa: BLE001
            results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return deco


def _app(live: bool, with_history: bool = True):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=300)
    at.run()
    if live:
        at.radio("mode").set_value("Live shadow (campaign in progress)")
    at.text_input("trades").set_value(str(TRADES))
    at.text_input("market").set_value(str(MARKET))
    at.text_input("udata").set_value(str(UDATA))
    if with_history:
        at.text_input("uhist").set_value(str(UHIST))
    if live:
        at.text_input("as_of").set_value(LIVE_CUTOFF)
    at.button("run").click().run()
    return at


def main() -> int:
    @check("the API imports and the frozen model verifies")
    def _():
        from sentinel_desk import verify_model
        h = verify_model()
        assert h["ok"], h["mismatches"]
        return f"model_sha256 {h['model_sha256'][:16]}… verified"

    @check("the CLI starts")
    def _():
        r = subprocess.run([sys.executable, str(PRODUCT / "score_campaign.py"), "--help"],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert "--user-data-history" in r.stdout
        return "score_campaign.py --help exits 0"

    @check("the CLI scores the synthetic campaign end to end")
    def _():
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable, str(PRODUCT / "score_campaign.py"),
                 "--trades", str(TRADES), "--market", str(MARKET),
                 "--as-of", LIVE_CUTOFF, "--output-dir", td],
                capture_output=True, text=True)
            assert r.returncode == 0, r.stderr
            written = sorted(p.name for p in Path(td).iterdir())
        return f"exit 0, wrote {len(written)} file(s)"

    @check("the synthetic demo completes")
    def _():
        r = subprocess.run([sys.executable, str(PRODUCT / "demo" / "run_demo.py")],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        assert "DEMONSTRATION COMPLETE" in r.stdout
        return "exit 0"

    @check("the dashboard starts")
    def _():
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=300)
        at.run()
        assert not at.exception, [str(e) for e in at.exception]
        return "script executes with no input and no exception"

    post = _app(live=False)
    live = _app(live=True)

    @check("all seven tabs render in POST-CAMPAIGN mode")
    def _():
        labels = [str(t.label) for t in post.tabs]
        missing = [t for t in TABS if t not in labels]
        assert not missing, f"missing {missing}"
        return f"{len(post.tabs)} tabs"

    @check("all seven tabs render in LIVE SHADOW mode")
    def _():
        labels = [str(t.label) for t in live.tabs]
        missing = [t for t in TABS if t not in labels]
        assert not missing, f"missing {missing}"
        return f"{len(live.tabs)} tabs"

    @check("no dashboard exception in either mode")
    def _():
        for at, name in ((post, "post-campaign"), (live, "live shadow")):
            assert not at.exception, f"{name}: {[str(e) for e in at.exception]}"
        return "both modes clean"

    @check("the breach-proxy timestamp marker renders")
    def _():
        """Read the chart spec Streamlit actually sent to the browser.

        AppTest exposes a plotly chart as an UnknownElement whose proto carries the figure
        as a JSON `spec` -- which is the real artefact: if the figure had raised while being
        built, or failed to serialise, there would be no spec to read.
        """
        import json as _json
        charts = post.get("plotly_chart")
        assert charts, "no charts rendered"
        marked, specs = [], 0
        for c in charts:
            spec = getattr(c.proto, "spec", None)
            if not spec:
                continue
            specs += 1
            fig = _json.loads(spec)
            for sh in (fig.get("layout", {}) or {}).get("shapes", []) or []:
                if (sh.get("type") == "line" and sh.get("yref") == "paper"
                        and isinstance(sh.get("x0"), str)):
                    marked.append(sh["x0"])
        assert specs == len(charts), f"only {specs} of {len(charts)} charts produced a spec"
        assert marked, ("no timestamped vertical line found -- the breach-proxy marker did "
                        "not render")
        anns = []
        for c in charts:
            fig = _json.loads(c.proto.spec)
            anns += [a.get("text") for a in
                     (fig.get("layout", {}) or {}).get("annotations", []) or []]
        assert "breach proxy" in anns, "the marker rendered without its label"
        return (f"{len(marked)} timestamped marker(s) at {marked[0]}, labelled, "
                f"{specs} figure spec(s) serialised")

    @check("a broken schema fails closed with a visible error")
    def _():
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(PRODUCT / "dashboard.py"), default_timeout=300)
        at.run()
        at.text_input("trades").set_value(str(BROKEN))
        at.text_input("market").set_value(str(MARKET))
        at.button("run").click().run()
        assert at.error, "no error surfaced"
        text = " ".join(str(e.value) for e in at.error)
        assert "refused" in text.lower()
        assert not at.dataframe, "a refusal still rendered a table"
        return "refusal shown, no partial table"

    @check("the app depends on no undeclared package")
    def _():
        import ast
        stdlib = set(sys.stdlib_module_names)
        local = {"sentinel_desk", "make_synthetic", "config", "s4config", "sentinel",
                 "sprint_features", "market", "identity", "conftest_synth"}
        declared = {d.lower().replace("-", "_") for d in DECLARED} | {
            "sklearn", "streamlit", "plotly", "pandas", "numpy", "scipy", "openpyxl"}
        seen = set()
        for f in [PRODUCT / "dashboard.py", PRODUCT / "score_campaign.py"] + \
                sorted((PRODUCT / "sentinel_desk").glob("*.py")) + \
                sorted((PRODUCT / "demo").glob("*.py")):
            tree = ast.parse(f.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    seen |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    seen.add(node.module.split(".")[0])
        undeclared = sorted(seen - stdlib - local - declared)
        assert not undeclared, f"undeclared imports: {undeclared}"
        return f"{len(seen)} distinct imports, all stdlib, declared or local"

    @check("the canonical score digest matches the pinned baseline")
    def _():
        sys.path.insert(0, str(PRODUCT / "sentinel_desk"))
        from sentinel_desk import score_campaign
        from sentinel_desk.canonical import canonical_digest
        r = score_campaign(trades_path=TRADES, market_path=MARKET)
        d = canonical_digest(r.events)
        expected = "a8a2741aad055ef3b0ea3eddd9b37e8cf03a707d5ed9b1f3c65f9933bd849f1b"
        assert d == expected, f"{d} != {expected}"
        return f"{d[:24]}… on this runtime too"

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    versions = {}
    for p in DECLARED + ["pytest"]:
        try:
            versions[p] = md.version(p)
        except Exception:                                        # noqa: BLE001
            versions[p] = "NOT INSTALLED"

    ok = all(passed for _, passed, _ in results)
    out = [
        "# Fresh-environment proof", "",
        f"Generated {ts} by `evidence/fresh_env_proof.py`, running inside the environment it "
        "describes.", "",
        "The environment was built from the committed requirement files and nothing else:",
        "", "```bash",
        "uv venv --python 3.10.12 /tmp/fresh",
        "uv pip install --python /tmp/fresh/bin/python \\",
        "    -r stage4/sentinel_product/requirements.txt \\",
        "    -r stage4/sentinel_product/requirements-dev.txt",
        "/tmp/fresh/bin/python stage4/sentinel_product/evidence/fresh_env_proof.py",
        "```", "",
        "## Runtime", "",
        f"* Python **{platform.python_version()}** ({platform.python_implementation()}, "
        f"{platform.machine()})",
        # the absolute path is machine-specific and would put a device path in the repo
        f"* interpreter: a virtual environment built from the committed requirement files",
        "",
        "| package | version |", "|---|---|",
    ]
    for p, v in versions.items():
        out.append(f"| {p} | `{v}` |")
    out += ["", "## Checks", "", "| check | result | detail |", "|---|---|---|"]
    for name, passed, detail in results:
        out.append(f"| {name} | {'**PASS**' if passed else '**FAIL**'} | {detail} |")
    out += ["", f"**{sum(p for _, p, _ in results)} of {len(results)} checks passed.**", ""]
    if not ok:
        out.append("**This environment did not pass. The product is not release-ready.**")
    (HERE / "FRESH_ENV_PROOF.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {HERE / 'FRESH_ENV_PROOF.md'}: "
          f"{sum(p for _, p, _ in results)}/{len(results)} passed")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
