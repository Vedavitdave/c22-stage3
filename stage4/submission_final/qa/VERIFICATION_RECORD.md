# Verification record — Stage 4 final submission

Every check below **actually ran**. Where an environment prevented a check, that is stated as
a limitation rather than recorded as a pass.

Recorded 17 September 2026 against repository commit `5d78764` (the starting point) plus the
packaging work committed alongside this file.

---

## 1. The shipped archive, verified from a clean extraction

The ZIP was extracted into `/tmp` — **outside the repository, with no Git and no access to the
original checkout** — and a fresh virtual environment was created from the archive's own
`requirements.txt` and `requirements-dev.txt`.

| | |
|---|---|
| report SHA-256 | `f3d7d355d069556dc99f5af30830e8b67f47d8cc8f335a55eee5313f8b8146d4` (2,043,047 bytes) |
| archive SHA-256 | `cb9a84f74cba08042194a7ecfcac4465ed2b007cde7f11c07ed57dde5a2739a0` (256,574 bytes) |
| Python | 3.10.12 |
| packages | pandas 2.3.3, numpy 2.2.6, scikit-learn 1.7.2, scipy 1.15.3, openpyxl 3.1.5, streamlit 1.64.0, plotly 7.1.0, pytest 9.1.1 |

### Package smoke test — **15 of 15 passed**

Run from the extracted archive by `packaging/package_smoke_test.py`:

| check | result |
|---|---|
| the runtime closure is complete — nothing imports from outside the archive | PASS |
| no absolute path from the build machine survives in any shipped file | PASS |
| no `.git`, environment or cache directory was shipped | PASS — 65 shipped files, none a cache or VCS artefact |
| the frozen model and scorer verify against their pinned hashes | PASS |
| the Python API scores the synthetic campaign | PASS — 36 trades, 6 accounts |
| the canonical synthetic score digest matches | PASS — `a8a2741a…` |
| the CLI runs and writes its outputs | PASS — exit 0, 5 files |
| the synthetic demo completes | PASS — exit 0 |
| a malformed input refuses, with no partial scores | PASS |
| live mode exposes no future outcome | PASS — breach, equity and lead-time fields withheld, none zeroed |
| incomplete identity history does not borrow the validated cohort labels | PASS — 64 campaigns missing, validated labels withheld; complete window enabled them |
| identity never changes a score | PASS — bit-identical with and without identity |
| no network call is made during product operation | PASS — scored with `socket.connect` disabled |
| no real trader identifier appears in any shipped data file | PASS |
| the package manifest matches the files on disk | PASS — 65 files verified against their recorded SHA-256 |

### Release test suite, run inside the extracted archive — **168 passed, 0 failed**

| suite | collected | passed |
|---|---:|---:|
| `tests/test_sentinel_product.py` | 67 | 67 |
| `tests/test_dashboard_tabs.py` | 38 | 38 |
| `tests/test_live_mode_contract.py` | 26 | 26 |
| `tests/test_cohort_identity.py` | 29 | 29 |
| `tests/test_charts_compat.py` | 8 | 8 |

The release suite and the package smoke test are **different things and were kept apart**: the
first asks whether the product is correct, the second whether *this archive* stands on its own.
No test was weakened to produce a pass.

### Dashboard, rendered from the extracted archive in a real browser

Streamlit served the shipped `dashboard.py`; Chromium loaded it and screenshotted every tab.

* **all seven tabs rendered in post-campaign mode** — no exception;
* **all seven tabs rendered in live shadow mode** with a mid-campaign cutoff — no exception;
* the breach-proxy timestamp marker rendered, labelled, on the account journey;
* the complete-history cohort view emitted the validated labels;
* a malformed file produced a visible refusal and no table.

### Archive reproducibility

The builder writes fixed entry timestamps and permissions, so two builds of identical content
produce identical bytes. Verified: two consecutive builds both produced
`cb9a84f74cba08042194a7ecfcac4465ed2b007cde7f11c07ed57dde5a2739a0`.

