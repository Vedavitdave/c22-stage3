#!/usr/bin/env python3
"""Fail-closed preflight for the combined one-look run.

EVERY CHECK HERE RUNS BEFORE A SINGLE SEALED BYTE IS READ.

The one-look test is worth something only if the thing that runs is provably the thing that
was pre-registered. That is not a matter of intention; it is a list of hashes and states,
and this module is that list. It reads only:

  * the git state of this repository
  * the bytes of files inside this repository
  * the FILENAMES in the campaign 67-82 directories

It never opens a campaign 67-82 file. Filename resolution is explicitly permitted by the
seal so that scope can be proved before content is touched, and `assert_holdout_scope`
returns only counts and campaign numbers -- never a row, never a hash of a data file's
contents.

A failure raises `PreflightError`. Nothing downstream catches it.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
INNOV = HERE.parent
REPO = INNOV.parent.parent
sys.path.insert(0, str(INNOV))
sys.path.insert(0, str(REPO / "stage4" / "code"))

import seal                                # noqa: E402

# --- what must be true, declared here and nowhere else --------------------------------
BRANCH = "stage4-innovation-sprint"
LOCKED_MAIN_COMMIT = "0251f76658c8e8134e37b6e86afb0de63e83b0d6"
HOLDOUT_CAMPAIGNS = list(range(67, 83))          # 67..82
N_HOLDOUT_CAMPAIGNS = 16
TRADE_EXTENSIONS = (".csv", ".xlsx")
USER_DATA_EXTENSIONS = (".xlsx", ".csv")

SENTINEL_ARTEFACT = "stage4/innovation/sentinel/sentinel_model_v1_1.json"
EXPECTED_MODEL_SHA = "07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564"
EXPECTED_ARTIFACT_SHA = "23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566"
EXPECTED_MODEL_VERSION = "sentinel-risk-model-1.0.0"
EXPECTED_PRODUCT_VERSION = "sentinel-risk-product-1.1.0"
BASELINE_CONSTANTS = "stage4/innovation/sentinel/sentinel_baseline_constants.json"
EXPECTED_BASELINE_SHA = "d1a2016e7f42514858d3e09c4b57b4e0db2c691abd73b37bdeb24a630ee523d3"

# Implementation files whose bytes decide a number. Pinned so a silent edit cannot ride
# into the one-look run. Filled by `pin_current_hashes` when the package is built.
PINNED_SOURCES = {
    "stage4/innovation/sentinel/sentinel.py": None,
    "stage4/innovation/identity.py": None,
    "stage4/innovation/compliance.py": None,
    "stage4/innovation/sprint_features.py": None,
    "stage4/innovation/person_cluster.py": None,
    "stage4/innovation/run_model_a.py": None,
    "stage4/innovation/onelook/sentinel_holdout.py": None,
    "stage4/code/run_holdout.py": None,
    "stage4/code/validate.py": None,
    "stage4/code/walkforward.py": None,
    "stage4/code/strategy.py": None,
    "stage4/code/features.py": None,
    "stage4/code/s4loader.py": None,
    "stage4/code/seal.py": None,
    "stage4/model/stage4_model_artifact.json": None,
}
PIN_FILE = HERE / "pinned_hashes.json"


class PreflightError(RuntimeError):
    """Raised when the run may not proceed. Never caught downstream."""


@dataclass
class PreflightReport:
    checks: list = field(default_factory=list)

    def ok(self, name, detail=""):
        self.checks.append({"check": name, "status": "PASS", "detail": str(detail)})

    def fail(self, name, detail):
        self.checks.append({"check": name, "status": "FAIL", "detail": str(detail)})
        raise PreflightError(f"PREFLIGHT FAILED -- {name}: {detail}")

    def as_dict(self):
        return {"checks": self.checks,
                "all_passed": all(c["status"] == "PASS" for c in self.checks),
                "n_checks": len(self.checks)}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    return r.stdout.strip()


def pin_current_hashes() -> dict:
    """Record the current bytes of every implementation file the run depends on."""
    pins = {rel: sha(REPO / rel) for rel in PINNED_SOURCES}
    PIN_FILE.write_text(json.dumps(pins, indent=2, sort_keys=True), encoding="utf-8")
    return pins


def load_pins() -> dict:
    if not PIN_FILE.exists():
        raise PreflightError(
            f"no pinned hashes at {PIN_FILE}. Build the pre-run package before the run.")
    return json.loads(PIN_FILE.read_text())


# --- the gates -------------------------------------------------------------------------

def check_authorisation(rep: PreflightReport, *, rehearsing: bool) -> None:
    """Two independent gates, both required. Neither alone opens anything."""
    flag = bool(seal.STAGE4_HOLDOUT_AUTHORIZED)
    env = os.environ.get(seal.AUTH_ENV_VAR, "")
    phrase_ok = env == seal.AUTHORIZATION_PHRASE
    if rehearsing:
        if flag or phrase_ok:
            rep.fail("rehearsal runs with the seal CLOSED",
                     "a rehearsal must never run with either authorisation gate open; "
                     "otherwise it is not a rehearsal")
        rep.ok("authorisation (rehearsal)", "both gates closed, as required")
        return
    if not flag:
        rep.fail("authorisation gate 1 -- source flag",
                 "STAGE4_HOLDOUT_AUTHORIZED is False in stage4/code/seal.py")
    if not phrase_ok:
        rep.fail("authorisation gate 2 -- environment phrase",
                 f"{seal.AUTH_ENV_VAR} is absent or does not match the declared phrase")
    if not seal.holdout_authorized():
        rep.fail("authorisation composite", "seal.holdout_authorized() is False")
    rep.ok("authorisation", "both independent gates satisfied")


def check_git_state(rep: PreflightReport, *, allow_seal_edit: bool,
                    rehearsal_skip_provenance: bool = False) -> dict:
    """`rehearsal_skip_provenance` skips ONLY the two checks that are about the real run's
    provenance -- clean tree and local-equals-remote -- and ONLY in rehearsal mode, where
    by definition work is still in progress. It is never honoured for the real run, it is
    recorded in the report, and the strict path is exercised by the test suite. The branch
    and locked-main checks are not skippable in either mode."""
    branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    if branch != BRANCH:
        rep.fail("branch", f"on {branch!r}, expected {BRANCH!r}")
    rep.ok("branch", branch)

    head = _git("rev-parse", "HEAD")
    remote = _git("rev-parse", f"origin/{BRANCH}")
    if rehearsal_skip_provenance:
        rep.ok("local equals remote", "SKIPPED -- rehearsal only; enforced for the real run")
    else:
        if not remote:
            rep.fail("remote ref", f"no local ref for origin/{BRANCH}")
        if head != remote:
            rep.fail("local equals remote",
                     f"HEAD {head[:12]} != origin/{BRANCH} {remote[:12]}. The run must be "
                     f"reproducible from a commit that exists outside this machine.")
        rep.ok("local equals remote", head[:12])

    main = _git("rev-parse", "main")
    if main != LOCKED_MAIN_COMMIT:
        rep.fail("locked main commit",
                 f"main is {main[:12]}, expected {LOCKED_MAIN_COMMIT[:12]}")
    rep.ok("locked main commit", main[:12])

    dirty = [l for l in _git("status", "--porcelain").splitlines() if l.strip()]
    if rehearsal_skip_provenance:
        rep.ok("working tree",
               f"SKIPPED -- rehearsal only ({len(dirty)} uncommitted path(s)); "
               f"enforced for the real run")
    elif allow_seal_edit:
        # The ONLY edit an authorised run may carry is the deliberate flip of the source
        # authorisation flag, and only in that one file.
        dirty = [l for l in dirty if l[3:].strip() != "stage4/code/seal.py"]
        if len(dirty) == 0:
            rep.ok("working tree",
                   "clean except for the deliberate seal.py authorisation edit")
        else:
            rep.fail("working tree", f"uncommitted changes beyond seal.py: {dirty[:5]}")
    else:
        if dirty:
            rep.fail("working tree", f"uncommitted changes: {dirty[:5]}")
        rep.ok("working tree", "clean")
    return {"head": head, "origin": remote, "main": main, "branch": branch}


def check_locked_artefacts(rep: PreflightReport) -> dict:
    """Every locked file byte-identical to the v1.3 lock commit."""
    from importlib import import_module
    mm = import_module("make_manifest")
    bad = []
    for rel in mm.LOCKED:
        now = _git("hash-object", rel)
        then = _git("rev-parse", f"{mm.LOCK_COMMIT}:{rel}")
        if not now or not then or now != then:
            bad.append(rel)
    if bad:
        rep.fail("locked v1.3 artefacts byte-identical", f"changed: {bad}")
    rep.ok("locked v1.3 artefacts byte-identical", f"{len(mm.LOCKED)} files")
    return {"locked_files_verified": len(mm.LOCKED), "lock_commit": mm.LOCK_COMMIT}


def check_model_and_sources(rep: PreflightReport) -> dict:
    art_path = REPO / SENTINEL_ARTEFACT
    art = json.loads(art_path.read_text())
    if art.get("model_sha256") != EXPECTED_MODEL_SHA:
        rep.fail("sentinel model_sha256",
                 f"{art.get('model_sha256')} != {EXPECTED_MODEL_SHA}")
    rep.ok("sentinel model_sha256", EXPECTED_MODEL_SHA[:16])
    if art.get("artifact_sha256") != EXPECTED_ARTIFACT_SHA:
        rep.fail("sentinel artifact_sha256",
                 f"{art.get('artifact_sha256')} != {EXPECTED_ARTIFACT_SHA}")
    rep.ok("sentinel artifact_sha256", EXPECTED_ARTIFACT_SHA[:16])
    if art.get("model_version") != EXPECTED_MODEL_VERSION or \
       art.get("product_version") != EXPECTED_PRODUCT_VERSION:
        rep.fail("sentinel versions",
                 f"{art.get('model_version')} / {art.get('product_version')}")
    rep.ok("sentinel versions", f"{EXPECTED_MODEL_VERSION} / {EXPECTED_PRODUCT_VERSION}")

    # the scorer recomputes both hashes itself; if it disagrees it refuses
    from importlib import import_module
    sys.path.insert(0, str(INNOV / "sentinel"))
    S = import_module("sentinel")
    S.load_artifact(art_path)                       # raises on any mismatch
    rep.ok("scorer re-verifies the artefact", "load_artifact accepted it")

    bl = json.loads((REPO / BASELINE_CONSTANTS).read_text())
    if bl.get("constants_sha256") != EXPECTED_BASELINE_SHA:
        rep.fail("hand-score baseline constants",
                 f"{bl.get('constants_sha256')} != {EXPECTED_BASELINE_SHA}")
    rep.ok("hand-score baseline constants", EXPECTED_BASELINE_SHA[:16])

    pins = load_pins()
    drift = {rel: {"pinned": h, "actual": sha(REPO / rel)}
             for rel, h in pins.items() if sha(REPO / rel) != h}
    if drift:
        rep.fail("pinned implementation hashes",
                 f"{len(drift)} file(s) changed since the package was built: "
                 f"{sorted(drift)[:5]}")
    rep.ok("pinned implementation hashes", f"{len(pins)} files unchanged")
    return {"model_sha256": EXPECTED_MODEL_SHA, "artifact_sha256": EXPECTED_ARTIFACT_SHA,
            "baseline_constants_sha256": EXPECTED_BASELINE_SHA,
            "scorer_sha256": pins["stage4/innovation/sentinel/sentinel.py"],
            "identity_loader_sha256": pins["stage4/innovation/identity.py"],
            "pinned_sources": pins}


def _campaign_of(name: str) -> int | None:
    m = re.search(r"Campaign (\d+)", name)
    return int(m.group(1)) if m else None


def assert_holdout_scope(rep: PreflightReport, trades_dir: str, user_data_dir: str) -> dict:
    """FILENAMES ONLY. No campaign 67-82 file is opened here or anywhere before this.

    Returns counts and campaign numbers. Deliberately returns no path, no size and no
    content hash of any sealed data file.
    """
    def resolve(folder, exts, label):
        d = Path(folder)
        if not d.is_dir():
            rep.fail(f"{label} directory", f"not found: {folder}")
        by_c: dict[int, list[str]] = {}
        outside = []
        for f in sorted(d.iterdir()):
            if not f.is_file() or f.name.startswith((".", "~$")):
                continue
            if f.suffix.lower() not in exts:
                rep.fail(f"{label} file type",
                         f"unrecognised extension {f.suffix!r}; a file type this resolver "
                         f"does not understand is refused, never skipped")
            c = _campaign_of(f.name)
            if c is None:
                rep.fail(f"{label} filename", f"no campaign number in {f.name!r}")
            if c in HOLDOUT_CAMPAIGNS:
                by_c.setdefault(c, []).append(f.suffix.lower())
            else:
                outside.append(c)
        missing = [c for c in HOLDOUT_CAMPAIGNS if c not in by_c]
        dupes = {c: v for c, v in by_c.items() if len(v) > 1}
        if missing:
            rep.fail(f"{label} completeness", f"missing campaigns {missing}")
        if dupes:
            rep.fail(f"{label} uniqueness", f"more than one file for {sorted(dupes)}")
        if len(by_c) != N_HOLDOUT_CAMPAIGNS:
            rep.fail(f"{label} count", f"{len(by_c)} campaigns, expected {N_HOLDOUT_CAMPAIGNS}")
        rep.ok(f"{label}: exactly {N_HOLDOUT_CAMPAIGNS} files, one per campaign 67-82",
               f"formats {sorted({e for v in by_c.values() for e in v})}")
        return by_c, sorted(set(outside))

    trades, t_out = resolve(trades_dir, TRADE_EXTENSIONS, "User Trades 67-82")
    udata, u_out = resolve(user_data_dir, USER_DATA_EXTENSIONS, "User Data 67-82")

    inside = [c for c in (t_out + u_out) if 67 <= c <= 82]
    if inside:
        rep.fail("scope partition", f"campaign {inside} classified as outside 67-82")
    rep.ok("no campaign outside 67-82 can enter the run",
           f"{len(set(t_out))} trades + {len(set(u_out))} user-data files resolved away "
           f"by filename, unopened")

    seal.assert_file_scope(trades.keys(), allow_holdout=True)
    rep.ok("seal.assert_file_scope on the resolved set", "accepted")
    return {"trade_files": {str(k): v[0] for k, v in sorted(trades.items())},
            "user_data_files": {str(k): v[0] for k, v in sorted(udata.items())},
            "campaigns": HOLDOUT_CAMPAIGNS,
            "n_trade_files": len(trades), "n_user_data_files": len(udata),
            "files_resolved_away_unopened": len(set(t_out)) + len(set(u_out))}


def run(trades_dir: str, user_data_dir: str, *, rehearsing: bool,
        rehearsal_skip_provenance: bool = False) -> dict:
    """The whole gate. Returns the report; raises PreflightError on the first failure."""
    if rehearsal_skip_provenance and not rehearsing:
        raise PreflightError(
            "rehearsal_skip_provenance is a rehearsal-only relaxation and can never apply "
            "to the real run")
    rep = PreflightReport()
    check_authorisation(rep, rehearsing=rehearsing)
    git = check_git_state(rep, allow_seal_edit=not rehearsing,
                          rehearsal_skip_provenance=rehearsal_skip_provenance)
    locked = check_locked_artefacts(rep)
    models = check_model_and_sources(rep)
    scope = ({} if rehearsing
             else assert_holdout_scope(rep, trades_dir, user_data_dir))
    return {"report": rep.as_dict(), "git": git, "locked": locked, "models": models,
            "holdout_scope": scope, "rehearsal": bool(rehearsing)}
