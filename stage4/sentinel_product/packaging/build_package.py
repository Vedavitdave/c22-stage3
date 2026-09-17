#!/usr/bin/env python3
"""Build C22_Sentinel_Prototype_Vedavit_Dave.zip -- the complete runtime closure.

Not a zip of `sentinel_product`. The engine imports nine modules and one model artefact from
elsewhere in the research repository, so a naive zip of the product directory produces an
archive that cannot import. This script copies the traced closure and preserves the relative
layout the existing code expects, then adds the documentation, synthetic demo, saved aggregate
evidence and verification checks a reviewer needs.

It also refuses to ship anything it should not: real account ids, email addresses, absolute
paths, `.git`, environments, caches. The refusal is a hard failure, not a warning.

    python packaging/build_package.py            # writes to ../submission_final/
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[1]
REPO = PRODUCT.parents[1]
OUT_DIR = REPO / "stage4" / "submission_final"
# Staged outside the repository: the archive is assembled in scratch space and only the
# finished .zip is written into the tree, so a half-built package can never be committed.
STAGE = Path(tempfile.gettempdir()) / "c22_sentinel_package_staging"
PKG_NAME = "C22_Sentinel_Prototype_Vedavit_Dave"
ZIP_PATH = OUT_DIR / f"{PKG_NAME}.zip"

# The release date, used for BOTH the ZIP entry timestamps and the manifest's own header.
# A wall-clock timestamp in the manifest silently defeated byte-reproducibility: the manifest
# ships inside the archive, so two builds a second apart produced two different archives while
# the builder advertised the opposite. Pinning it here makes the claim true.
RELEASE_DATE = (2026, 9, 17, 0, 0, 0)

# --------------------------------------------------------------------------- the closure
# Traced by importing the product and scoring the synthetic campaign, then listing every
# repository module left in sys.modules. Layout is preserved exactly: the product's
# `REPO = PRODUCT.parents[1]` and its sys.path inserts must keep resolving.
RUNTIME_MODULES = [
    "code/config.py",
    "code/loader.py",
    "stage4/code/features.py",
    "stage4/code/market.py",
    "stage4/code/s4config.py",
    "stage4/code/s4loader.py",
    "stage4/code/seal.py",
    "stage4/innovation/identity.py",
    "stage4/innovation/sprint_features.py",
    "stage4/innovation/sentinel/sentinel.py",
    "stage4/innovation/sentinel/sentinel_model_v1_1.json",
]

PRODUCT_TREE = [
    "sentinel_desk", "demo", "docs", "tests", "evidence", "presentation", "packaging",
    "dashboard.py", "score_campaign.py", "run_dashboard.sh",
    "requirements.txt", "requirements-dev.txt", "README.md",
]

SKIP_DIR_NAMES = {"__pycache__", ".pytest_cache", ".git", ".venv", "venv", "node_modules"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".DS_Store"}

# --------------------------------------------------------------------------- safety scan
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAIL_DOMAINS = ("example.com", "example.net", "example.org", "anthropic.com")
ABSOLUTE_PATH = re.compile(
    # a REAL leaked path, not the pattern that looks for one: require a concrete user or
    # session segment after the prefix. `/Users/` followed by `|` in a regex literal is not
    # a leaked path, and a scanner that trips on its own vocabulary is a scanner nobody keeps.
    r"/Users/[A-Za-z0-9._-]+/|/sessions/rcw-[a-z0-9]{6,}|/home/[a-z][A-Za-z0-9._-]*/"
    r"|[A-Za-z]:\\\\Users\\\\[A-Za-z0-9._-]+")
SECRETISH = re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|password|token)\s*[:=]\s*['\"][^'\"]{8,}")
TEXT_SUFFIXES = {".py", ".md", ".txt", ".json", ".csv", ".sh", ".cfg", ".toml", ".yml"}


def scan(path: Path, rel: str) -> list[str]:
    """Anything that must not ship. Returns a list of reasons; empty means clean."""
    problems = []
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return problems
    text = path.read_text(errors="replace")
    for m in set(EMAIL.findall(text)):
        if not any(m.lower().endswith(d) for d in ALLOWED_EMAIL_DOMAINS):
            problems.append(f"{rel}: email-shaped value {m!r}")
    if ABSOLUTE_PATH.search(text):
        problems.append(f"{rel}: machine-specific absolute path")
    if SECRETISH.search(text):
        problems.append(f"{rel}: looks like a credential")
    # real C22 account ids are bare integers in an `accountId` column; the synthetic ones all
    # carry the SYNTH prefix. Any data file whose accountId column is not SYNTH- is refused.
    if path.suffix.lower() == ".csv" and "accountId" in text[:2000]:
        head = text.splitlines()
        cols = head[0].split(",") if head else []
        if "accountId" in cols:
            i = cols.index("accountId")
            for line in head[1:50]:
                parts = line.split(",")
                if len(parts) > i and parts[i] and not parts[i].startswith("SYNTH"):
                    problems.append(f"{rel}: non-synthetic accountId {parts[i]!r}")
                    break
    return problems


def copy_tree(src: Path, dst: Path) -> list[Path]:
    copied = []
    for p in sorted(src.rglob("*")):
        if any(part in SKIP_DIR_NAMES for part in p.parts):
            continue
        if p.suffix in SKIP_SUFFIXES or p.name == ".DS_Store":
            continue
        if p.is_dir():
            continue
        target = dst / p.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        copied.append(target)
    return copied


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# Paths that a reviewer is documented to invoke directly and that therefore need an execute
# bit inside the archive. Kept as an explicit set rather than a suffix rule so that adding a
# launcher is a deliberate act and EXECUTABLE_ENTRIES can be asserted against by the smoke
# test.
EXECUTABLE_ENTRIES = {"stage4/sentinel_product/run_dashboard.sh"}


def zip_mode(rel: Path) -> int:
    """0755 for documented shell launchers, 0644 for everything else."""
    return 0o755 if rel.as_posix() in EXECUTABLE_ENTRIES else 0o644


def main() -> int:
    if STAGE.exists():
        shutil.rmtree(STAGE, ignore_errors=True)
    root = STAGE / PKG_NAME
    root.mkdir(parents=True)

    # 1. the runtime closure, at its original relative paths
    for rel in RUNTIME_MODULES:
        src = REPO / rel
        if not src.is_file():
            raise SystemExit(f"MISSING RUNTIME DEPENDENCY: {rel}")
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # 2. the product itself
    prod_dst = root / "stage4" / "sentinel_product"
    prod_dst.mkdir(parents=True, exist_ok=True)
    for item in PRODUCT_TREE:
        src = PRODUCT / item
        if not src.exists():
            raise SystemExit(f"MISSING PRODUCT ITEM: {item}")
        if src.is_dir():
            copied = copy_tree(src, prod_dst / item)
            if item == "packaging":
                # the builder needs the research repository; only the smoke test ships
                for c in copied:
                    if c.name != "package_smoke_test.py":
                        c.unlink()
        else:
            shutil.copy2(src, prod_dst / item)

    # 3. saved aggregate validation evidence -- privacy-safe derivative, clearly labelled
    ev = root / "validation_evidence"
    ev.mkdir(parents=True, exist_ok=True)
    build_evidence_extract(ev)

    # 4. the reviewer-facing files
    (root / "START_HERE.md").write_text(start_here(), encoding="utf-8")

    # 5. refuse to ship anything that should not ship
    problems = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            problems += scan(p, str(p.relative_to(root)))
    if problems:
        print("PACKAGE REFUSED -- these must not ship:")
        for x in problems[:40]:
            print("  ", x)
        return 1

    # 6. inventory and manifest
    files = sorted(p for p in root.rglob("*") if p.is_file())
    manifest = build_manifest(root, files)
    (root / "PACKAGE_MANIFEST.md").write_text(manifest, encoding="utf-8")

    # 7. zip, deterministically ordered
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # written via a scratch temp file and moved into place, so a previous archive is
    # overwritten rather than unlinked -- some mounted filesystems refuse deletion
    tmp_zip = Path(tempfile.gettempdir()) / f"{PKG_NAME}.zip"
    if tmp_zip.exists():
        tmp_zip.unlink()
    # Deterministic: fixed entry timestamps and permissions, sorted order. Two builds of
    # the same content produce the same bytes, so the archive's SHA-256 is a real identity
    # rather than a record of when it was zipped.
    #
    # Permissions are fixed but NOT uniform. An earlier build wrote every entry 0644, which
    # made the documented quick-start command `./run_dashboard.sh` fail on a clean extraction
    # with "permission denied" -- the launcher shipped without its execute bit. Shell
    # launchers therefore ship 0755 and everything else 0644. The choice is still a constant
    # of the path, so the archive stays byte-reproducible.
    with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            info = zipfile.ZipInfo(str(p.relative_to(STAGE)), date_time=RELEASE_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (zip_mode(p.relative_to(root)) << 16) | 0o100000
            z.writestr(info, p.read_bytes())
    ZIP_PATH.write_bytes(tmp_zip.read_bytes())
    tmp_zip.unlink()
    size = ZIP_PATH.stat().st_size
    print(f"wrote {ZIP_PATH}")
    print(f"  {len(files)+1} files, {size:,} bytes")
    print(f"  sha256 {sha(ZIP_PATH)}")
    return 0


def build_evidence_extract(ev: Path) -> None:
    """Aggregate validation figures only. No row-level data, no identifiers.

    The originals stay in the research repository; this is an explicitly labelled derivative
    and says so in its own header. It is not byte-identical to any source file.
    """
    src = json.loads((REPO / "stage4/innovation/onelook/onelook_run/ONELOOK_RESULT.json")
                     .read_text())
    s = src["sentinel"]
    fade = json.loads((REPO / "stage4/innovation/onelook/onelook_run/fade/"
                       "Stage4_Holdout_Result.json").read_text())
    out = {
        "_what_this_is": (
            "A PRIVACY-SAFE DERIVATIVE of the immutable Campaigns 67-82 one-look result. "
            "Aggregate figures only: no trade rows, no account ids, no emails, no market "
            "data. It is NOT byte-identical to its source and must not be presented as the "
            "original."),
        "_source_files": {
            "sentinel": "stage4/innovation/onelook/onelook_run/ONELOOK_RESULT.json",
            "fade": "stage4/innovation/onelook/onelook_run/fade/Stage4_Holdout_Result.json",
        },
        "_source_sha256": {
            "ONELOOK_RESULT.json": sha(REPO / "stage4/innovation/onelook/onelook_run/"
                                       "ONELOOK_RESULT.json"),
            "Stage4_Holdout_Result.json": sha(
                REPO / "stage4/innovation/onelook/onelook_run/fade/"
                "Stage4_Holdout_Result.json"),
        },
        "_seal": "One authorised evaluation. The seal is spent; these numbers are fixed.",
        "campaigns": s["scope"]["campaigns"],
        "scope": s["scope"],
        "primary": {
            "sentinel_pr_auc": s["arm_A_sentinel"]["pr_auc"],
            "corrected_hand_score_pr_auc": s["arm_B_hand_score_corrected"]["pr_auc"],
            "base_rate": s["arm_A_sentinel"]["base_rate"],
            "difference": s["uncertainty"]["primary_person_clustered"]["difference"],
            "difference_ci_person_clustered":
                s["uncertainty"]["primary_person_clustered"]["ci"],
            "n_person_clusters": s["uncertainty"]["primary_person_clustered"]["n_clusters"],
            "criterion": s["primary"]["criterion"],
            "result": "PASSED" if s["primary"]["SUCCESS"] else "FAILED",
            "note": ("PR-AUC is the area under the precision-recall curve of a RANKING. An "
                     "uninformative ranking scores about the base rate. It is not accuracy "
                     "and it is not a probability."),
        },
        "band_table": s["band_table"],
        "band_rate_ci_person_clustered": s["uncertainty"]["band_rates_person_clustered"],
        "cohorts": {
            "returning_person": {k: v for k, v in s["cohorts"]["returning_person"].items()
                                 if k != "band_table"},
            "first_appearance": {k: v for k, v in s["cohorts"]["first_appearance"].items()
                                 if k != "band_table"},
            "development_expectation": {"returning": 0.6141, "first_appearance": 0.5493},
            "note": ("The development expectation was recorded BEFORE the seal was opened. "
                     "The ordering replicated. This is supporting evidence, not a causal "
                     "claim and not evidence that personalisation works -- personalisation "
                     "was tested separately and rejected."),
        },
        "lead_time": s["lead_time"],
        "lead_time_note": ("Denominator is BREACHING ACCOUNT-CAMPAIGNS, not trades. Band "
                           "separation above is trade-level discrimination; this is "
                           "account-level warning usefulness. They are different questions."),
        "fade_confirmatory": {
            "rule": fade["candidate"], "n_selected": fade["n_selected"],
            "coverage_all": fade["coverage_all"], "accounts": fade["accounts"],
            "lots": fade["lots"], "effect_per_lot": fade["effect_per_lot"],
            "ci": [fade["ci_low"], fade["ci_high"]], "p_value": fade["p_value"],
            "campaigns_positive": fade["campaigns_positive"],
            "campaign_sign_required": fade["campaign_sign_required"],
            "verdict": fade["verdict"], "meaning": fade["meaning"],
            "note": ("A failure to validate at this design's power. NOT proof that no "
                     "behavioural edge exists. No fade decision is active in this product."),
        },
        "environment_of_record": {"python": src["python"], "pandas": src["pandas"],
                                  "numpy": src["numpy"]},
    }
    (ev / "ONE_LOOK_AGGREGATE_EVIDENCE.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    (ev / "README.md").write_text(
        "# Validation evidence (privacy-safe derivative)\n\n"
        "`ONE_LOOK_AGGREGATE_EVIDENCE.json` carries the aggregate figures from the single "
        "authorised Campaigns 67-82 evaluation.\n\n"
        "It is a **derivative**, not a copy. The originals live in the private research "
        "repository and their SHA-256 values are recorded inside this file so the derivative "
        "can be traced back to them. It contains no trade rows, no account identifiers, no "
        "email addresses and no market data.\n\n"
        "The product reads these numbers and recomputes none of them. The seal is spent.\n",
        encoding="utf-8")


def build_manifest(root: Path, files: list[Path]) -> str:
    ts = datetime(*RELEASE_DATE, tzinfo=timezone.utc).strftime("%Y-%m-%d UTC")
    groups: dict[str, list[Path]] = {}
    for p in files:
        rel = p.relative_to(root)
        top = rel.parts[0] if len(rel.parts) > 1 else "(root)"
        groups.setdefault(top, []).append(p)
    total = sum(p.stat().st_size for p in files)
    lines = [
        f"# Package manifest — {PKG_NAME}", "",
        f"Release {ts}. Every file in this archive with its SHA-256.", "",
        "This header carries the fixed **release** date, not the moment the archive was "
        "zipped. A wall-clock timestamp here would ship inside the archive and make two "
        "builds of identical content differ, which is exactly what the deterministic "
        "builder exists to prevent.", "",
        f"**{len(files) + 1} files, {total:,} bytes uncompressed** "
        "(this manifest is added after the count and excludes itself).", "",
        "The archive is the complete runtime closure: the product plus the nine repository "
        "modules and one model artefact its engine imports, at the relative paths the code "
        "expects. It is not a copy of the research repository.", "",
        "---", "",
    ]
    for g in sorted(groups):
        lines += [f"## {g}", "", "| file | bytes | sha256 |", "|---|---:|---|"]
        for p in sorted(groups[g]):
            lines.append(f"| `{p.relative_to(root).as_posix()}` | {p.stat().st_size:,} | "
                         f"`{sha(p)}` |")
        lines.append("")
    lines += ["---", "", "## Frozen model integrity", "",
              "Verified by `verify_model()` before every scoring run:", "",
              "| what | sha256 |", "|---|---|"]
    art = root / "stage4/innovation/sentinel/sentinel_model_v1_1.json"
    scorer = root / "stage4/innovation/sentinel/sentinel.py"
    a = json.loads(art.read_text())
    lines += [f"| model block | `{a['model_sha256']}` |",
              f"| artefact self-hash | `{a['artifact_sha256']}` |",
              f"| artefact file | `{sha(art)}` |",
              f"| scorer file | `{sha(scorer)}` |", "",
              "These are the values the shipped code checks against. A mismatch raises "
              "before any score is produced.", ""]
    return "\n".join(lines)


def start_here() -> str:
    return """# START HERE — C22 Sentinel

