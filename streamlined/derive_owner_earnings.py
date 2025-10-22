

"""
Script to derive owner earnings and Buffett Net Working Capital change from an input XLSX file.
Input is expected in the 'input' folder, output is saved to the 'output' folder.
"""

import os
import pandas as pd
from working_capital import extract_buffett_nwc_change
from prepare_input import prepare_input_file

if __name__ == "__main__":
    import sys

    

    if len(sys.argv) < 2:
        print("Usage: python derive_owner_earnings.py <XLSX_FILE>")
        sys.exit(1)
    # Always look for input file in the 'input' folder
    input_dir = os.path.join(os.path.dirname(__file__), 'input')

    xlsx_file = os.path.join(input_dir, sys.argv[1])
    if not os.path.exists(xlsx_file):
        print(f"Input file not found: {xlsx_file}")
        sys.exit(1)

    # Calculate Buffett NWC and change
    output_dir = os.path.join(os.path.dirname(__file__), 'output')
    os.makedirs(output_dir, exist_ok=True)
    nwc_df = extract_buffett_nwc_change(xlsx_file)
    print("\nBuffett Net Working Capital (in millions):")
    print((nwc_df / 1e6).round(2))
    nwc_path = os.path.join(output_dir, 'buffett_nwc_output.csv')
    nwc_df.to_csv(nwc_path)
    print(f"Saved output to {nwc_path}.\n")

    # --- Owner Earnings Calculation ---
    # Load cash flow sheet for Net Income, DA, CAPEX
    xl = pd.ExcelFile(xlsx_file)
    sheet_name = next(
        (name for name in xl.sheet_names if name.strip().lower() == 'cash flow, q'),
        None
    )
    if not sheet_name:
        raise ValueError("No 'Cash Flow, Q' sheet found.")
    cflow = xl.parse(sheet_name, header=0, index_col=0).transpose()
    cflow.columns = cflow.columns.str.strip()
    NET_INCOME_COL = 'Net Income'
    DA_COL = 'Depreciation & Amortization'
    CAPEX_COL = 'Capital expenditures'
    for col in [NET_INCOME_COL, DA_COL, CAPEX_COL]:
        if col not in cflow.columns:
            cflow[col] = 0
        cflow[col] = pd.to_numeric(cflow[col], errors='coerce').fillna(0)
    # Align index with NWC DataFrame
    combined = cflow[[NET_INCOME_COL, DA_COL, CAPEX_COL]].join(
        nwc_df['Buffett NWC Change'], how='left')
    # Owner Earnings = Net Income + DA - CAPEX - Buffett NWC Change
    combined['Owner Earnings'] = (
        combined[NET_INCOME_COL]
        + combined[DA_COL]
        - (-1 * combined[CAPEX_COL])
        - combined['Buffett NWC Change']
    )
    print("\nOwner Earnings (using Buffett NWC Change, in millions):")
    print((combined / 1e6).round(2))
    # Extract ticker from XLSX filename (before first underscore or dot)
    base_xlsx = os.path.basename(xlsx_file)
    ticker = base_xlsx.split('_')[0].split('.')[0].upper()
    owner_earnings_path = os.path.join(
        output_dir, f'{ticker}_owner_earnings_output.csv')
    combined.to_csv(owner_earnings_path)
    print(f"Saved output to {owner_earnings_path}.\n")
