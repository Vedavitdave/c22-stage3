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

THE AUTHORISATION EDIT IS PART OF THE HASH CONTRACT, NOT AN EXCEPTION TO IT
---------------------------------------------------------------------------
An authorised run requires exactly one source edit: `STAGE4_HOLDOUT_AUTHORIZED` in
`stage4/code/seal.py` goes from `False` to `True`. But `seal.py` is also a LOCKED artefact
and a PINNED source, and the first version of this module hashed the WORKING TREE. The
authorised run therefore refused itself -- twice, through two checks that would each have
reported a different-looking failure.

The fix is not to exempt `seal.py`. It is to hash the COMMITTED bytes, which are and must
remain the `False` version, and to prove the working-tree difference is exactly the single
authorisation line and nothing else:

  * `HEAD:stage4/code/seal.py` must hash to the pinned `False` value;
  * the working tree must be either byte-identical to that, or identical except for one
    line, where the committed line is `STAGE4_HOLDOUT_AUTHORIZED = False` and the working
    line is `STAGE4_HOLDOUT_AUTHORIZED = True`, same indentation, same line ending;
  * putting the committed line back must restore the file byte for byte;
  * and the LOADED module flag must agree with the file on disk, so patching the variable
    in memory without editing the source is refused rather than accepted.

Post-run verification applies the same function. A file that was canonical at preflight and
edited during the run is caught at the end, before anything is published.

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

# The one commit Vedavit explicitly authorises, supplied out of band in the environment so
# that the package cannot name itself. Preflight requires HEAD, origin/<branch> and this
# value to be the same commit.
AUTHORIZED_COMMIT_ENV = "C22_AUTHORIZED_ONELOOK_COMMIT"

# The authorisation edit, declared here as data so the diff check cannot drift from it.
SEAL_REL = "stage4/code/seal.py"
AUTH_LINE_FALSE = "STAGE4_HOLDOUT_AUTHORIZED = False"
AUTH_LINE_TRUE = "STAGE4_HOLDOUT_AUTHORIZED = True"
EXPECTED_SEAL_SHA = "9b5f85e701b4925dbb37970ff639cc067a8ae732cd231c8d282430018e0eeff5"

# Written by the manifest-only commit, which is why it is not itself a pinned source: the
# implementation freeze cannot contain a reference to a commit that does not exist yet.
FREEZE_REF_FILE = "stage4/innovation/onelook/freeze_ref.json"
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
EXPECTED_BASELINE_SHA = "7bc6dc35798813273bfe650992b4b6d8768fa0320cff7f0c814ea3d9009a82c3"

