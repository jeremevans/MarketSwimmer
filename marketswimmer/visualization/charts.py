# --- Minimal load_data helper ---
def load_data(ticker):
    """
    Loads annual and quarterly data sheets for the given ticker from the latest Excel file.
    Returns (annual_df, quarterly_df) or (None, None) if not found.
    """
    latest_file = find_latest_excel_file(ticker)
    if not latest_file:
        print(f"[ERROR] No Excel file found for ticker {ticker}")
        return None, None
    xl = pd.ExcelFile(latest_file)
    # Try to find annual and quarterly sheets
    annual_sheet = None
    quarterly_sheet = None
    for sheet in xl.sheet_names:
        if ', A' in sheet and annual_sheet is None:
            annual_sheet = sheet
        if ', Q' in sheet and quarterly_sheet is None:
            quarterly_sheet = sheet
    if not annual_sheet or not quarterly_sheet:
        print(f"[ERROR] Could not find both annual and quarterly sheets for {ticker}")
        return None, None
    annual_df = xl.parse(annual_sheet)
    quarterly_df = xl.parse(quarterly_sheet)
    return annual_df, quarterly_df
import pandas as pd
import matplotlib
# Set non-interactive backend for headless operation - must be before pyplot import
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Ensure matplotlib is in non-interactive mode
plt.ioff()
import seaborn as sns
import numpy as np
from matplotlib.legend import Legend
from datetime import datetime
import os
import glob
import re
import sys
import itertools

