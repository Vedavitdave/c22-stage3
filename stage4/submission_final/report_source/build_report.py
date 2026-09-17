#!/usr/bin/env python3
"""Rebuild report.html and the submission PDF from report.md.

The report has three pieces and this script is the only thing that joins them:

  cover.html   the hand-written cover block -- title, cover card, page break. It is HTML
               rather than Markdown because it is a designed page, not prose.
  report.md    everything else, and the single source of truth for the report's text.
  style.css    print stylesheet, including the @page rules that produce the running footer
               and the "n / total" page numbers.

    python build_report.py            # report.html + the PDF
    python build_report.py --html     # report.html only

Requires pandoc and WeasyPrint. Both versions are printed and belong in the verification
record, because a different pandoc wraps differently and a different WeasyPrint paginates
differently.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_PDF = HERE.parent / "C22_Stage4_Final_Report_Vedavit_Dave.pdf"
TAIL = "\n</body></html>\n"


def build_html() -> Path:
    body = subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "html5", "--wrap=none", str(HERE / "report.md")],
        capture_output=True, text=True, check=True).stdout
    html = (HERE / "cover.html").read_text() + body + TAIL
    out = HERE / "report.html"
    out.write_text(html, encoding="utf-8")
    return out


def build_pdf(html: Path) -> Path:
    from weasyprint import HTML
    HTML(filename=str(html), base_url=str(HERE)).write_pdf(str(OUT_PDF))
    return OUT_PDF


def main(argv: list[str]) -> int:
    pv = subprocess.run(["pandoc", "--version"], capture_output=True, text=True).stdout
    print(pv.splitlines()[0])
    html = build_html()
    print(f"wrote {html.name}  {html.stat().st_size:,} bytes  "
          f"sha256 {hashlib.sha256(html.read_bytes()).hexdigest()}")
    if "--html" in argv:
        return 0
    import weasyprint
    print(f"weasyprint {weasyprint.__version__}")
    pdf = build_pdf(html)
    print(f"wrote {pdf}  {pdf.stat().st_size:,} bytes  "
          f"sha256 {hashlib.sha256(pdf.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
