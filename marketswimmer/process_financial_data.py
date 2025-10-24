#!/usr/bin/env python3
"""
Financial Data Processor for MarketSwimmer
Converts downloaded XLSX files into processed annual data for analysis
"""

import pandas as pd
import json
from pathlib import Path
import sys
from datetime import datetime

def process_xlsx_to_quarterly_data(xlsx_file, ticker, output_path=Path("data")):
    """
    Process XLSX financial export to extract quarterly data
    """
    # Read all relevant quarterly sheets
    income_df = pd.read_excel(xlsx_file, sheet_name='Income Statement, Q')
    cashflow_df = pd.read_excel(xlsx_file, sheet_name='Cash Flow, Q')
    balance_df = pd.read_excel(xlsx_file, sheet_name='Balance Sheet, Q')

    # Diagnostic: print all column headers from each quarterly sheet immediately
    import sys
    print("[DIAGNOSTIC] Income Statement, Q columns:", list(income_df.columns)); sys.stdout.flush()
    print("[DIAGNOSTIC] Cash Flow, Q columns:", list(cashflow_df.columns)); sys.stdout.flush()
    print("[DIAGNOSTIC] Balance Sheet, Q columns:", list(balance_df.columns)); sys.stdout.flush()

    print(f">> Processing quarterly financial data for {ticker}...")

    # Extract all columns that look like quarters (e.g., "Jan '25", "Apr '25", etc.)
    # Robustly detect all valid quarter columns (e.g., Jan '25, Apr '25, Jul '24, Oct '24, etc.)
    # Map months to quarter numbers
    month_to_quarter = {
        'Jan': 1, 'Feb': 1, 'Mar': 1,
        'Apr': 2, 'May': 2, 'Jun': 2,
        'Jul': 3, 'Aug': 3, 'Sep': 3,
        'Oct': 4, 'Nov': 4, 'Dec': 4
    }
    def is_quarter_col(col):
        if not isinstance(col, str):
            return False
        parts = col.split(" '")
        if len(parts) != 2:
            return False
        month = parts[0]
        return month in month_to_quarter

    # Diagnostic: print all column headers from each quarterly sheet
    print("[DIAGNOSTIC] Income Statement, Q columns:", list(income_df.columns))
    print("[DIAGNOSTIC] Cash Flow, Q columns:", list(cashflow_df.columns))
    print("[DIAGNOSTIC] Balance Sheet, Q columns:", list(balance_df.columns))

    quarter_cols = []
    seen_periods = set()
    for df in [income_df, cashflow_df, balance_df]:
        for col in df.columns[1:]:
            if is_quarter_col(col):
                month_part, year_part = col.split(" '")
                year = 2000 + int(year_part) if int(year_part) < 50 else 1900 + int(year_part)
                quarter_num = month_to_quarter.get(month_part, None)
                if not quarter_num:
                    continue
                period_key = f"{year}Q{quarter_num}"
                # Only add if not already seen (prevents duplicates)
                if period_key not in seen_periods:
                    quarter_cols.append((col, year, quarter_num, period_key))
                    seen_periods.add(period_key)

    print(f">> Found {len(quarter_cols)} unique quarterly columns: {[c[0] for c in quarter_cols[:12]]}")

    # Build a dict of period_key -> metrics
    quarterly_data = {}
    for col, year, quarter_num, period_key in quarter_cols:
        try:
            # Extract metrics from each sheet
            def get_metric(df, metric_names):
            import sys
            print(f"[DIAGNOSTIC] Entered process_xlsx_to_quarterly_data for {ticker}"); sys.stdout.flush()
            try:
                income_df = pd.read_excel(xlsx_file, sheet_name='Income Statement, Q')
                cashflow_df = pd.read_excel(xlsx_file, sheet_name='Cash Flow, Q')
                balance_df = pd.read_excel(xlsx_file, sheet_name='Balance Sheet, Q')
            except Exception as e:
                print(f"[DIAGNOSTIC] ERROR loading quarterly sheets: {e}"); sys.stdout.flush()
                raise

                        if pd.notna(val):
                            return float(val)
                return 0.0

            net_income = get_metric(income_df, ['Net Income Common', 'Net Income'])
            depreciation = get_metric(cashflow_df, ['Depreciation & Amortization', 'Depreciation'])
            capex = get_metric(cashflow_df, ['Capital expenditures', 'Capital Expenditures', 'Purchase of property'])
            curr_assets = get_metric(balance_df, ['Total current assets', 'Current Assets'])
            curr_liab = get_metric(balance_df, ['Total current liabilities', 'Current Liabilities'])
            quarterly_data[period_key] = {
                'Net Income': net_income,
                'Depreciation': depreciation,
                'CapEx': capex,
                'Current Assets': curr_assets,
                'Current Liabilities': curr_liab,
                'year': year,
                'quarter': quarter_num
            }
        except Exception as e:
            print(f"   Warning: Could not process period {col}: {e}")
            continue

    # Sort periods by year and quarter numerically
    sorted_periods = sorted(quarterly_data.keys(), key=lambda x: (int(x[:4]), int(x[-1])))

    # Calculate working capital change for each period
    periods = []
    net_incomes = []
    depreciations = []
    capexs = []
    wc_changes = []
    owner_earnings = []
    prev_assets = None
    prev_liab = None
    for period in sorted_periods:
        data = quarterly_data[period]
        periods.append(period)
        net_incomes.append(data['Net Income'])
        depreciations.append(data['Depreciation'])
        capexs.append(data['CapEx'])
        # Calculate WC change if possible
        if prev_assets is not None and prev_liab is not None:
            wc_change = (data['Current Assets'] - data['Current Liabilities']) - (prev_assets - prev_liab)
        else:
            wc_change = 0.0
        wc_changes.append(wc_change)
        # Owner Earnings = Net Income + Depreciation - CapEx - WC Change
        oe = data['Net Income'] + data['Depreciation'] - data['CapEx'] - wc_change
        owner_earnings.append(oe)
        prev_assets = data['Current Assets']
        prev_liab = data['Current Liabilities']

    quarterly_df = pd.DataFrame({
        'Period': periods,
        'Net Income': net_incomes,
        'Depreciation': depreciations,
        'CapEx': capexs,
        'Working Capital Change': wc_changes,
        'Owner Earnings': owner_earnings
    })

    # Diagnostic: print first few period labels to verify granularity
    print(f"[DIAGNOSTIC] First 10 period labels: {periods[:10]}")
    print(f"[DIAGNOSTIC] All period labels: {periods}")

    # Save to CSV
    quarterly_df = quarterly_df.sort_values('Period')
    csv_file = output_path / f"owner_earnings_quarterly_{ticker.lower()}.csv"
    quarterly_df.to_csv(csv_file, index=False)
    print(f">> Saved MarketSwimmer quarterly CSV to: {csv_file}")
    return quarterly_data