# --- Color palette helper (module level) ---
COLOR_PALETTES = [plt.get_cmap('tab10'), plt.get_cmap('Set2'), plt.get_cmap('Dark2'), plt.get_cmap('tab20')]
def get_distinct_color(i):
    palette = COLOR_PALETTES[i // 10 % len(COLOR_PALETTES)]
    return palette(i % palette.N)

def is_bank_or_insurance(ticker, company_name=None):
    """
    Improved bank/insurance detection for visualization purposes.
    Returns True if the company should exclude working capital from charts.
    Checks ticker, company name, and known lists.
    """
    if not ticker:
        return False

    ticker_upper = ticker.upper()
    name_upper = company_name.upper() if company_name else ""

    # Known bank tickers
    bank_keywords = [
        'BANK', 'BANCORP', 'BANC', 'FINANCIAL', 'TRUST', 'CREDIT', 'SAVINGS',
        'FARGO', 'CHASE', 'MORGAN', 'GOLDMAN', 'CITI', 'AMERICA'
    ]

    # Insurance keywords
    insurance_keywords = [
        'INSURANCE', 'INSUR', 'LIFE', 'MUTUAL', 'ASSURANCE', 'REINSURANCE', 'HEALTH', 'BENEFIT', 'UNDERWRITERS'
    ]

    # Check ticker and company name for keywords
    if any(keyword in ticker_upper for keyword in bank_keywords + insurance_keywords):
        return True
    if any(keyword in name_upper for keyword in bank_keywords + insurance_keywords):
        return True

    # Common bank/insurance tickers (add UNH and other major insurers)
    financial_tickers = {
        'JPM', 'BAC', 'WFC', 'C', 'GS', 'MS', 'USB', 'PNC', 'TFC', 'SCHW',
        'BK', 'STT', 'NTRS', 'CFG', 'RF', 'KEY', 'FITB', 'HBAN', 'ZION',
        'MTB', 'CMA', 'EWBC', 'SIVB', 'WAL', 'PBCT', 'BRK.B', 'BRK.A',
        'AIG', 'PRU', 'MET', 'AFL', 'ALL', 'TRV', 'PGR', 'CB', 'AXP',
        'UNH', 'CI', 'HUM', 'ANTM', 'CNC', 'MMC', 'LNC', 'GL', 'AIZ', 'CNO', 'TMK', 'RGA', 'RE', 'WRB', 'L', 'AGO', 'RLI', 'SIGI', 'KMPR', 'ORI', 'AFG', 'PFG', 'UNM', 'VOYA', 'PRI', 'BHF', 'CINF', 'CNA', 'RNR', 'ACGL', 'MKL', 'WTM', 'AJG', 'BRO', 'AON', 'WTW', 'PRA', 'MCY', 'HIG', 'ERIE', 'FAF', 'NMIH', 'ESNT', 'MTG', 'GNW', 'AMBC', 'STC', 'FNF', 'FG', 'GLRE', 'AMG', 'LPLA', 'AMP', 'LNC', 'EQH', 'CRBG', 'BRP', 'SLF', 'MFC', 'GWO', 'IAG', 'FFH', 'PWF', 'MFC', 'GWO', 'IAG', 'FFH', 'PWF'
    }

    return ticker_upper in financial_tickers

def setup_plotting_style():
    """Set up a professional plotting style."""
    plt.style.use('default')
    sns.set_palette("husl")
    plt.rcParams['figure.figsize'] = (15, 10)
    plt.rcParams['font.size'] = 10
    plt.rcParams['axes.labelsize'] = 12
    plt.rcParams['axes.titlesize'] = 14
    plt.rcParams['legend.fontsize'] = 10
    plt.rcParams['xtick.labelsize'] = 9
    plt.rcParams['ytick.labelsize'] = 9

def detect_ticker_symbol():
    """Detect the ticker symbol from the most recent XLSX file."""
    try:
        # Check downloaded_files folder for recent files
        xlsx_files = glob.glob("./downloaded_files/*.xlsx")
        if xlsx_files:
            # Get the most recent file
            latest_file = max(xlsx_files, key=os.path.getmtime)
            filename = os.path.basename(latest_file)
            
            # Extract ticker from filename like "financials_export_brkb_2025_08_02_221804.xlsx"
            if 'financials_export_' in filename:
                parts = filename.split('_')
                if len(parts) >= 3:
                    ticker = parts[2].upper()
                    # Handle special cases like BRK.B
                    if ticker == 'BRKB':
                        ticker = 'BRK.B'
                    return ticker
        
        # Fallback: try to detect from data patterns
        return "TICKER"
    except:
        return "TICKER"

def create_shares_outstanding_analysis(ticker, output_dir='./charts'):
    """
    Create comprehensive analysis of shares outstanding data from downloaded financial statements.
    
    Args:
        ticker (str): Stock ticker symbol
        output_dir (str): Directory to save analysis charts (now defaults to './charts')
    
    Returns:
        bool: True if analysis was successful, False otherwise
    """
    """
    Create comprehensive analysis of shares outstanding data from downloaded financial statements.
    
    Args:
        ticker (str): Stock ticker symbol
    output_dir (str): Directory to save analysis charts (now defaults to './charts')
        
    Returns:
        bool: True if analysis was successful, False otherwise
    """
    debt_df = None  # Ensure debt_df is always defined before use
    def parse_quarter_date(date_str):
        """Convert quarter strings like "Jun '25" to readable format"""
        try:
            if "'" in date_str:
                # Handle formats like "Jun '25", "Mar '24"
                month_abbr, year_abbr = date_str.split(" '")
                year = int("20" + year_abbr) if int(year_abbr) < 50 else int("19" + year_abbr)
                
                # Convert month abbreviation to quarter
                month_to_quarter = {
                    'Mar': 'Q1', 'Jun': 'Q2', 'Sep': 'Q3', 'Dec': 'Q4'
                }
                quarter = month_to_quarter.get(month_abbr, 'Q1')
                return f"{quarter} {year}"
            else:
                return date_str
        except:
            return date_str
    
    try:
        # Find the most recent downloaded file for the ticker
        # Normalize ticker by replacing dots with underscores (e.g., BRK.B -> brk_b)
        normalized_ticker = ticker.lower().replace('.', '_')
        pattern = f'./downloaded_files/*{normalized_ticker}*.xlsx'
        xlsx_files = glob.glob(pattern)
        
        if not xlsx_files:
            print(f"No downloaded files found for ticker {ticker} (searched for pattern: {pattern})")
            return False
            
        # Get the most recent file
        latest_file = max(xlsx_files, key=os.path.getmtime)
        print(f"Analyzing shares data from: {os.path.basename(latest_file)}")
        
        # Read Excel file
        xl = pd.ExcelFile(latest_file)
        
        # Initialize data storage
        shares_data = {}
        issuance_data = {}  # For share issuance (positive bars)
        repurchase_data = {}  # For share repurchase (negative bars)
        debt_issuance_data = {}  # For debt issuance (positive bars)
        debt_repayment_data = {}  # For debt repayment (negative bars)
        debt_metrics_data = {}  # For debt level metrics (lines on debt chart)
        quarterly_data = []
        annual_data = []
        
        # Store stock price data for converting cash flow amounts to share counts
        stock_price_data = {}  # Will store {date: price} mapping
        
        # Process each sheet - Use quarterly balance sheet, cash flow, AND income statement data for shares
        balance_sheet_metrics = [
            'Common Stock (Net)',
            'Retained Earnings',
            'Treasury Stock',
            'Common Equity (Total)',
            'Shareholders Equity (Total)',
            'Shareholders Equity and Liabilities (Total)',
            'Shares (Common)'
        ]
        # Always ensure 'Retained Earnings' is included in $-metrics and CSV
        retained_earnings_aliases = ['Retained Earnings', 'Retained earnings', 'retained earnings']
        for sheet_name in xl.sheet_names:
            # Process both quarterly and annual sheets for 'Retained Earnings', but only quarterly for other share metrics
            sheet_name_stripped = sheet_name.strip().lower().replace(' ', '')
            is_quarterly = sheet_name_stripped.endswith(',q')
            is_annual = sheet_name_stripped.endswith(',a')
            if sheet_name_stripped.endswith(',t'):
                print(f"Skipping sheet '{sheet_name}' - is a T sheet")
                continue
            if not is_quarterly and not is_annual:
                print(f"Skipping sheet '{sheet_name}' - not a quarterly or annual sheet")
                continue
            try:
                df = pd.read_excel(latest_file, sheet_name=sheet_name)
                print(f"Processing sheet: {sheet_name}")

                # For share metrics, only process quarterly sheets as before
                if is_quarterly:
                    share_keywords = ['share', 'outstanding', 'diluted', 'basic', 'common', 'weighted', 'stock', 'issuance', 'issued', 'repurchase', 'buyback', 'stock']
                    debt_keywords = ['debt', 'borrowing', 'loan', 'bond', 'credit', 'financing']
                    all_keywords = share_keywords + debt_keywords
                    exclude_keywords = ['equity', 'liabilit', 'asset', 'book', 'value', 'price', 'market', 'treasury', 'common stock (net)', 'common stock net', 'financing cash flow']

                    # Always include lines with 'stock' in the title for shares analysis
                    stock_rows = df[df.iloc[:, 0].astype(str).str.contains('stock', case=False, na=False)]
                    if 'income' in sheet_name_stripped:
                        relevant_rows = df[df.iloc[:, 0].astype(str).str.contains('shares', case=False, na=False)]
                    else:
                        relevant_rows = df[df.iloc[:, 0].astype(str).str.contains('|'.join(all_keywords), case=False, na=False)]
                    # Union with stock_rows (avoid duplicates)
                    if not stock_rows.empty:
                        relevant_rows = pd.concat([relevant_rows, stock_rows]).drop_duplicates()
                else:
                    relevant_rows = pd.DataFrame()

                # Always search for 'Retained Earnings' (case-insensitive, partial match) in both quarterly and annual sheets
                retained_rows = df[df.iloc[:, 0].astype(str).str.contains('retained earnings', case=False, na=False)]
                if not retained_rows.empty:
                    relevant_rows = pd.concat([relevant_rows, retained_rows]).drop_duplicates()

                # Always include liability lines for debt analysis
                liability_rows = df[df.iloc[:, 0].astype(str).str.contains('liabilit', case=False, na=False)]
                if not liability_rows.empty:
                    for idx, row in liability_rows.iterrows():
                        metric_name = str(row.iloc[0]).strip()
                        # Exclude rows with 'change in' in the title
                        if 'change in' in metric_name.lower():
                            continue
                        values = row.iloc[1:].dropna()
                        numeric_values = []
                        dates = []
                        for i, val in enumerate(values):
                            try:
                                if pd.notna(val) and str(val) != '—' and str(val) != '':
                                    if isinstance(val, str):
                                        clean_val = str(val).replace(',', '').replace('$', '').replace('%', '').strip()
                                        if clean_val and clean_val != '—':
                                            numeric_val = float(clean_val)
                                        else:
                                            continue
                                    else:
                                        numeric_val = float(val)
                                    if numeric_val > 100:  # Only include significant liabilities
                                        numeric_values.append(numeric_val)
                                        if i + 1 < len(df.columns):
                                            date_str = str(df.columns[i + 1])
                                            formatted_date = parse_quarter_date(date_str)
                                            dates.append(formatted_date)
                                        else:
                                            dates.append(f"Period_{i+1}")
                            except (ValueError, TypeError):
                                continue
                        if numeric_values:
                            key = f"{sheet_name}_{metric_name}"
                            debt_metrics_data[key] = {
                                'values': numeric_values,
                                'dates': dates,
                                'sheet': sheet_name,
                                'metric': metric_name
                            }
                        # Store for time series analysis
                        quarterly_data.extend([(d, v, metric_name) for d, v in zip(dates, numeric_values)])
                # Store for time series analysis for shares
                for idx, row in relevant_rows.iterrows():
                    metric_name = str(row.iloc[0]).strip()
                    values = row.iloc[1:].dropna()
                    numeric_values = []
                    dates = []
                    for i, val in enumerate(values):
                        try:
                            if pd.notna(val) and str(val) != '—' and str(val) != '':
                                if isinstance(val, str):
                                    clean_val = str(val).replace(',', '').replace('$', '').replace('%', '').strip()
                                    if clean_val and clean_val != '—':
                                        numeric_val = float(clean_val)
                                    else:
                                        continue
                                else:
                                    numeric_val = float(val)
                                numeric_values.append(numeric_val)
                                if i + 1 < len(df.columns):
                                    date_str = str(df.columns[i + 1])
                                    formatted_date = parse_quarter_date(date_str)
                                    dates.append(formatted_date)
                                else:
                                    dates.append(f"Period_{i+1}")
                        except (ValueError, TypeError):
                            continue
                    if numeric_values:
                        key = f"{sheet_name}_{metric_name}"
                        shares_data[key] = {
                            'values': numeric_values,
                            'dates': dates,
                            'sheet': sheet_name,
                            'metric': metric_name
                        }
                        quarterly_data.extend([(d, v, metric_name) for d, v in zip(dates, numeric_values)])
            except Exception as e:
                print(f"Warning: Could not process sheet {sheet_name}: {str(e)}")
                continue
        
        if not shares_data and not issuance_data and not repurchase_data and not debt_issuance_data and not debt_repayment_data and not debt_metrics_data:
            print(f"No relevant share or debt data found for {ticker}")
            return False
        
        # --- DEBT CSV LOGIC ---
        data_dir = os.path.abspath(os.path.join(output_dir, '..', 'data'))
        os.makedirs(data_dir, exist_ok=True)
        debt_csv_path = os.path.join(data_dir, f'{ticker.upper()}_debt_timeseries.csv')
        debt_rows = []
        # Include all metrics with 'debt' in the name except those with 'change in', and all liability lines except those with 'change in'
        exclude_metrics = [
            'shareholders equity and liabilities (total)',
            'assets liabilities change (total)'
        ]
        for key, data in (debt_metrics_data or {}).items():
            metric = data.get('metric', key)
            metric_lower = metric.lower()
            # Exclude unwanted metrics
            if any(excl in metric_lower for excl in exclude_metrics):
                continue
            include_debt = 'debt' in metric_lower and 'change in' not in metric_lower
            include_liability = 'liabilit' in metric_lower and 'change in' not in metric_lower
            if include_debt or include_liability:
                print(f"[DEBT EXPORT] Including: Sheet={data.get('sheet','?')}, Metric={metric}")
                for date, value in zip(data.get('dates', []), data.get('values', [])):
                    debt_rows.append({'Metric': metric, 'Date': date, 'Value': value})
        # Always produce the debt CSV, even if empty
        debt_df_export = pd.DataFrame(debt_rows)
        # Deduplicate before export
        if not debt_df_export.empty:
            before = len(debt_df_export)
            debt_df_export = debt_df_export.drop_duplicates(subset=['Date', 'Metric'], keep='first')
            after = len(debt_df_export)
            if after < before:
                print(f"[EXPORT] Dropped {before - after} duplicate (Date, Metric) rows from debt export.")
        debt_df_export.to_csv(debt_csv_path, index=False)
        print(f"[EXPORT] Debt time series exported to: {debt_csv_path}")
        if debt_df_export.empty:
            print(f"[WARNING] Debt CSV was produced but is empty: {debt_csv_path}")

        # Extract stock price data from metrics ratios to convert cash flow amounts to share counts
        try:
            ratios_df = pd.read_excel(latest_file, sheet_name='Metrics Ratios, Q')
            
            # Look for Book value per Share to calculate approximate stock price
            book_value_per_share_row = ratios_df[ratios_df.iloc[:, 0].astype(str).str.contains('Book value per Share', case=False, na=False)]
            pb_ratio_row = ratios_df[ratios_df.iloc[:, 0].astype(str).str.contains('P/B ratio', case=False, na=False)]
            
            if not book_value_per_share_row.empty and not pb_ratio_row.empty:
                # Calculate estimated stock prices for share count conversion
                
                # Extract book value per share data
                bv_row = book_value_per_share_row.iloc[0]
                pb_row = pb_ratio_row.iloc[0]
                
                for i in range(1, len(bv_row)):
                    if pd.notna(bv_row.iloc[i]) and pd.notna(pb_row.iloc[i]):
                        try:
                            book_value = float(str(bv_row.iloc[i]).replace(',', '').replace('$', ''))
                            pb_ratio = float(str(pb_row.iloc[i]).replace(',', '').replace('$', ''))
                            stock_price = book_value * pb_ratio
                            
                            # Get the date for this column
                            date_str = str(ratios_df.columns[i])
                            formatted_date = parse_quarter_date(date_str)
                            stock_price_data[formatted_date] = stock_price
                        except (ValueError, TypeError):
                            continue
                            
                print(f"Extracted stock prices for {len(stock_price_data)} periods")
                if len(stock_price_data) > 0:
                    # Show a few examples of the calculated stock prices
                    sample_dates = list(stock_price_data.keys())[:3]
                    print("Sample stock price calculations:")
                    for date in sample_dates:
                        print(f"  {date}: ${stock_price_data[date]:.2f}")
            else:
                # No stock price data available - proceed without price conversion
                pass
        except Exception as e:
            print(f"Warning: Could not extract stock price data: {str(e)}")
        
        # Create visualizations
        os.makedirs(output_dir, exist_ok=True)
        
        # Create two separate charts: one for shares, one for debt
        plt.style.use('default')  # Clean, professional style
        
        # Sort dates chronologically - create a custom sort function
        def date_sort_key(date_str):
            """Sort dates like Q1 2023, Q2 2023, etc. chronologically"""
            try:
                if 'Q' in date_str and len(date_str.split()) == 2:
                    quarter, year = date_str.split()
                    quarter_num = int(quarter[1])  # Extract number from Q1, Q2, etc.
                    year_num = int(year)
                    return (year_num, quarter_num)
                else:
                    return (2000, 1)  # Default for unparseable dates
            except:
                return (2000, 1)
        

        # --- SHARES CSV LOGIC ---
        data_dir = os.path.abspath(os.path.join(output_dir, '..', 'data'))
        os.makedirs(data_dir, exist_ok=True)
        shares_csv_path = os.path.join(data_dir, f'{ticker.upper()}_shares_timeseries.csv')

        # --- Modularized shares CSV logic ---
        INCLUDE_KEYWORDS = ['stock', 'share', 'issuance', 'repurchase', 'equity']
        EXCLUDE_KEYWORDS = ['per share', 'shareholder equity']

        def should_include_metric(metric: str, balance_sheet_metrics) -> bool:
            """Return True if metric should be included in shares CSV export."""
            metric_lower = metric.lower()
            if any(ex in metric_lower for ex in EXCLUDE_KEYWORDS):
                return False
            if any(inc in metric_lower for inc in INCLUDE_KEYWORDS):
                return True
            if metric.strip() in balance_sheet_metrics:
                return True
            return False

        def build_shares_rows(shares_data, issuance_data, repurchase_data, balance_sheet_metrics):
            """Builds a list of dicts for shares CSV export."""
            return [
                {'Metric': metric, 'Date': date, 'Value': value}
                for data_dict in [shares_data, issuance_data, repurchase_data]
                for key, data in data_dict.items()
                for metric in [data.get('metric', key)]
                if should_include_metric(metric, balance_sheet_metrics)
                for date, value in zip(data.get('dates', []), data.get('values', []))
            ]

        def export_shares_csv(shares_rows, shares_csv_path):
            """Exports shares_rows to CSV, deduplicating and logging as needed."""
            if not shares_rows:
                return
            shares_df_export = pd.DataFrame(shares_rows)
            before = len(shares_df_export)
            shares_df_export = shares_df_export.drop_duplicates(subset=['Date', 'Metric'], keep='first')
            after = len(shares_df_export)
            if after < before:
                print(f"[EXPORT] Dropped {before - after} duplicate (Date, Metric) rows from shares export.")
            shares_df_export.to_csv(shares_csv_path, index=False)
            print(f"[EXPORT] Shares time series exported to: {shares_csv_path}")

        shares_rows = build_shares_rows(shares_data, issuance_data, repurchase_data, balance_sheet_metrics)
        export_shares_csv(shares_rows, shares_csv_path)

        # Always use the exported shares time series CSV for chart generation if it exists
        def load_and_check_shares_csv(shares_csv_path):
            """Load shares CSV, print duplicate info, and return DataFrame or None."""
            if not os.path.exists(shares_csv_path):
                return None
            try:
                shares_df = pd.read_csv(shares_csv_path)
                print(f"[INFO] Loaded shares time series from CSV: {shares_csv_path}")
                dupes = shares_df.duplicated(subset=['Date', 'Metric'], keep=False)
                if dupes.any():
                    print("[DEBUG] Duplicates found in shares_df immediately after loading CSV:")
                    print(shares_df.loc[dupes, ['Date', 'Metric', 'Value']])
                else:
                    print("[DEBUG] No duplicates in shares_df immediately after loading CSV.")
                return shares_df
            except Exception as e:
                print(f"[ERROR] Failed to load shares CSV: {e}")
                return None

        shares_df = load_and_check_shares_csv(shares_csv_path)
        print(f"[DEBUG] shares_df shape: {shares_df.shape if shares_df is not None else None}")
        if shares_df is not None:
            print(f"[DEBUG] shares_df head:\n{shares_df.head()}")

        def load_and_check_debt_csv(debt_csv_path):
            """Load debt CSV, print duplicate info, and return DataFrame or None."""
            if not os.path.exists(debt_csv_path):
                return None
            try:
                debt_df = pd.read_csv(debt_csv_path)
                print(f"[INFO] Loaded debt time series from CSV: {debt_csv_path}")
                dupes = debt_df.duplicated(subset=['Date', 'Metric'], keep=False)
                if dupes.any():
                    print("[DEBUG] Duplicates found in debt_df immediately after loading CSV:")
                    print(debt_df.loc[dupes, ['Date', 'Metric', 'Value']])
                else:
                    print("[DEBUG] No duplicates in debt_df immediately after loading CSV.")
                return debt_df
            except Exception as e:
                print(f"[ERROR] Failed to load debt CSV: {e}")
                return None

        debt_df = load_and_check_debt_csv(debt_csv_path)


        # CHART 1: SHARES ANALYSIS (lines only, always include 'stock' lines)
        if shares_df is not None and not shares_df.empty:
            print("[DEBUG] Entering shares chart plotting block.")
            dupes = shares_df.duplicated(subset=['Date', 'Metric'], keep=False)
            if dupes.any():
                print("[DEBUG] Duplicate (Date, Metric) pairs in shares_df before pivot:")
                print(shares_df.loc[dupes, ['Date', 'Metric', 'Value']])
                before = len(shares_df)
                shares_df = shares_df.drop_duplicates(subset=['Date', 'Metric'], keep='first')
                after = len(shares_df)
                print(f"[DEBUG] Dropped {before - after} duplicate rows from shares_df before pivot.")
            else:
                shares_df = shares_df.drop_duplicates(subset=['Date', 'Metric'], keep='first')
            shares_pivot = shares_df.pivot(index='Date', columns='Metric', values='Value')
            def quarter_sort_key(q):
                try:
                    qtr, yr = q.split()
                    return (int(yr), int(qtr[1]))
                except Exception:
                    return (9999, 9)
            sorted_dates = sorted(shares_pivot.index, key=quarter_sort_key)
            shares_pivot = shares_pivot.loc[sorted_dates]

            COLOR_PALETTES = [plt.get_cmap('tab10'), plt.get_cmap('Set2'), plt.get_cmap('Dark2'), plt.get_cmap('tab20')]
            def get_distinct_color(i):
                palette = COLOR_PALETTES[i // 10 % len(COLOR_PALETTES)]
                return palette(i % palette.N)

            # Define $-type and share-type columns, but exclude 'average common equity' from $-type
            dollar_keywords = ['value', 'equity', 'retained earnings', 'treasury', 'book', 'capital', 'cash', 'asset', 'liabilit', 'price', 'market']
            debt_keywords = ['debt issuance', 'debt issue', 'debt raised', 'debt proceeds', 'debt offering']
            dollar_cols = [col for col in shares_pivot.columns if (any(x in str(col).lower() for x in dollar_keywords) or any(alias in str(col) for alias in retained_earnings_aliases)) and 'average common equity' not in str(col).lower()]
            share_cols = [col for col in shares_pivot.columns if col not in dollar_cols and 'average common equity' not in str(col).lower() and not any(debt_kw in str(col).lower() for debt_kw in debt_keywords)]

            # Chart 1: $-type metrics
            if dollar_cols:
                fig_d, ax_d = plt.subplots(1, 1, figsize=(16, 10))
                fig_d.suptitle(f'{ticker.upper()} - Equity & $ Metrics', fontsize=24, fontweight='bold', y=0.98)
                plt.subplots_adjust(top=0.90, right=0.78)
                lines_plotted = 0
                y_min, y_max = None, None
                for i, col in enumerate(dollar_cols):
                    if shares_pivot[col].notna().any() and (shares_pivot[col] != 0).any():
                        color = get_distinct_color(i)
                        ax_d.plot(shares_pivot.index, shares_pivot[col]/1e6, marker='o', label=f"{col} ($)", color=color, linewidth=2)
                        lines_plotted += 1
                        col_min = (shares_pivot[col]/1e6).min()
                        col_max = (shares_pivot[col]/1e6).max()
                        y_min = col_min if y_min is None else min(y_min, col_min)
                        y_max = col_max if y_max is None else max(y_max, col_max)
                if lines_plotted == 0:
                    ax_d.text(0.5, 0.5, 'No data available for $ metrics', transform=ax_d.transAxes, fontsize=18, color='gray', ha='center', va='center')
                    ax_d.set_ylim(0, 1)
                else:
                    ax_d.set_ylim(y_min * 1.1 if y_min < 0 else 0, y_max * 1.1 if y_max > 0 else 1)
                ax_d.set_xticks(range(len(shares_pivot.index)))
                ax_d.set_xticklabels(shares_pivot.index, rotation=45, ha='right')
                ax_d.set_xlabel('Time Period', fontsize=16, fontweight='bold')
                ax_d.set_ylabel('Millions ($)', fontsize=16, fontweight='bold')
                ax_d.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
                ax_d.set_facecolor('#f7f7f7')
                handles_d, labels_d = ax_d.get_legend_handles_labels()
                if lines_plotted > 0:
                    ax_d.legend(handles_d, labels_d, bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=11, frameon=True, title='$ Metrics')
                plt.tight_layout(rect=[0, 0, 1, 0.93])
                dollar_chart_path = os.path.join(output_dir, f'{ticker.upper()}_shares_dollar_metrics.png')
                plt.savefig(dollar_chart_path, dpi=300, bbox_inches='tight')
                plt.close(fig_d)
                print(f"$ metrics chart saved to: {dollar_chart_path}")

            # Chart 2: share-type metrics
            if share_cols:
                fig_s, ax_s = plt.subplots(1, 1, figsize=(16, 10))
                fig_s.suptitle(f'{ticker.upper()} - Shares Outstanding & Share Metrics', fontsize=24, fontweight='bold', y=0.98)
                plt.subplots_adjust(top=0.90, right=0.78)
                lines_plotted = 0
                y_min, y_max = None, None
                import re
                for i, col in enumerate(share_cols):
                    col_lower = str(col).lower()
                    # Remove spaces, parentheses, and slashes for robust matching
                    col_clean = re.sub(r'[\s/()]+', '', col_lower)
                    # Exclude any column containing 'repaymentissuanceofdebt'
                    if 'repaymentissuanceofdebt' in col_clean:
                        continue
                    # Exclude 'stock based compensation', 'issuance/purchase of shares', and 'share based compensation of revenue' lines (not true share counts)
                    if (
                        'stock based compensation' in col_lower
                        or 'issuance/purchase of shares' in col_lower
                        or 'share based compensation of revenue' in col_lower
                    ):
                        continue
                    # Otherwise, plot as before
                    if shares_pivot[col].notna().any() and (shares_pivot[col] != 0).any():
                        color = get_distinct_color(i)
                        label = f"{col} (shares)"
                        ax_s.plot(shares_pivot.index, shares_pivot[col]/1e6, marker='o', label=label, color=color, linewidth=2)
                        lines_plotted += 1
                        col_min = (shares_pivot[col]/1e6).min()
                        col_max = (shares_pivot[col]/1e6).max()
                        y_min = col_min if y_min is None else min(y_min, col_min)
                        y_max = col_max if y_max is None else max(y_max, col_max)
                if lines_plotted == 0:
                    ax_s.text(0.5, 0.5, 'No data available for share metrics', transform=ax_s.transAxes, fontsize=18, color='gray', ha='center', va='center')
                    ax_s.set_ylim(0, 1)
                else:
                    ax_s.set_ylim(y_min * 1.1 if y_min < 0 else 0, y_max * 1.1 if y_max > 0 else 1)
                ax_s.set_xticks(range(len(shares_pivot.index)))
                ax_s.set_xticklabels(shares_pivot.index, rotation=45, ha='right')
                ax_s.set_xlabel('Time Period', fontsize=16, fontweight='bold')
                ax_s.set_ylabel('Shares (Millions)', fontsize=16, fontweight='bold')
                ax_s.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
                ax_s.set_facecolor('#f7f7f7')
                handles_s, labels_s = ax_s.get_legend_handles_labels()
                if lines_plotted > 0:
                    ax_s.legend(handles_s, labels_s, bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=11, frameon=True, title='Share Metrics')
                plt.tight_layout(rect=[0, 0, 1, 0.93])
                shares_chart_path = os.path.join(output_dir, f'{ticker.upper()}_shares_share_metrics.png')
                plt.savefig(shares_chart_path, dpi=300, bbox_inches='tight')
                plt.close(fig_s)
                print(f"Share metrics chart saved to: {shares_chart_path}")
        else:
            print("[DEBUG] shares_df is empty or None, skipping shares chart plot.")

        # CHART 2: DEBT ANALYSIS (lines only)
        if debt_df is not None and not debt_df.empty:
            # Debug: print duplicate (Date, Metric) pairs before deduplication
            dupes = debt_df.duplicated(subset=['Date', 'Metric'], keep=False)
            if dupes.any():
                print("[DEBUG] Duplicate (Date, Metric) pairs in debt_df before pivot:")
                print(debt_df.loc[dupes, ['Date', 'Metric', 'Value']])
                before = len(debt_df)
                debt_df = debt_df.drop_duplicates(subset=['Date', 'Metric'], keep='first')
                after = len(debt_df)
                print(f"[DEBUG] Dropped {before - after} duplicate rows from debt_df before pivot.")
            else:
                debt_df = debt_df.drop_duplicates(subset=['Date', 'Metric'], keep='first')
            pivot_df = debt_df.pivot(index='Date', columns='Metric', values='Value')
            def quarter_sort_key(q):
                try:
                    qtr, yr = q.split()
                    return (int(yr), int(qtr[1]))
                except Exception:
                    return (9999, 9)
            sorted_dates = sorted(pivot_df.index, key=quarter_sort_key)
            pivot_df = pivot_df.loc[sorted_dates]
            debt_timeline = list(pivot_df.index)
            debt_date_to_x = {date: i for i, date in enumerate(debt_timeline)}
            fig2, ax2 = plt.subplots(1, 1, figsize=(16, 10))
            fig2.suptitle(f'{ticker.upper()} - Debt Activity Analysis', fontsize=24, fontweight='bold', y=0.98)
            plt.subplots_adjust(top=0.90)
            exclude_labels = [
                'shareholders equity and liabilities (total)',
                'assets liabilities change (total)'
            ]
            plot_cols = [col for col in pivot_df.columns if all(excl not in str(col).lower() for excl in exclude_labels)]
            for i, col in enumerate(plot_cols):
                color = get_distinct_color(i)
                ax2.plot(pivot_df.index, pivot_df[col]/1e6, marker='o', label=col, color=color, linewidth=2)
            # Remove excluded labels from legend
            handles, labels = ax2.get_legend_handles_labels()
            filtered = [
                (h, l) for h, l in zip(handles, labels)
                if all(excl not in str(l).lower() for excl in exclude_labels)
            ]
            if filtered:
                handles, labels = zip(*filtered)
                ax2.legend(handles, labels, bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=11, frameon=True, title='Debt Metrics & Activity')
            # Add the explanatory note after the legend
            explanation = (
                "Abbreviations:\n"
                "• TL = TC + TNC\n"
                "• TC/TNC = sum(components)\n"
                "(TL: Total Liabilities, TC: Total Current, TNC: Total Non-Current)"
            )
            # Place the note in the white space below the legend
            plt.subplots_adjust(right=0.78)
            fig2.text(0.80, 0.40, explanation, ha='left', va='top', fontsize=10, style='italic', alpha=0.8, transform=fig2.transFigure, wrap=True)
            ax2.set_xticks(range(len(pivot_df.index)))
            ax2.set_xticklabels(pivot_df.index, rotation=45, ha='right')
            ax2.set_xlabel('Time Period', fontsize=16, fontweight='bold')
            ax2.set_ylabel('Amount (Millions)', fontsize=16, fontweight='bold')
            ax2.grid(True, alpha=0.5, linestyle='--', linewidth=0.7)
            ax2.set_facecolor('#f7f7f7')
            handles, labels = ax2.get_legend_handles_labels()
            unique = dict()
            for h, l in zip(handles, labels):
                if l not in unique:
                    unique[l] = h
            ax2.legend(unique.values(), unique.keys(), bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=12, frameon=True, title='Debt Metrics & Activity')
            plt.tight_layout(rect=[0, 0, 1, 0.93])
            debt_chart_path = os.path.join(output_dir, f'{ticker.upper()}_debt_analysis.png')
            plt.savefig(debt_chart_path, dpi=300, bbox_inches='tight')
            print(f"Debt chart saved to: {debt_chart_path}")
            plt.close(fig2)
            # Ensure the figure is closed before any new chart is created

            # CHART 1B: ISSUANCE/REPURCHASE BARS (separate chart)
            if any('issuance' in col.lower() or 'repurchase' in col.lower() for col in pivot_df.columns):
                fig1, ax1 = plt.subplots(1, 1, figsize=(16, 10))
                fig1.suptitle(f'{ticker.upper()} - Shares Outstanding & Equity Metrics', fontsize=24, fontweight='bold', y=0.98)
                plt.subplots_adjust(top=0.90)
                lines_plotted = 0
                y_min, y_max = None, None
                for i, col in enumerate(shares_pivot.columns):
                    if shares_pivot[col].notna().any() and (shares_pivot[col] != 0).any():
                        color = get_distinct_color(i)
                        ax1.plot(shares_pivot.index, shares_pivot[col]/1e6, marker='o', label=col, color=color, linewidth=2)
                        lines_plotted += 1
                        col_min = (shares_pivot[col]/1e6).min()
                        col_max = (shares_pivot[col]/1e6).max()
                        y_min = col_min if y_min is None else min(y_min, col_min)
                        y_max = col_max if y_max is None else max(y_max, col_max)
                    color = bar_palette(i % bar_palette.N)
                    bar = ax2.bar(x, vals_plot, 0.6, label=col, color=color, alpha=0.7, zorder=2)
                    for idx, val in enumerate(vals_plot):
                        if abs(val) > 0:
                            ax2.annotate(f"{val:.2f}", (idx, vals_plot[idx]), textcoords="offset points", xytext=(0,3), ha='center', fontsize=8, color=color)
                for i, col in enumerate(repurchase_cols):
                    vals = pivot_df[col].abs()
                    vals_plot = []
                    for idx, v in enumerate(vals):
                        period = pivot_df.index[idx]
                        price = stock_price_data.get(period)
                        if price and price > 0:
                            val_millions = v / price / 1e6
                            vals_plot.append(val_millions)
                        else:
                            val_millions = v / 1e6 if vals.max() > 1e5 else v
                            vals_plot.append(val_millions)
                    color = bar_palette((i + len(issuance_cols)) % bar_palette.N)
                    bar = ax2.bar(x, vals_plot, 0.6, label=col, color=color, alpha=0.7, zorder=2, bottom=None)
                    for idx, val in enumerate(vals_plot):
                        if abs(val) > 0:
                            ax2.annotate(f"{val:.2f}", (idx, vals_plot[idx]), textcoords="offset points", xytext=(0,3), ha='center', fontsize=8, color=color)
                ax2.set_xticks(range(len(pivot_df.index)))
                ax2.set_xticklabels(pivot_df.index, rotation=45, ha='right')
                ax2.set_xlabel("Time Period", fontsize=13, fontweight='bold')
                ax2.set_ylabel("Issuance/Repurchase (Millions of Shares)", fontsize=13, fontweight='bold')
                ax2.grid(True, alpha=0.3, linestyle='--', linewidth=0.7)
                ax2.set_facecolor('#f7f7f7')
                ax2.set_ylim(bottom=0)
                handles2, labels2 = ax2.get_legend_handles_labels()
                ax2.legend(handles2, labels2, bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=11, frameon=True, title='Issuance/Repurchase')
                plt.tight_layout(rect=[0, 0, 1, 0.93])
                issuance_chart_path = os.path.join(output_dir, f'{ticker}_issuance_repurchase_analysis.png')
                plt.savefig(issuance_chart_path, dpi=300, bbox_inches='tight')
                plt.close(fig2)
                print(f"Issuance/Repurchase chart saved to: {issuance_chart_path}")
        elif shares_data or issuance_data or repurchase_data:
            fig1, ax1 = plt.subplots(1, 1, figsize=(16, 10))
            fig1.suptitle(f'{ticker.upper()} - Shares Outstanding Analysis', fontsize=24, fontweight='bold', y=0.98)
            
            # Add more space at the top
            plt.subplots_adjust(top=0.92)
            
            # Find unique dates for shares data only
            shares_dates = set()
            for data_dict in [shares_data, issuance_data, repurchase_data]:
                for data in data_dict.values():
                    shares_dates.update(data['dates'])
            
            shares_timeline = sorted(list(shares_dates), key=date_sort_key)
            shares_date_to_x = {date: i for i, date in enumerate(shares_timeline)}
            # Always define shares_timeline_recent for downstream code
            if len(shares_timeline) > 12:
                shares_timeline_recent = shares_timeline[-12:]
            else:
                shares_timeline_recent = shares_timeline
            
            # Enhanced color palette, line styles, and marker shapes for clarity
            color_palette = plt.get_cmap('tab20')
            line_styles = ['-', '--', '-.', ':']
            marker_styles = ['o', 's', 'D', '^', 'v', '<', '>', 'P', 'X', '*', 'h', 'H', '+', 'x', 'd', '|', '_']
            style_cycle = itertools.cycle([(c, ls, m) for c in color_palette.colors for ls in line_styles for m in marker_styles])
            label_seen = set()
            for i, (key, data) in enumerate(shares_data.items()):
                values = data['values']
                dates = data['dates']
                date_value_pairs = list(zip(dates, [v/1e6 for v in values]))
                date_value_pairs.sort(key=lambda x: date_sort_key(x[0]))
                y_values = []
                for date in shares_timeline_recent:
                    found = False
                    for d, v in date_value_pairs:
                        if d == date:
                            y_values.append(v)
                            found = True
                            break
                    if not found:
                        y_values.append(0)
                x_positions = list(range(len(shares_timeline_recent)))
                if any(y_values):
                    label = data['metric'][:40] if len(data['metric']) <= 40 else data['metric'][:37] + '...'
                    if label in label_seen:
                        continue
                    label_seen.add(label)
                    color, line_style, marker = next(style_cycle)
                    ax1.plot(x_positions, y_values, marker=marker, label=label, color=color,
                           linewidth=2.5, markersize=7, linestyle=line_style, alpha=0.85)
        
            # Minimal, professional, clean shares chart
            fig, ax = plt.subplots(figsize=(14, 8))
            fig.suptitle(f"{ticker.upper()} - Shares Outstanding Analysis", fontsize=22, fontweight='bold', y=0.98)
            ax.set_title("Historical Shares Outstanding (Millions)", fontsize=14, fontweight='normal', pad=12)
            ax.text(0.5, 1.04, "Each line represents a unique share metric. Markers and colors distinguish metrics.",
                    ha='center', va='center', transform=ax.transAxes, fontsize=11, style='italic', alpha=0.7)

            color_palette = plt.get_cmap('tab10')
            # Ensure shares_rows is a DataFrame before iterating
            # Removed duplicate local import; use global import
            if isinstance(shares_rows, list):
                if len(shares_rows) > 0 and isinstance(shares_rows[0], dict):
                    shares_rows = pd.DataFrame(shares_rows)
                else:
                    shares_rows = pd.DataFrame()
            for i, (idx, row) in enumerate(shares_rows.iterrows()):
                label = str(row.iloc[0])
                period_to_value = {str(col): val for col, val in zip(shares_rows.columns[1:], row.iloc[1:])}
                values_aligned = [period_to_value.get(str(period), float('nan')) for period in shares_timeline_recent]
                x_positions = list(range(len(shares_timeline_recent)))
                if any([v is not None and not (isinstance(v, float) and (v != v)) for v in values_aligned]):
                    ax.plot(
                        x_positions,
                        values_aligned,
                        marker='o',
                        label=label,
                        color=color_palette(i % 10),
                        linewidth=2
                    )

            ax.set_xlim(-0.5, len(shares_timeline_recent) - 0.5)
            ax.set_xticks(range(len(shares_timeline_recent)))
            ax.set_xticklabels(shares_timeline_recent, rotation=45, ha='right')
            ax.set_xlabel("Time Period", fontsize=13, fontweight='bold')
            ax.set_ylabel("Shares (Millions)", fontsize=13, fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.7)
            ax.set_facecolor('#f7f7f7')

            # Deduplicate legend entries
            handles, labels = ax.get_legend_handles_labels()
            unique = dict()
            for h, l in zip(handles, labels):
                if l not in unique:
                    unique[l] = h
            ax.legend(unique.values(), unique.keys(), bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=11, frameon=True, title='Share Metrics')

            plt.tight_layout(rect=[0, 0, 1, 0.93])
            shares_chart_path = os.path.join(output_dir, f'{ticker.upper()}_shares_analysis.png')
            plt.savefig(shares_chart_path, dpi=300, bbox_inches='tight')
            plt.close(fig)
            print(f"Shares chart saved to: {shares_chart_path}")
        
        # CHART 2: DEBT ANALYSIS

        # CHART 2: DEBT ANALYSIS (always use the exported CSV for plotting if it exists)
        data_dir = os.path.abspath(os.path.join(output_dir, '..', 'data'))
        os.makedirs(data_dir, exist_ok=True)
        debt_csv_path = os.path.join(data_dir, f'{ticker.upper()}_debt_timeseries.csv')
        debt_df = None
        if os.path.exists(debt_csv_path):
            try:
                debt_df = pd.read_csv(debt_csv_path)
                print(f"[INFO] Loaded debt time series from CSV: {debt_csv_path}")
            except Exception as e:
                print(f"[ERROR] Failed to load debt CSV: {e}")

        if debt_df is not None and not debt_df.empty:
            # Strip whitespace from Date values
            debt_df['Date'] = debt_df['Date'].astype(str).str.strip()
            # Pivot the DataFrame to have dates as x-axis and metrics as lines
            pivot_df = debt_df.pivot(index='Date', columns='Metric', values='Value')
            # Debug: print index and columns
            print('[DEBUG] Debt pivot_df index:', list(pivot_df.index))
            print('[DEBUG] Debt pivot_df columns:', list(pivot_df.columns))
            print('[DEBUG] Debt pivot_df head:\n', pivot_df.head())

            # Check for all-NaN or all-zero columns and print min/max
            for col in pivot_df.columns:
                all_nan = pivot_df[col].isna().all()
                all_zero = (pivot_df[col].fillna(0) == 0).all()
                min_val = pivot_df[col].min()
                max_val = pivot_df[col].max()
                print(f"[DEBUG] Column '{col}': all_nan={all_nan}, all_zero={all_zero}, min={min_val}, max={max_val}")

            # Sort index (Date) in true chronological order: Q1-Q4 for each year ascending
            def quarter_sort_key(q):
                try:
                    qtr, yr = q.split()
                    return (int(yr), int(qtr[1]))
                except Exception:
                    return (9999, 9)
            sorted_dates = sorted(pivot_df.index, key=quarter_sort_key)
            pivot_df = pivot_df.loc[sorted_dates]

            fig2, ax2 = plt.subplots(1, 1, figsize=(16, 10))
            fig2.suptitle(f'{ticker.upper()} - Debt Activity Analysis', fontsize=24, fontweight='bold', y=0.98)
            # Add explanatory text about field relationships
            explanation = (
                'Note: All items from the CSV are shown as lines. Lines may start/end at different times based on data availability.\n'
                'Relationships:\n'
                '  - Total liabilities = Total current liabilities + Total non-current liabilities\n'
                '  - Total current liabilities = sum of current liability components (e.g., Other current liabilities)\n'
                '  - Total non-current liabilities = sum of non-current liability components (e.g., Long Term Tax Liability (Deferred), Non-current Liabilities (Other), Pension and Post-Retirement Liabilities)'
            )
            fig2.text(0.5, 0.94, explanation, ha='center', fontsize=11, style='italic', alpha=0.7, wrap=True)
            plt.subplots_adjust(top=0.90)
            color_palettes = [plt.get_cmap('tab10'), plt.get_cmap('Set2'), plt.get_cmap('Dark2'), plt.get_cmap('tab20')]
            def get_distinct_color(i):
                palette = color_palettes[i // 10 % len(color_palettes)]
                return palette(i % palette.N)
            lines_plotted = 0
            x_positions = list(range(len(pivot_df.index)))
            date_labels = list(pivot_df.index)
            # Plot all columns from the CSV as separate lines
            for i, col in enumerate(pivot_df.columns):
                y_values = (pivot_df[col]/1e6).values  # Plot in millions
                if np.any(~np.isnan(y_values)) and not np.all(np.nan_to_num(y_values) == 0):
                    # print(f"[PLOT DEBUG] Plotting column: {col}")
                    # print(f"[PLOT DEBUG] x_positions: {x_positions}")
                    # print(f"[PLOT DEBUG] y_values: {y_values}")
                    ax2.plot(
                        x_positions,
                        y_values,
                        marker='o',
                        label=col,
                        color=get_distinct_color(i),
                        linewidth=2,
                        markersize=6,
                        alpha=0.85
                    )
                    lines_plotted += 1
            if lines_plotted == 0:
                ax2.text(0.5, 0.5, 'No data available for selected debt metrics',
                         transform=ax2.transAxes, fontsize=18, color='gray', ha='center', va='center')
                ax2.set_ylim(0, 1)
            else:
                ax2.set_ylim(bottom=0)
            # Save after plotting all lines
            # step1_path = os.path.join(output_dir, f'{ticker}_debt_analysis_step1.png')
            # plt.savefig(step1_path, dpi=300, bbox_inches='tight')
            # print(f"[STEP1] Debt chart saved to: {step1_path}")
            ax2.set_xticks(x_positions)
            ax2.set_xticklabels(date_labels, rotation=45, ha='right')
            ax2.set_xlabel('Time Period', fontsize=16, fontweight='bold')
            ax2.set_ylabel('Amount (Millions)', fontsize=16, fontweight='bold')
            ax2.grid(True, alpha=0.7, linestyle='--', linewidth=1.2)
            ax2.set_facecolor('#f7f7f7')
            # Save after formatting
            # step2_path = os.path.join(output_dir, f'{ticker}_debt_analysis_step2.png')
            # plt.savefig(step2_path, dpi=300, bbox_inches='tight')
            # print(f"[STEP2] Debt chart saved to: {step2_path}")
            handles, labels = ax2.get_legend_handles_labels()
            unique = dict()
            for h, l in zip(handles, labels):
                if l not in unique:
                    unique[l] = h
            if lines_plotted > 0:
                ax2.legend(unique.values(), unique.keys(), bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=12, frameon=True, title='Debt Metrics & Activity')
            plt.tight_layout(rect=[0, 0, 1, 0.93])
            # Save after legend
            # step3_path = os.path.join(output_dir, f'{ticker}_debt_analysis_step3.png')
            # plt.savefig(step3_path, dpi=300, bbox_inches='tight')
            # print(f"[STEP3] Debt chart saved to: {step3_path}")
            debt_chart_path = os.path.join(output_dir, f'{ticker}_debt_analysis.png')
            plt.savefig(debt_chart_path, dpi=300, bbox_inches='tight')
            plt.close(fig2)
            print(f"Debt chart saved to: {debt_chart_path}")

        
        # Print detailed summary to console
        print(f"\n=== {ticker.upper()} SHARES OUTSTANDING SUMMARY ===")
        
        # Group by sheet type for better organization
        balance_sheet_data = {}
        income_statement_data = {}
        other_data = {}
        
        for key, data in shares_data.items():
            sheet = data['sheet'].lower()
            metric = data['metric']
            current = data['values'][0] if data['values'] else 0
            
            if 'balance' in sheet:
                balance_sheet_data[metric] = current
            elif 'income' in sheet:
                income_statement_data[metric] = current
            else:
                other_data[metric] = current
        
        if balance_sheet_data:
            print("\nBalance Sheet (Shares Outstanding):")
            for metric, value in balance_sheet_data.items():
                print(f"  {metric}: {value:,.0f} shares ({value/1e6:.1f}M)")
        
        if income_statement_data:
            print("\nIncome Statement (Weighted Average Shares):")
            for metric, value in income_statement_data.items():
                print(f"  {metric}: {value:,.0f} shares ({value/1e6:.1f}M)")
        
        if other_data:
            print("\nOther Share Metrics:")
            for metric, value in other_data.items():
                print(f"  {metric}: {value:,.0f} shares ({value/1e6:.1f}M)")
        
        # Key insights
        print(f"\n=== KEY INSIGHTS ===")
        if balance_sheet_data and income_statement_data:
            balance_max = max(balance_sheet_data.values()) if balance_sheet_data else 0
            income_max = max(income_statement_data.values()) if income_statement_data else 0
            
            if balance_max > income_max * 1.1:  # More than 10% difference
                print(f"NOTICE: Balance sheet shows {balance_max/1e6:.1f}M shares outstanding")
                print(f"        Income statement shows {income_max/1e6:.1f}M weighted average shares")
                print(f"        Difference: {(balance_max-income_max)/1e6:.1f}M shares ({((balance_max-income_max)/income_max*100):.1f}%)")
                print("        This suggests significant share issuance during reporting periods")
        
        return True
        
    except Exception as e:
        print(f"Error in shares outstanding analysis: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def load_data(ticker=None):
    print("[DEBUG] >>>>> ENTERED load_data in charts.py <<<<<")
    """Load both annual and quarterly CSV data for a specific ticker."""
    try:
        # import glob
        # import os

        # Use provided ticker or detect it
        if not ticker:
            ticker = detect_ticker_symbol()

        # Try both uppercase and lowercase for robust file matching
        clean_ticker_lower = ticker.lower().replace('.', '') if ticker and ticker != "TICKER" else None
        clean_ticker_upper = ticker.upper().replace('.', '') if ticker and ticker != "TICKER" else None

        # Search for annual data files - prioritize specific ticker files
        annual_files = []
        # Try both lowercase and uppercase patterns for ticker
        for clean_ticker in filter(None, [clean_ticker_lower, clean_ticker_upper]):
            specific_patterns = [
                f'data/owner_earnings_annual_{clean_ticker}.csv',
                f'owner_earnings_annual_{clean_ticker}.csv',
                f'./data/owner_earnings_annual_{clean_ticker}.csv',
                f'../data/owner_earnings_annual_{clean_ticker}.csv',
                f'marketswimmer/gui/data/owner_earnings_annual_{clean_ticker}.csv'
            ]
            for pattern in specific_patterns:
                files = glob.glob(pattern)
                if files:
                    annual_files.extend(files)
                    print(f"[DEBUG] Found ticker-specific files with pattern '{pattern}': {files}")
                    break  # Use first match for specific ticker
            if annual_files:
                break

        # If no specific files found, search for any files
        if not annual_files:
            general_patterns = [
                'data/owner_earnings_annual_*.csv',
                'owner_earnings_annual_*.csv', 
                './data/owner_earnings_annual_*.csv',
                '../data/owner_earnings_annual_*.csv',
                'marketswimmer/gui/data/owner_earnings_annual_*.csv'
            ]
            
            for pattern in general_patterns:
                files = glob.glob(pattern)
                if files:
                    annual_files.extend(files)
                    print(f"[DEBUG] General pattern '{pattern}' found: {files}")
        
        # Remove duplicates and sort by modification time (most recent first)
        annual_files = list(set(annual_files))
        if annual_files:
            annual_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        # Fallback to old filename format
        if not annual_files:
            fallback_patterns = [
                'data/owner_earnings_financials_annual.csv',
                'owner_earnings_financials_annual.csv'
            ]
            for pattern in fallback_patterns:
                files = glob.glob(pattern)
                annual_files.extend(files)
        
        if not annual_files:
            print("[ERROR] No annual data files found in any location")
            print(f"[DEBUG] Current directory contents: {os.listdir('.')}")
            if os.path.exists('data'):
                print(f"[DEBUG] Data directory contents: {os.listdir('data')}")
            return None, None
        
        annual_path = annual_files[0]  # Use the most recent file
        print(f"[DEBUG] Found annual files: {annual_files}")
        print(f"[DEBUG] Using most recent annual file: {annual_path}")
        
        annual_df = pd.read_csv(annual_path)
        # Strip whitespace from all column names for robustness
        annual_df.columns = [col.strip() for col in annual_df.columns]
        # Prefer Non-Bank, else Bank, for 'Owner Earnings'
        if 'Owner Earnings' not in annual_df.columns:
            if 'Owner Earnings (Non-Bank)' in annual_df.columns:
                annual_df['Owner Earnings'] = annual_df['Owner Earnings (Non-Bank)']
            elif 'Owner Earnings (Bank)' in annual_df.columns:
                annual_df['Owner Earnings'] = annual_df['Owner Earnings (Bank)']
        print(f"[DEBUG] Columns in annual_df after loading: {list(annual_df.columns)}")
        if 'Owner Earnings' not in annual_df.columns:
            print("[ERROR] 'Owner Earnings' column is missing after attempted aliasing!")
            print("[DEBUG] Available columns:", list(annual_df.columns))
            raise ValueError("Critical: 'Owner Earnings' column is missing from annual data. Check your CSV headers and aliasing logic.")
        print(f"[OK] Loaded annual data: {len(annual_df)} years from {annual_path}")
        
        # Search for quarterly data files - prioritize specific ticker files
        quarterly_files = []
        if clean_ticker:
            specific_patterns = [
                f'owner_earnings_quarterly_{clean_ticker}.csv',
                f'./data/owner_earnings_quarterly_{clean_ticker}.csv',
                f'../data/owner_earnings_quarterly_{clean_ticker}.csv',
                f'marketswimmer/gui/data/owner_earnings_quarterly_{clean_ticker}.csv'
            ]
            
            for pattern in specific_patterns:
                files = glob.glob(pattern)
                if files:
                    quarterly_files.extend(files)
                    print(f"[DEBUG] Found quarterly ticker-specific files with pattern '{pattern}': {files}")
                    break  # Use first match for specific ticker
        
        # If no specific files found, search for any quarterly files
        if not quarterly_files:
            general_patterns = [
                'data/owner_earnings_quarterly_*.csv',
                'owner_earnings_quarterly_*.csv',
                './data/owner_earnings_quarterly_*.csv',
                '../data/owner_earnings_quarterly_*.csv',
                'marketswimmer/gui/data/owner_earnings_quarterly_*.csv'
            ]
            
            for pattern in general_patterns:
                files = glob.glob(pattern)
                if files:
                    quarterly_files.extend(files)
                    print(f"[DEBUG] Quarterly general pattern '{pattern}' found: {files}")
        
        # Remove duplicates and sort by modification time
        quarterly_files = list(set(quarterly_files))
        if quarterly_files:
            quarterly_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        # Fallback to old filename format
        if not quarterly_files:
            fallback_patterns = [
                'data/owner_earnings_financials_quarterly.csv',
                'owner_earnings_financials_quarterly.csv'
            ]
            for pattern in fallback_patterns:
                files = glob.glob(pattern)
                quarterly_files.extend(files)
            
        if not quarterly_files:
            print("[ERROR] No quarterly data files found in any location")
            print(f"[DEBUG] Searched quarterly patterns for ticker: {clean_ticker}")
            return None, None
        
        quarterly_path = quarterly_files[0]  # Use the most recent file
        print(f"[DEBUG] Found quarterly files: {quarterly_files}")
        print(f"[DEBUG] Using most recent quarterly file: {quarterly_path}")
        quarterly_df = pd.read_csv(quarterly_path)
        print(f"[OK] Loaded quarterly data: {len(quarterly_df)} quarters from {quarterly_path}")
        
        return annual_df, quarterly_df
        
    except Exception as e:
        print(f"[ERROR] Error loading data: {e}")
        import traceback
        print(f"[DEBUG] Traceback: {traceback.format_exc()}")
        return None, None
        print(f"[DEBUG] Found quarterly files: {quarterly_files}")
        print(f"[DEBUG] Using most recent quarterly file: {quarterly_path}")
        quarterly_df = pd.read_csv(quarterly_path)
        print(f"[OK] Loaded quarterly data: {len(quarterly_df)} quarters from {quarterly_path}")
        
        return annual_df, quarterly_df
    
    except FileNotFoundError as e:
        print(f"[ERROR] Error loading CSV files: {e}")
        print("[INFO] Make sure to run owner_earnings_fixed.py first to generate the CSV files")
        print("[INFO] CSV files should be in the 'data/' directory")
        return None, None

def prepare_quarterly_data(df):
    # Ensure Stock-Based Compensation column exists and fill missing with 0
    if 'Stock-Based Compensation' in df.columns:
        df['stock_based_comp_millions'] = df['Stock-Based Compensation'].fillna(0) / 1_000_000
    elif 'stock_based_comp_millions' not in df.columns:
        df['stock_based_comp_millions'] = 0
    """Prepare quarterly data for plotting."""
    # Convert period to datetime for better plotting
    df = df.copy()
    
    print(f"[DEBUG] Raw quarterly data shape: {df.shape}")
    print(f"[DEBUG] Period column sample values: {df['Period'].head().tolist()}")
    print(f"[DEBUG] Period column data types: {df['Period'].dtype}")
    
    # Ensure Period column is string type for string operations
    df['Period'] = df['Period'].astype(str)
    print(f"[DEBUG] Period column after string conversion: {df['Period'].head().tolist()}")
    
    # Check if this is actually annual data masquerading as quarterly data
    period_values = df['Period'].unique()
    is_annual_data = all(len(p) == 4 and p.isdigit() for p in period_values)
    
    if is_annual_data:
        print(f"[WARNING] Detected annual data in quarterly file - treating as annual")
        # This is annual data, so just parse as years
        df['year'] = df['Period'].astype(int)
        df['quarter'] = 2  # Use Q2 as a middle-of-year approximation
        df['date'] = pd.to_datetime(df[['year']].assign(month=7, day=1))  # July 1st
        print(f"[DEBUG] Converted annual-as-quarterly data: {df['date'].head().tolist()}")
    else:
        # Extract year and quarter from Period (format should be like "2024Q1")
        try:
            # Handle different Period formats more robustly
            print(f"[DEBUG] Attempting to parse quarterly Period values: {df['Period'].unique()}")
            
            if df['Period'].str.contains('Q').any():
                # Format like "2024Q1"
                df['year'] = df['Period'].str[:4].astype(int)
                df['quarter'] = df['Period'].str[-1].astype(int)
            elif df['Period'].str.contains('-').any():
                # Format like "2024-Q1" or "Q1-2024"
                # Try to extract 4-digit year and 1-digit quarter
                year_pattern = df['Period'].str.extract(r'(\d{4})')
                quarter_pattern = df['Period'].str.extract(r'Q(\d)')
                df['year'] = year_pattern[0].astype(int)
                df['quarter'] = quarter_pattern[0].astype(int)
            else:
                # Fallback: try to parse as much as possible
                print(f"[WARNING] Unknown Period format, attempting generic parsing")
                # Try to extract any 4-digit number as year
                year_match = df['Period'].str.extract(r'(\d{4})')
                if not year_match[0].isna().all():
                    df['year'] = year_match[0].astype(int)
                else:
                    df['year'] = 2024  # Default year
                
                # Try to extract quarter number
                quarter_match = df['Period'].str.extract(r'(\d)')
                if not quarter_match[0].isna().all():
                    df['quarter'] = quarter_match[0].astype(int)
                else:
                    df['quarter'] = 1  # Default quarter
            
            print(f"[DEBUG] Extracted years: {df['year'].tolist()}")
            print(f"[DEBUG] Extracted quarters: {df['quarter'].tolist()}")
            
            # Validate extracted values
            if df['year'].isna().any() or df['quarter'].isna().any():
                raise ValueError("Failed to extract valid year/quarter values")
            if (df['quarter'] < 1).any() or (df['quarter'] > 4).any():
                print(f"[WARNING] Invalid quarter values found: {df['quarter'].unique()}")
                df['quarter'] = df['quarter'].clip(1, 4)  # Clamp to valid range
                
        except Exception as e:
            print(f"[ERROR] Failed to extract year/quarter: {e}")
            print(f"[DEBUG] Period values causing issues: {df['Period'].unique()}")
            # Create fallback values to prevent complete failure
            df['year'] = 2024
            df['quarter'] = 1
            print(f"[WARNING] Using fallback year/quarter values")
        
        # Create a proper date column
        try:
            df['date'] = pd.to_datetime(df[['year']].assign(month=(df['quarter']-1)*3+1, day=1))
            print(f"[DEBUG] Successfully created date column: {df['date'].head().tolist()}")
        except Exception as e:
            print(f"[ERROR] Failed to create date column: {e}")
            print(f"[DEBUG] Year values: {df['year'].tolist()}")
            print(f"[DEBUG] Quarter values: {df['quarter'].tolist()}")
            # Create a simple date column based on just the year
            df['date'] = pd.to_datetime(df['year'], format='%Y')
            print(f"[WARNING] Using year-only dates: {df['date'].head().tolist()}")
    
    # Convert to millions for better readability - use the actual CSV column names
    financial_cols_map = {
        'Net Income': 'net_income',
        'Depreciation': 'depreciation', 
        'CapEx': 'capex',
        'Working Capital Change': 'working_capital_change',
        'Owner Earnings': 'owner_earnings',
        'Owner Earnings (Bank)': 'owner_earnings_bank',
        'Owner Earnings (Non-Bank)': 'owner_earnings_nonbank'
    }
    for csv_col, standard_col in financial_cols_map.items():
        if csv_col in df.columns:
            df[f'{standard_col}_millions'] = df[csv_col] / 1_000_000

    # Ensure 'owner_earnings_millions' exists for downstream code
    if 'owner_earnings_millions' not in df.columns:
        if 'owner_earnings_bank_millions' in df.columns:
            df['owner_earnings_millions'] = df['owner_earnings_bank_millions']
        elif 'owner_earnings_nonbank_millions' in df.columns:
            df['owner_earnings_millions'] = df['owner_earnings_nonbank_millions']

    # Sort by date for proper chronological plotting
    df = df.sort_values('date')
    return df

def prepare_annual_data(df):
    """Prepare annual data for plotting with robust error handling."""
    df = df.copy()
    
    print(f"[DEBUG] Annual Period column: {df['Period'].head().tolist()}")
    print(f"[DEBUG] Annual Period dtypes: {df['Period'].dtype}")
    
    # Robustly parse annual periods, supporting 'YYYY', 'YYYYQ1', and similar
    import re
    period_col = df['Period'].astype(str)
    date_list = []
    for period in period_col:
        # Try to match 'YYYYQ1', 'YYYYQ4', etc.
        m = re.match(r"(\d{4})Q(\d)", period)
        if m:
            year = int(m.group(1))
            quarter = int(m.group(2))
            # Fiscal year-end: Q1 = Jan (prior year), Q4 = Dec (current year)
            # For MarketSwimmer, treat Q1 as fiscal year ending Jan (so map to previous year end)
            if quarter == 1:
                # Fiscal year ending Jan: assign to previous year, use Dec 31
                date = pd.Timestamp(year=year-1, month=12, day=31)
            elif quarter == 4:
                # Fiscal year ending Dec: assign to current year, use Dec 31
                date = pd.Timestamp(year=year, month=12, day=31)
            else:
                # For other quarters, use last day of that quarter
                month = {2:3, 3:6}[quarter] if quarter in (2,3) else 12
                date = pd.Timestamp(year=year, month=month, day=1) + pd.offsets.MonthEnd(0)
            date_list.append(date)
        elif period.isdigit() and len(period) == 4:
            # Just a year
            date_list.append(pd.Timestamp(year=int(period), month=12, day=31))
        else:
            # Fallback: try to parse generically
            try:
                date_list.append(pd.to_datetime(period, errors='coerce'))
            except Exception:
                date_list.append(pd.Timestamp('2020-01-01'))
    df['date'] = date_list
    print(f"[DEBUG] Annual dates after robust parsing: {df['date'].head().tolist()}")
    

    # Ensure 'Owner Earnings' column exists for compatibility
    if 'Owner Earnings' not in df.columns:
        if 'Owner Earnings (Bank)' in df.columns:
            df['Owner Earnings'] = df['Owner Earnings (Bank)']
        elif 'Owner Earnings (Non-Bank)' in df.columns:
            df['Owner Earnings'] = df['Owner Earnings (Non-Bank)']

    # Convert to millions for better readability - use the actual CSV column names
    # Support both Bank and Non-Bank columns
    financial_cols_map = {
        'Net Income': 'net_income',
        'Depreciation': 'depreciation', 
        'CapEx': 'capex',
        'Working Capital Change': 'working_capital_change',
        'Owner Earnings (Bank)': 'owner_earnings_bank',
        'Owner Earnings (Non-Bank)': 'owner_earnings_nonbank',
        'Owner Earnings': 'owner_earnings'
    }

    for csv_col, standard_col in financial_cols_map.items():
        if csv_col in df.columns:
            df[f'{standard_col}_millions'] = df[csv_col] / 1_000_000

    # Ensure Stock-Based Compensation column exists and fill missing with 0
    if 'Stock-Based Compensation' in df.columns:
        df['stock_based_comp_millions'] = df['Stock-Based Compensation'].fillna(0) / 1_000_000
    elif 'stock_based_comp_millions' not in df.columns:
        df['stock_based_comp_millions'] = 0

    # Ensure 'owner_earnings_millions' exists for downstream code
    if 'owner_earnings_millions' not in df.columns:
        if 'owner_earnings_bank_millions' in df.columns:
            df['owner_earnings_millions'] = df['owner_earnings_bank_millions']
        elif 'owner_earnings_nonbank_millions' in df.columns:
            df['owner_earnings_millions'] = df['owner_earnings_nonbank_millions']
        elif 'owner_earnings_millions' not in df.columns and 'owner_earnings_millions' in df:
            # fallback if already present
            pass

    # Sort by date for proper chronological plotting (oldest to newest)
    df = df.sort_values('date')
    return df

def create_owner_earnings_comparison(annual_df, quarterly_df, ticker):
    """Create a comparison chart of annual vs quarterly owner earnings."""
    # Create two sets of charts: Bank and Non-Bank
    figs = []
    for label, col in [("Bank", "owner_earnings_bank_millions"), ("Non-Bank", "owner_earnings_nonbank_millions")]:
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 12))
        # Annual chart
        if col in annual_df.columns:
            annual_df.plot(x='date', y=col, kind='line', 
                           ax=ax1, marker='o', linewidth=2, markersize=6, label=f'Owner Earnings ({label})')
            ax1.axhline(y=0, color='red', linestyle='--', alpha=0.7)
            ax1.set_title(f'{ticker} Annual Owner Earnings ({label})', fontweight='bold', fontsize=16)
            ax1.set_ylabel('Owner Earnings ($ Millions)')
            ax1.set_xlabel('Year')
            ax1.grid(True, alpha=0.3)
            ax1.legend([f'Owner Earnings ({label})', 'Break-even'], loc='upper left')
        # Quarterly chart (limit to most recent 12 quarters, sorted by date)
        if col in quarterly_df.columns:
            # Always sort by date and select the most recent 12 quarters
            quarterly_sorted = quarterly_df.sort_values('date')
            quarterly_recent = quarterly_sorted.tail(12).copy()
            quarterly_recent.plot(x='date', y=col, kind='line', 
                                 ax=ax2, marker='s', linewidth=1.5, markersize=4, label=f'Owner Earnings ({label})', alpha=0.8)
            ax2.axhline(y=0, color='red', linestyle='--', alpha=0.7)
            ax2.set_title(f'{ticker} Quarterly Owner Earnings ({label})', fontweight='bold', fontsize=16)
            ax2.set_ylabel('Owner Earnings ($ Millions)')
            ax2.set_xlabel('Date')
            ax2.grid(True, alpha=0.3)
            ax2.legend([f'Owner Earnings ({label})', 'Break-even'], loc='upper left')
        plt.tight_layout()
        figs.append(fig)
    return figs

def create_components_breakdown(annual_df, quarterly_df, ticker, exclude_working_capital=False):
    """Create waterfall charts showing the components of owner earnings.
    
    Args:
        annual_df: annual data DataFrame
        quarterly_df: quarterly data DataFrame
        ticker: company ticker symbol
        exclude_working_capital: bool, if True excludes working capital (for banks/insurance)
    """
    mode_label = "Bank/Insurance" if exclude_working_capital else "Non-Bank"
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 14))
    # Use correct owner earnings column for each mode
    annual_df = annual_df.copy()
    quarterly_df = quarterly_df.copy()
    if exclude_working_capital:
        if 'owner_earnings_bank_millions' in annual_df.columns:
            annual_df['owner_earnings_millions'] = annual_df['owner_earnings_bank_millions']
        if 'owner_earnings_bank_millions' in quarterly_df.columns:
            quarterly_df['owner_earnings_millions'] = quarterly_df['owner_earnings_bank_millions']
    else:
        if 'owner_earnings_nonbank_millions' in annual_df.columns:
            annual_df['owner_earnings_millions'] = annual_df['owner_earnings_nonbank_millions']
        if 'owner_earnings_nonbank_millions' in quarterly_df.columns:
            quarterly_df['owner_earnings_millions'] = quarterly_df['owner_earnings_nonbank_millions']
    
    # Annual components waterfall: use all years available in the DataFrame
    annual_sorted = annual_df.sort_values('date')
    create_annual_waterfall_chart(ax1, annual_sorted, ticker, exclude_working_capital, mode_label)

    # Quarterly components (most recent 12 quarters for readability)
    quarterly_sorted = quarterly_df.sort_values('date')
    quarterly_recent = quarterly_sorted.tail(12).copy()
    create_waterfall_chart(ax2, quarterly_recent, ticker, exclude_working_capital, mode_label)

    # Rotate x-axis labels for better readability
    ax2.tick_params(axis='x', rotation=45)

    plt.tight_layout()
    return fig

