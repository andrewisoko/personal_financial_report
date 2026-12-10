"""Extract Monzo PDF statements and append new monthly periods to the workbook.

Usage: python scripts/extract_monzo_pdfs.py [pdf_dir] [xlsx_path]

Monzo rows wrap the description above and below the date/amount line, so text
lines are clustered into rows by vertical gap (rows are ~29pt apart, wrapped
lines within ~16pt). Each cluster must contain exactly one date line. Rows are
validated against the running balance and the statement's summary totals.
"""
import re
import sys
from copy import copy
from datetime import datetime
from pathlib import Path

import openpyxl
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/extract/banks/bank_statements/monzo"
XLSX = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data/extract/excel/monzo_excel/monzo_statements.xlsx"

HEADER = ["Date", "Description", "(GBP) Amount", "(GBP) Balance", "Source PDF"]
DATE_X_MAX = 100          # date column starts at x~70; descriptions at x~153
ROW_GAP = 22.0            # top-to-top gap that starts a new row
DATE_LINE_RE = re.compile(r"^(\d{2}/\d{2}/\d{4})\s+(?:(.*?)\s+)?(-?[\d,]+\.\d{2})\s+(-?[\d,]+\.\d{2})$")
PERIOD_RE = re.compile(r"(\d{2}/\d{2}/\d{4}) - (\d{2}/\d{2}/\d{4})")
MONEY = r"-?\D?([\d,]+\.\d{2})"


def num(s):
    return float(s.replace(",", ""))


def parse_pdf(path):
    with pdfplumber.open(path) as pdf:
        first = pdf.pages[0].extract_text() or ""
        m = PERIOD_RE.search(first)
        if not m:
            raise ValueError("statement period not found")
        start, end = (datetime.strptime(x, "%d/%m/%Y") for x in m.groups())
        outgoings = re.search(r"(-?)\S?([\d,]+\.\d{2})\s*\nTotal outgoings", first)
        deposits = re.search(r"\+\S?([\d,]+\.\d{2})\s*\n[^\n]*\nTotal deposits", first) or \
            re.search(r"\+\S?([\d,]+\.\d{2})\s*\nTotal deposits", first)
        closing = re.search(r"\S?([\d,]+\.\d{2})\s*\nPersonal Account balance", first)

        rows, in_table = [], False
        for pg in pdf.pages:
            lines = pg.extract_text_lines()
            if not in_table:
                idx = next((i for i, l in enumerate(lines) if l["text"].startswith("Date Description")), None)
                if idx is None:
                    continue
                in_table, lines = True, lines[idx + 1:]
            # stop at footer / end of table
            cut = next((i for i, l in enumerate(lines) if l["text"].startswith("Monzo Bank Limited")), None)
            ended = cut is not None
            lines = lines[:cut] if ended else lines

            clusters = []
            for l in lines:
                if clusters and l["top"] - clusters[-1][-1]["top"] < ROW_GAP:
                    clusters[-1].append(l)
                else:
                    clusters.append([l])
            for ci, c in enumerate(clusters):
                dated = [l for l in c if l["x0"] < DATE_X_MAX]
                if not dated and ci == 0 and rows:
                    # description tail of the previous page's last row
                    rows[-1][1] = re.sub(r"\s+", " ", rows[-1][1] + " " + " ".join(l["text"] for l in c))
                    continue
                if len(dated) != 1:
                    raise ValueError(f"page {pg.page_number}: cluster with {len(dated)} date lines: "
                                     f"{[l['text'] for l in c]}")
                dm = DATE_LINE_RE.match(dated[0]["text"])
                if not dm:
                    raise ValueError(f"page {pg.page_number}: unparsable row {dated[0]['text']!r}")
                d, inline, amt, bal = dm.groups()
                parts = []
                for l in c:
                    parts.append(inline if l is dated[0] else l["text"])
                desc = " ".join(p for p in parts if p).strip()
                rows.append([datetime.strptime(d, "%d/%m/%Y"), re.sub(r"\s+", " ", desc),
                             num(amt), num(bal), path.name])
            if ended:
                break

    summary = {
        "outgoings": -num(outgoings.group(2)) if outgoings else None,
        "deposits": num(deposits.group(1)) if deposits else None,
        "closing": num(closing.group(1)) if closing else None,
    }
    return start, end, rows, summary


def validate(rows, summary):
    """rows are in PDF order (newest first)."""
    errs = []
    for newer, older in zip(rows, rows[1:]):
        if abs(older[3] + newer[2] - newer[3]) > 0.005:
            errs.append(f"balance break at {newer[0]:%d/%m} {newer[1]!r}: {older[3]} + {newer[2]} != {newer[3]}")
    out = round(sum(r[2] for r in rows if r[2] < 0), 2)
    inc = round(sum(r[2] for r in rows if r[2] > 0), 2)
    if summary["outgoings"] is not None and abs(out - summary["outgoings"]) > 0.005:
        errs.append(f"outgoings {out} != statement {summary['outgoings']}")
    if summary["deposits"] is not None and abs(inc - summary["deposits"]) > 0.005:
        errs.append(f"deposits {inc} != statement {summary['deposits']}")
    if summary["closing"] is not None and rows and abs(rows[0][3] - summary["closing"]) > 0.005:
        errs.append(f"closing balance {rows[0][3]} != statement {summary['closing']}")
    return errs, out, inc


def main():
    wb = openpyxl.load_workbook(XLSX)
    template = wb.worksheets[-1]
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    created, total_txn, errors = [], 0, []
    for p in pdfs:
        try:
            start, end, rows, summary = parse_pdf(p)
        except Exception as e:
            errors.append(f"{p.name}: {e}")
            print(f"ERROR {p.name}: {e}")
            continue
        errs, out, inc = validate(rows, summary)
        print(f"{p.name}: {len(rows)} txns, out {out}, in {inc}, summary {summary}")
        if errs:
            errors += [f"{p.name}: {e}" for e in errs]
            print("  VALIDATION FAILED:\n   " + "\n   ".join(errs))
            continue
        name = f"{start:%b %Y} ({start:%d}-{end:%d})"
        if name in wb.sheetnames:
            print(f"  sheet '{name}' already exists - skipped")
            continue
        # match existing convention: ascending by date, PDF order kept within a day
        rows = sorted(rows, key=lambda r: r[0])
        ws = wb.create_sheet(name)
        ws.append(HEADER)
        for r in rows:
            ws.append(r)
        for col, tcell in enumerate(template[1], 1):
            ws.cell(1, col)._style = copy(tcell._style)
        for r in range(2, ws.max_row + 1):
            for col in range(1, 6):
                ws.cell(r, col)._style = copy(template.cell(2, col)._style)
        for k, d in template.column_dimensions.items():
            ws.column_dimensions[k].width = d.width
        ws.freeze_panes = template.freeze_panes
        created.append(name)
        total_txn += len(rows)
    wb.save(XLSX)
    print(f"\nPDFs processed: {len(pdfs)}")
    print(f"Transactions extracted (new sheets): {total_txn}")
    print(f"Excel: {XLSX}")
    print(f"Worksheets created: {created}")
    print(f"Errors: {errors or 'none'}")


if __name__ == "__main__":
    main()