# Implementation files whose bytes decide a number. Pinned so a silent edit cannot ride
# into the one-look run. Filled by `pin_current_hashes` when the package is built.
PINNED_SOURCES = {
    "stage4/innovation/run_final_onelook.py": None,
    "stage4/innovation/onelook/preflight.py": None,
    "stage4/innovation/onelook/staged_identity.py": None,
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


def _git_bytes(*args) -> bytes:
    """Raw bytes from git. Used for content comparison, where text mode would lie."""
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True)
    if r.returncode != 0:
        raise PreflightError(
            f"git {' '.join(args)} failed: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def canonical_bytes(rel: str, ref: str = "HEAD") -> bytes:
    """The COMMITTED bytes of a tracked file. This, never the working tree, is what the
    pinned and locked hash contracts are written against."""
    return _git_bytes("show", f"{ref}:{rel}")


def canonical_sha(rel: str, ref: str = "HEAD") -> str:
    return hashlib.sha256(canonical_bytes(rel, ref)).hexdigest()


_PORCELAIN = re.compile(r"^\s*[A-Z?!ARMDCU ]{1,2}\s+(.*)$")


def porcelain_path(line: str) -> str:
    """The path out of one `git status --porcelain` line, robustly.

    `_git` strips its output, which eats the LEADING SPACE of the first porcelain line --
    an unstaged modification is reported as " M path", so after stripping it reads
    "M path". The original code took `line[3:]`, which on that first line silently returned
    "ath..." with two characters missing. The seal-edit exemption therefore never matched
    its own file, and an authorised run was refused for "uncommitted changes beyond
    seal.py" whose only listed change WAS seal.py.

    That is a third, independent way the authorised run could not have run, and it is
    invisible to any test that supplies the status text itself. It was found by the
    end-to-end test that makes the real edit and lets git report it.
    """
    m = _PORCELAIN.match(line)
    path = m.group(1) if m else line.strip()
    return path.split(" -> ")[-1].strip().strip('"')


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


def classify_seal_edit(committed: bytes, working: bytes) -> tuple[str, str]:
    """Return ("canonical" | "authorised-edit" | "rejected", reason).

    "authorised-edit" is granted ONLY for the single False -> True authorisation line, with
    identical indentation and identical line endings, in a file that is otherwise byte-for-
    byte the committed version. Every other difference -- an extra blank line, a changed
    comment, a reordered import, a second edit hiding behind the first -- is "rejected".
    """
    if working == committed:
        return "canonical", "working tree identical to the committed False version"
    try:
        cl = committed.decode("utf-8").splitlines(keepends=True)
        wl = working.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError as e:
        return "rejected", f"seal.py is not valid UTF-8: {e}"
    if len(cl) != len(wl):
        return "rejected", (f"line count changed ({len(cl)} committed, {len(wl)} working). "
                            f"The authorisation edit changes one line in place and adds "
                            f"none.")
    diffs = [i for i, (a, b) in enumerate(zip(cl, wl)) if a != b]
    if len(diffs) != 1:
        return "rejected", (f"{len(diffs)} line(s) differ from the committed file; exactly "
                            f"one is permitted. Differing line numbers: "
                            f"{[i + 1 for i in diffs[:8]]}")
    i = diffs[0]
    c_line, w_line = cl[i], wl[i]
    if c_line.strip() != AUTH_LINE_FALSE:
        return "rejected", (f"line {i + 1} of the committed file is not the authorisation "
                            f"line; the only permitted edit is to {AUTH_LINE_FALSE!r}")
    if w_line.strip() != AUTH_LINE_TRUE:
        return "rejected", (f"line {i + 1} was edited to something other than "
                            f"{AUTH_LINE_TRUE!r}")
    c_indent = c_line[:len(c_line) - len(c_line.lstrip())]
    w_indent = w_line[:len(w_line) - len(w_line.lstrip())]
    if c_indent != w_indent:
        return "rejected", f"line {i + 1} indentation changed ({c_indent!r} -> {w_indent!r})"
    rebuilt = list(wl)
    rebuilt[i] = c_line
    if "".join(rebuilt).encode("utf-8") != committed:
        return "rejected", ("restoring the committed authorisation line does not restore "
                            "the committed file byte for byte, so more than the "
                            "authorisation line was changed")
    return "authorised-edit", f"line {i + 1}: False -> True, and nothing else"


def check_seal_exact_diff(rep: PreflightReport, *, expect_authorised: bool) -> dict:
    """The committed seal is the False version; the working tree is it, or it plus the one
    authorisation line. Also used unchanged by post-run verification."""
    committed = canonical_bytes(SEAL_REL)
    csha = hashlib.sha256(committed).hexdigest()
    if csha != EXPECTED_SEAL_SHA:
        rep.fail("committed seal.py is the locked False version",
                 f"HEAD:{SEAL_REL} hashes to {csha}, expected {EXPECTED_SEAL_SHA}. The "
                 f"authorisation flag must be False in every commit; an authorised run "
                 f"carries the edit in the working tree only.")
    if AUTH_LINE_FALSE not in committed.decode("utf-8"):
        rep.fail("committed seal.py declares the flag False",
                 f"{AUTH_LINE_FALSE!r} is not present in HEAD:{SEAL_REL}")
    rep.ok("committed seal.py is the locked False version", csha[:16])

    working = (REPO / SEAL_REL).read_bytes()
    state, why = classify_seal_edit(committed, working)
    if state == "rejected":
        rep.fail("seal.py working-tree diff", why)
    if expect_authorised and state != "authorised-edit":
        rep.fail("seal.py carries the authorisation edit",
                 f"an authorised run requires the working tree to differ from the commit "
                 f"by exactly the {AUTH_LINE_FALSE!r} -> {AUTH_LINE_TRUE!r} line; found: "
                 f"{why}")
    if not expect_authorised and state != "canonical":
        rep.fail("seal.py is unedited",
                 f"an unauthorised or rehearsal run requires the working tree to be "
                 f"byte-identical to the commit; found: {why}")
    rep.ok(f"seal.py working-tree state: {state}", why)

    # The loaded module and the file on disk must agree. Patching the variable in memory
    # without editing the source is the exact thing this check exists to refuse.
    source_says_true = state == "authorised-edit"
    if bool(seal.STAGE4_HOLDOUT_AUTHORIZED) != source_says_true:
        rep.fail("loaded flag agrees with the source file",
                 f"seal.STAGE4_HOLDOUT_AUTHORIZED is "
                 f"{bool(seal.STAGE4_HOLDOUT_AUTHORIZED)} in memory but the source file "
                 f"says {source_says_true}. An in-memory patch is not an authorisation.")
    rep.ok("loaded flag agrees with the source file", str(source_says_true))
    return {"committed_sha256": csha, "working_tree_state": state, "detail": why}


def check_working_tree_matches_committed(rep: PreflightReport, rels) -> dict:
    """Every governed file's working bytes equal its committed bytes.

    `seal.py` is the single exception, and only because `check_seal_exact_diff` has already
    proved its difference is exactly the authorisation line. Nothing else gets an exception,
    which is what stops "allow the seal edit" from quietly becoming "allow an edit".
    """
    drift = []
    for rel in sorted(set(rels)):
        if rel == SEAL_REL:
            continue
        if (REPO / rel).read_bytes() != canonical_bytes(rel):
            drift.append(rel)
    if drift:
        rep.fail("working tree matches the commit",
                 f"{len(drift)} governed file(s) differ from their committed bytes: "
                 f"{drift[:5]}")
    rep.ok("working tree matches the commit",
           f"{len(set(rels)) - 1} file(s) identical to HEAD; {SEAL_REL} covered by the "
           f"exact-diff check")
    return {"checked": len(set(rels)), "drifted": drift}


def check_implementation_freeze(rep: PreflightReport) -> dict:
    """The implementation that runs is the one frozen before the manifest was written.

    The manifest commit cannot name itself, so the package is built in two commits: an
    implementation freeze, then a manifest-only commit that references it. This check proves
    the second changed no implementation byte.
    """
    ref_path = REPO / FREEZE_REF_FILE
    if not ref_path.exists():
        rep.fail("implementation freeze reference",
                 f"{FREEZE_REF_FILE} is missing; the manifest commit must record which "
                 f"commit froze the implementation")
    ref = json.loads(ref_path.read_text())
    freeze = str(ref.get("implementation_freeze_commit", ""))
    if not re.fullmatch(r"[0-9a-f]{40}", freeze):
        rep.fail("implementation freeze reference",
                 f"implementation_freeze_commit is not a full sha: {freeze!r}")
    head = _git("rev-parse", "HEAD")
    if _git("merge-base", "--is-ancestor", freeze, head) != "" or             subprocess.run(["git", "merge-base", "--is-ancestor", freeze, head],
                           cwd=REPO).returncode != 0:
        rep.fail("implementation freeze reference",
                 f"{freeze[:12]} is not an ancestor of HEAD {head[:12]}")
    mismatched = [rel for rel in PINNED_SOURCES
                  if canonical_sha(rel, freeze) != canonical_sha(rel, head)]
    if mismatched:
        rep.fail("implementation unchanged since the freeze",
                 f"{len(mismatched)} pinned file(s) changed between {freeze[:12]} and "
                 f"HEAD: {mismatched[:5]}")
    changed = [l for l in _git("diff", "--name-only", freeze, head).splitlines() if l.strip()]
    allowed = set(ref.get("permitted_paths_changed_after_freeze", []))
    stray = sorted(set(changed) - allowed)
    if stray:
        rep.fail("only the manifest changed after the freeze",
                 f"paths changed between the freeze and HEAD that the freeze reference does "
                 f"not permit: {stray[:8]}")
    rep.ok("implementation unchanged since the freeze",
           f"{len(PINNED_SOURCES)} pinned file(s) byte-identical at {freeze[:12]} and "
           f"{head[:12]}; {len(changed)} documentation path(s) changed after the freeze")
    return {"implementation_freeze_commit": freeze, "head": head,
            "paths_changed_after_freeze": sorted(changed)}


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
                 "STAGE4_HOLDOUT_AUTHORIZED is False in stage4/code/seal.py. The edit is "
                 "made in the WORKING TREE only and is never committed; check_seal_exact_"
                 "diff proves it is exactly the one authorisation line.")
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

    # The commit Vedavit authorised, supplied out of band. HEAD, the pushed branch and
    # this value must be one and the same commit; the package cannot vouch for itself.
    if rehearsal_skip_provenance:
        rep.ok("authorised commit", "SKIPPED -- rehearsal only; enforced for the real run")
        authorised = ""
    else:
        authorised = os.environ.get(AUTHORIZED_COMMIT_ENV, "").strip()
        if not authorised:
            rep.fail("authorised commit",
                     f"{AUTHORIZED_COMMIT_ENV} is not set. The real run requires the exact "
                     f"commit Vedavit authorised, named in the environment, so that the "
                     f"thing that runs is the thing that was reviewed and pushed.")
        if not re.fullmatch(r"[0-9a-f]{40}", authorised):
            rep.fail("authorised commit",
                     f"{AUTHORIZED_COMMIT_ENV} must be a full 40-character commit sha; got "
                     f"{authorised[:16]!r}")
        if authorised != head:
            rep.fail("authorised commit",
                     f"HEAD is {head[:12]} but {AUTHORIZED_COMMIT_ENV} names "
                     f"{authorised[:12]}")
        if authorised != remote:
            rep.fail("authorised commit",
                     f"origin/{BRANCH} is {remote[:12]} but {AUTHORIZED_COMMIT_ENV} names "
                     f"{authorised[:12]}")
        rep.ok("authorised commit", f"{authorised[:12]} == HEAD == origin/{BRANCH}")

    main = _git("rev-parse", "main")
    if main != LOCKED_MAIN_COMMIT:
        rep.fail("locked main commit",
                 f"main is {main[:12]}, expected {LOCKED_MAIN_COMMIT[:12]}")
    rep.ok("locked main commit", main[:12])

    dirty = [l for l in _git("status", "--porcelain").splitlines() if l.strip()]
    dirty_paths = [porcelain_path(l) for l in dirty]
    if rehearsal_skip_provenance:
        rep.ok("working tree",
               f"SKIPPED -- rehearsal only ({len(dirty)} uncommitted path(s)); "
               f"enforced for the real run")
    elif allow_seal_edit:
        # The ONLY edit an authorised run may carry is the deliberate flip of the source
        # authorisation flag, and only in that one file.
        beyond = [q for q in dirty_paths if q != SEAL_REL]
        if beyond:
            rep.fail("working tree", f"uncommitted changes beyond {SEAL_REL}: {beyond[:5]}")
        if SEAL_REL not in dirty_paths:
            rep.fail("working tree",
                     f"an authorised run must carry the {SEAL_REL} authorisation edit, and "
                     f"git reports no modification to it")
        rep.ok("working tree",
               f"clean except for the deliberate {SEAL_REL} authorisation edit")
    else:
        if dirty:
            rep.fail("working tree", f"uncommitted changes: {dirty[:5]}")
        rep.ok("working tree", "clean")
    return {"head": head, "origin": remote, "main": main, "branch": branch,
            "authorised_commit": authorised,
            "authorised_commit_env": AUTHORIZED_COMMIT_ENV}


