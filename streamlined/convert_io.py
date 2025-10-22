"""Small helper to convert between CSV and XLSX.

Usage examples:
    from streamlined.convert_io import csv_to_xlsx, xlsx_to_csv
    csv_to_xlsx('data/my.csv', 'streamlined/output/my.xlsx')

Also provides a simple CLI when run as a module:
    python -m streamlined.convert_io --csv-to-xlsx data/input.csv streamlined/output/out.xlsx
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import pandas as pd


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def csv_to_xlsx(csv_path: str | Path, xlsx_path: str | Path) -> Path:
    csv_path = Path(csv_path)
    xlsx_path = Path(xlsx_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    df = pd.read_csv(csv_path)
    ensure_parent(xlsx_path)
    df.to_excel(xlsx_path, index=False)
    return xlsx_path


def xlsx_to_csv(xlsx_path: str | Path, csv_path: str | Path) -> Path:
    xlsx_path = Path(xlsx_path)
    csv_path = Path(csv_path)
    if not xlsx_path.exists():
        raise FileNotFoundError(f"XLSX not found: {xlsx_path}")
    df = pd.read_excel(xlsx_path)
    ensure_parent(csv_path)
    df.to_csv(csv_path, index=False)
    return csv_path


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert between CSV and XLSX files")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--csv-to-xlsx", nargs=2, metavar=("CSV", "XLSX"), help="Convert CSV to XLSX")
    group.add_argument("--xlsx-to-csv", nargs=2, metavar=("XLSX", "CSV"), help="Convert XLSX to CSV")
    args = parser.parse_args(argv)

    try:
        if args.csv_to_xlsx:
            src, dst = args.csv_to_xlsx
            csv_to_xlsx(src, dst)
            print(f"Wrote: {dst}")
        elif args.xlsx_to_csv:
            src, dst = args.xlsx_to_csv
            xlsx_to_csv(src, dst)
            print(f"Wrote: {dst}")
    except Exception as exc:
        print(f"Error: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
