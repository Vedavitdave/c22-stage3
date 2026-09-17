#!/usr/bin/env python3
"""Smoke-test THIS archive: is it complete, self-contained and runnable where it stands?

Different from the release test suite, and deliberately kept apart from it. `pytest tests`
asks whether the product is correct. This asks whether the extracted package can stand on its
own -- no original checkout, no Git, no absolute path, nothing imported from outside the
archive. A package can be wrong in ways a passing test suite would never notice.

    python packaging/package_smoke_test.py

Exit 0 if every check passes. Writes nothing; prints a table.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[1]
PKG_ROOT = PRODUCT.parents[1]                 # the archive root
DATA = PRODUCT / "demo" / "synthetic_campaign"
TRADES = DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
MARKET = DATA / "M1_XAUUSD_synthetic.csv"
UDATA = DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"
UHIST = DATA / "history"
BROKEN = DATA / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"
COMPLETE = DATA / "complete_history_campaign_35"

EXPECTED_DIGEST = "a8a2741aad055ef3b0ea3eddd9b37e8cf03a707d5ed9b1f3c65f9933bd849f1b"

results: list[tuple[str, bool, str]] = []


def check(name):
    def deco(fn):
        try:
            results.append((name, True, str(fn() or "ok")))
        except Exception as e:                                   # noqa: BLE001
            results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return deco


def main() -> int:
    sys.path.insert(0, str(PRODUCT))

    @check("the runtime closure is complete -- nothing imports from outside the archive")
    def _():
        from sentinel_desk import score_campaign      # noqa: F401
        import sentinel_desk.engine                   # noqa: F401
        outside = []
        for name, mod in sorted(sys.modules.items()):
            f = getattr(mod, "__file__", None)
            if not f or "site-packages" in f:
                continue
            p = Path(f).resolve()
            if PKG_ROOT in p.parents or p == PKG_ROOT:
                continue
            if any(part in ("lib", "lib64", "encodings") for part in p.parts):
                continue
            if str(p).startswith(sys.prefix) or str(p).startswith(sys.base_prefix):
                continue
            outside.append(str(p))
        assert not outside, f"imported from outside the archive: {outside[:5]}"
        return "all repository imports resolve inside the package"

    @check("no absolute path from the build machine survives in any shipped file")
    def _():
        import re
        bad = []
        # a REAL leaked path, not the pattern that looks for one
        pat = re.compile(
            r"/Users/[A-Za-z0-9._-]+/|/sessions/rcw-[a-z0-9]{6,}"
            r"|/home/[a-z][A-Za-z0-9._-]*/|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+")
        for p in PKG_ROOT.rglob("*"):
            if p.is_file() and p.suffix in {".py", ".md", ".txt", ".json", ".sh", ".csv"}:
                if pat.search(p.read_text(errors="replace")):
                    bad.append(str(p.relative_to(PKG_ROOT)))
        assert not bad, f"machine-specific paths in {bad[:5]}"
        return "clean"

    @check("no .git, environment or cache directory was SHIPPED")
    def _():
        """Asked of the manifest, not the live tree.

        Importing the product compiles bytecode, so by the time the later checks have run
        there are `__pycache__` directories on disk that the archive never contained. The
        manifest is the record of what shipped, so that is what this check reads -- and it
        cross-checks that the extracted tree has no shipped `.pyc`, which would show up as a
        manifest row.
        """
        man = (PKG_ROOT / "PACKAGE_MANIFEST.md").read_text()
        import re as _re
        shipped = _re.findall(r"\| `([^`]+)` \| [\d,]+ \| `[0-9a-f]{64}` \|", man)
        assert shipped, "no manifest rows parsed"
        bad = [f for f in shipped
               if any(part in {".git", ".venv", "venv", "__pycache__", ".pytest_cache",
                               "node_modules"} for part in Path(f).parts)
               or f.endswith((".pyc", ".pyo"))]
        assert not bad, f"shipped {bad[:5]}"
        return f"{len(shipped)} shipped files, none a cache, environment or VCS artefact"

    @check("the frozen model and scorer verify against their pinned hashes")
    def _():
        from sentinel_desk import verify_model
        h = verify_model()
        assert h["ok"], h["mismatches"]
        return f"model {h['model_sha256'][:16]}… scorer {h['scorer_file_sha256'][:16]}…"

    @check("the Python API scores the synthetic campaign")
    def _():
        from sentinel_desk import score_campaign
        r = score_campaign(trades_path=TRADES, market_path=MARKET)
        assert len(r.events) == 36, len(r.events)
        assert r.queue["risk_band"].notna().all()
        return f"{len(r.events)} trades, {r.summary['accounts']} accounts"

    @check("the canonical synthetic score digest matches")
    def _():
        from sentinel_desk import score_campaign
        from sentinel_desk.canonical import canonical_digest
        d = canonical_digest(score_campaign(trades_path=TRADES, market_path=MARKET).events)
        assert d == EXPECTED_DIGEST, f"{d} != {EXPECTED_DIGEST}"
        return d[:24] + "…"

    @check("the CLI runs and writes its outputs")
    def _():
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable, str(PRODUCT / "score_campaign.py"),
                 "--trades", str(TRADES), "--market", str(MARKET),
                 "--output-dir", td], capture_output=True, text=True)
            assert r.returncode == 0, r.stderr[-1500:]
            n = len(list(Path(td).iterdir()))
        return f"exit 0, {n} output file(s)"

    @check("the synthetic demo completes")
    def _():
        r = subprocess.run([sys.executable, str(PRODUCT / "demo" / "run_demo.py")],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
        assert "DEMONSTRATION COMPLETE" in r.stdout
        return "exit 0"

    @check("a malformed input refuses, with no partial scores")
    def _():
        from sentinel_desk import SentinelProductError, score_campaign
        try:
            score_campaign(trades_path=BROKEN, market_path=MARKET)
        except SentinelProductError as e:
            assert "SCHEMA ERROR" in str(e)
            return "refused with a schema error"
        raise AssertionError("a broken file was scored")

    @check("live mode exposes no future outcome")
    def _():
        from sentinel_desk import score_campaign
        from sentinel_desk.engine import NOT_AVAILABLE_LIVE
        r = score_campaign(trades_path=TRADES, market_path=MARKET,
                           as_of="2026-04-06 12:00:00")
        assert r.review["breach_proxy_hit"].isna().all(), "a breach outcome leaked"
        assert r.review["flagged_before_proxy"].isna().all()
        assert r.review["lowest_realised_equity"].isna().all()
        assert r.summary["outcome_availability"] == NOT_AVAILABLE_LIVE
        assert r.evaluation["status"] == NOT_AVAILABLE_LIVE
        return "breach, equity and lead-time fields all withheld, none set to zero"

    @check("incomplete identity history does not borrow the validated cohort labels")
    def _():
        from sentinel_desk import score_campaign
        import sentinel_desk.engine as E
        partial = score_campaign(trades_path=TRADES, market_path=MARKET,
                                 user_data_path=UDATA, user_data_history=UHIST)
        st = partial.summary["cohort_identity_status"]
        assert st["validated_cohort_available"] is False
        assert st["missing_campaigns"], "an incomplete window reported nothing missing"
        names = set(partial.cohorts["cohort"])
        assert E.COHORT_RETURNING not in names and E.COHORT_FIRST not in names
        assert E.COHORT_UNKNOWN_PARTIAL in names or E.COHORT_SEEN_IN_PARTIAL in names
        full = score_campaign(
            trades_path=COMPLETE / "Campaign 35 Data 09 Mar 2026 XAUUSD only (1D).csv",
            market_path=MARKET,
            user_data_path=COMPLETE / "Campaign 35 Data 09 Mar 2026 Traders only (1D).csv",
            user_data_history=COMPLETE / "history")
        assert full.summary["cohort_identity_status"]["validated_cohort_available"] is True
        return (f"partial window withheld ({len(st['missing_campaigns'])} campaigns "
                f"missing); complete window enabled the validated labels")

    @check("identity never changes a score")
    def _():
        from sentinel_desk import score_campaign
        import numpy as np
        a = score_campaign(trades_path=TRADES, market_path=MARKET)
        b = score_campaign(trades_path=TRADES, market_path=MARKET,
                           user_data_path=UDATA, user_data_history=UHIST)
        assert np.allclose(a.events["risk_score"], b.events["risk_score"],
                           rtol=0, atol=0, equal_nan=True)
        assert (a.events["risk_band"] == b.events["risk_band"]).all()
        return "scores and bands bit-identical with and without identity"

    @check("no network call is made during product operation")
    def _():
        import socket
        from sentinel_desk import score_campaign
        real = socket.socket.connect

        def refuse(self, *a, **k):
            raise AssertionError("the product attempted a network connection")
        socket.socket.connect = refuse
        try:
            score_campaign(trades_path=TRADES, market_path=MARKET,
                           user_data_path=UDATA, user_data_history=UHIST)
        finally:
            socket.socket.connect = real
        return "scored with socket.connect disabled"

    @check("no real trader identifier appears in any shipped data file")
    def _():
        import re
        EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
        allowed = ("example.com", "example.net", "example.org", "anthropic.com")
        bad = []
        for p in PKG_ROOT.rglob("*.csv"):
            t = p.read_text(errors="replace")
            for m in set(EMAIL.findall(t)):
                if not any(m.lower().endswith(d) for d in allowed):
                    bad.append(f"{p.name}: {m}")
            head = t.splitlines()
            if head and "accountId" in head[0].split(","):
                i = head[0].split(",").index("accountId")
                for line in head[1:200]:
                    parts = line.split(",")
                    if len(parts) > i and parts[i] and not parts[i].startswith("SYNTH"):
                        bad.append(f"{p.name}: accountId {parts[i]!r}")
                        break
        assert not bad, bad[:5]
        return "every account id is SYNTH-, every email is a documentation domain"

    @check("the documented quick-start launcher is executable on a clean extraction")
    def _():
        """`./run_dashboard.sh` is a documented command, so the archive must ship it +x.

        An earlier builder wrote every ZIP entry 0644, which made this exact command fail
        with "permission denied" on a freshly unzipped copy while every other check passed.
        This is asked of the file as it sits in THIS extracted tree, which is what a reviewer
        actually has in their hands.
        """
        sh = PRODUCT / "run_dashboard.sh"
        assert sh.is_file(), "run_dashboard.sh is missing from the archive"
        mode = sh.stat().st_mode
        assert mode & stat.S_IXUSR, (
            f"run_dashboard.sh is not executable (mode {stat.filemode(mode)}); "
            f"`./run_dashboard.sh` would fail with permission denied")
        assert os.access(sh, os.X_OK), "run_dashboard.sh fails os.access(X_OK)"
        first = sh.read_text().splitlines()[0]
        assert first.startswith("#!"), f"no shebang: {first!r}"
        r = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
        assert r.returncode == 0, f"bash -n rejected the launcher: {r.stderr[-400:]}"
        return f"mode {stat.filemode(mode)}, shebang {first[2:]}, bash -n clean"

    @check("the launcher actually starts the dashboard, then stops cleanly")
    def _():
        """Runs `./run_dashboard.sh` as a reviewer would, waits for Streamlit to bind, and
        terminates it. Skipped only when streamlit is not installed (requirements-dev-only
        environments), never when it is present but fails."""
        try:
            import streamlit                              # noqa: F401
        except ImportError:
            return "skipped: streamlit not installed in this environment"
        import socket as _s
        with _s.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        # The launcher calls `python3 -m streamlit`, which is correct for the documented
        # quick-start (create the venv, ACTIVATE it, then `./run_dashboard.sh`). This check is
        # run by the venv's interpreter directly, so activation is reproduced by putting that
        # interpreter's bin directory first on PATH -- otherwise the launcher would find the
        # system python3 and fail for a reason that has nothing to do with the archive.
        bindir = str(Path(sys.executable).parent)
        # The launcher passes `--server.headless false`, which on a machine that has never run
        # Streamlit triggers its interactive "welcome, enter your email" prompt and blocks. A
        # reviewer answers it once; an unattended check cannot, so it runs under a throwaway
        # HOME carrying an empty credentials file. That is a property of Streamlit's first run,
        # not of this archive, and the launcher is left exactly as documented.
        home = tempfile.mkdtemp(prefix="sentinel_launch_home_")
        cfg = Path(home) / ".streamlit"
        cfg.mkdir(parents=True, exist_ok=True)
        (cfg / "credentials.toml").write_text('[general]\nemail = ""\n')
        env = dict(os.environ,
                   HOME=home,
                   PATH=bindir + os.pathsep + os.environ.get("PATH", ""),
                   VIRTUAL_ENV=str(Path(sys.executable).parent.parent),
                   STREAMLIT_SERVER_PORT=str(port),
                   STREAMLIT_BROWSER_GATHER_USAGE_STATS="false")
        proc = subprocess.Popen(["./run_dashboard.sh"], cwd=str(PRODUCT), env=env,
                                stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, start_new_session=True)
        try:
            up = False
            for _ in range(120):                          # up to 60s
                if proc.poll() is not None:
                    break
                with _s.socket() as c:
                    c.settimeout(0.4)
                    if c.connect_ex(("127.0.0.1", port)) == 0:
                        up = True
                        break
                time.sleep(0.5)
            if not up and proc.poll() is not None:
                out = proc.stdout.read()[-800:] if proc.stdout else ""
                raise AssertionError(f"launcher exited {proc.returncode}: {out}")
            assert up, f"dashboard did not accept a connection on port {port} within 60s"
        finally:
            import signal
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                proc.wait(timeout=10)
            if proc.stdout:
                proc.stdout.close()
            shutil.rmtree(home, ignore_errors=True)
        return f"served on 127.0.0.1:{port}, terminated cleanly"

    @check("the package manifest matches the files on disk")
    def _():
        man = PKG_ROOT / "PACKAGE_MANIFEST.md"
        assert man.is_file(), "PACKAGE_MANIFEST.md is missing"
        import re
        rows = re.findall(r"\| `([^`]+)` \| ([\d,]+) \| `([0-9a-f]{64})` \|", man.read_text())
        assert rows, "no manifest rows parsed"
        bad = []
        for rel, _size, h in rows:
            p = PKG_ROOT / rel
            if not p.is_file():
                bad.append(f"{rel}: missing")
            elif hashlib.sha256(p.read_bytes()).hexdigest() != h:
                bad.append(f"{rel}: hash mismatch")
        assert not bad, bad[:5]
        return f"{len(rows)} files verified against their recorded SHA-256"

    ok = all(p for _, p, _ in results)
    w = max(len(n) for n, _, _ in results)
    print("\nPACKAGE SMOKE TEST\n" + "=" * (w + 30))
    for name, passed, detail in results:
        print(f"{'PASS' if passed else 'FAIL'}  {name:<{w}}  {detail}")
    print("=" * (w + 30))
    print(f"{sum(p for _, p, _ in results)} of {len(results)} checks passed\n")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
