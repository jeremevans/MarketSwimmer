
"""
Owner earnings extraction utility for streamlined MarketSwimmer.
"""

import pandas as pd

def extract_owner_earnings_from_xlsx(xlsx_file_path):
    """Extract owner earnings from the first sheet with a column named 'Owner Earnings'."""
    df = pd.read_excel(xlsx_file_path, sheet_name=None)
    for sheet in df.values():
        if 'Owner Earnings' in sheet.columns:
            return sheet['Owner Earnings']
    raise ValueError("No 'Owner Earnings' column found in any sheet.")