def create_annual_waterfall_chart(ax, df, ticker, exclude_working_capital=False, mode_label=None):
    """Create a waterfall chart showing annual owner earnings components for all years.
    
    Args:
        ax: matplotlib axis
        df: dataframe with owner earnings data
        ticker: company ticker symbol
        exclude_working_capital: bool, if True excludes working capital (for banks/insurance)
    """
    
    # Ensure all years in the range are present, filling missing years with zeros
    df = df.copy()
    # Extract all years from Period column (supporting YYYY, YYYYQ4, etc.)
    import re
    def extract_year(period):
        if isinstance(period, (int, float)):
            return int(period)
        if isinstance(period, str):
            m = re.match(r"(\d{4})Q\d", period)
            if m:
                return int(m.group(1))
            elif period.isdigit():
                return int(period)
        return None
    df['plot_year'] = df['Period'].apply(extract_year)
    min_year = df['plot_year'].min()
    max_year = df['plot_year'].max()
    all_years = list(range(min_year, max_year + 1))
    # Reindex DataFrame to include all years, filling missing with zeros
    df_full = df.set_index('plot_year').reindex(all_years).reset_index()
    # Fill missing Period labels for empty years
    df_full['Period'] = df_full['Period'].combine_first(df_full['plot_year'].astype(str))
    # Fill NaN for numeric columns with 0 (so missing years show as empty bars)
    for col in ['net_income_millions', 'depreciation_millions', 'stock_based_comp_millions', 'capex_millions', 'working_capital_change_millions', 'owner_earnings_millions']:
        if col in df_full.columns:
            df_full[col] = df_full[col].fillna(0)
    recent_years = df_full
    # Set up the chart dimensions - adjust bar width based on number of years
    n_years = len(recent_years)
    bar_width = max(0.08, min(0.15, 2.0 / n_years))  # Dynamic bar width
    # Create positions for each year (only for years actually plotted)
    year_positions = np.arange(len(recent_years))
    # Colors for each component
    colors = {
        'Net Income': '#2E86AB',
        'Depreciation': '#A23B72',
        'Stock-Based Compensation': '#7E57C2',
        'CapEx': '#F18F01',
        'WC Changes': '#C73E1D',
        'Owner Earnings': '#4CAF50'
    }
    # Define the order and labels of components to plot
    components = [
        ('Net Income', 'net_income_millions'),
        ('Depreciation', 'depreciation_millions'),
        ('Stock-Based Compensation', 'stock_based_comp_millions'),
        ('CapEx', 'capex_millions')
    ]
    if not exclude_working_capital:
        # Plot WC as -WC, matching the formula and quarterly chart
        components.append(('WC Changes', None))  # We'll handle the sign in the plotting loop

    n_components = len(components)
    offsets = np.linspace(-n_components/2*bar_width + bar_width/2, n_components/2*bar_width - bar_width/2, n_components)

    # Plot bars for each year
    for i, (_, year) in enumerate(recent_years.iterrows()):
        period = year['Period']
        values = []
        for comp_name, label in components:
            if comp_name == 'WC Changes' and not exclude_working_capital:
                # Use -WC for plotting
                wc_val = -year['working_capital_change_millions'] if 'working_capital_change_millions' in year else 0
                values.append(wc_val)
            elif label is not None:
                values.append(year[label])
        bottoms = np.zeros(n_components)
        for j in range(1, n_components):
            bottoms[j] = bottoms[j-1] + values[j-1]

        # Diagnostic: check if sum of components matches Owner Earnings
        sum_components = sum(values)
        owner_earnings = year['owner_earnings_millions']
        if not np.isclose(sum_components, owner_earnings, atol=1e-2):
            print(f"[WATERFALL WARNING] Owner Earnings mismatch for {period}: sum of components = {sum_components}, Owner Earnings = {owner_earnings}")

        x_base = i
        for j, (comp_name, label) in enumerate(components):
            val = values[j]
            # Dynamic color for WC bar: green if positive (inflow), red if negative (outflow)
            if comp_name == 'WC Changes' and not exclude_working_capital:
                wc_color = '#90EE90' if val > 0 else colors['WC Changes']
                bar_color = wc_color
            else:
                bar_color = colors[comp_name]
            ax.bar(x_base + offsets[j], val, bar_width,
                   bottom=bottoms[j], color=bar_color, alpha=0.8,
                   edgecolor='black', linewidth=0.3,
                   label=(f'+ {comp_name}' if comp_name != 'CapEx' and comp_name != 'Net Income' and j == 1 else comp_name) if i == 0 and j == 0 else "")

        # Owner Earnings (plot as a total bar from zero)
        oe_x_position = x_base + offsets[-1] + bar_width
        oe_color = colors['Owner Earnings'] if owner_earnings >= 0 else '#F44336'
        ax.bar(oe_x_position, owner_earnings, bar_width,
            bottom=0, color=oe_color, alpha=0.8,
            edgecolor='black', linewidth=0.5,
            label='Owner Earnings' if i == 0 else "")

        # Add value labels for Owner Earnings (in billions for annual)
        oe_billions = owner_earnings / 1000
        ax.text(oe_x_position, owner_earnings/2, f'${oe_billions:.1f}B',
            ha='center', va='center', fontweight='bold', fontsize=9, rotation=90)

        # Add connecting line to show the flow to final result
        if owner_earnings >= 0:
            ax.plot([x_base + offsets[-1] + bar_width/2, oe_x_position - bar_width/2],
                [bottoms[-1] + values[-1], owner_earnings/2], 'k--', alpha=0.3, linewidth=1)
    
    # Formatting
    import re
    def period_label(period):
        # Always show only the fiscal year (e.g., '2024')
        if isinstance(period, (int, float)):
            return str(int(period))
        if isinstance(period, str):
            m = re.match(r"(\d{4})Q(\d)", period)
            if m:
                q = int(m.group(2))
                year = int(m.group(1))
                # Q1 (Jan fiscal year end) is for previous year, Q4 (Dec) is for current year
                if q == 1:
                    return str(year - 1)
                if q == 4:
                    return str(year)
                # For other quarters, fallback to year
                return str(year)
            elif period.isdigit():
                return period
        return str(period)
    # Set x-ticks and labels only for plotted bars
    plotted_periods = [period_label(y['Period']) for _, y in recent_years.iterrows()]
    ax.set_xticks(np.arange(len(plotted_periods)))
    ax.set_xticklabels(plotted_periods)
    if mode_label is None:
        mode_label = "Bank/Insurance" if exclude_working_capital else "Non-Bank"
    ax.set_title(f'{ticker} Annual Owner Earnings Waterfall - All Years ({mode_label})', fontweight='bold', fontsize=16)
    ax.set_ylabel('Amount ($ Millions)')
    
    # Create custom legend to show both positive and negative WC changes and Owner Earnings
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#2E86AB', alpha=0.8, label='Net Income'),
        Patch(facecolor='#A23B72', alpha=0.8, label='+ Depreciation'),
        Patch(facecolor='#7E57C2', alpha=0.8, label='+ Stock Comp'),
        Patch(facecolor='#F18F01', alpha=0.8, label='- CapEx'),
    ]
    # Only add working capital legend elements if not excluded (i.e., not a bank/insurance)
    if not exclude_working_capital:
        legend_elements.extend([
            Patch(facecolor='#C73E1D', alpha=0.8, label='WC Changes (-)'),
            Patch(facecolor='#90EE90', alpha=0.8, label='WC Changes (+)'),
        ])
    legend_elements.extend([
        Patch(facecolor='#4CAF50', alpha=0.8, label='Owner Earnings (+)'),
        Patch(facecolor='#F44336', alpha=0.8, label='Owner Earnings (-)')
    ])
    ax.legend(handles=legend_elements, loc='upper left', fontsize=10)
    
    ax.grid(True, alpha=0.3, axis='y')
    ax.axhline(y=0, color='black', linestyle='-', alpha=0.8)

