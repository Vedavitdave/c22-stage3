# Verification record — Stage 4 final submission

Every check below **actually ran**. Where an environment prevented a check, that is stated as
a limitation rather than recorded as a pass.

Recorded 17 September 2026, after the final corrective pass applied on top of commit
`e7f8459` (market-bar timing disclosure, alert-workload withdrawal, PR-AUC wording and page
count, packaged launcher permissions).

---

## 0. What the corrective pass changed, and what it deliberately did not

**Changed:** documentation, report text, dashboard copy, the packaging builder, the package
smoke test, and one new test file. **Not changed:** the frozen model artefact, the frozen
scorer, the frozen feature construction in `stage4/code/market.py`, the Campaigns 67–82
one-look result, log and manifest, any threshold, band, coefficient or abstention rule. The
canonical synthetic score digest is still `a8a2741aad055ef3b0ea3eddd9b37e8cf03a707d5ed9b1f3c65f9933bd849f1b`.

The one-look evaluation was **not** rerun and no Campaigns 67–82 file was opened, read, hashed
or counted at any point in this pass.

### The market-bar timing correction, stated precisely

The documentation claimed the product used completed market bars only — that a bar was visible
to a trade at time *t* only when `t_bar + 1min <= t`, and that the in-progress minute was never
used. **The frozen code does not do that.** `market.attach` calls
`merge_asof(direction="backward", allow_exact_matches=False)`, which returns the newest bar
whose timestamp is **strictly earlier** than the trade. A bar stamped 10:31 covers
10:31:00–10:31:59 and closes at 10:32:00, so a trade opening at 10:31:20 is joined to the
10:31 bar — the candle containing it.

The claim has been removed everywhere and replaced with the disclosure:

* the frozen evaluation and the product **may attach the final OHLC values of the candle
  containing the trade**, when the trade occurs after that candle's timestamp but before the
  minute closes;
* the affected frozen features are **`mkt_vol_30m`** and **`mkt_bar_age_min`**;
* their frozen coefficients are small (+0.0034 and −0.0026 against +0.5030 on
  `drawdown_used_frac`), but **the effect on the validated PR-AUC has not been quantified**;
* before operational shadow use, C22 should either provide only **fully closed candles** at
  each scoring instant, or the integration should enforce a **completed-candle cutoff**,
  followed by appropriate revalidation.

This is recorded as a **known live-time timing limitation**. It is **not** a statement that the
saved one-look result is invalid, and it is **not** a claim that the effect is immaterial.

`stage4/code/market.py` was **not** edited. Its own docstring states the stricter rule and is
inaccurate about the code's behaviour; it is frozen, so the inaccuracy is disclosed rather than
patched, and `tests/test_market_bar_timing.py` pins its SHA-256
(`b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089`) so a silent edit fails.

Files corrected: `report_source/report.md`, `docs/MODEL_CARD.md`, `docs/ARCHITECTURE.md`,
`docs/INPUT_DATA_CONTRACT.md`, `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md`,
`docs/TECHNICAL_INTEGRATION_GUIDE.md`, `docs/C22_Sentinel_Shadow_Pilot.md`, `dashboard.py`,
`sentinel_desk/engine.py` (the displayed evidence caveats), `presentation/DEMO_SCRIPT.md`,
`qa/DEMO_SCRIPT.md`, and the generated `START_HERE.md`.

### The alert-workload correction

`band_table["Critical"]["alerts"] = 4,457` counts **Critical trade rows**. 4,457 / 16 = 278.6
**Critical trade-row assignments per campaign** — not deduplicated alert transitions, not
unique Critical accounts, not review cases. "278 Critical alerts per campaign" as review
workload, and every judgement about whether that volume is manageable, are withdrawn.
"Critical 0.44, Red 0.87 false alerts per breach caught" is `(1 − rate) / rate` over trade
rows; it no longer appears as an operational alert cost in the report and survives in the
evidence ledger only, relabelled as the descriptive trade-row band ratio it is. **The actual
unique transition-alert volume per campaign was not preserved as a locked aggregate metric and
must be measured during the shadow pilot.** The queue's deduplication to one current row per
account remains a tested software feature, not a validated historical workload number.

