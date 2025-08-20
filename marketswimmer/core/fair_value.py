"""
Fair Value Calculator for MarketSwimmer

Implements a conservative fair value approach using:
1. 10-year average Owner Earnings as perpetual cash flow
2. 10-year Treasury rate as discount rate
3. Balance sheet adjustments (cash, investments, debt)
4. Per-share intrinsic value calculation
"""

import pandas as pd
import numpy as np
import requests
from datetime import datetime
from typing import Dict, Optional, Tuple
from pathlib import Path


class FairValueCalculator:
    """
    Calculate fair value using simplified Owner Earnings approach.
    
    Methodology:
    - Use 10-year average Owner Earnings as perpetual cash flow
    - Apply growing perpetuity formula: Earnings * (1+g) / (r-g)
    - Add net cash and investment assets
    - Subtract debt to get equity value
    - Divide by shares outstanding for per-share value
    """
    
    def __init__(self):
        """Initialize the fair value calculator."""
        self.treasury_rate = None
        self.owner_earnings_data = None
        self.balance_sheet_data = None
        self.shares_outstanding = None
        self.company_name = None
        
    def get_10_year_treasury_rate(self) -> float:
        """
        Fetch current 10-year Treasury rate from FRED API.
        Falls back to reasonable default if API unavailable.
        
        Returns:
            float: 10-year Treasury rate as decimal (e.g., 0.045 for 4.5%)
        """
        try:
            # Try to fetch from Federal Reserve Economic Data (FRED)
            url = "https://api.stlouisfed.org/fred/series/observations"
            params = {
                'series_id': 'DGS10',  # 10-Year Treasury Constant Maturity Rate
                'api_key': 'YOUR_FRED_API_KEY',  # Would need API key for production
                'limit': 1,
                'sort_order': 'desc',
                'file_type': 'json'
            }
            
            # For now, use a reasonable default since we don't have API key
            # In production, would implement proper API call
            default_rate = 0.045  # 4.5% as reasonable current estimate
            print(f"[RATE] Using default 10-year Treasury rate: {default_rate:.2%}")
            print(f"[INFO] To use live rates, configure FRED API key")
            
            self.treasury_rate = default_rate
            return default_rate
            
        except Exception as e:
            print(f"[WARNING] Could not fetch Treasury rate: {e}")
            default_rate = 0.045  # 4.5% fallback
            print(f"[RATE] Using fallback Treasury rate: {default_rate:.2%}")
            self.treasury_rate = default_rate
            return default_rate
    
    def load_owner_earnings_data(self, csv_file_path: str) -> bool:
        print("[DEBUG] >>>>> ENTERED load_owner_earnings_data in core/fair_value.py <<<<<")
        """
        Load owner earnings data from MarketSwimmer CSV output.
        Adds robust column aliasing and whitespace stripping.
        """
        try:
            df = pd.read_csv(csv_file_path)
            print(f"[DATA] Loaded owner earnings from: {Path(csv_file_path).name}")
            print(f"[INFO] Data shape: {df.shape}")
            # Strip whitespace from all column names for robustness
            df.columns = [col.strip() for col in df.columns]
            # Prefer Non-Bank, else Bank, for 'Owner Earnings'
            if 'Owner Earnings' not in df.columns:
                if 'Owner Earnings (Non-Bank)' in df.columns:
                    df['Owner Earnings'] = df['Owner Earnings (Non-Bank)']
                elif 'Owner Earnings (Bank)' in df.columns:
                    df['Owner Earnings'] = df['Owner Earnings (Bank)']
            print(f"[DEBUG] Columns in owner_earnings_df after loading: {list(df.columns)}")
            # Ensure we have the required columns
            required_cols = ['Period', 'Owner Earnings']
            if not all(col in df.columns for col in required_cols):
                print(f"[ERROR] Missing required columns. Need: {required_cols}")
                print(f"[DEBUG] Available columns: {list(df.columns)}")
                return False
            # Clean and sort data
            df = df.dropna(subset=['Owner Earnings'])
            df = df.sort_values('Period', ascending=False)  # Most recent first
            self.owner_earnings_data = df
            print(f"[OK] Loaded {len(df)} periods of owner earnings data")
            # Show recent data for verification
            print(f"[PREVIEW] Recent owner earnings:")
            for _, row in df.head(5).iterrows():
                period = row['Period']
                earnings = row['Owner Earnings']
                if pd.notna(earnings):
                    print(f"   {period}: ${earnings:,.0f}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to load owner earnings data: {e}")
            return False
    
    def calculate_average_owner_earnings(self, years: int = 10) -> Optional[float]:
        """
        Calculate average owner earnings over specified years.
        
        Args:
            years: Number of recent years to average
            
        Returns:
            float: Average annual owner earnings, or None if insufficient data
        """
        if self.owner_earnings_data is None:
            print(f"[ERROR] No owner earnings data loaded")
            return None
        
        # Get recent years of data
        recent_data = self.owner_earnings_data.head(years)
        valid_earnings = recent_data['Owner Earnings'].dropna()
        
        """
        Save comprehensive valuation report to file.
        
        Args:
            valuation_results: Base case valuation results
            scenario_df: Scenario analysis DataFrame
            output_file: Output file path
        """
        try:
            # Detect insurance/bank tickers
            is_insurance = ticker.strip().lower() in ["lnc", "brk.b", "brk.a", "pru", "met", "all", "hig", "aig", "afg", "cna", "l", "unm", "gl", "ajg", "pfg", "cno", "sig", "ath", "voya", "lfg", "bro", "trv", "wrb", "acgl", "mkln", "kmpr", "argo", "rli", "faft", "mcsy", "hmn", "ufcs", "nghc", "mbi", "esnt", "mtg", "amhc", "amhc.u", "amhc.ws"]
            with open(output_file, 'w') as f:
                f.write(f"MARKETSWIMMER ENHANCED FAIR VALUE ANALYSIS - {ticker.upper()}\n")
                f.write("=" * 50 + "\n\n")
                # Alternative Owner Earnings Methods section
                if alternative_methods and not is_insurance:
                    f.write("ALTERNATIVE OWNER EARNINGS METHODS:\n")
                    f.write("=" * 50 + "\n")
                    # Calculate averages for each method
                    method_averages = {}
                    for method_name in ['traditional', 'operating_cash_flow', 'free_cash_flow', 'maintenance_capex_runrate']:
                        values = []
                        for year_data in alternative_methods.values():
                            if method_name in year_data:
                                values.append(year_data[method_name]['value'])
                        if values:
                            avg_value = sum(values) / len(values)
                            method_averages[method_name] = avg_value
                    f.write("\nMETHOD COMPARISON (10-Year Averages):\n")
                    for method_name, avg_value in method_averages.items():
                        method_display = method_name.replace('_', ' ').title()
                        f.write(f"{method_display:25s}: ${avg_value:>15,.0f}\n")
                    # Show methodology explanation
                    f.write("\nMETHODOLOGY EXPLANATION:\n")
                    f.write("1. Traditional Method: Net Income + Depreciation - CapEx - Working Capital Changes\n")
                    f.write("   - Warren Buffett's original formula\n")
                    f.write("   - Best for stable businesses with predictable working capital\n\n")
                    f.write("2. Operating Cash Flow Method: Operating Cash Flow - CapEx\n")
                    f.write("   - Alternative approach discussed by Buffett\n")
                    f.write("   - Uses actual cash flow from operations\n")
                    f.write("   - May be more accurate for businesses with volatile working capital\n\n")
                    f.write("3. Free Cash Flow Method: Operating Cash Flow - CapEx\n")
                    f.write("   - Standard financial analysis approach\n")
                    f.write("   - Widely used by analysts and investors\n\n")
                    f.write("4. Maintenance CapEx Run-Rate: Operating Cash Flow - Maintenance CapEx (10-quarter average)\n")
                    f.write("   - Maintenance CapEx is estimated as the average CapEx over the last 10 quarters, as a proxy for the capital needed to sustain operations.\n")
                    f.write("   - This method is useful when true maintenance CapEx is not disclosed, providing a practical run-rate estimate.\n\n")
                    # Show differences
                    if 'traditional' in method_averages and 'operating_cash_flow' in method_averages:
                        trad_avg = method_averages['traditional']
                        ocf_avg = method_averages['operating_cash_flow']
                        if trad_avg != 0:
                            diff_pct = ((ocf_avg - trad_avg) / trad_avg) * 100
                            f.write(f"Operating Cash Flow vs Traditional: {diff_pct:+.1f}% difference\n")
                            if abs(diff_pct) > 20:
                                f.write("Large difference suggests reviewing working capital treatment\n")
                            elif abs(diff_pct) < 5:
                                f.write("Methods are very consistent\n")
                    f.write("\n")
                    # Alternative valuations if available
                    if alternative_valuations:
                        f.write("FAIR VALUE USING ALTERNATIVE METHODS:\n")
                        primary_fv = valuation_results.get('fair_value_per_share', 0)
                        f.write(f"Traditional Method Fair Value: ${primary_fv:.2f} per share\n")
                        for method_name, results in alternative_valuations.items():
                            method_display = method_name.replace('_', ' ').title()
                            alt_fv = results.get('fair_value_per_share', 0)
                            f.write(f"{method_display} Fair Value: ${alt_fv:.2f} per share\n")
                            if primary_fv > 0:
                                diff_pct = ((alt_fv - primary_fv) / primary_fv) * 100
                                f.write(f"   Difference from Traditional: {diff_pct:+.1f}%\n")
                        f.write("\n")
                elif is_insurance:
                    f.write("ALTERNATIVE OWNER EARNINGS METHODS:\n")
                    f.write("=" * 50 + "\n")
                    f.write("[WARNING] OCF-based and FCF-based fair value are suppressed for insurance/bank tickers due to unreliable cash flow metrics. Only the traditional method is shown.\n\n")
                # ...existing code...
                # ...rest of file writing logic...
                # (from previous code, unchanged)
                for config in scenarios:
                    # Recalculate for detailed breakdown
                    adjusted_earnings = (valuation_results.get('average_owner_earnings', 0) or 0) * (1 + config['growth'])
                    perpetuity_value = adjusted_earnings / (config['discount'] - config['growth'])
                    cash_investments = valuation_results.get('cash_and_investments', 0)
                    debt = valuation_results.get('total_debt', 0)
                    preferred = valuation_results.get('preferred_stock', 0)
                    equity_value = perpetuity_value + cash_investments - debt - preferred
                    f.write(f"{config['name'].upper()} SCENARIO ({config['growth']:.1%} Growth, {config['discount']:.1%} Discount):\n")
                    f.write(f"Base Owner Earnings: ${(valuation_results.get('average_owner_earnings', 0) or 0):,.0f}\n")
                    f.write(f"Next Year Owner Earnings: {(adjusted_earnings or 0):,.0f}\n")
                    f.write(f"Perpetuity Value: {(perpetuity_value or 0):,.0f}\n")
                    f.write(f"Plus: Cash & Investments: +{(cash_investments or 0):,.0f}\n")
                    f.write(f"Less: Total Debt: -{(debt or 0):,.0f}\n")
                    if preferred and preferred > 0:
                        f.write(f"Less: Preferred Stock: -{(preferred or 0):,.0f}\n")
                    f.write(f"Final Equity Value: {(equity_value or 0):,.0f}\n")
                    shares_out = valuation_results.get('shares_outstanding', 0) or 0
                    if shares_out:
                        per_share = (equity_value or 0) / shares_out
                        f.write(f"Fair Value per Share: ${(per_share or 0):.2f}\n")
                    f.write("\n")
                # Methodology notes
                f.write("METHODOLOGY:\n")
                f.write("1. Calculate 10-year average of Owner Earnings\n")
                f.write("2. Apply growing perpetuity formula with discount rate\n")
                f.write("3. Add cash and investments\n")
                f.write("4. Subtract debt and preferred stock\n")
                f.write("5. Calculate per-share fair value\n\n")
                f.write("NOTES:\n")
                f.write("- Preferred stock treated as debt-like obligation\n")
                f.write("- Insurance company methodology excludes working capital changes\n")
                f.write("- Balance sheet data from most recent quarter\n")
                print(f"\n[SAVE] Enhanced valuation report saved to: {output_file}")
        except Exception as e:
            print(f"[ERROR] Failed to save report: {e}")


        try:
            print(f"[DEBUG] Available balance sheet sheets: {xl.sheet_names}")
            print(f"[DEBUG] Balance sheet columns: {list(balance_sheet.columns) if balance_sheet is not None else 'None'}")

            cash_terms = [
                'cash and cash equivalents', 'cash & cash equivalents', 
                'cash and short term investments', 'total cash'
            ]
            cash_value = self._extract_financial_item_from_df(balance_sheet, cash_terms)
            print(f"[DEBUG] Extracted cash_and_equivalents: {cash_value}")
            if cash_value:
                balance_sheet_data['cash_and_equivalents'] = cash_value
                print(f"[CASH] Found cash and equivalents: ${cash_value:,.0f}")

            # Extract short-term investments
            investment_terms = [
                'short term investments', 'short-term investments',
                'marketable securities', 'current investments'
            ]
            investment_value = self._extract_financial_item_from_df(balance_sheet, investment_terms)
            print(f"[DEBUG] Extracted short_term_investments: {investment_value}")
            if investment_value:
                balance_sheet_data['short_term_investments'] = investment_value
                print(f"[INVESTMENTS] Found short-term investments: ${investment_value:,.0f}")

            # Extract total debt
            debt_terms = [
                'total debt', 'long term debt (total)', 'long term debt',
                'total borrowings', 'debt total'
            ]
            debt_value = self._extract_financial_item_from_df(balance_sheet, debt_terms)
            print(f"[DEBUG] Extracted total_debt: {debt_value}")
            if debt_value:
                balance_sheet_data['total_debt'] = debt_value
                print(f"[DEBT] Found total debt: ${debt_value:,.0f}")

            # Extract preferred stock
            preferred_terms = [
                'Preferred Stock (Total)', 'preferred stock (total)', 'preferred stock', 'preferred shares',
                'preferred equity', 'class b shares'
            ]
            preferred_value = self._extract_financial_item_from_df(balance_sheet, preferred_terms)
            print(f"[DEBUG] Extracted preferred_stock: {preferred_value}")
            if preferred_value:
                balance_sheet_data['preferred_stock'] = preferred_value
                print(f"[PREFERRED] Found preferred stock: ${preferred_value:,.0f}")

            # Extract preferred shares count
            preferred_shares_terms = [
                'shares (preferred)', 'preferred shares outstanding', 'preferred shares',
                'class b shares outstanding'
            ]
            preferred_shares_value = self._extract_financial_item_from_df(balance_sheet, preferred_shares_terms)
            print(f"[DEBUG] Extracted preferred_shares: {preferred_shares_value}")
            if preferred_shares_value:
                balance_sheet_data['preferred_shares'] = preferred_shares_value
                print(f"[PREFERRED] Found preferred shares: {preferred_shares_value:,.0f}")
        except Exception as e:
            print(f"[WARNING] Could not load balance sheet: {e}")

        # Try to extract shares outstanding from multiple possible sheets
        try:
                shares_outstanding_found = False
                
                # FIRST try Balance Sheet - this has actual shares outstanding (not weighted averages)
                # Prioritize quarterly (most recent) over annual data
                for sheet_name in xl.sheet_names:
                    if 'balance sheet' in sheet_name.lower() and ', q' in sheet_name.lower():  # Quarterly first
                        balance_df = pd.read_excel(xlsx_file, sheet_name=sheet_name)
                        print(f"[OK] Loaded balance sheet: {sheet_name}")
                        
                        shares_terms = [
                            'shares (common)', 'common shares', 'shares outstanding',
                            'common stock shares', 'outstanding shares'
                        ]
                        shares_value = self._extract_financial_item_from_df(balance_df, shares_terms)
                        if shares_value:
                            # Convert to actual shares (assuming millions)
                            if shares_value < 100_000:  # Likely in millions
                                shares_value = shares_value * 1_000_000
                            balance_sheet_data['shares_outstanding'] = shares_value
                            print(f"[SHARES] Found shares outstanding in quarterly balance sheet: {shares_value:,.0f}")
                            shares_outstanding_found = True
                            break
                
                # If not found in quarterly, try annual balance sheet
                if not shares_outstanding_found:
                    for sheet_name in xl.sheet_names:
                        if 'balance sheet' in sheet_name.lower() and ', a' in sheet_name.lower():  # Annual fallback
                            balance_df = pd.read_excel(xlsx_file, sheet_name=sheet_name)
                            print(f"[OK] Loaded balance sheet: {sheet_name}")
                            
                            shares_terms = [
                                'shares (common)', 'common shares', 'shares outstanding',
                                'common stock shares', 'outstanding shares'
                            ]
                            shares_value = self._extract_financial_item_from_df(balance_df, shares_terms)
                            if shares_value:
                                # Convert to actual shares (assuming millions)
                                if shares_value < 100_000:  # Likely in millions
                                    shares_value = shares_value * 1_000_000
                                balance_sheet_data['shares_outstanding'] = shares_value
                                print(f"[SHARES] Found shares outstanding in annual balance sheet: {shares_value:,.0f}")
                                shares_outstanding_found = True
                                break
                
                # If not found in balance sheet, fall back to Income Statement (weighted averages)
                if not shares_outstanding_found:
                    for sheet_name in xl.sheet_names:
                        if 'income statement' in sheet_name.lower() and ', a' in sheet_name.lower():
                            income_df = pd.read_excel(xlsx_file, sheet_name=sheet_name)
                            print(f"[OK] Loaded income statement sheet: {sheet_name}")
                            
                            shares_terms = [
                                'shares (diluted, weighted)', 'shares (basic, weighted)', 
                                'shares (diluted, average)', 'weighted average shares outstanding',
                                'shares outstanding', 'common shares outstanding'
                            ]
                            shares_value = self._extract_financial_item_from_df(income_df, shares_terms)
                            if shares_value:
                                # Convert to actual shares (assuming millions)
                                if shares_value < 100_000:  # Likely in millions
                                    shares_value = shares_value * 1_000_000
                                balance_sheet_data['shares_outstanding'] = shares_value
                                print(f"[SHARES] Found shares outstanding in income statement (fallback): {shares_value:,.0f}")
                                shares_outstanding_found = True
                                break
                                break
                
                # If still not found, try metrics ratios sheet
                if not shares_outstanding_found:
                    for sheet_name in xl.sheet_names:
                        if 'metrics' in sheet_name.lower() and ', a' in sheet_name.lower():
                            metrics_df = pd.read_excel(xlsx_file, sheet_name=sheet_name)
                            print(f"[OK] Loaded metrics sheet: {sheet_name}")
                            
                            shares_terms = [
                                'shares outstanding', 'shares (diluted)', 'weighted shares outstanding',
                                'shares outstanding (millions)', 'common shares outstanding'
                            ]
                            shares_value = self._extract_financial_item_from_df(metrics_df, shares_terms)
                            if shares_value:
                                # Convert to actual shares (assuming millions)
                                if shares_value < 100_000:  # Likely in millions
                                    shares_value = shares_value * 1_000_000
                                balance_sheet_data['shares_outstanding'] = shares_value
                                print(f"[SHARES] Found shares outstanding in metrics: {shares_value:,.0f}")
                                shares_outstanding_found = True
                                break
                
        except Exception as e:
            print(f"[WARNING] Could not load metrics sheet: {e}")
            
            # Calculate net cash position
            net_cash = (balance_sheet_data['cash_and_equivalents'] + 
                       balance_sheet_data['short_term_investments'] - 
                       balance_sheet_data['total_debt'])
            
            print(f"\n[SUMMARY] Balance Sheet Summary:")
            print(f"   Cash & Equivalents: ${balance_sheet_data['cash_and_equivalents']:,.0f}")
            print(f"   Short-term Investments: ${balance_sheet_data['short_term_investments']:,.0f}")
            print(f"   Total Debt: ${balance_sheet_data['total_debt']:,.0f}")
            if balance_sheet_data['preferred_stock'] > 0:
                print(f"   Preferred Stock: ${balance_sheet_data['preferred_stock']:,.0f}")
                if balance_sheet_data['preferred_shares'] > 0:
                    preferred_per_share = balance_sheet_data['preferred_stock'] / balance_sheet_data['preferred_shares']
                    print(f"   Preferred Shares: {balance_sheet_data['preferred_shares']:,.0f} (${preferred_per_share:,.0f} each)")
            print(f"   Net Cash Position: ${net_cash:,.0f}")
            if balance_sheet_data['shares_outstanding']:
                print(f"   Shares Outstanding: {balance_sheet_data['shares_outstanding']:,.0f}")
            if balance_sheet_data['market_cap']:
                print(f"   Market Cap: ${balance_sheet_data['market_cap']:,.0f}")
            
            return balance_sheet_data

        except Exception as e:
            print(f"[ERROR] Failed to extract balance sheet data: {e}")
            return balance_sheet_data
    
    def _extract_financial_item_from_df(self, df: pd.DataFrame, search_terms: list) -> Optional[float]:
        """
        Extract a financial item from a DataFrame using search terms.
        
        Args:
            df: DataFrame to search
            search_terms: List of terms to search for
            
        Returns:
            float: Most recent value found, or None
        """
        if df is None or df.empty:
            return None
        
        # Try different approaches to find the data
        for search_term in search_terms:
            # Search in first column (typically contains line item names)
            if len(df.columns) > 0:
                first_col = df.iloc[:, 0]
                for idx, item in enumerate(first_col):
                    if pd.notna(item) and search_term.lower() in str(item).lower():
                        # Found the row, get the most recent value (typically FIRST data column, not last)
                        row_data = df.iloc[idx]
                        
                        # Look for numeric columns starting from LEFT (most recent data)
                        for col in df.columns[1:]:  # Start from first data column (skip labels)
                            value = row_data[col]
                            if pd.notna(value) and value != '—':
                                if isinstance(value, (int, float)):
                                    return float(value)
                                elif isinstance(value, str):
                                    # Try to parse string value
                                    clean_value = str(value).replace(',', '').replace('$', '').strip()
                                    if clean_value.replace('.', '').replace('-', '').isdigit():
                                        return float(clean_value)
        
        return None

    def get_balance_sheet_adjustments(self, balance_sheet_file: Optional[str] = None) -> Dict[str, float]:
        # Print every cell containing 'share' or 'outstanding' (case-insensitive) in every sheet, with value in next column
        print("[FALLBACK][SCAN] Starting full scan for 'share' or 'outstanding' in all sheets...")
        if balance_sheet_file and Path(balance_sheet_file).exists():
            try:
                import pandas as pd
                xl = pd.ExcelFile(balance_sheet_file)
                for sheet in xl.sheet_names:
                    print(f"[FALLBACK][SCAN] --- Sheet: {sheet} ---")
                    df = xl.parse(sheet)
                    print(f"[FALLBACK][SCAN] First 10 rows of '{sheet}':\n{df.head(10)}\n")
                    found_in_sheet = False
                    for row_idx, row in df.iterrows():
                        for col_idx, col in enumerate(df.columns):
                            cell = str(row[col]).lower() if pd.notnull(row[col]) else ''
                            if 'share' in cell or 'outstanding' in cell:
                                print(f"[FALLBACK][SCAN] Sheet '{sheet}' Row {row_idx+1} Col '{col}': {row[col]}")
                                # Print value in next column if it exists
                                if col_idx+1 < len(df.columns):
                                    next_col = df.columns[col_idx+1]
                                    print(f"[FALLBACK][SCAN] Value next to '{row[col]}' in col '{next_col}': {row[next_col]}")
                                found_in_sheet = True
                    if not found_in_sheet:
                        print(f"[FALLBACK][SCAN] No 'share' or 'outstanding' found in sheet '{sheet}'.")
                print("[FALLBACK][SCAN] Finished full scan for 'share' or 'outstanding' in all sheets.")
            except Exception as e:
                print(f"[FALLBACK][SCAN] Error during cell scan: {e}")
        else:
            print("[FALLBACK][SCAN] No balance sheet file found or file does not exist.")
        """
        Extract balance sheet items for fair value adjustments (fallback method).
        Prints diagnostics and robustly searches for shares outstanding in all cells.
        """
        import pandas as pd
        print("[FALLBACK] get_balance_sheet_adjustments called!")
        adjustments = {
            'cash_and_equivalents': 0,
            'short_term_investments': 0,
            'equity_investments': 0,
            'total_debt': 0,
            'net_adjustments': 0,
            'shares_outstanding': 0
        }
        if balance_sheet_file and Path(balance_sheet_file).exists():
            try:
                print(f"[FALLBACK] Attempting to load Excel file: {balance_sheet_file}")
                xl = pd.ExcelFile(balance_sheet_file)
                print(f"[FALLBACK] Sheets in {balance_sheet_file}: {xl.sheet_names}")
                for sheet in xl.sheet_names:
                    print(f"[FALLBACK] Reading sheet: {sheet}")
                    df = xl.parse(sheet)
                    print(f"[FALLBACK] Columns in {sheet}: {df.columns.tolist()}")
                    print(f"[FALLBACK] First 5 rows of sheet '{sheet}':\n{df.head()}\n")
                # Now, try to find shares outstanding in any sheet
                shares_labels = [
                    'shares outstanding', 'common shares outstanding', 'basic shares outstanding',
                    'weighted average shares outstanding', 'weighted avg shares outstanding',
                    'shares', 'shares (basic)', 'shares (diluted)', 'common shares',
                    'weighted average shares', 'weighted avg shares',
                    'total shares outstanding', 'ending shares outstanding', 'diluted shares outstanding',
                    'shares used in computation', 'shares used in calculation', 'shares used in computing',
                    'shares issued', 'number of shares', 'number of shares outstanding',
                    'shares o/s', 'shares os', 'shares-outstanding', 'shares_outstanding',
                    'shares - basic', 'shares - diluted', 'shares outstanding (basic)', 'shares outstanding (diluted)'
                ]
                found = False
                for sheet in xl.sheet_names:
                    print(f"[FALLBACK] Searching for shares outstanding in sheet: {sheet}")
                    df = xl.parse(sheet)
                    for row_idx, row in df.iterrows():
                        for col in df.columns:
                            cell = str(row[col]).lower() if pd.notnull(row[col]) else ''
                            for label in shares_labels:
                                if label in cell:
                                    print(f"[FALLBACK] Found label '{label}' in row {row_idx}, col '{col}' (cell value: {row[col]})")
                                    # Try to extract the value from the next column or same row
                                    for c2 in df.columns:
                                        if c2 != col:
                                            val = row[c2]
                                            try:
                                                val_f = float(str(val).replace(',', '').replace('$', '').strip())
                                                adjustments['shares_outstanding'] = val_f
                                                print(f"[FALLBACK] Extracted shares_outstanding: {val_f} (label: '{label}', row: {row_idx}, col: '{c2}', sheet: '{sheet}')")
                                                found = True
                                                break
                                            except Exception as e:
                                                print(f"[FALLBACK] Could not parse shares_outstanding value: {val} | {e}")
                                    if found:
                                        break
                            if found:
                                break
                        if found:
                            break
                    if found:
                        break
                if not found:
                    print("[FALLBACK] No shares outstanding found in any cell of any sheet (fallback method).")
            except Exception as e:
                print(f"[FALLBACK] Could not load balance sheet data: {e}")
        print(f"[FALLBACK] Final adjustments dict: {adjustments}")
        return adjustments
    
    def enhanced_fair_value_analysis(self,
                                  ticker: str,
                                  save_detailed_report: bool = True) -> Dict:
        """
        Perform enhanced fair value analysis with detailed balance sheet breakdown.
        
        This is the main entry point for comprehensive fair value analysis that includes:
        - Multiple Owner Earnings calculation methods
        - Automatic detection of preferred shares
        - Detailed balance sheet components
        - Insurance company methodology
        - Comprehensive scenario analysis
        - Enhanced reporting
        
        Args:
            ticker: Stock ticker symbol
            save_detailed_report: Whether to save a detailed report file
            
        Returns:
            Dict: Comprehensive analysis results
        """
        print(f"\n[INFO] Starting enhanced fair value analysis for {ticker.upper()}")
        
        # Load owner earnings data and calculate alternatives
        annual_data = self.load_owner_earnings_data(ticker, 'annual')
        if annual_data.empty:
            raise ValueError(f"No annual owner earnings data found for {ticker}")
        
        # Calculate traditional 10-year average
        years_to_use = min(10, len(annual_data))
        recent_data = annual_data.head(years_to_use)
        traditional_avg = recent_data['Owner Earnings'].mean()
        
        # Try to get alternative methods if available
        alternative_methods = None
        is_insurance = ticker.strip().lower() in ["lnc", "brk.b", "brk.a", "pru", "met", "all", "hig", "aig", "afg", "cna", "l", "unm", "gl", "ajg", "pfg", "cno", "sig", "ath", "voya", "lfg", "bro", "trv", "wrb", "acgl", "mkln", "kmpr", "argo", "rli", "faft", "mcsy", "hmn", "ufcs", "nghc", "mbi", "esnt", "mtg", "amhc", "amhc.u", "amhc.ws"]
        try:
            # Load the calculator to get alternative methods
            from .owner_earnings import OwnerEarningsCalculator
            latest_file = self._find_latest_ticker_file(ticker)
            if latest_file:
                calc = OwnerEarningsCalculator(latest_file)
                calc.preferred_data_type = 'Annual'
                calc.load_financial_statements_by_type('Annual')
                alternative_methods = calc.calculate_alternative_owner_earnings_methods()
        except Exception as e:
            print(f"[INFO] Alternative methods not available: {e}")
        
        # Display alternative methods if available
        method_averages = {}
        if alternative_methods:
            print(f"\n[METHODS] ALTERNATIVE OWNER EARNINGS APPROACHES:")
            print("=" * 60)
            # Calculate averages for each method
            for method_name in ['traditional', 'operating_cash_flow', 'free_cash_flow']:
                values = []
                for year_data in alternative_methods.values():
                    if method_name in year_data:
                        values.append(year_data[method_name]['value'])
                if values:
                    avg_value = sum(values) / len(values)
                    method_averages[method_name] = avg_value
            # Show each method
            for method_name, avg_value in method_averages.items():
                method_display = method_name.replace('_', ' ').title()
                print(f"{method_display:25s}: ${avg_value:>15,.0f} (10-year average)")
            # Show differences
            if 'traditional' in method_averages and 'operating_cash_flow' in method_averages:
                trad_avg = method_averages['traditional']
                ocf_avg = method_averages['operating_cash_flow']
                if trad_avg != 0:
                    diff_pct = ((ocf_avg - trad_avg) / abs(trad_avg)) * 100
                    print(f"\nOperating Cash Flow vs Traditional: {diff_pct:+.1f}% difference")
            # Add insurance warning if applicable
            if is_insurance:
                print("\n[WARNING] OCF-based fair value is suppressed for insurance companies due to unreliable cash flow metrics. Use only the traditional method.")
        
        # Extract all balance sheet data with preferred stock detection
        # Find the latest Excel file for the ticker
        latest_file = self._find_latest_ticker_file(ticker)
        balance_data = self.get_balance_sheet_adjustments(latest_file)
        
        # Calculate fair value using traditional method (primary)
        valuation_results = self.calculate_fair_value_from_ticker(ticker, preferred_stock=balance_data.get('preferred_stock', 0))
        
        # If alternative methods available, calculate fair value using OCF method too
        alternative_valuations = {}
        if alternative_methods and 'operating_cash_flow' in method_averages and not is_insurance:
            print(f"\n[ALTERNATIVE] Fair Value Using Operating Cash Flow Method:")
            print("-" * 50)
            ocf_results = self.calculate_fair_value(
                average_owner_earnings=method_averages['operating_cash_flow'],
                cash_and_investments=balance_data.get('cash_and_equivalents', 0) + balance_data.get('short_term_investments', 0),
                total_debt=balance_data.get('total_debt', 0),
                preferred_stock=balance_data.get('preferred_stock', 0),
                shares_outstanding=balance_data.get('shares_outstanding') if balance_data.get('shares_outstanding', 0) > 0 else None
            )
            # Diagnostic printout for OCF method
            print("\n[DEBUG] OCF METHOD INPUTS:")
            print(f"  OCF 10yr Avg: ${method_averages['operating_cash_flow']:,.0f}")
            print(f"  Cash+Investments: ${balance_data.get('cash_and_equivalents', 0) + balance_data.get('short_term_investments', 0):,.0f}")
            print(f"  Total Debt: ${balance_data.get('total_debt', 0):,.0f}")
            print(f"  Preferred Stock: ${balance_data.get('preferred_stock', 0):,.0f}")
            print(f"  Shares Outstanding: {balance_data.get('shares_outstanding', 0):,.0f}")
            print(f"  OCF Fair Value per Share: ${ocf_results.get('fair_value_per_share', 0):,.2f}")
            print(f"  OCF Equity Value: ${ocf_results.get('equity_value', 0):,.0f}")
            print(f"  OCF Perpetuity Value: ${ocf_results.get('perpetuity_value', 0):,.0f}")
            alternative_valuations['operating_cash_flow'] = ocf_results
            print(f"OCF-Based Fair Value per Share: ${ocf_results.get('fair_value_per_share', 0):,.2f}")
        elif is_insurance:
            print("\n[INFO] OCF-based fair value calculation is suppressed for insurance tickers. Only the traditional method is shown.")
        
        # Diagnostic printout for Traditional method
        def safe_num(val):
            try:
                if val is None or val == '' or (isinstance(val, float) and (val != val)):
                    return 0
                return val
            except Exception:
                return 0

        # Force all key values to be numbers (0 if missing/None)
        valuation_results['average_owner_earnings'] = safe_num(valuation_results.get('average_owner_earnings'))
        valuation_results['cash_and_investments'] = safe_num(valuation_results.get('cash_and_investments'))
        valuation_results['total_debt'] = safe_num(valuation_results.get('total_debt'))
        valuation_results['preferred_stock'] = safe_num(valuation_results.get('preferred_stock'))
        valuation_results['shares_outstanding'] = safe_num(valuation_results.get('shares_outstanding'))
        valuation_results['fair_value_per_share'] = safe_num(valuation_results.get('fair_value_per_share'))
        valuation_results['equity_value'] = safe_num(valuation_results.get('equity_value'))
        valuation_results['perpetuity_value'] = safe_num(valuation_results.get('perpetuity_value'))

        print("\n[DEBUG] TRADITIONAL METHOD INPUTS:")
        print(f"  Traditional 10yr Avg: ${valuation_results['average_owner_earnings']:,.0f}")
        print(f"  Cash+Investments: ${valuation_results['cash_and_investments']:,.0f}")
        print(f"  Total Debt: ${valuation_results['total_debt']:,.0f}")
        print(f"  Preferred Stock: ${valuation_results['preferred_stock']:,.0f}")
        print(f"  Shares Outstanding: {valuation_results['shares_outstanding']:,.0f}")
        print(f"  Traditional Fair Value per Share: ${valuation_results['fair_value_per_share']:,.2f}")
        print(f"  Traditional Equity Value: ${valuation_results['equity_value']:,.0f}")
        print(f"  Traditional Perpetuity Value: ${valuation_results['perpetuity_value']:,.0f}")

        # Print all raw values for debugging
        print("[DEBUG] Raw valuation_results dict:", valuation_results)
        print("[DEBUG] Raw balance_data dict:", balance_data)

        # Create enhanced scenario analysis
        scenario_df = self.create_scenario_analysis(
            valuation_results['average_owner_earnings'],
            valuation_results.get('shares_outstanding'),
            valuation_results.get('cash_and_investments', 0),
            valuation_results.get('total_debt', 0),
            preferred_stock=balance_data.get('preferred_stock', 0)
        )
        
        # Display results
        print(f"\n[BALANCE SHEET] Enhanced Analysis for {ticker.upper()}")
        print("=" * 50)
        print(f"Cash & Investments: ${(balance_data.get('cash_and_equivalents', 0) + balance_data.get('short_term_investments', 0)):,.0f}")
        print(f"Total Debt: ${balance_data.get('total_debt', 0):,.0f}")
        
        if balance_data.get('preferred_stock', 0) > 0:
            print(f"Preferred Stock: ${balance_data.get('preferred_stock', 0):,.0f}")
            if balance_data.get('preferred_shares', 0) > 0:
                per_share_pref = balance_data.get('preferred_stock', 0) / balance_data.get('preferred_shares', 0)
                print(f"Preferred Shares: {balance_data['preferred_shares']:,.0f} (${per_share_pref:,.0f} per share)")
                print(f"[NOTE] Preferred shares treated as debt-like obligation")
        
        if balance_data.get('shares_outstanding', 0) > 0:
            print(f"Common Shares Outstanding: {balance_data.get('shares_outstanding', 0):,.0f}")
        
        print(f"\n[VALUATION] Base Case Fair Value")
        print("=" * 50)
        print(f"10-Year Avg Owner Earnings: ${valuation_results['average_owner_earnings']:,.0f}")
        print(f"Discount Rate: {valuation_results['discount_rate']:.2%}")
        print(f"Growth Rate: {valuation_results['growth_rate']:.1%}")
        print(f"Perpetuity Value: ${valuation_results['perpetuity_value']:,.0f}")
        print(f"Equity Value: ${valuation_results['equity_value']:,.0f}")
        
        if valuation_results.get('fair_value_per_share'):
            print(f"Fair Value per Share: ${valuation_results['fair_value_per_share']:,.2f}")
        
        print(f"\n[SCENARIOS] Enhanced Scenario Analysis")
        print("=" * 50)
        print(scenario_df.to_string(index=False))
        
        # Save detailed report if requested
        if save_detailed_report:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_file = f"{ticker.upper()}_enhanced_fair_value_{timestamp}.txt"
            self.save_valuation_report(valuation_results, scenario_df, report_file, ticker, balance_data, alternative_methods, alternative_valuations)
        
        # Return comprehensive results
        return {
            'ticker': ticker.upper(),
            'balance_sheet_data': balance_data,
            'valuation_results': valuation_results,
            'alternative_methods': alternative_methods,
            'alternative_valuations': alternative_valuations,
            'scenario_analysis': scenario_df,
            'methodology': 'Enhanced fair value with multiple Owner Earnings methods'
        }
    
    def _find_latest_ticker_file(self, ticker: str) -> Optional[str]:
        """Find the latest downloaded file for a ticker."""
        try:
            from pathlib import Path
            downloaded_files = Path("downloaded_files")
            if not downloaded_files.exists():
                return None
            
            normalized_ticker = ticker.lower().replace('.', '_')
            ticker_files = list(downloaded_files.glob(f"*{normalized_ticker}*.xlsx"))
            if not ticker_files:
                return None
            
            # Return most recent file
            latest_file = sorted(ticker_files, key=lambda x: x.stat().st_mtime)[-1]
            return str(latest_file)
        except Exception:
            return None
    
    def calculate_fair_value_from_ticker(self, ticker: str, preferred_stock: float = 0) -> Dict:
        """
        Calculate fair value for a ticker by loading owner earnings data and using balance sheet adjustments.
        
        Args:
            ticker: Stock ticker symbol
            preferred_stock: Additional preferred stock amount to subtract
            
        Returns:
            Dict: Complete valuation results
        """
        # Load owner earnings data
        annual_data = self.load_owner_earnings_data(ticker, 'annual')
        if annual_data.empty:
            raise ValueError(f"No annual owner earnings data found for {ticker}")
        
        # Calculate 10-year average (or available years)
        years_to_use = min(10, len(annual_data))
        recent_data = annual_data.head(years_to_use)
        avg_owner_earnings = recent_data['Owner Earnings'].mean()
        
        print(f"[EARNINGS] Using {years_to_use}-year average Owner Earnings: ${avg_owner_earnings:,.0f}")
        
        # Extract balance sheet data
        latest_file = self._find_latest_ticker_file(ticker)
        balance_data = self.get_balance_sheet_adjustments(latest_file)
        
        # Calculate fair value using the core method
        results = self.calculate_fair_value(
            average_owner_earnings=avg_owner_earnings,
            cash_and_investments=balance_data['cash_and_equivalents'] + balance_data['short_term_investments'],
            total_debt=balance_data['total_debt'],
            preferred_stock=balance_data.get('preferred_stock', 0) + preferred_stock,
            shares_outstanding=balance_data.get('shares_outstanding', 0) if balance_data.get('shares_outstanding', 0) > 0 else None
        )
        
        # Add original data for reference
        results.update({
            'years_used': years_to_use,
            'cash_and_investments': balance_data['cash_and_equivalents'] + balance_data['short_term_investments'],
            'total_debt': balance_data['total_debt'],
            'preferred_stock': balance_data.get('preferred_stock', 0) + preferred_stock,
            'shares_outstanding': balance_data.get('shares_outstanding', 0) if balance_data.get('shares_outstanding', 0) > 0 else None
        })
        
        return results
    
    def load_owner_earnings_data(self, ticker: str, period: str = 'annual') -> pd.DataFrame:
        """
        Load owner earnings data for a ticker using the new naming convention.
        Args:
            ticker: Stock ticker symbol
            period: 'annual' or 'quarterly'
        Returns:
            DataFrame: Owner earnings data with Year and Owner Earnings columns
        """
        from pathlib import Path
        ticker_upper = ticker.upper().replace('.', '_')
        # New naming convention: {TICKER}_owner_earnings_annual.csv
        possible_paths = [
            Path(f"data/{ticker_upper}_owner_earnings_{period}.csv"),
            Path(f"../data/{ticker_upper}_owner_earnings_{period}.csv"),
        ]
        data_file = None
        for path in possible_paths:
            if path.exists():
                data_file = path
                break
        if not data_file:
            print(f"[WARNING] No {period} owner earnings data found. Tried:")
            for path in possible_paths:
                print(f"  - {path}")
            return pd.DataFrame()
        try:
            df = pd.read_csv(data_file)
            print(f"[DATA] Loaded {period} owner earnings data: {len(df)} records from {data_file}")
            return df
        except Exception as e:
            print(f"[ERROR] Failed to load {period} data from {data_file}: {e}")
            return pd.DataFrame()
    
    def calculate_fair_value_auto(self, 
                                 ticker: str,
                                 average_owner_earnings: float,
                                 discount_rate: Optional[float] = None,
                                 growth_rate: float = 0.02,
                                 years_to_project: int = 10,
                                 terminal_multiple: float = 15.0) -> Dict[str, float]:
        """
        Calculate fair value with automatic balance sheet data extraction.
        
        Args:
            ticker: Stock ticker symbol
            average_owner_earnings: Annual owner earnings to project
            discount_rate: Discount rate (uses 10Y Treasury if None)
            growth_rate: Annual growth rate for owner earnings
            years_to_project: Years to project cash flows
            terminal_multiple: P/E multiple for terminal value
            
        Returns:
            dict: Valuation components and final fair value
        """
        print(f"\n[AUTO] Extracting balance sheet data for {ticker.upper()}...")
        latest_file = self._find_latest_ticker_file(ticker)
        balance_data = self.get_balance_sheet_adjustments(latest_file)
        
        # Calculate total cash and investments
        total_cash = balance_data['cash_and_equivalents'] + balance_data['short_term_investments']
        total_debt = balance_data['total_debt']
        preferred_stock = balance_data.get('preferred_stock', 0)
        shares_outstanding = balance_data.get('shares_outstanding', 0) if balance_data.get('shares_outstanding', 0) > 0 else None
        
        print(f"[AUTO] Using extracted data:")
        print(f"   Total Cash & Investments: ${total_cash:,.0f}")
        print(f"   Total Debt: ${total_debt:,.0f}")
        if preferred_stock > 0:
            print(f"   Preferred Stock: ${preferred_stock:,.0f}")
        if shares_outstanding:
            print(f"   Shares Outstanding: {shares_outstanding:,.0f}")
        else:
            print("[WARNING] Shares outstanding not found in downloaded data")
            print("Per-share fair value will not be calculated")
        
        # Use the regular fair value calculation with extracted data
        return self.calculate_fair_value(
            average_owner_earnings=average_owner_earnings,
            discount_rate=discount_rate,
            growth_rate=growth_rate,
            years_to_project=years_to_project,
            terminal_multiple=terminal_multiple,
            cash_and_investments=total_cash,
            total_debt=total_debt,
            preferred_stock=preferred_stock,
            shares_outstanding=shares_outstanding
        )
    
    def calculate_fair_value(self, 
                           average_owner_earnings: float,
                           discount_rate: Optional[float] = None,
                           growth_rate: float = 0.0,
                           years_to_project: int = 10,
                           terminal_multiple: float = 15.0,
                           cash_and_investments: float = 0,
                           total_debt: float = 0,
                           preferred_stock: float = 0,
                           shares_outstanding: Optional[float] = None) -> Dict[str, float]:
        """
        Calculate fair value using simplified Owner Earnings approach.
        
        Methodology:
        1. Treat Owner Earnings as perpetual cash flow
        2. Apply discount rate to get present value
        3. Add cash and investments
        4. Subtract total debt
        5. Divide by shares for per-share value
        
        Args:
            average_owner_earnings: Annual owner earnings to project
            discount_rate: Discount rate (uses 10Y Treasury + 2% if None)
            growth_rate: Annual growth rate for owner earnings
            years_to_project: Not used in simplified approach (kept for compatibility)
            terminal_multiple: Not used in simplified approach (kept for compatibility)
            cash_and_investments: Net cash and investment assets
            total_debt: Total debt to subtract
            shares_outstanding: Shares outstanding for per-share value
            
        Returns:
            dict: Valuation components and final fair value
        """
        if discount_rate is None:
            treasury_rate = self.get_10_year_treasury_rate()
            discount_rate = treasury_rate + 0.02  # Add 2% risk premium
        
        print(f"\n[VALUATION] Fair Value Calculation")
        print(f"=" * 50)
        print(f"Base Owner Earnings: ${average_owner_earnings:,.0f}")
        print(f"Growth Rate: {growth_rate:.1%}")
        print(f"Discount Rate: {discount_rate:.2%}")
        
        # Calculate growing perpetuity value
        # Formula: Owner Earnings * (1 + growth) / (discount - growth)
        if discount_rate <= growth_rate:
            print(f"Warning: Discount rate ({discount_rate:.2%}) must be greater than growth rate ({growth_rate:.2%})")
            print(f"Using discount rate of {growth_rate + 0.02:.2%}")
            discount_rate = growth_rate + 0.02
        
        # Growing perpetuity formula
        adjusted_earnings = average_owner_earnings * (1 + growth_rate)
        perpetuity_value = adjusted_earnings / (discount_rate - growth_rate)
        
        # Calculate final equity value
        equity_value = perpetuity_value + cash_and_investments - total_debt - preferred_stock
        
        print(f"\n[CALCULATION] Perpetuity Valuation:")
        print(f"   Next Year Owner Earnings: ${adjusted_earnings:,.0f}")
        print(f"   Perpetuity Value: ${perpetuity_value:,.0f}")
        
        print(f"\n[ADJUSTMENTS] Balance Sheet:")
        print(f"   Cash & Investments: +${cash_and_investments:,.0f}")
        print(f"   Total Debt: -${total_debt:,.0f}")
        if preferred_stock > 0:
            print(f"   Preferred Stock: -${preferred_stock:,.0f}")
        print(f"   Final Equity Value: ${equity_value:,.0f}")
        
        # Calculate per-share value if shares provided
        per_share_value = None
        if shares_outstanding and shares_outstanding > 0:
            per_share_value = equity_value / shares_outstanding
            print(f"\n[PER SHARE] Valuation:")
            print(f"   Shares Outstanding: {shares_outstanding:,.0f}")
            print(f"   Fair Value per Share: ${per_share_value:,.2f}")
        
        return {
            'average_owner_earnings': average_owner_earnings,
            'discount_rate': discount_rate,
            'growth_rate': growth_rate,
            'perpetuity_value': perpetuity_value,
            'cash_and_investments': cash_and_investments,
            'total_debt': total_debt,
            'preferred_stock': preferred_stock,
            'equity_value': equity_value,
            'shares_outstanding': shares_outstanding,
            'fair_value_per_share': per_share_value,
            'terminal_multiple': terminal_multiple,  # Kept for compatibility
            'years_projected': years_to_project,     # Kept for compatibility
            # Legacy fields for backward compatibility
            'enterprise_value': perpetuity_value,   
            'cash_flow_pv': perpetuity_value,
            'terminal_pv': 0
        }
    
    def create_scenario_analysis(self, 
                               average_owner_earnings: float,
                               shares_outstanding: Optional[float] = None,
                               cash_and_investments: float = 0,
                               total_debt: float = 0,
                               preferred_stock: float = 0) -> pd.DataFrame:
        """
        Create scenario analysis with different growth rates and discount rates.
        
        Args:
            average_owner_earnings: Base annual owner earnings
            shares_outstanding: Shares outstanding for per-share calculations
            cash_and_investments: Net cash and investments
            total_debt: Total debt
            preferred_stock: Preferred stock value (treated as debt-like)
            
        Returns:
            DataFrame: Scenario analysis results
        """
        scenarios = []
        
        # Define scenarios
        scenario_configs = [
            {'name': 'Conservative', 'growth': 0.0, 'discount': 0.06, 'terminal_multiple': 12},
            {'name': 'Base Case', 'growth': 0.02, 'discount': 0.045, 'terminal_multiple': 15},
            {'name': 'Optimistic', 'growth': 0.04, 'discount': 0.04, 'terminal_multiple': 18},
            {'name': 'Pessimistic', 'growth': -0.01, 'discount': 0.07, 'terminal_multiple': 10}
        ]
        
        print(f"\n[SCENARIOS] Fair Value Scenario Analysis")
        print(f"=" * 60)
        
        for config in scenario_configs:
            result = self.calculate_fair_value(
                average_owner_earnings=average_owner_earnings,
                discount_rate=config['discount'],
                growth_rate=config['growth'],
                terminal_multiple=config['terminal_multiple'],
                cash_and_investments=cash_and_investments,
                total_debt=total_debt,
                preferred_stock=preferred_stock,
                shares_outstanding=shares_outstanding
            )
            
            scenario = {
                'Scenario': config['name'],
                'Growth Rate': f"{config['growth']:.1%}",
                'Discount Rate': f"{config['discount']:.1%}",
                'Equity Value': result['equity_value']
            }
            
            if result['fair_value_per_share']:
                scenario['Fair Value per Share'] = result['fair_value_per_share']
            
            scenarios.append(scenario)
            
            print(f"\n{config['name'].upper()} SCENARIO:")
            print(f"   Growth: {config['growth']:.1%}, Discount: {config['discount']:.1%}")
            print(f"   Equity Value: ${result['equity_value']:,.0f}")
            if result['fair_value_per_share']:
                print(f"   Per Share: ${result['fair_value_per_share']:,.2f}")
        
        return pd.DataFrame(scenarios)
    
    def save_valuation_report(self, 
                            valuation_results: Dict,
                            scenario_df: pd.DataFrame,
                            output_file: str,
                            ticker: str = "",
                            balance_data: Dict = None,
                            alternative_methods: Dict = None,
                            alternative_valuations: Dict = None):
        """
        Save comprehensive valuation report to file.
        
        Args:
            valuation_results: Base case valuation results
            scenario_df: Scenario analysis DataFrame
            output_file: Output file path
        """
        try:
            # Detect insurance/bank tickers
                is_insurance = ticker.strip().lower() in ["lnc", "brk.b", "brk.a", "pru", "met", "all", "hig", "aig", "afg", "cna", "l", "unm", "gl", "ajg", "pfg", "cno", "sig", "ath", "voya", "lfg", "bro", "trv", "wrb", "acgl", "mkln", "kmpr", "argo", "rli", "faft", "mcsy", "hmn", "ufcs", "nghc", "mbi", "esnt", "mtg", "amhc", "amhc.u", "amhc.ws"]
                with open(output_file, 'w') as f:
                    f.write(f"MARKETSWIMMER ENHANCED FAIR VALUE ANALYSIS - {ticker.upper()}\n")
                    f.write("=" * 50 + "\n\n")
                    # Alternative Owner Earnings Methods section
                    if alternative_methods and not is_insurance:
                        f.write("ALTERNATIVE OWNER EARNINGS METHODS:\n")
                        f.write("=" * 50 + "\n")
                        # Calculate averages for each method
                        method_averages = {}
                        for method_name in ['traditional', 'operating_cash_flow', 'free_cash_flow', 'maintenance_capex_runrate']:
                            values = []
                            for year_data in alternative_methods.values():
                                if method_name in year_data:
                                    values.append(year_data[method_name]['value'])
                            if values:
                                avg_value = sum(values) / len(values)
                                method_averages[method_name] = avg_value
                        f.write("\nMETHOD COMPARISON (10-Year Averages):\n")
                        for method_name, avg_value in method_averages.items():
                            method_display = method_name.replace('_', ' ').title()
                            f.write(f"{method_display:25s}: ${avg_value:>15,.0f}\n")
                        # Show methodology explanation
                        f.write("\nMETHODOLOGY EXPLANATION:\n")
                        f.write("1. Traditional Method: Net Income + Depreciation - CapEx - Working Capital Changes\n")
                        f.write("   - Warren Buffett's original formula\n")
                        f.write("   - Best for stable businesses with predictable working capital\n\n")
                        f.write("2. Operating Cash Flow Method: Operating Cash Flow - CapEx\n")
                        f.write("   - Alternative approach discussed by Buffett\n")
                        f.write("   - Uses actual cash flow from operations\n")
                        f.write("   - May be more accurate for businesses with volatile working capital\n\n")
                        f.write("3. Free Cash Flow Method: Operating Cash Flow - CapEx\n")
                        f.write("   - Standard financial analysis approach\n")
                        f.write("   - Widely used by analysts and investors\n\n")
                        f.write("4. Maintenance CapEx Run-Rate: Operating Cash Flow - Maintenance CapEx (10-quarter average)\n")
                        f.write("   - Maintenance CapEx is estimated as the average CapEx over the last 10 quarters, as a proxy for the capital needed to sustain operations.\n")
                        f.write("   - This method is useful when true maintenance CapEx is not disclosed, providing a practical run-rate estimate.\n\n")
                        # Show differences
                        if 'traditional' in method_averages and 'operating_cash_flow' in method_averages:
                            trad_avg = method_averages['traditional']
                            ocf_avg = method_averages['operating_cash_flow']
                            if trad_avg != 0:
                                diff_pct = ((ocf_avg - trad_avg) / trad_avg) * 100
                                f.write(f"Operating Cash Flow vs Traditional: {diff_pct:+.1f}% difference\n")
                                if abs(diff_pct) > 20:
                                    f.write("Large difference suggests reviewing working capital treatment\n")
                                elif abs(diff_pct) < 5:
                                    f.write("Methods are very consistent\n")
                        f.write("\n")
                        # Alternative valuations if available
                        if alternative_valuations:
                            f.write("FAIR VALUE USING ALTERNATIVE METHODS:\n")
                            primary_fv = valuation_results.get('fair_value_per_share', 0)
                            f.write(f"Traditional Method Fair Value: ${primary_fv:.2f} per share\n")
                            for method_name, results in alternative_valuations.items():
                                method_display = method_name.replace('_', ' ').title()
                                alt_fv = results.get('fair_value_per_share', 0)
                                f.write(f"{method_display} Fair Value: ${alt_fv:.2f} per share\n")
                                if primary_fv > 0:
                                    diff_pct = ((alt_fv - primary_fv) / primary_fv) * 100
                                    f.write(f"   Difference from Traditional: {diff_pct:+.1f}%\n")
                            f.write("\n")
                    elif is_insurance:
                        f.write("ALTERNATIVE OWNER EARNINGS METHODS:\n")
                        f.write("=" * 50 + "\n")
                        f.write("[WARNING] OCF-based and FCF-based fair value are suppressed for insurance/bank tickers due to unreliable cash flow metrics. Only the traditional method is shown.\n\n")
                    # ...existing code...
                
                # Balance sheet components if available
                if balance_data:
                    f.write("BALANCE SHEET COMPONENTS:\n")
                    f.write(f"Cash & Short-term Investments: ${balance_data.get('cash_and_equivalents', 0) + balance_data.get('short_term_investments', 0):,.0f}\n")
                    f.write(f"Total Debt: ${balance_data.get('total_debt', 0):,.0f}\n")
                    if balance_data.get('preferred_stock', 0) > 0:
                        f.write(f"Preferred Stock: ${balance_data.get('preferred_stock', 0):,.0f}\n")
                        if balance_data.get('preferred_shares', 0) > 0:
                            per_share = balance_data.get('preferred_stock', 0) / balance_data.get('preferred_shares', 0)
                            f.write(f"Preferred Shares Outstanding: {balance_data['preferred_shares']:,.0f}\n")
                            f.write(f"Preferred Stock per Share: ${per_share:,.0f}\n")
                    if balance_data.get('shares_outstanding', 0) > 0:
                        f.write(f"Common Shares Outstanding: {balance_data.get('shares_outstanding', 0):,.0f}\n")
                    f.write("\n")
                
                # Base case summary
                f.write("BASE CASE VALUATION:\n")
                f.write(f"Average Owner Earnings: ${valuation_results['average_owner_earnings']:,.0f}\n")
                f.write(f"Discount Rate: {valuation_results['discount_rate']:.2%}\n")
                f.write(f"Growth Rate: {valuation_results['growth_rate']:.1%}\n")
                f.write(f"Perpetuity Value: ${valuation_results['perpetuity_value']:,.0f}\n")
                f.write(f"Equity Value: ${valuation_results['equity_value']:,.0f}\n")
                
                if valuation_results.get('fair_value_per_share'):
                    f.write(f"Fair Value per Share: ${valuation_results['fair_value_per_share']:,.2f}\n")
                else:
                    f.write("Fair Value per Share: Not available (shares outstanding not provided)\n")
                
                f.write("\n\nSCENARIO ANALYSIS:\n")
                f.write(scenario_df.to_string(index=False))
                f.write("\n\n")
                
                # Enhanced scenario breakdown
                f.write("DETAILED SCENARIO BREAKDOWN:\n")
                f.write("=" * 50 + "\n\n")
                
                scenarios = [
                    {'name': 'Conservative', 'growth': 0.0, 'discount': 0.06},
                    {'name': 'Base Case', 'growth': 0.02, 'discount': 0.065},
                    {'name': 'Optimistic', 'growth': 0.02, 'discount': 0.045},
                    {'name': 'Pessimistic', 'growth': -0.01, 'discount': 0.07}
                ]
                
                for config in scenarios:
                    # Recalculate for detailed breakdown
                    adjusted_earnings = valuation_results['average_owner_earnings'] * (1 + config['growth'])
                    perpetuity_value = adjusted_earnings / (config['discount'] - config['growth'])
                    cash_investments = valuation_results.get('cash_and_investments', 0)
                    debt = valuation_results.get('total_debt', 0)
                    preferred = valuation_results.get('preferred_stock', 0)
                    equity_value = perpetuity_value + cash_investments - debt - preferred
                    
                    f.write(f"{config['name'].upper()} SCENARIO ({config['growth']:.1%} Growth, {config['discount']:.1%} Discount):\n")
                    f.write(f"Base Owner Earnings: ${valuation_results['average_owner_earnings']:,.0f}\n")
                    f.write(f"Next Year Owner Earnings: ${adjusted_earnings:,.0f}\n")
                    f.write(f"Perpetuity Value: ${perpetuity_value:,.0f}\n")
                    f.write(f"Plus: Cash & Investments: +${cash_investments:,.0f}\n")
                    f.write(f"Less: Total Debt: -${debt:,.0f}\n")
                    if preferred > 0:
                        f.write(f"Less: Preferred Stock: -${preferred:,.0f}\n")
                    f.write(f"Final Equity Value: ${equity_value:,.0f}\n")
                    if valuation_results.get('shares_outstanding'):
                        per_share = equity_value / valuation_results['shares_outstanding']
                        f.write(f"Fair Value per Share: ${per_share:.2f}\n")
                    f.write("\n")
                
                # Methodology notes
                f.write("METHODOLOGY:\n")
                f.write("1. Calculate 10-year average of Owner Earnings\n")
                f.write("2. Apply growing perpetuity formula with discount rate\n")
                f.write("3. Add cash and investments\n")
                f.write("4. Subtract debt and preferred stock\n")
                f.write("5. Calculate per-share fair value\n\n")
                
                f.write("NOTES:\n")
                f.write("- Preferred stock treated as debt-like obligation\n")
                f.write("- Insurance company methodology excludes working capital changes\n")
                f.write("- Balance sheet data from most recent quarter\n")
                print(f"\n[SAVE] Enhanced valuation report saved to: {output_file}")
        except Exception as e:
            print(f"[ERROR] Failed to save report: {e}")


def main():
    """Example usage of FairValueCalculator."""
    calculator = FairValueCalculator()
    
    # Example with dummy data
    print("MarketSwimmer Fair Value Calculator")
    print("=" * 40)
    
    # This would normally load from MarketSwimmer output
    # calculator.load_owner_earnings_data("data/owner_earnings_annual_AAPL.csv")
    
    # Example calculation
    example_earnings = 50_000_000_000  # $50B annual owner earnings
    example_shares = 15_000_000_000    # 15B shares
    example_cash = 100_000_000_000     # $100B cash
    example_debt = 20_000_000_000      # $20B debt
    
    results = calculator.calculate_fair_value(
        average_owner_earnings=example_earnings,
        shares_outstanding=example_shares,
        cash_and_investments=example_cash,
        total_debt=example_debt
    )
    
    scenarios = calculator.create_scenario_analysis(
        average_owner_earnings=example_earnings,
        shares_outstanding=example_shares,
        cash_and_investments=example_cash,
        total_debt=example_debt
    )
    
    print(f"\nFinal Fair Value: ${results['fair_value_per_share']:,.2f} per share")


if __name__ == "__main__":
    main()

