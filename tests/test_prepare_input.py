import os
import shutil
from pathlib import Path

import pytest
import sys
import os

# Ensure project root is on sys.path so `streamlined` package can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from streamlined.prepare_input import prepare_input_file


def setup_downloaded_file(tmp_path, name="financials_export_cvna_2025_08_20_100816.xlsx"):
    root = Path(os.getcwd())
    dl = root / "downloaded_files"
    dl.mkdir(exist_ok=True)
    p = dl / name
    p.write_text("dummy")
    return p


def teardown_downloaded_file(path: Path):
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    dl = path.parent
    try:
        dl.rmdir()
    except Exception:
        pass


def test_prepare_input_case_insensitive_copy():
    # Create a dummy downloaded file (lowercase ticker) in repo downloaded_files
    root = Path(os.getcwd())
    dl = root / "downloaded_files"
    dl.mkdir(exist_ok=True)
    test_file = dl / "financials_export_cvna_2025_08_20_100816.xlsx"
    test_file.write_bytes(b"dummy")

    try:
        dest = prepare_input_file("CVNA")
        assert dest is not None
        dest_path = Path(dest)
        assert dest_path.exists()
        # Destination should be in streamlined/input and named CVNA.xlsx
        assert dest_path.parent.name == "input"
        assert dest_path.name.upper() == "CVNA.XLSX"
    finally:
        # cleanup
        if dest and Path(dest).exists():
            Path(dest).unlink()
        if test_file.exists():
            test_file.unlink()
        # remove downloaded_files dir if empty
        try:
            dl.rmdir()
        except Exception:
            pass