### The PR-AUC sentence

"0.17 of the distance from an uninformative ranking to a perfect one" conflated an absolute gap
with a normalised one — the absolute difference is 0.6039 − 0.4308 = 0.173, while the
normalised fraction would be 0.304. The report now states only **an absolute PR-AUC improvement
of 0.173 above the 0.431 base rate**, and the normalised fraction is not promoted anywhere.

### The packaged launcher

`build_package.py` wrote every ZIP entry `0644`, so `./run_dashboard.sh` — the documented
quick-start command — was non-executable on a clean extraction. Shell launchers now ship
`0755`, everything else `0644`, chosen by path so the archive stays byte-reproducible.

---

## 1. The shipped archive, verified from a clean extraction

The ZIP was extracted into `/tmp` — **outside the repository, with no Git and no access to the
original checkout** — and a virtual environment was created from the archive's own
`requirements.txt` and `requirements-dev.txt`.

| | |
|---|---|
| report SHA-256 | `4e41e51e2b06f388434467fd14972795e7e657d0ad1aebf6e5d8fe87c0f4d6ec` (2,062,278 bytes) |
| archive SHA-256 | `58aae774a9b8e43f43d830731cdecc3bb7782506c1aedf5aab8546a91b7783ee` (268,584 bytes) |
| Python | 3.10.12 |
| packages | pandas 2.3.3, numpy 2.2.6, scikit-learn 1.7.2, scipy 1.15.3, openpyxl 3.1.5, streamlit 1.64.0, plotly 7.1.0, pytest 9.1.1 |

### Package smoke test — **17 of 17 passed**

Run from the extracted archive by `packaging/package_smoke_test.py`:

| check | result |
|---|---|
| the runtime closure is complete — nothing imports from outside the archive | PASS |
| no absolute path from the build machine survives in any shipped file | PASS |
| no `.git`, environment or cache directory was shipped | PASS — 66 shipped files, none a cache or VCS artefact |
| the frozen model and scorer verify against their pinned hashes | PASS — model `07682fe5…`, scorer `3696b1c2…` |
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
| **the documented quick-start launcher is executable on a clean extraction** | PASS — `-rwxr-xr-x`, shebang `/usr/bin/env bash`, `bash -n` clean |
| **the launcher actually starts the dashboard, then stops cleanly** | PASS — served on an ephemeral loopback port, terminated cleanly |
| the package manifest matches the files on disk | PASS — 66 files verified against their recorded SHA-256 |

The two new checks are the fix for the `0644` defect, asserted rather than assumed: the first
reads the mode of `run_dashboard.sh` as a reviewer's `unzip` leaves it, the second runs the
documented command, waits for Streamlit to accept a TCP connection, and then sends SIGTERM to
the process group and waits for exit. The launcher is run under a throwaway `HOME` carrying an
empty Streamlit credentials file, because `--server.headless false` on a machine that has never
run Streamlit opens an interactive email prompt that an unattended check cannot answer. That is
a property of Streamlit's first run, not of the archive, and the launcher was left exactly as
documented.

### Release test suite, run inside the extracted archive — **182 passed, 0 failed**

| suite | collected | passed |
|---|---|---:|
| `tests/test_sentinel_product.py` | 67 | 67 |
| `tests/test_dashboard_tabs.py` | 38 | 38 |
| `tests/test_live_mode_contract.py` | 26 | 26 |
| `tests/test_cohort_identity.py` | 29 | 29 |
| `tests/test_charts_compat.py` | 8 | 8 |
| **`tests/test_market_bar_timing.py`** | **14** | **14** |

The new file is the regression test the corrective pass required. Five tests demonstrate what
the frozen join actually does — a trade at 10:31:20 joins the 10:31 bar; offsets of +1s, +30s
and +59s all join the containing candle; a trade exactly on a bar stamp falls back to the
previous bar; `mkt_vol_30m` takes the containing candle's value; and the two affected features
are exactly the two Sentinel consumes. Five assert that each reviewer-facing document states
the real rule, names both affected features, says the PR-AUC effect is unquantified and states
the remediation. One scans every report, doc, presentation and package document for the
unsupported completed-candle phrasings and fails on any survivor. One pins the frozen module's
SHA-256 and the presence of its original rule text, so the inaccurate docstring is provably
disclosed rather than quietly edited.