---

## 2. The PDF, inspected page by page

* 21 pages: cover, 18 main pages (sections A–H), 3 appendix pages. SHA-256 `f3d7d355d069556dc99f5af30830e8b67f47d8cc8f335a55eee5313f8b8146d4`.
* Every page rasterised at 80 dpi and inspected. No clipped text, no broken table, no missing
  glyph, no overflowing figure, no placeholder.
* Automated scan for `TODO`, `TBD`, `XXX`, `lorem`, `placeholder`, `[AFTER RUN]`, `FIXME` —
  none present.
* All 27 headline figures cross-checked between the report source and the evidence ledger, and
  confirmed present in the extracted PDF text.
* Page numbers and a running footer render on every page except the cover.

### Wording rules, scanned automatically

Forbidden phrasing scan: no accuracy claim about PR-AUC, no probability language for the
score, no Platt attribution to Sentinel, no production/deployed claim, no measured ROI, no
claim that a null proves no edge, no confirmed compliance breach, no active fade
recommendation, no simultaneous-account claim. Required statements all present.

---

## 3. Frozen evidence, before and after

Recorded before the first edit of this task and again after the last:

| file | SHA-256 | changed? |
|---|---|---|
| `sentinel_model_v1_1.json` | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` | no |
| `sentinel.py` | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` | no |
| `ONELOOK_RESULT.json` | `55d67573b67bbc6b70c6ae24672ffacb45aa28e59c75912642422463318f2432` | no |
| `ONELOOK_LOG.txt` | `e9196f2baf2f171765e889cada9c1ddb88e7a333034b32a91c9f9e72ab4ab11b` | no |
| `RESULT_MANIFEST.md` | `6f63763503fb98d817fe4195146495152999d59deb8dc6fae5339368642a5159` | no |

No campaign 67–82 file was opened, read, hashed or counted during this task. Every product
check used synthetic data.

---

## 4. Defects found and fixed during this task

Listed because a verification record that finds nothing is usually a verification record that
did not look.

1. **Dashboard caveat bars were dark-on-dark** in a light browser — the CSS set a dark
   background without a foreground colour, so the most important warnings on screen were
   nearly unreadable. Found by looking at the first screenshot. Fixed.
2. **Band-threshold labels were clipped** on the account-journey chart — the annotations sit
   outside the plotting area and the right margin was 10px. Fixed to 78px.
3. **A release test could not run inside the package.** It read the raw one-look result, which
   is private research evidence and deliberately not shipped. Rewritten to check the product's
   displayed figures against whichever authoritative source is present — the original in the
   repository, the packaged aggregate derivative in the archive — and to skip with a reason if
   neither is. Not a weakening: in both locations it still checks against a file the product
   did not write.
4. **The smoke test's cache check was wrong, not the package.** It scanned the extracted tree
   *after* its own imports had compiled bytecode. Rewritten to ask the manifest what actually
   shipped.
5. **The archive was not byte-reproducible** — zip entry timestamps made every rebuild a
   different hash. Fixed with fixed timestamps and permissions.

---

## 5. Limitations of this verification, stated plainly

* **The dashboard was verified headlessly and by screenshot, not by a human clicking it.**
  Every tab was rendered in a real browser from the shipped archive and inspected as an image;
  no interactive session was driven end to end.
* **The screenshots and browser checks ran on Linux/Chromium.** The product has not been run on
  macOS or Windows, and no cross-platform check was performed.
* **Python 3.10.12 only.** The pinned runtime was verified; no other interpreter version was
  tested, and the product deliberately pins the one the frozen model was validated on.
* **The report PDF was inspected as rasterised pages**, which catches layout and text defects
  but not, for example, PDF accessibility tagging.
* **No real C22 campaign was scored** at any point in this task. Everything the product was
  asked to do here, it did on synthetic data.