**Behavioural Risk Early Warning and Campaign Intelligence.**
Validated prototype, for shadow evaluation. Product release 1.1.3.

---

## What this is, in four sentences

C22's platform already detects a max-drawdown breach **when it happens**, automatically. The
information Sentinel needs — the trades themselves — exists **while the campaign is running**.
Sentinel ranks accounts by breach risk before a breach occurs, explains what is driving each
score, and afterwards reports honestly whether those warnings actually warned.

It changes nothing. It terminates no account, alters no leverage, changes no routing, and
never decides whether a breach occurred. C22's automatic enforcement remains the only
authority on that.

---

## Run it in three minutes

Requires **Python 3.10.12** (the interpreter the frozen model was validated on).

```bash
cd stage4/sentinel_product
python3.10 -m venv .venv && . .venv/bin/activate     # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt

python demo/run_demo.py        # 1. the whole product on synthetic data, ~20 seconds
./run_dashboard.sh             # 2. the dashboard  (or: python -m streamlit run dashboard.py)
```

`demo/run_demo.py` prints nine numbered sections: a scored campaign, the account queue, alert
transitions, a schema refusal, an altered-model refusal, an identity review flag that provably
moves no score, the two modes side by side, live-mode outcome withholding, and the
prior-appearance cohort rules. Nothing in it touches real data.