On the repository (not the archive), in the same fresh 3.10.12 environment:
**452 passed, 27 skipped, 0 failed** out of 479 collected — the product's 182, Stage 3 locked
29/45, Stage 4 locked 206/217, and the directional fade sprint 35/35.

### Fresh-environment proof — **12 of 12 passed**

Regenerated by `evidence/fresh_env_proof.py` running inside the environment it describes: the
API imports and the model verifies, the CLI starts and scores end to end, the demo completes,
the dashboard starts, all seven tabs render in post-campaign mode, all seven in live shadow
mode, no exception in either, the breach-proxy timestamp marker renders and is labelled, a
broken schema fails closed with no partial table, no undeclared package is imported, and the
canonical digest matches on that runtime.

### Dashboard, rendered from the extracted archive in a real browser

Streamlit served the shipped `dashboard.py`; Chromium loaded it and screenshotted every tab.
Re-captured for this pass because the dashboard copy changed.

* **all seven tabs rendered in post-campaign mode** — no exception;
* **all seven tabs rendered in live shadow mode** with a mid-campaign cutoff — no exception;
* the breach-proxy timestamp marker rendered, labelled, on the account journey;
* the complete-history cohort view emitted the validated labels;
* a malformed file produced a visible refusal and no table;
* the new timing caveat renders in the Model Health tab and the revised account-journey
  caption renders in full.

The report's eight dashboard figures were re-cut from these new screenshots with the crop boxes
now recorded in `report_source/make_crops.py`, so a future re-capture cannot silently reframe a
figure. One box was widened (`post_2_account`, 1420 → 1460 px) because the revised caption is
three lines rather than two.

### Archive reproducibility — and a defect found here

The builder writes fixed entry timestamps and per-path permissions, so two builds of identical
content should produce identical bytes. **On re-testing, they did not.** `PACKAGE_MANIFEST.md`
carried a wall-clock generation timestamp and ships *inside* the archive, so two builds seconds
apart differed while the builder advertised the opposite. The previous record's claim that two
consecutive builds matched cannot have held except by coincidence of timing, and is withdrawn.

Fixed: the manifest now carries the fixed release date. Re-verified — two consecutive builds
two seconds apart both produced
`58aae774a9b8e43f43d830731cdecc3bb7782506c1aedf5aab8546a91b7783ee`.

### Nothing that should not ship

A scan of every text file in the extracted archive found no email outside RFC 2606
documentation domains, no `D#`-style real account identifier, no non-`SYNTH-` `accountId` in
any CSV, no credential-shaped assignment, and no machine-specific absolute path. The archive
carries aggregate validation figures as an explicitly labelled privacy-safe derivative, never
the raw research evidence.

---

## 2. The PDF, inspected page by page

* **23 pages**, actual rendered breakdown: **cover — page 1; main body, sections A–H — pages
  2–21; appendix — pages 22–23.** SHA-256
  `4e41e51e2b06f388434467fd14972795e7e657d0ad1aebf6e5d8fe87c0f4d6ec`, 2,062,278 bytes.
* The previous record stated "21 pages: cover, 18 main pages (sections A–H), 3 appendix pages",
  which does not add up — 1 + 18 + 3 = 22 against a 21-page file. That breakdown was wrong and
  is replaced above with the breakdown read off the rendered file, page by page.
* Every page rasterised and inspected. No clipped text, no broken table, no missing glyph, no
  overflowing figure, no placeholder.
* Automated scan for `TODO`, `TBD`, `XXX`, `lorem`, `placeholder`, `[AFTER RUN]`, `FIXME` —
  none present.
* Automated scan for the withdrawn claims — "278 Critical alerts", "0.44 false alerts",
  "distance from an uninformative", "completed market bars only", "in-progress minute is
  never", and the stale "168 passed" / "15 of 15" counts — **none present**.