def check_locked_artefacts(rep: PreflightReport, *, canonical: bool = True) -> dict:
    """Every locked file byte-identical to the v1.3 lock commit.

    `canonical=False` compares the WORKING TREE instead of the commit. It exists for one
    situation only -- a rehearsal run while the package is still being built, when by
    definition nothing is committed yet -- and `run()` refuses to pass it for the real run.
    """
    from importlib import import_module
    mm = import_module("make_manifest")
    bad = []
    for rel in mm.LOCKED:
        # COMMITTED blob at HEAD vs COMMITTED blob at the lock. Hashing the working tree
        # here is what made the authorised run refuse itself: the deliberate seal.py
        # authorisation edit is a working-tree edit and is never committed, so comparing
        # commits is both the correct question and the one that survives authorisation.
        now = _git("hash-object", rel) if not canonical else _git("rev-parse", f"HEAD:{rel}")
        then = _git("rev-parse", f"{mm.LOCK_COMMIT}:{rel}")
        if not now or not then or now != then:
            bad.append(rel)
    if bad:
        rep.fail("locked v1.3 artefacts byte-identical", f"changed: {bad}")
    rep.ok(f"locked v1.3 artefacts byte-identical "
           f"({'committed' if canonical else 'working-tree'} bytes)",
           f"{len(mm.LOCKED)} files == {mm.LOCK_COMMIT[:12]}")
    if canonical:
        check_working_tree_matches_committed(rep, mm.LOCKED)
    return {"locked_files_verified": len(mm.LOCKED), "lock_commit": mm.LOCK_COMMIT,
            "compared": "committed blob at HEAD vs committed blob at the lock commit"}


