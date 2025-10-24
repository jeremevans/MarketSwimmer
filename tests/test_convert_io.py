import sys
from pathlib import Path
import pandas as pd

# Ensure the repository root is on sys.path so tests can import local package
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_csv_to_xlsx_and_back(tmp_path: Path):
    src_csv = tmp_path / "sample.csv"
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    df.to_csv(src_csv, index=False)

    import importlib

    mod = importlib.import_module("streamlined.convert_io")

    out_xlsx = tmp_path / "out.xlsx"
    out_csv = tmp_path / "out_back.csv"

    # Convert csv -> xlsx
    out_path = mod.csv_to_xlsx(src_csv, out_xlsx)
    assert out_path.exists()

    # Convert xlsx -> csv
    back_path = mod.xlsx_to_csv(out_xlsx, out_csv)
    assert back_path.exists()

    # Read back and compare
    df_back = pd.read_csv(back_path)
    assert list(df.columns) == list(df_back.columns)
    assert df.shape == df_back.shape
