"""
SQLite / S3DB Industrial Telemetry to Excel Converter.

Reads all tables from a SQLite-compatible archive (.s3db / .sqlite) and exports
each table into its own worksheet inside an Excel (.xlsx) workbook.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd


def sanitize_sheet_name(name: str) -> str:
    """Ensure worksheet names comply with Excel's 31-character and character rules."""
    invalid_chars = r"[]:*?/\\"
    cleaned = "".join(ch for ch in name if ch not in invalid_chars)
    return cleaned[:31] or "Sheet"


def s3db_to_excel(s3db_path: str | Path, excel_path: str | Path) -> None:
    """Convert all tables in a SQLite/S3DB database into a multi-sheet Excel file."""
    s3db_file = Path(s3db_path)
    if not s3db_file.exists():
        raise FileNotFoundError(f"Database file not found: {s3db_file}")

    with sqlite3.connect(s3db_file) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        if not tables:
            raise ValueError(f"No tables found in database: {s3db_file}")

        with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
            for table_name in tables:
                df = pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn)
                sheet_name = sanitize_sheet_name(table_name)
                df.to_excel(writer, sheet_name=sheet_name, index=False)

    print(f"Converted '{s3db_file}' ({len(tables)} table(s)) -> '{excel_path}'")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert an .s3db / SQLite telemetry archive to an Excel workbook."
    )
    parser.add_argument("input_db", help="Path to the input .s3db or .sqlite file")
    parser.add_argument("output_xlsx", help="Path to the output .xlsx file")
    args = parser.parse_args()

    s3db_to_excel(args.input_db, args.output_xlsx)


if __name__ == "__main__":
    main()