def check_model_and_sources(rep: PreflightReport, *, canonical: bool = True) -> dict:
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

    # Pins are compared against the COMMITTED bytes, for the same reason the locked-file
    # check is: the authorisation edit lives in the working tree and must not look like
    # drift. Working-tree drift is caught separately, and exhaustively, by
    # check_working_tree_matches_committed.
    pins = load_pins()
    current = (lambda rel: canonical_sha(rel)) if canonical else (lambda rel: sha(REPO / rel))
    drift = {rel: {"pinned": h, "actual": current(rel)}
             for rel, h in pins.items() if current(rel) != h}
    if drift:
        rep.fail("pinned implementation hashes",
                 f"{len(drift)} file(s) changed since the package was built: "
                 f"{sorted(drift)[:5]}")
    rep.ok(f"pinned implementation hashes "
           f"({'committed' if canonical else 'working-tree'} bytes)",
           f"{len(pins)} files unchanged")
    if canonical:
        check_working_tree_matches_committed(rep, pins.keys())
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


def verify_integrity(rep: PreflightReport, *, authorised_run: bool,
                     canonical: bool = True) -> dict:
    """The integrity half of preflight, in one function so POST-RUN verification is the
    SAME code rather than a second implementation that can drift from it.

    Called once before any sealed byte is read, and once after every computation finishes
    and before a single output file is published.
    """
    sealstate = check_seal_exact_diff(rep, expect_authorised=authorised_run)
    locked = check_locked_artefacts(rep, canonical=canonical)
    models = check_model_and_sources(rep, canonical=canonical)
    return {"seal_source": sealstate, "locked": locked, "models": models}


