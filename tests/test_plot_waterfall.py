import os
from pathlib import Path

import pandas as pd
import sys
import os

# Ensure project root is on sys.path so `streamlined` package can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from streamlined.plot_owner_earnings_waterfall import plot_owner_earnings_waterfall


def test_plot_reads_csv_and_writes_png(tmp_path):
    # create a tiny owner_earnings CSV
    csv_dir = Path(os.getcwd()) / "streamlined" / "output"
    csv_dir.mkdir(parents=True, exist_ok=True)
    csv_path = csv_dir / "TEST_owner_earnings_output.csv"
    df = pd.DataFrame({
        'Net Income': [100, -50],
        'Depreciation & Amortization': [10, 5],
        'Capital expenditures': [-20, -10],
        'Buffett NWC Change': [5, -5],
        'Owner Earnings': [85, -60],
    }, index=['2024-06-30', '2024-09-30'])
    df.to_csv(csv_path)

    try:
        plot_owner_earnings_waterfall(str(csv_path), output_path=str(csv_dir / 'TEST_owner_earnings_waterfall.png'))
        assert (csv_dir / 'TEST_owner_earnings_waterfall.png').exists()
    finally:
        # cleanup
        try:
            (csv_dir / 'TEST_owner_earnings_waterfall.png').unlink()
        except Exception:
            pass
        try:
            csv_path.unlink()
        except Exception:
            pass