def process_xlsx_to_annual_data(xlsx_file, ticker, output_path=Path("data")):
    """
    Process downloaded XLSX financial data into annual summary format
    
    Args:
        xlsx_file: Path to the downloaded XLSX file
        ticker: Stock ticker symbol
        output_path: Directory to save processed data
    
    Returns:
        dict: Processed annual financial data
    """
    print(f">> Processing financial data for {ticker}...")
    
    # Read the XLSX file
    try:
        df = pd.read_excel(xlsx_file)
        print(f">> Loaded data with shape: {df.shape}")
    except Exception as e:
        print(f"ERROR: Could not read XLSX file: {e}")
        return None
    
    # Create output directory
    output_path.mkdir(exist_ok=True)
    
    # Extract financial metrics
    metrics_data = {}
    
    # Set the first column as index (metric names)
    df = df.set_index(df.columns[0])
    
    # Get annual columns (December quarters)
    annual_columns = [col for col in df.columns if "Dec" in str(col)]
    print(f">> Found {len(annual_columns)} annual data points: {annual_columns}")
    
    # Extract key metrics for owner earnings calculation
    key_metrics = [
        'Revenue',
        'Net Income Common',
        'Operating Cash Flow Margin',
        'EPS (Diluted)',
        'Shares (Diluted, Weighted)',
        'Operating Income',
        'EBITDA Margin'
    ]
    
    annual_data = {}
    for year_col in annual_columns[:10]:  # Last 10 years
        year_data = {}
        for metric in key_metrics:
            if metric in df.index:
                value = df.loc[metric, year_col]
                if pd.notna(value):
                    year_data[metric] = float(value) if isinstance(value, (int, float)) else value
                else:
                    year_data[metric] = None
            else:
                year_data[metric] = None
        
        # Extract year from column name (e.g., "Dec '24" -> "2024")
        try:
            year_str = year_col.split("'")[1]
            if len(year_str) == 2:
                year = f"20{year_str}" if int(year_str) < 50 else f"19{year_str}"
            else:
                year = year_str
            annual_data[year] = year_data
        except:
            annual_data[year_col] = year_data
    
    # Save processed data
    output_file = output_path / f"{ticker.lower()}_annual_data.json"
    
    # Also save in MarketSwimmer expected format
    csv_file = output_path / f"owner_earnings_annual_{ticker.lower()}.csv"
    json_file = output_path / f"{ticker.lower()}_annual_data.json"  # Keep backup
    
    annual_df = pd.DataFrame(annual_data).T
    
    # Create the expected CSV format with correct column names
    expected_df = pd.DataFrame()
    expected_df['Period'] = annual_df.index
    
    # Convert financial data to expected format (in dollars, not millions)
    for col in expected_df['Period']:
        year_data = annual_data.get(str(col), {})
        # Extract values and convert to full dollars
        revenue = year_data.get('Revenue (in millions)', 0) * 1_000_000
        net_income = year_data.get('Net Income (in millions)', 0) * 1_000_000
        depreciation = year_data.get('Depreciation & Amortization (in millions)', 0) * 1_000_000
        capex = year_data.get('Capital Expenditures (in millions)', 0) * 1_000_000
        
    # Use actual data from our processed results
    periods = []
    net_incomes = []
    depreciations = []
    capexs = []
    
    for year, year_data in annual_data.items():
        periods.append(year)
        # Use the actual column names from our data
        net_incomes.append(year_data.get('Net Income Common', 0))
        # For now, use zeros for data we don't have
        depreciations.append(0) 
        capexs.append(0)
    
    expected_df = pd.DataFrame({
        'Period': periods,
        'Net Income': net_incomes,
        'Depreciation': depreciations,
        'CapEx': capexs,
        'Working Capital Change': [0] * len(periods),  # We don't have this data yet
        'Owner Earnings': net_incomes  # For now, just use net income
    })
    
    expected_df.to_csv(csv_file, index=False)
    print(f">> Saved MarketSwimmer format CSV to: {csv_file}")
    
    # Save original format too
    backup_csv = output_path / f"{ticker.lower()}_annual_data.csv"
    annual_df.to_csv(backup_csv)
    print(f">> Saved backup CSV to: {backup_csv}")
    
    # JSON
    with open(json_file, 'w') as f:
        json.dump(annual_data, f, indent=2)
    print(f">> Saved JSON data to: {json_file}")
    
    return annual_data