The dashboard opens on the same synthetic campaign. Paste these into the sidebar:

| box | value |
|---|---|
| User Trades file | `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` |
| M1 XAUUSD market file | `demo/synthetic_campaign/M1_XAUUSD_synthetic.csv` |
| User Data file | `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 Traders only (1D).csv` |
| Historical User Data | `demo/synthetic_campaign/history` |

Leave **as_of** empty for post-campaign evaluation; set it to `2026-04-06 12:00:00` to see
live shadow mode.

---

## What you are looking at

Seven tabs, two modes, one frozen model.

| tab | question it answers |
|---|---|
| Live Shadow Queue | which accounts are at risk right now, and why |
| Account Risk Journey | how one account's risk developed, and how much warning there was |
| Campaign Evaluation | did the warnings actually warn (post-campaign only) |
| Failure Pathways | what high-risk accounts were doing when risk turned |
| Cohort Comparison | returning versus first-appearance participants |
| Model Health & Evidence | hash verification, guards, and the fixed validation numbers |
| Pilot & Intervention Framework | what a shadow pilot would measure |

---

## Three things to know before reading any score

1. **The score is a RANKING, not a probability.** Bands are quantile-defined. 0.71 does not
   mean a 71% chance of anything.
2. **The target is a realised-equity PROXY** — account equity falling below $4,800 after a
   trade opens — **not** C22's official platform breach event.
