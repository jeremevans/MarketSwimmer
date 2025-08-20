
"""
Buffett Net Working Capital extraction and change calculation from balance sheet XLSX.
"""

import pandas as pd


def extract_buffett_nwc_change(xlsx_file):
    """Extract Buffett Net Working Capital and its change from the 'Balance Sheet, Q' sheet."""
    xl = pd.ExcelFile(xlsx_file)
    sheet_name = next(
        (name for name in xl.sheet_names if name.strip().lower() == 'balance sheet, q'),
        None
    )
    if not sheet_name:
        raise ValueError("No 'Balance Sheet, Q' sheet found.")
    df = xl.parse(sheet_name, header=0, index_col=0).transpose()
    df.columns = df.columns.str.strip().str.lower()
    required = {
        'receivables': None,
        'inventory': None,
        'other current assets': None,
        'accounts payable': None,
        'current part of debt': None,
        'other current liabilities': None
    }
    def find_col(df, name):
        for c in df.columns:
            if name in c:
                return c
        return None
    for key in required:
        required[key] = find_col(df, key)
    missing = [k for k, v in required.items() if v is None]
    if missing:
        print(f"Warning: Missing columns for Buffett NWC calculation: {missing}")
    for col in required.values():
        if col and col not in df.columns:
            df[col] = 0
    df['Buffett NWC'] = (
        pd.to_numeric(df.get(required['receivables'], 0), errors='coerce').fillna(0)
        + pd.to_numeric(df.get(required['inventory'], 0), errors='coerce').fillna(0)
        + pd.to_numeric(df.get(required['other current assets'], 0), errors='coerce').fillna(0)
        - (
            pd.to_numeric(df.get(required['accounts payable'], 0), errors='coerce').fillna(0)
            + pd.to_numeric(
                df.get(required['current part of debt'], 0), errors='coerce'
            ).fillna(0)
            + pd.to_numeric(
                df.get(required['other current liabilities'], 0), errors='coerce'
            ).fillna(0)
        )
    )
    df_rev = df.iloc[::-1].copy()
    df_rev['Buffett NWC Change'] = df_rev['Buffett NWC'].diff()
    df['Buffett NWC Change'] = df_rev['Buffett NWC Change'].iloc[::-1].values
    return df[['Buffett NWC', 'Buffett NWC Change']]
