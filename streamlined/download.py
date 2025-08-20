
"""
Simulated XLSX download utility for streamlined MarketSwimmer.
"""

import shutil
from pathlib import Path

def download_xlsx_for_ticker(ticker):
    """Copy and rename the XLSX file from the downloaded_files folder."""
    # Looks in the 'downloaded_files' folder inside the streamlined directory
    src_folder = Path("downloaded_files")
    for file in src_folder.glob(f"*{ticker}*.xlsx"):
        dest = Path(f"{ticker}.xlsx")
        shutil.copy(file, dest)
        return str(dest)
    raise FileNotFoundError(
        f"No XLSX file found for ticker {ticker}"
    )
