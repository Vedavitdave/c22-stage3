# Stage 4 final submission — C22 Sentinel

**Deadline 18 September 2026. Stage 4 is the final stage; Stage 5 was removed by C22's
September amendment.** The programme requires exactly two graded deliverables: one written
report and one strategy framework or prototype.

## The two files to submit

| file | what it is |
|---|---|
| **`C22_Stage4_Final_Report_Vedavit_Dave.pdf`** | the written report — 23 pages: cover (1), sections A–H (2–21), appendix (22–23) |
| **`C22_Sentinel_Prototype_Vedavit_Dave.zip`** | the runnable prototype — complete runtime closure, `START_HERE.md` at the root |

Nothing else in this directory is for submission.

## Everything else here

| path | what |
|---|---|
| `report_source/` | the report's editable source: `report.md`, the HTML and CSS it renders through, the figure scripts and the screenshot capture script, plus every image |
| `qa/EVIDENCE_LEDGER.md` | every headline claim traced to its saved source, with its definition, denominator and evidence class |
| `qa/VERIFICATION_RECORD.md` | what was checked, what passed, what was fixed, and what this verification does **not** cover |

## Rebuilding either deliverable

```bash
cd stage4/sentinel_product
python packaging/build_package.py          # rebuilds the ZIP, byte-identically
```

```bash
cd stage4/submission_final/report_source
python build_report.py                     # report.html + the PDF, from report.md
```

`build_report.py` joins `cover.html` (the designed cover page), `report.md` (the single source
of truth for the text) and `style.css` with pandoc, then renders the PDF with WeasyPrint; it
prints both tool versions. The figures come from `make_figures.py` and
`make_workflow_figure.py`; the dashboard screenshots from `capture_screenshots.py`, driving a
real browser against the extracted package, with `make_crops.py` holding the crop boxes so a
re-capture cannot silently reframe a figure.

## What is deliberately not here

No real trader rows, account identifiers, emails, IP or device identifiers, and no proprietary
market data. The prototype ships aggregate validation figures as an explicitly labelled
privacy-safe derivative, never the raw research evidence.
