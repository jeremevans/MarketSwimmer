

"""
Minimal entry point for streamlined MarketSwimmer.
Takes a ticker, prepares the XLSX, extracts owner earnings, and calculates fair value.
"""

import sys
from streamlined.prepare_input import prepare_input_file
from streamlined.data_io import extract_owner_earnings_from_xlsx
from streamlined.owner_earnings import calculate_owner_earnings
from streamlined.fair_value import calculate_fair_value

if __name__ == "__main__":
    import subprocess
    import pandas as pd
    if len(sys.argv) < 2:
        print("Usage: python main.py <TICKER>")
        sys.exit(1)
    ticker = sys.argv[1].upper()
    # Step 1: Prepare input XLSX
    XLSX_FILE = prepare_input_file(ticker)
    # Step 2: Run derive_owner_earnings.py to produce the CSV
    subprocess.run([
        sys.executable,
        'streamlined/derive_owner_earnings.py',
        f'{ticker}.xlsx'
    ], check=True)
    # Step 3: Read the resulting CSV for owner earnings and fair value
    output_dir = 'streamlined/output'
    owner_earnings_csv = f'{output_dir}/{ticker}_owner_earnings_output.csv'
    df = pd.read_csv(owner_earnings_csv, index_col=0)
    owner_earnings = df['Owner Earnings']
    avg_earnings = calculate_owner_earnings(owner_earnings)
    fair_value = calculate_fair_value(avg_earnings)
    print(f"Average Owner Earnings: {avg_earnings}")
    print(f"Fair Value: {fair_value}")
