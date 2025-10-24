
"""
Prepare input XLSX file for streamlined MarketSwimmer workflow.

This module provides a function to locate, copy, and rename an XLSX file for a given ticker
from the 'downloaded_files' folder to the current working directory, making it ready for analysis.

Usage:
    from prepare_input import prepare_input_file
    xlsx_path = prepare_input_file('CVNA')
    # xlsx_path will be 'CVNA.xlsx' if found and copied
"""

import shutil
from pathlib import Path


def prepare_input_file(ticker):
    """
    Locate, copy, and rename the XLSX file for the given ticker from the 'downloaded_files' folder.
    The copied file will be placed in the `streamlined/input` folder and named '<TICKER>.xlsx'.

    Args:
        ticker (str): The stock ticker symbol (e.g., 'CVNA').

    Returns:
        str: The path to the prepared XLSX file.

    Raises:
        FileNotFoundError: If no matching XLSX file is found in 'downloaded_files'.
    """
    src_folder = Path("downloaded_files")
    dest_folder = Path(__file__).parent / "input"
    dest_folder.mkdir(exist_ok=True)

    # Case-insensitive search for any .xlsx file containing the ticker
    for file in src_folder.glob("*.xlsx"):
        if ticker.lower() in file.name.lower():
            dest = dest_folder / f"{ticker}.xlsx"
            shutil.copy(file, dest)
            return str(dest)

    raise FileNotFoundError(f"No XLSX file found for ticker {ticker}")