3. **ABSTAIN means unknown, not safe.** In validation, abstained rows hit the proxy at 42.2%
   against a 43.1% base rate. An abstention is missing information, never a clean record.
4. **A known live-time market-bar timing limitation.** The frozen market join takes the newest
   bar stamped **strictly earlier** than the trade; it does not enforce
   `t_bar + 1min <= t_trade`. The frozen evaluation and this product may therefore attach the
   final OHLC values of the candle *containing* the trade when the trade occurs after that
   candle's timestamp but before the minute closes. Affected frozen features: `mkt_vol_30m`
   and `mkt_bar_age_min`. Their frozen coefficients are small, but **the effect on the
   validated PR-AUC has not been quantified**. Before operational shadow use, C22 should
   either provide only fully closed candles at each scoring instant, or the integration should
   enforce a completed-candle cutoff — followed by appropriate revalidation. See
   `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md`.

And the honest limit: roughly **30–38% of Red/Critical alerts arrived too late to act on**,
and the median Critical warning was about **six minutes**.

---

## Verify it yourself

```bash
cd stage4/sentinel_product
pip install -r requirements-dev.txt
python -m pytest tests -q                       # 182 tests
python packaging/package_smoke_test.py          # this archive, end to end
```

The release test suite and the package smoke test are different things and are kept apart on
purpose: the first tests the product, the second tests that *this archive* is complete and
runnable on its own.

