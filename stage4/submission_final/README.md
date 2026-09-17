# Stage 4 final submission — C22 Sentinel

**Deadline 18 September 2026. Stage 4 is the final stage; Stage 5 was removed by C22's
September amendment.** The programme requires exactly two graded deliverables: one written
report and one strategy framework or prototype.

## The two files to submit

| file | what it is |
|---|---|
| **`C22_Stage4_Final_Report_Vedavit_Dave.pdf`** | the written report — 21 pages: cover, sections A–H, appendix |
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

The report renders from `report_source/` with pandoc and WeasyPrint; the figures come from
`make_figures.py` and `make_workflow_figure.py`, and the dashboard screenshots from
`capture_screenshots.py` driving a real browser against the shipped package.

## What is deliberately not here

No real trader rows, account identifiers, emails, IP or device identifiers, and no proprietary
market data. The prototype ships aggregate validation figures as an explicitly labelled
privacy-safe derivative, never the raw research evidence.