def create_waterfall_chart(ax, df, ticker, exclude_working_capital=False, mode_label=None):
    """Create a waterfall chart showing owner earnings components for all quarters.
    
    Args:
        ax: matplotlib axis
        df: dataframe with owner earnings data
        ticker: company ticker symbol
        exclude_working_capital: bool, if True excludes working capital (for banks/insurance)
    """
    
    # Always sort by date and select the most recent 12 quarters for quarterly charts
    recent_quarters = df.sort_values('date').tail(12).copy()
    
    # Set up the chart dimensions - adjust bar width based on number of quarters
    n_quarters = len(recent_quarters)
    n_components = 5 if not exclude_working_capital else 4
    bar_width = max(0.08, min(0.15, 3.0 / n_quarters))
    # Create positions for each quarter
    quarter_positions = np.arange(n_quarters)
    # Calculate offsets for stepped waterfall (like annual)
    offsets = np.linspace(-n_components/2*bar_width + bar_width/2, n_components/2*bar_width - bar_width/2, n_components)
    
    # Colors for each component
    colors = {
        'Net Income': '#2E86AB',
        'Depreciation': '#A23B72',
        'Stock-Based Compensation': '#7E57C2',
        'CapEx': '#F18F01',
        'WC Changes': '#C73E1D',
        'Owner Earnings': '#4CAF50'
    }
    
    # Create grouped waterfall charts for each quarter
    for i, (_, quarter) in enumerate(recent_quarters.iterrows()):
        period = quarter['Period']
        # Check for missing/NaN values in required columns
        required_cols = ['net_income_millions', 'depreciation_millions', 'stock_based_comp_millions', 'capex_millions', 'owner_earnings_millions']
        if not exclude_working_capital:
            required_cols.append('working_capital_change_millions')
        missing = False
        for col in required_cols:
            if col not in quarter or pd.isna(quarter[col]):
                print(f"[WATERFALL ERROR] Skipping period {period}: missing or NaN in column '{col}'")
                missing = True
                break
        if missing:
            continue

        # Component values
        net_income = quarter['net_income_millions']
        depreciation = quarter['depreciation_millions']
        stock_comp = quarter['stock_based_comp_millions']
        capex = quarter['capex_millions']
        wc_change = quarter['working_capital_change_millions'] if 'working_capital_change_millions' in quarter else 0
        owner_earnings = quarter['owner_earnings_millions']

        # Prepare values and colors for each component
        values = [net_income, depreciation, stock_comp, capex]
        comp_names = ['Net Income', 'Depreciation', 'Stock-Based Compensation', 'CapEx']
        if not exclude_working_capital:
            wc_val = -wc_change
            values.append(wc_val)
            comp_names.append('WC Changes')

        # Calculate cumulative for waterfall
        cumulative = [0]
        for v in values:
            cumulative.append(cumulative[-1] + v)

        # Plot each component as a stepped bar
        x_base = i
        for j, comp_name in enumerate(comp_names):
            val = values[j]
            bar_bottom = cumulative[j]
            bar_color = (
                '#90EE90' if comp_name == 'WC Changes' and val > 0 else
                colors['WC Changes'] if comp_name == 'WC Changes' else
                colors[comp_name]
            )
            ax.bar(x_base + offsets[j], val, bar_width,
                   bottom=bar_bottom, color=bar_color, alpha=0.8,
                   edgecolor='black', linewidth=0.3,
                   label=comp_name if i == 0 else "")

        # Owner Earnings (plot as a total bar from zero, to the right of components)
        oe_x_position = x_base + offsets[-1] + bar_width
        oe_color = colors['Owner Earnings'] if owner_earnings >= 0 else '#F44336'
        ax.bar(oe_x_position, owner_earnings, bar_width,
            bottom=0, color=oe_color, alpha=0.8,
            edgecolor='black', linewidth=0.5,
            label='Owner Earnings' if i == 0 else "")

        # Add value labels for Owner Earnings
        ax.text(oe_x_position, owner_earnings/2, f'${owner_earnings:,.0f}M',
            ha='center', va='center', fontweight='bold', fontsize=8, rotation=90)
    
    # Formatting
    # Set x-ticks and labels for each group (centered on the component bars)
    group_centers = [i for i in range(n_quarters)]
    quarter_labels = [q['Period'] for _, q in recent_quarters.iterrows()]
    ax.set_xticks(group_centers)
    ax.set_xticklabels(quarter_labels, rotation=45, ha='center')
    
    if mode_label is None:
        mode_label = "Bank/Insurance" if exclude_working_capital else "Non-Bank"
    ax.set_title(f'{ticker} Owner Earnings Waterfall - All Quarters ({mode_label})', fontweight='bold', fontsize=14)
    ax.set_ylabel('Amount ($ Millions)')
    
    # Create custom legend to show all components including negative owner earnings
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#2E86AB', alpha=0.8, label='Net Income'),
        Patch(facecolor='#A23B72', alpha=0.8, label='+ Depreciation'),
        Patch(facecolor='#7E57C2', alpha=0.8, label='+ Stock Comp'),
        Patch(facecolor='#F18F01', alpha=0.8, label='- CapEx'),
    ]
    # Only add working capital legend elements if not excluded (i.e., not a bank/insurance)
    if not exclude_working_capital:
        legend_elements.extend([
            Patch(facecolor='#C73E1D', alpha=0.8, label='WC Changes (-)'),
            Patch(facecolor='#90EE90', alpha=0.8, label='WC Changes (+)'),
        ])
    legend_elements.extend([
        Patch(facecolor='#4CAF50', alpha=0.8, label='Owner Earnings (+)'),
        Patch(facecolor='#F44336', alpha=0.8, label='Owner Earnings (-)')
    ])
    ax.legend(handles=legend_elements, loc='upper left', fontsize=10)
    
    ax.grid(True, alpha=0.3, axis='y')
    ax.axhline(y=0, color='black', linestyle='-', alpha=0.8)