* Automated scan for the required new statements — "strictly earlier", `mkt_vol_30m`,
  `mkt_bar_age_min`, "has not been quantified", "fully closed candles", "completed-candle
  cutoff", "final OHLC values of the candle containing the trade", "not preserved as a locked
  aggregate metric", "must be measured during the shadow pilot", "absolute PR-AUC improvement
  of 0.173 above the 0.431 base rate" — **all present**.
* Page numbers and a running footer render on every page except the cover.

### How the report is built

`report_source/build_report.py`, added in this pass, is now the only thing that joins
`cover.html`, `report.md` and `style.css`: pandoc 3.1.3 (`-f markdown -t html5 --wrap=none`)
for the body, WeasyPrint 70.0 for the PDF. Before this pass the command lived only in shell
history. Verified to reproduce the previous `report.html` exactly, with the corrective edits as
the only diff.

The PDF itself is **not** byte-reproducible — WeasyPrint embeds a creation timestamp — and that
is stated here rather than claimed otherwise.

---

## 3. Frozen evidence, before and after

Recorded before the first edit of this pass and again after the last:

| file | SHA-256 | changed? |
|---|---|---|
| `sentinel_model_v1_1.json` | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` | no |
| `sentinel.py` | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` | no |
| `ONELOOK_RESULT.json` | `55d67573b67bbc6b70c6ae24672ffacb45aa28e59c75912642422463318f2432` | no |
| `ONELOOK_LOG.txt` | `e9196f2baf2f171765e889cada9c1ddb88e7a333034b32a91c9f9e72ab4ab11b` | no |
| `RESULT_MANIFEST.md` | `6f63763503fb98d817fe4195146495152999d59deb8dc6fae5339368642a5159` | no |
| `stage4/code/market.py` | `b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089` | no |

No campaign 67–82 file was opened, read, hashed or counted during this pass. Every product
check used synthetic data.

---

## 4. Defects found and fixed in this corrective pass

Listed because a verification record that finds nothing is usually a verification record that
did not look. The four the brief named, plus three found while fixing them.

1. **Documentation asserted a completed-candle rule the frozen code does not implement.**
   Corrected as §0 describes, with a 14-test regression file.
2. **Trade-row counts were reported as desk alert workload.** Withdrawn as §0 describes.
3. **A normalised PR-AUC fraction was stated as an absolute one.** Corrected to the absolute
   form.
4. **Every ZIP entry shipped `0644`, so the documented `./run_dashboard.sh` was not
   executable.** Fixed to `0755` for shell launchers, with two new smoke-test checks including
   an actual launch and clean termination.
5. **The archive was not byte-reproducible.** Found while re-testing (4) — a wall-clock
   timestamp inside `PACKAGE_MANIFEST.md`. Fixed and re-verified.
6. **The previous record's page breakdown was arithmetically impossible.** 1 + 18 + 3 = 22 was
   recorded against a 21-page file. Replaced with the breakdown read off the rendered PDF.
7. **The report build command was not committed anywhere.** `build_report.py` and
   `make_crops.py` now hold it, so the report and its figures can be rebuilt by someone who was
   not there.

---

## 5. Limitations of this verification, stated plainly

* **The market-bar timing effect is unquantified.** Its size on the validated PR-AUC is
  unknown, and quantifying it would mean rescoring the spent holdout. Nothing here should be
  read as evidence that the effect is small; the frozen coefficients are small, which is not
  the same thing.
* **The dashboard was verified headlessly and by screenshot, not by a human clicking it.**
  Every tab was rendered in a real browser from the shipped archive and inspected as an image;
  no interactive session was driven end to end.
* **The screenshots and browser checks ran on Linux/Chromium.** The product has not been run on
  macOS or Windows, and no cross-platform check was performed. The launcher's execute bit is
  meaningful on POSIX systems; on Windows it is inert and the documented
  `python -m streamlit run dashboard.py` fallback applies.
* **Python 3.10.12 only.** The pinned runtime was verified; no other interpreter version was
  tested, and the product deliberately pins the one the frozen model was validated on.
* **The report PDF was inspected as rasterised pages**, which catches layout and text defects
  but not, for example, PDF accessibility tagging. The PDF is not byte-reproducible.
* **No real C22 campaign was scored** at any point in this pass. Everything the product was
  asked to do here, it did on synthetic data.
