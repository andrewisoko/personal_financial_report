"""Extract Barclays PDF statements and append new monthly periods to the workbook.

Usage: python scripts/extract_barclays_pdfs.py [pdf_dir] [xlsx_path]
"""
import re
import sys
from copy import copy
from datetime import datetime
from pathlib import Path

import openpyxl
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/extract/banks/bank_statements/barclays"
XLSX = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data/extract/excel/barclays_excel/barclays_statements.xlsx"

MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
AMOUNT_RE = re.compile(r"^\d{1,3}(,\d{3})*\.\d{2}$")
PERIOD_RE = re.compile(r"(\d{1,2}) (\w{3}) - (\d{1,2}) (\w{3}) (\d{4})")


def to_num(s):
    return float(s.replace(",", ""))


def group_lines(words, tol=2.0):
    lines = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0]["top"] - w["top"]) <= tol:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(l, key=lambda w: w["x0"]) for l in lines]


def parse_pdf(path):
    with pdfplumber.open(path) as pdf:
        first_text = pdf.pages[0].extract_text() or ""
        m = PERIOD_RE.search(first_text)
        if not m:
            raise ValueError(f"statement period not found in {path.name}")
        sd, smon, ed, emon, eyear = m.groups()
        end_year = int(eyear)
        start = datetime(end_year - (MONTHS[smon] > MONTHS[emon]), MONTHS[smon], int(sd))
        end = datetime(end_year, MONTHS[emon], int(ed))

        def mkdate(day, mon):
            mo = MONTHS[mon]
            return datetime(end_year - (mo > end.month), mo, int(day))

        rows, cur_date, done = [], None, False
        for page in pdf.pages:
            if done:
                break
            words = page.extract_words()
            lines = group_lines(words)
            # locate header line: "Date Description Money out Money in Balance"
            hdr_idx = next((i for i, l in enumerate(lines)
                            if [w["text"] for w in l][:2] == ["Date", "Description"]), None)
            if hdr_idx is None:
                continue
            hdr = lines[hdr_idx]
            money = [w for w in hdr if w["text"] == "Money"]
            bal = next(w for w in hdr if w["text"] == "Balance")
            out_w = next(w for w in hdr if w["text"] == "out")
            in_w = next(w for w in hdr if w["text"] == "in")
            # right edges of each column (amounts are right-aligned)
            col_edges = {"Money Out": out_w["x1"], "Money In": in_w["x1"], "Balance": bal["x1"]}
            amt_min_x = money[0]["x0"] - 15
            desc_x = next(w for w in hdr if w["text"] == "Description")["x0"] - 5

            for line in lines[hdr_idx + 1:]:
                texts = [w["text"] for w in line]
                if texts and texts[0] in ("Continued",):
                    break
                # date at left margin
                if len(line) >= 2 and line[0]["x1"] < desc_x and line[0]["text"].isdigit() \
                        and line[1]["text"] in MONTHS:
                    cur_date = mkdate(line[0]["text"], line[1]["text"])
                    line = line[2:]
                desc_words = [w["text"] for w in line if w["x0"] < amt_min_x]
                amounts = [w for w in line if w["x0"] >= amt_min_x and AMOUNT_RE.match(w["text"])]
                if not desc_words and not amounts:
                    continue
                desc = " ".join(desc_words)
                if amounts:
                    row = {"Date": cur_date, "Description": desc,
                           "Money Out": None, "Money In": None, "Balance": None}
                    for a in amounts:
                        col = min(col_edges, key=lambda c: abs(col_edges[c] - a["x1"]))
                        row[col] = to_num(a["text"])
                    if desc in ("Start balance", "End balance"):
                        # these carry their value in the balance position
                        val = row["Money Out"] or row["Money In"] or row["Balance"]
                        row.update({"Money Out": None, "Money In": None, "Balance": val})
                    rows.append(row)
                    if desc == "End balance":
                        done = True
                        break
                elif rows and rows[-1]["Description"] not in ("Start balance", "End balance"):
                    rows[-1]["Description"] += " " + desc  # continuation line
    return start, end, rows


def validate(rows):
    errs = []
    bal = rows[0]["Balance"]
    run = bal
    for r in rows[1:]:
        if r["Description"] == "End balance":
            if round(run - r["Balance"], 2) != 0:
                errs.append(f"end balance mismatch: computed {run:.2f} vs {r['Balance']:.2f}")
            break
        run = round(run - (r["Money Out"] or 0) + (r["Money In"] or 0), 2)
        if r["Balance"] is not None and round(run - r["Balance"], 2) != 0:
            errs.append(f"running balance mismatch on {r['Date']:%d %b}: {run:.2f} vs {r['Balance']:.2f}")
            run = r["Balance"]
    return errs


def main():
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    wb = openpyxl.load_workbook(XLSX)
    all_ws = wb["All Transactions"]
    template = wb[[n for n in wb.sheetnames if n != "All Transactions"][-1]]
    cols = ["Date", "Description", "Money Out", "Money In", "Balance"]

    created, total_txn, errors, parsed = [], 0, [], []
    for pdf in pdfs:
        try:
            start, end, rows = parse_pdf(pdf)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{pdf.name}: {e}")
            continue
        parsed.append(pdf.name)
        name = f"{start:%Y-%m} to {end:%Y-%m}"
        errors += [f"{pdf.name}: {e}" for e in validate(rows)]
        n_txn = sum(r["Description"] not in ("Start balance", "End balance") for r in rows)
        print(f"{pdf.name}: period {name}, {n_txn} transactions")
        if name in wb.sheetnames:
            print(f"  sheet '{name}' already exists - skipped")
            continue
        total_txn += n_txn

        ws = wb.create_sheet(name, index=wb.sheetnames.index("All Transactions"))
        ws.append(cols)
        for r in rows:
            ws.append([r[c] for c in cols])
            all_ws.append([name] + [r[c] for c in cols])
        # copy formatting from previous period sheet
        for c_idx in range(1, 6):
            ws.cell(1, c_idx).font = copy(template.cell(1, c_idx).font)
            for r_idx in range(2, ws.max_row + 1):
                ws.cell(r_idx, c_idx).number_format = template.cell(2, c_idx).number_format
        for k, d in template.column_dimensions.items():
            ws.column_dimensions[k].width = d.width
        ws.freeze_panes = template.freeze_panes
        for r_idx in range(all_ws.max_row - len(rows) + 1, all_ws.max_row + 1):
            for c_idx in range(1, 7):
                all_ws.cell(r_idx, c_idx).number_format = all_ws.cell(2, c_idx).number_format
        created.append(name)

    wb.save(XLSX)
    print("\n=== SUMMARY ===")
    print(f"PDFs processed: {len(parsed)}/{len(pdfs)}")
    print(f"Transactions extracted (new sheets): {total_txn}")
    print(f"Excel file: {XLSX}")
    print(f"Worksheets created: {created}")
    print(f"Errors: {errors or 'none'}")


if __name__ == "__main__":
    main()