def save_and_show_plots(figures, filenames, ticker):
    """Save plots to files and display them."""
    # Ensure we're using non-interactive backend
    matplotlib.use('Agg')
    plt.ioff()
    
    # Create charts directory if it doesn't exist
    charts_dir = "charts"
    if not os.path.exists(charts_dir):
        os.makedirs(charts_dir)
        print(f"[DIR] Created directory: {charts_dir}/")
    
    for fig, filename in zip(figures, filenames):
        # Use the filename as-is since it's already properly formatted
        filepath = os.path.join(charts_dir, f"{filename}.png")
        fig.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"[CHART] Saved chart: {filepath}")
        # Close the figure to free memory
        plt.close(fig)
    
    # Don't show interactive plots in GUI mode - just save them
    # plt.show()
    print("\n[OK] All charts displayed and saved!")

def main(ticker=None):
    """Main function to create all visualizations."""
    # Use provided ticker or detect it
    if ticker is None:
        ticker = detect_ticker_symbol()
    
    print(f"{ticker} Owner Earnings Visualization Tool")
    print("=" * 50)
    
    # Detect if this is a bank or insurance company
    is_financial = is_bank_or_insurance(ticker)
    if is_financial:
        print(f"[INFO] Detected {ticker} as bank/insurance - excluding working capital from charts")
    
    # Set up plotting style
    setup_plotting_style()
    
    # Load data with specific ticker
    annual_df, quarterly_df = load_data(ticker)
    if annual_df is None or quarterly_df is None:
        return
    
    # Prepare data
    print("[ANALYSIS] Preparing data for visualization...")
    annual_df = prepare_annual_data(annual_df)
    quarterly_df = prepare_quarterly_data(quarterly_df)
    
    print(f"[CHARTS] Creating visualizations...")
    
    # Create only relevant charts for the detected type
    figures = []
    filenames = []

    if is_financial:
        # Only create and save bank/insurance charts
        # Owner earnings comparison (Bank only)
        figs1 = create_owner_earnings_comparison(annual_df, quarterly_df, ticker)
        if figs1:
            figures.append(figs1[0])  # Bank chart only
            filenames.append(f"{ticker.lower().replace('.', '')}_owner_earnings_comparison_bank")
        # Components breakdown (Bank/Insurance only)
        fig2_bank = create_components_breakdown(annual_df, quarterly_df, ticker, exclude_working_capital=True)
        figures.append(fig2_bank)
        filenames.append(f"{ticker.lower().replace('.', '')}_earnings_components_breakdown_bank")
    else:
        # Only create and save non-bank charts
        # Owner earnings comparison (Non-Bank only)
        figs1 = create_owner_earnings_comparison(annual_df, quarterly_df, ticker)
        if figs1 and len(figs1) > 1:
            figures.append(figs1[1])  # Non-Bank chart only
            filenames.append(f"{ticker.lower().replace('.', '')}_owner_earnings_comparison_nonbank")
        # Components breakdown (Non-Bank only)
        fig2_nonbank = create_components_breakdown(annual_df, quarterly_df, ticker, exclude_working_capital=False)
        figures.append(fig2_nonbank)
        filenames.append(f"{ticker.lower().replace('.', '')}_earnings_components_breakdown_nonbank")

    # Save and show only the relevant plots
    save_and_show_plots(figures, filenames, ticker)

    # --- ANNUAL OWNER EARNINGS WATERFALL CHART (standalone) ---
    print(f"\n[CHARTS] [DEBUG] Entering standalone annual owner earnings waterfall chart block...")
    try:
        fig_wf, ax_wf = plt.subplots(figsize=(15, 7))
        # Use correct owner earnings column for each mode
        annual_df_wf = annual_df.copy()
        exclude_wc = is_financial
        if exclude_wc:
            if 'owner_earnings_bank_millions' in annual_df_wf.columns:
                annual_df_wf['owner_earnings_millions'] = annual_df_wf['owner_earnings_bank_millions']
        else:
            if 'owner_earnings_nonbank_millions' in annual_df_wf.columns:
                annual_df_wf['owner_earnings_millions'] = annual_df_wf['owner_earnings_nonbank_millions']
        print(f"[CHARTS] [DEBUG] Calling create_annual_waterfall_chart for {ticker}...")
        create_annual_waterfall_chart(ax_wf, annual_df_wf, ticker, exclude_working_capital=exclude_wc)
        wf_filename = f"{ticker.upper().replace('.', '')}_owner_earnings_annual_waterfall.png"
        wf_path = os.path.join("charts", wf_filename)
        fig_wf.savefig(wf_path, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close(fig_wf)
        print(f"[CHART] Saved standalone annual owner earnings waterfall chart: {wf_path}")
    except Exception as e:
        print(f"[ERROR] Failed to create/save annual owner earnings waterfall chart: {e}")
        import traceback
        print(traceback.format_exc())
    
    # Print summary statistics
    print(f"\n[SUMMARY] {ticker} SUMMARY STATISTICS:")
    print(f"Annual Data Range: {annual_df['Period'].min()} to {annual_df['Period'].max()}")
    print(f"Quarterly Data Range: {quarterly_df['Period'].min()} to {quarterly_df['Period'].max()}")
    print(f"Best Annual Owner Earnings: ${annual_df['owner_earnings_millions'].max():.0f}M ({annual_df.loc[annual_df['owner_earnings_millions'].idxmax(), 'Period']})")
    print(f"Worst Annual Owner Earnings: ${annual_df['owner_earnings_millions'].min():.0f}M ({annual_df.loc[annual_df['owner_earnings_millions'].idxmin(), 'Period']})")
    print(f"Best Quarterly Owner Earnings: ${quarterly_df['owner_earnings_millions'].max():.0f}M ({quarterly_df.loc[quarterly_df['owner_earnings_millions'].idxmax(), 'Period']})")
    print(f"Worst Quarterly Owner Earnings: ${quarterly_df['owner_earnings_millions'].min():.0f}M ({quarterly_df.loc[quarterly_df['owner_earnings_millions'].idxmin(), 'Period']})")
    
    positive_quarters = len(quarterly_df[quarterly_df['owner_earnings_millions'] > 0])
    total_quarters = len(quarterly_df)
    print(f"Positive Quarters: {positive_quarters}/{total_quarters} ({positive_quarters/total_quarters*100:.1f}%)")

    # --- SHARES & DEBT ANALYSIS ---
    print(f"\n[SHARES/DEBT] Creating shares and debt analysis charts...")
    try:
        shares_result = create_shares_outstanding_analysis(ticker)
        if shares_result:
            print(f"[SHARES/DEBT] Shares and debt analysis charts created successfully!")
        else:
            print(f"[SHARES/DEBT] Shares and debt analysis failed or no data available.")
    except Exception as e:
        print(f"[SHARES/DEBT] Error during shares/debt analysis: {e}")

if __name__ == "__main__":
    # Check for command line argument
    ticker = None
    if len(sys.argv) > 1:
        ticker = sys.argv[1].upper()
    main(ticker)
