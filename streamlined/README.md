# Streamlined MarketSwimmer

This is a minimal, function-based version of MarketSwimmer, focused on the core workflow:

- Downloading the XLSX file for a given ticker (simulated by copying from `downloaded_files/`)
- Extracting owner earnings from the XLSX file
- Calculating average owner earnings
- Computing a simple fair value

## Files

- `main.py`: Entry point for the workflow.
- `download.py`: Simulates downloading the XLSX file for a ticker.
- `data_io.py`: Extracts owner earnings from the XLSX file.
- `owner_earnings.py`: Calculates average owner earnings.
- `fair_value.py`: Calculates fair value using a simple capitalization formula.

## Usage

1. Place your downloaded XLSX files in the `downloaded_files/` folder (named with the ticker, e.g., `LNC_...xlsx`).
2. Set the ticker in `main.py`.
3. Run the workflow:
   ```
   python main.py
   ```
4. The script will print the average owner earnings and the calculated fair value.

## Requirements

- Python 3.x
- pandas

Install dependencies (if needed):

```
pip install pandas
```

## Notes

- This version omits all advanced features, GUI, and CLI for maximum simplicity.
- The download step is simulated for demo purposes.