---

## Where everything is

| path | what |
|---|---|
| `stage4/sentinel_product/` | the product: engine, dashboard, CLI, tests, demo |
| `stage4/sentinel_product/docs/` | model card, data contract, limitations, user and integration guides, pilot plan |
| `stage4/sentinel_product/evidence/` | test results, fresh-environment proof, visual verification, demo transcript |
| `stage4/innovation/sentinel/` | the frozen model artefact and scorer |
| `code/`, `stage4/code/`, `stage4/innovation/` | the nine modules the engine imports |
| `validation_evidence/` | privacy-safe aggregate figures from the one authorised evaluation |
| `presentation/` | a 3–5 minute demo script and a one-page cheat sheet |
| `PACKAGE_MANIFEST.md` | every file with its SHA-256 |

Start with `stage4/sentinel_product/docs/BUSINESS_USER_GUIDE.md` if you want the operator's
view, or `docs/MODEL_CARD.md` if you want the model's.

---

## What is not here, deliberately

No real trader rows, account ids, emails, IP or device identifiers. No proprietary market
data. Every file in this archive is either code, documentation, aggregate validation figures,
or synthetic demonstration data using `SYNTH-` identifiers and RFC 2606 documentation domains.

---

**Status: validated prototype ready for C22 shadow-mode evaluation.** Not production, not
deployed, and no fade strategy is approved for use.
"""


if __name__ == "__main__":
    raise SystemExit(main())
