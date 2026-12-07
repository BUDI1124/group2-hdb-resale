"""
Purpose: add the CPI columns and real-price measures to the Group 2 Power BI model (PBIP / TMDL)
Input:   path to group2_hdb_dashboard.SemanticModel (Power BI must be CLOSED)
Output:  Sales.tmdl     - query reads 32 columns, 4 new columns typed and defined
         Measures (2).tmdl - 4 new measures (Median Real PSM, First/Latest 12M, Real Growth %)
A backup of the SemanticModel folder is made first. Safe to re-run: nothing is added twice.

Usage:
    python update_model_cpi.py "<path>\\group2_hdb_dashboard.SemanticModel"
"""
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

NEW_TYPES = ('{"cpi", type number}, {"cpi_carried_forward", type logical}, '
             '{"real_resale_price", type number}, {"real_price_per_sqm", type number}, ')

NEW_COLUMNS = [  # name, TMDL data type
    ("cpi", "double"),
    ("cpi_carried_forward", "boolean"),
    ("real_resale_price", "double"),
    ("real_price_per_sqm", "double"),
]

NEW_MEASURES = [  # name, one-line DAX, format string
    ("Median Real PSM", "MEDIAN ( Sales[real_price_per_sqm] )", r"\$#,0;(\$#,0);\$#,0"),
    ("Median Real PSM First 12M",
     "VAR d0 = CALCULATE ( MIN ( Sales[month_date] ), REMOVEFILTERS () ) "
     "RETURN CALCULATE ( [Median Real PSM], DATESBETWEEN ( 'Date'[Date], d0, EOMONTH ( d0, 11 ) ) )",
     r"\$#,0;(\$#,0);\$#,0"),
    ("Median Real PSM Latest 12M",
     "VAR d1 = CALCULATE ( MAX ( Sales[month_date] ), REMOVEFILTERS () ) "
     "RETURN CALCULATE ( [Median Real PSM], DATESBETWEEN ( 'Date'[Date], EDATE ( d1, -11 ), EOMONTH ( d1, 0 ) ) )",
     r"\$#,0;(\$#,0);\$#,0"),
    ("Real Growth %",
     "DIVIDE ( [Median Real PSM Latest 12M] - [Median Real PSM First 12M], [Median Real PSM First 12M] )",
     "0.0%;-0.0%;0.0%"),
]


def read(path):
    raw = path.read_bytes().decode("utf-8-sig")
    nl = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n"), nl


def write(path, text, nl):
    path.write_text(text.replace("\n", nl), encoding="utf-8", newline="")


def main(model_dir):
    model_dir = Path(model_dir).resolve()
    tables = model_dir / "definition" / "tables"
    sales_f, meas_f = tables / "Sales.tmdl", tables / "Measures (2).tmdl"
    if not sales_f.exists() or not meas_f.exists():
        sys.exit(f"Can't find Sales.tmdl and 'Measures (2).tmdl' under {tables}")

    backup = model_dir.with_name(model_dir.name + "_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    shutil.copytree(model_dir, backup)
    print("Backup:", backup)

    # ---- Sales: query + column definitions
    s, nl = read(sales_f)
    if "Columns=28" in s:
        s = s.replace("Columns=28", "Columns=32")
        print("Sales query: Columns=28 -> 32")
    if '"real_price_per_sqm", type number' not in s:
        anchor = '{"rpi_index", type number}, '
        if anchor not in s:
            sys.exit('Could not find {"rpi_index", type number} in the Sales query - send a screenshot of Sales.tmdl')
        s = s.replace(anchor, anchor + NEW_TYPES, 1)
        print("Sales query: 4 column types added")
    blocks = ""
    for name, dtype in NEW_COLUMNS:
        if f"\tcolumn {name}\n" in s:
            continue
        blocks += (f"\tcolumn {name}\n"
                   f"\t\tdataType: {dtype}\n"
                   f"\t\tlineageTag: {uuid.uuid4()}\n"
                   f"\t\tsummarizeBy: none\n"
                   f"\t\tsourceColumn: {name}\n\n"
                   f"\t\tannotation SummarizationSetBy = Automatic\n\n")
    if blocks:
        i = s.index("\tpartition Sales = m")
        s = s[:i] + blocks + s[i:]
        print("Sales table: column definitions added")
    write(sales_f, s, nl)

    # ---- Measures
    m, nl = read(meas_f)
    added = 0
    for name, dax, fmt in NEW_MEASURES:
        if f"measure '{name}'" in m:
            continue
        m = m.rstrip("\n") + "\n\n" + (f"\tmeasure '{name}' = {dax}\n"
                                      f"\t\tformatString: {fmt}\n"
                                      f"\t\tlineageTag: {uuid.uuid4()}\n")
        added += 1
    if added:
        m += "\n"
    write(meas_f, m, nl)
    print(f"Measures added: {added}")
    print("Done. Open the .pbip, then Home -> Refresh to load the new columns.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