def check_output_destination(rep: PreflightReport, out_dir: str, *, rehearsing: bool) -> dict:
    """The real run's output directory must not already contain files.

    WHY THIS IS A PREFLIGHT GATE AND NOT A PUBLICATION CHECK
    --------------------------------------------------------
    `_publish` already refuses to overwrite an existing result. But it refuses at the END,
    after the seal has been opened and every number computed -- and the failure handler then
    destroys the staging directory and writes ONELOOK_FAILURE.txt. A leftover file in the
    destination would therefore spend the one-look test on a housekeeping error and report
    it as a failed run.

    Attempt 1 left exactly such a file: `onelook_run/ONELOOK_FAILURE.txt`. Checking here
    turns a catastrophic late failure into a cheap refusal before a sealed byte is read.
    """
    out = Path(out_dir)
    existing = sorted(q.name for q in out.iterdir()) if out.is_dir() else []
    if existing and not rehearsing:
        rep.fail("output destination is clear",
                 f"{out_dir} already contains {existing[:5]}. A one-look result is written "
                 f"once. Archive the existing directory and remove it before the run; "
                 f"discovering this after the seal opens would waste the test on "
                 f"housekeeping.")
    rep.ok("output destination is clear",
           f"{out_dir} " + ("does not exist yet" if not out.is_dir()
                            else f"exists with {len(existing)} entr(y/ies), rehearsal"))
    return {"out_dir": out_dir, "pre_existing_entries": existing}


def run(trades_dir: str, user_data_dir: str, *, rehearsing: bool,
        rehearsal_skip_provenance: bool = False, out_dir: str | None = None) -> dict:
    """The whole gate. Returns the report; raises PreflightError on the first failure.

    Order matters. The source-state check runs FIRST, so an in-memory patch of the
    authorisation flag is refused before anything else is even looked at.
    """
    if rehearsal_skip_provenance and not rehearsing:
        raise PreflightError(
            "rehearsal_skip_provenance is a rehearsal-only relaxation and can never apply "
            "to the real run")
    rep = PreflightReport()
    authorised_run = not rehearsing
    sealstate = check_seal_exact_diff(rep, expect_authorised=authorised_run)
    check_authorisation(rep, rehearsing=rehearsing)
    git = check_git_state(rep, allow_seal_edit=authorised_run,
                          rehearsal_skip_provenance=rehearsal_skip_provenance)
    freeze = ({"skipped": "rehearsal"} if rehearsal_skip_provenance
              else check_implementation_freeze(rep))
    canonical = not rehearsal_skip_provenance
    locked = check_locked_artefacts(rep, canonical=canonical)
    models = check_model_and_sources(rep, canonical=canonical)
    dest = ({} if out_dir is None
            else check_output_destination(rep, out_dir, rehearsing=rehearsing))
    scope = ({} if rehearsing
             else assert_holdout_scope(rep, trades_dir, user_data_dir))
    return {"report": rep.as_dict(), "git": git, "locked": locked, "models": models,
            "seal_source": sealstate, "implementation_freeze": freeze,
            "output_destination": dest,
            "holdout_scope": scope, "rehearsal": bool(rehearsing)}
