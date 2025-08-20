
"""
Minimal entry point for streamlined MarketSwimmer.
Takes a ticker, downloads the XLSX, extracts owner earnings, and calculates fair value.
"""

import sys
from download import download_xlsx_for_ticker
from data_io import extract_owner_earnings_from_xlsx
from owner_earnings import calculate_owner_earnings
from fair_value import calculate_fair_value

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <TICKER>")
        sys.exit(1)
    ticker = sys.argv[1].upper()
    XLSX_FILE = download_xlsx_for_ticker(ticker)
    owner_earnings = extract_owner_earnings_from_xlsx(XLSX_FILE)
    avg_earnings = calculate_owner_earnings(owner_earnings)
    fair_value = calculate_fair_value(avg_earnings)
    print(f"Average Owner Earnings: {avg_earnings}")
    print(f"Fair Value: {fair_value}")
