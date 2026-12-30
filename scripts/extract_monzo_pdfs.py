"""Extract Monzo PDF statements and add one worksheet per monthly period.

Usage: python scripts/extract_monzo_pdfs.py [pdf_dir] [xlsx_path]

Monzo wraps descriptions above/below the amount line (and sometimes across a
page break), so lines are grouped into blocks separated by large vertical gaps;
each block holds exactly one dated amount line.
"""
import calendar
import re
import sys
from copy import copy
from datetime import datetime
from pathlib import Path

import openpyxl
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/extract/banks/bank_statements"
XLSX = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data/extract/excel/monzo_excel/monzo_statements.xlsx"

DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
AMT_RE = re.compile(r"^-?\d{1,3}(,\d{3})*\.\d{2}$")
PERIOD_RE = re.compile(r"(\d{2}/\d{2}/\d{4}) - (\d{2}/\d{2}/\d{4})")
BLOCK_GAP = 20  # pt; within-transaction line spacing is <= ~16pt, between is ~28pt
COLS = ["Date", "Description", "(GBP) Amount", "(GBP) Balance", "Source PDF"]


def group_lines(words, tol=2.0):
    lines = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0]["top"] - w["top"]) <= tol:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(l, key=lambda w: w["x0"]) for l in lines]


def parse_pdf(path):
    rows, pending = [], []  # pending: description text carried across a page break
    with pdfplumber.open(path) as pdf:
        m = PERIOD_RE.search(pdf.pages[0].extract_text() or "")
        if not m:
            raise ValueError("statement period not found")
        start, end = (datetime.strptime(d, "%d/%m/%Y") for d in m.groups())
        amt_x = None
        for page in pdf.pages:
            lines = group_lines(page.extract_words())
            hdr = next((i for i, l in enumerate(lines)
                        if [w["text"] for w in l][:2] == ["Date", "Description"]), None)
            if hdr is not None:
                amt_x = next(w for w in lines[hdr] if w["text"] == "(GBP)")["x0"] - 10
                body = lines[hdr + 1:]
            elif amt_x is None:
                continue
            else:
                body = lines
            # keep only table lines: dated lines or description-column lines
            tbl = []
            for l in body:
                txt = " ".join(w["text"] for w in l)
                if txt.startswith("Monzo Bank Limited") or txt.startswith("Important information"):
                    break
                tbl.append(l)
            blocks, prev_top = [], None
            for l in tbl:
                if prev_top is None or l[0]["top"] - prev_top > BLOCK_GAP:
                    blocks.append([])
                blocks[-1].append(l)
                prev_top = l[0]["top"]
            for bi, block in enumerate(blocks):
                anchor, desc = None, list(pending) if bi == 0 else []
                if bi == 0:
                    pending = []
                for l in block:
                    if DATE_RE.match(l[0]["text"]):
                        amts = [w for w in l if w["x0"] >= amt_x and AMT_RE.match(w["text"])]
                        if len(amts) != 2:
                            raise ValueError(f"p{page.page_number}: bad amount line {[w['text'] for w in l]}")
                        anchor = (datetime.strptime(l[0]["text"], "%d/%m/%Y"),
                                  float(amts[0]["text"].replace(",", "")),
                                  float(amts[1]["text"].replace(",", "")))
                        desc += [w["text"] for w in l[1:] if w["x0"] < amt_x]
                    else:
                        desc += [w["text"] for w in l]
                if anchor is None:
                    if bi != len(blocks) - 1:
                        raise ValueError(f"p{page.page_number}: block without date line: {desc}")
                    pending = desc  # continues on next page
                else:
                    rows.append({"Date": anchor[0], "Description": " ".join(desc),
                                 "(GBP) Amount": anchor[1], "(GBP) Balance": anchor[2],
                                 "Source PDF": path.name})
    if pending:
        raise ValueError(f"dangling description at end: {pending}")
    return start, end, rows


def validate(rows):
    """PDF is newest-first: balance[i] == balance[i+1] + amount[i]."""
    return [f"balance mismatch at {a['Date']:%d/%m} {a['Description'][:30]}"
            for a, b in zip(rows, rows[1:])
            if round(b["(GBP) Balance"] + a["(GBP) Amount"] - a["(GBP) Balance"], 2) != 0]


def main():
    pdfs = sorted(p for p in PDF_DIR.glob("*.pdf") if "monzo" in p.name.lower())
    wb = openpyxl.load_workbook(XLSX)
    template = wb[wb.sheetnames[-1]]
    created, total, errors, parsed = [], 0, [], []
    for pdf in pdfs:
        try:
            start, end, rows = parse_pdf(pdf)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{pdf.name}: {e}")
            continue
        parsed.append(pdf.name)
        errors += [f"{pdf.name}: {e}" for e in validate(rows)]
        # one sheet per calendar month within the statement period
        for ym in sorted({(r["Date"].year, r["Date"].month) for r in rows}):
            mrows = sorted((r for r in rows if (r["Date"].year, r["Date"].month) == ym),
                           key=lambda r: r["Date"])  # stable: keeps PDF order within a day
            lo = max(start, datetime(*ym, 1))
            hi = min(end, datetime(*ym, calendar.monthrange(*ym)[1]))
            name = f"{lo:%b %Y} ({lo:%d}-{hi:%d})"
            print(f"{pdf.name}: sheet '{name}', {len(mrows)} transactions")
            if name in wb.sheetnames:
                print("  already exists - skipped")
                continue
            ws = wb.create_sheet(name)
            ws.append(COLS)
            for r in mrows:
                ws.append([r[c] for c in COLS])
            for c in range(1, len(COLS) + 1):
                ws.cell(1, c).font = copy(template.cell(1, c).font)
                for ri in range(2, ws.max_row + 1):
                    ws.cell(ri, c).number_format = template.cell(2, c).number_format
            for k, d in template.column_dimensions.items():
                ws.column_dimensions[k].width = d.width
            ws.freeze_panes = template.freeze_panes
            created.append(name)
            total += len(mrows)
    wb.save(XLSX)
    print("\n=== SUMMARY ===")
    print(f"PDFs processed: {len(parsed)}/{len(pdfs)}")
    print(f"Transactions extracted (new sheets): {total}")
    print(f"Excel file: {XLSX}")
    print(f"Worksheets created: {created}")
    print(f"Errors: {errors or 'none'}")


if __name__ == "__main__":
    main()