def find_and_process_downloaded_files(ticker=None):
    """
    Find downloaded XLSX files and process them
    """
    downloads_dir = Path("downloaded_files")
    if not downloads_dir.exists():
        print("ERROR: downloaded_files directory not found")
        return False
    
    # Find XLSX files
    xlsx_files = list(downloads_dir.glob("*.xlsx"))
    if not xlsx_files:
        print("ERROR: No XLSX files found in downloaded_files directory")
        return False
    
    print(f">> Found {len(xlsx_files)} XLSX files")
    
    # Process each file
    for xlsx_file in xlsx_files:
        # Extract ticker from filename if not provided
        if ticker is None:
            # Try to extract from filename like "financials_export_ally_2025_08_04_125820.xlsx"
            parts = xlsx_file.stem.split('_')
            if len(parts) >= 3:
                file_ticker = parts[2].upper()
            else:
                file_ticker = "UNKNOWN"
        else:
            file_ticker = ticker.upper()
        
        print(f"\n>> Processing {xlsx_file.name} for ticker {file_ticker}")
        
        # Process both annual and quarterly data
        annual_result = process_xlsx_to_annual_data(xlsx_file, file_ticker)
        quarterly_result = process_xlsx_to_quarterly_data(xlsx_file, file_ticker)
        
        if annual_result or quarterly_result:
            print(f"✅ Successfully processed {file_ticker} data")
            return True
        else:
            print(f"❌ Failed to process {file_ticker} data")
    
    return False

def main():
    """Main function for command line usage"""
    if len(sys.argv) > 1:
        ticker = sys.argv[1].upper()
        print(f"Processing data for specific ticker: {ticker}")
        success = find_and_process_downloaded_files(ticker)
    else:
        print("Processing all downloaded files...")
        success = find_and_process_downloaded_files()
    
    if success:
        print("\n🎉 Data processing completed successfully!")
        print("You can now use the 'Calculate Owner Earnings' and 'Create Visualizations' buttons")
    else:
        print("\n❌ Data processing failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
