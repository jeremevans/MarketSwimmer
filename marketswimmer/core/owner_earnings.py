"""
Owner earnings calculation and financial analysis utilities for MarketSwimmer.
"""
import os
import sys
import glob
import pandas as pd

class OwnerEarningsCalculator:
    def _get_maintenance_capex_run_rate(self, periods=10):
        """
        Calculate maintenance CapEx as the average of the last N quarters of CapEx.
        Returns the average value (float). If not enough data, returns 0.
        """
        capex_data = self.owner_earnings_data.get('capex', {})
        if not capex_data:
            return 0.0
        # Sort periods (should be in YYYYQ or similar format)
        sorted_periods = sorted(capex_data.keys(), reverse=True)
        last_periods = sorted_periods[:periods]
        capex_values = [capex_data[p] for p in last_periods if capex_data[p] is not None]
        if not capex_values:
            return 0.0
        return sum(capex_values) / len(capex_values)
    def _find_or_empty(self, df, terms, periods_to_extract):
        result = self._find_financial_item(df, terms, periods_to_extract)
        return result if result is not None else {}

    def __init__(self, xlsx_file_path=None, force_bank=False, force_insurance=False):
        """
        Initialize the calculator.

        Args:
            xlsx_file_path (str, optional): Path to the XLSX file with financial data
            force_bank (bool, optional): Force treatment as bank financials
            force_insurance (bool, optional): Force treatment as insurance financials
        """
        self.meta = {
            'ticker': None,
            'company_name': None,
            'file_path': xlsx_file_path
        }
        # Ensure company_name and ticker are set if file path is provided
        if xlsx_file_path:
            file_basename = os.path.basename(xlsx_file_path)
            if '_' in file_basename:
                parts = file_basename.split('_')
                if len(parts) >= 3 and parts[0] == "financials" and parts[1] == "export":
                    self.meta['ticker'] = parts[2].upper()
                    self.meta['company_name'] = self.meta['ticker']
                else:
                    for part in parts:
                        if 'export' in part.lower():
                            idx = parts.index(part)
                            if idx + 1 < len(parts):
                                self.meta['ticker'] = parts[idx + 1].upper()
                                self.meta['company_name'] = self.meta['ticker']
                                break
                    else:
                        self.meta['ticker'] = parts[0].upper() if parts else "UNKNOWN"
                        self.meta['company_name'] = self.meta['ticker']
            else:
                self.meta['company_name'] = file_basename.split('.')[0]
                self.meta['ticker'] = self.meta['company_name'].upper()
            if not self.meta.get('company_name'):
                self.meta['company_name'] = file_basename.split('.')[0] if file_basename else "UNKNOWN"
        self.owner_earnings_data = {}
        self.force_bank = force_bank
        self.force_insurance = force_insurance
        self.preferred_data_type = None
        self.statements = {
            'income_statement': None,
            'balance_sheet': None,
            'cash_flow': None
        }

    def extract_owner_earnings_components(self):
        """Extract owner earnings components from loaded financial statements."""
        # Extract Net Income
        net_income = self._find_financial_item(
            self.statements['income_statement'],
            ['net income common', 'net income', 'net earnings'],
            40
        )
        # Extract Depreciation & Amortization
        depreciation = self._find_financial_item(
            self.statements['cash_flow'],
            ['depreciation', 'depreciation & amortization', 'depreciation/amortization'],
            40
        )
        # Extract CapEx (Capital Expenditures)
        capex = self._find_financial_item(
            self.statements['cash_flow'],
            ['capital expenditures', 'capex', 'capital expenditure', 'purchase of property'],
            40
        )
        # Extract Stock-Based Compensation (optional, fallback to 0 if not found)
        stock_based_comp = self._find_financial_item(
            self.statements['cash_flow'],
            [
                'stock-based compensation',
                'stock based compensation',
                'stock compensation',
                'stockcomp',
                'share-based compensation',
                'share based compensation',
                'share compensation',
                'stock based comp',
                'stock-based comp',
                'stock awards',
                'equity compensation',
                'equity-based compensation',
                'equity based compensation'
            ],
            40
        )
        print("DEBUG: stock_based_comp keys:", list(stock_based_comp.keys()))
        # Extract Operating Cash Flow (optional, fallback to 0 if not found)
        operating_cash_flow = self._find_financial_item(
            self.statements['cash_flow'],
            ['operating cash flow', 'net cash from operating activities', 'cash from operations'],
            40
        )
        # Extract Working Capital Change (from balance sheet calculation)
        working_capital_change = self._get_working_capital_changes_from_balance_sheet(40)

        # Store in owner_earnings_data
        self.owner_earnings_data = {
            'net_income': net_income or {},
            'depreciation': depreciation or {},
            'capex': capex or {},
            'stock_based_comp': stock_based_comp or {},
            'operating_cash_flow': operating_cash_flow or {},
            'working_capital_change': working_capital_change or {},
        }
        """Extract owner earnings components from loaded financial statements."""
        # Extract Net Income
        net_income = self._find_financial_item(
            self.statements['income_statement'],
            ['net income common', 'net income', 'net earnings'],
            40
        )
        # Extract Depreciation & Amortization
        depreciation = self._find_financial_item(
            self.statements['cash_flow'],
            ['depreciation', 'depreciation & amortization', 'depreciation/amortization'],
            40
        )
        # Extract CapEx (Capital Expenditures)
        capex = self._find_financial_item(
            self.statements['cash_flow'],
            ['capital expenditures', 'capex', 'capital expenditure', 'purchase of property'],
            40
        )
        # Extract Stock-Based Compensation (optional, fallback to 0 if not found)
        print("DEBUG: Cash flow statement first column values:")
        print(self.statements['cash_flow'].iloc[:, 0].astype(str).tolist())
        stock_based_comp = self._find_financial_item(
            self.statements['cash_flow'],
            [
                'stock-based compensation',
                'stock based compensation',
                'stock compensation',
                'stockcomp',
                'share-based compensation',
                'share based compensation',
                'share compensation',
                'stock based comp',
                'stock-based comp',
                'stock awards',
                'equity compensation',
                'equity-based compensation',
                'equity based compensation'
            ],
            40
        )
        print("DEBUG: stock_based_comp keys:", list(stock_based_comp.keys()))
        # Extract Operating Cash Flow (optional, fallback to 0 if not found)
        operating_cash_flow = self._find_financial_item(
            self.statements['cash_flow'],
            ['operating cash flow', 'net cash from operating activities', 'cash from operations'],
            40
        )
        # Extract Working Capital Change (from balance sheet calculation)
        working_capital_change = self._get_working_capital_changes_from_balance_sheet(40)

        # Store in owner_earnings_data
        self.owner_earnings_data = {
            'net_income': net_income or {},
            'depreciation': depreciation or {},
            'capex': capex or {},
            'stock_based_comp': stock_based_comp or {},
            'operating_cash_flow': operating_cash_flow or {},
            'working_capital_change': working_capital_change or {},
        }
    def _quarter_to_number(self, month_part):
        """Convert a month abbreviation to a quarter number (1-4)."""
        month_part = month_part.strip().lower()
        if month_part.startswith('mar'):
            return 1
        if month_part.startswith('jun'):
            return 2
        if month_part.startswith('sep'):
            return 3
        if month_part.startswith('dec'):
            return 4
        return 0
    def _find_sheet(self, sheet_names, possible_names):
        """
        Find a sheet name from a list of possible names (case-insensitive, partial match allowed).
        Args:
            sheet_names (list): List of sheet names from the Excel file.
            possible_names (list): List of possible names or keywords to match.
        Returns:
            str or None: The matched sheet name, or None if not found.
        """
        sheet_names_lower = [s.lower() for s in sheet_names]
        for name in possible_names:
            name_lower = name.lower()
            # Exact match
            if name_lower in sheet_names_lower:
                return sheet_names[sheet_names_lower.index(name_lower)]
            # Partial match
            for i, s in enumerate(sheet_names_lower):
                if name_lower in s:
                    return sheet_names[i]
        return None
    """
    Calculator for Warren Buffett's owner earnings and related financial metrics.
    Handles extraction, calculation, and reporting for annual and quarterly data.
    """

    def calculate_owner_earnings(self):
        """Calculate owner earnings for each available period (year or quarter)."""
        if not self.owner_earnings_data:
            self.extract_owner_earnings_components()

        print(f"\n[MONEY] Calculating Owner Earnings for {self.meta['company_name']}...")
        # Get all available periods (not just years)
        all_periods = set()
        for component in self.owner_earnings_data.values():
            if component is None:
                continue
            all_periods.update(component.keys())

        if not all_periods:
            print("[ERROR] No available periods found. Skipping calculation.")
            return {}

        owner_earnings = {}

        for period in sorted(all_periods, reverse=True):
            try:
                data = self._gather_components_for_period(period)
                if data is None or not isinstance(data, dict):
                    print(f"[WARNING] No data found for period {period}. Skipping.")
                    continue
                owner_earnings[period] = self._assemble_owner_earnings_row(data)
            except (KeyError, ValueError, TypeError, AttributeError) as e:
                print(f"[WARNING]  Error calculating owner earnings for {period}: {e}")
                continue

        if not owner_earnings:
            print("[ERROR] No owner earnings could be calculated for any period.")
        return owner_earnings

    def _gather_components_for_period(self, period):
        """
        Gather all relevant owner earnings components for a given period (year or quarter) from self.owner_earnings_data.
        """
        return {
            'net_income': self.owner_earnings_data.get('net_income', {}).get(period, 0),
            'depreciation': self.owner_earnings_data.get('depreciation', {}).get(period, 0),
            'stock_based_comp': self.owner_earnings_data.get('stock_based_comp', {}).get(period, 0),
            'capex': self.owner_earnings_data.get('capex', {}).get(period, 0),
            'working_capital_change': self.owner_earnings_data.get('working_capital_change', {}).get(period, 0),
            'operating_cash_flow': self.owner_earnings_data.get('operating_cash_flow', {}).get(period, 0)
        }

    def _gather_components_for_year(self, year):
        """
    Gather all relevant owner earnings components for a given year from
    self.owner_earnings_data.
        """
        return {
            'net_income': self.owner_earnings_data.get('net_income', {}).get(year, 0),
            'depreciation': self.owner_earnings_data.get('depreciation', {}).get(year, 0),
            'stock_based_comp': self.owner_earnings_data.get('stock_based_comp', {}).get(year, 0),
            'capex': self.owner_earnings_data.get('capex', {}).get(year, 0),
            'working_capital_change': self.owner_earnings_data.get('working_capital_change', {})
                .get(year, 0),
            'operating_cash_flow': self.owner_earnings_data.get(
                'operating_cash_flow', {}).get(year, 0)
        }
    def _assemble_owner_earnings_row(self, data, is_bank=None, is_insurance=None):
        """
        Assemble a dictionary for a single period's owner earnings calculation.
        """
        net_income = data.get('net_income', 0)
        depreciation = data.get('depreciation', 0)
        stock_comp = data.get('stock_based_comp', 0)
        capex = data.get('capex', 0)
        wc_change = data.get('working_capital_change', 0)
        # Allow explicit override for is_bank/is_insurance, else detect
        if is_bank is None:
            is_bank = self.force_bank or self._detect_bank()
        if is_insurance is None:
            is_insurance = self.force_insurance or self._detect_insurance_company()
        owner_earnings_value = self._calculate_owner_earnings_value(
            net_income, depreciation, stock_comp, capex, wc_change,
            is_bank=is_bank, is_insurance=is_insurance
        )
        return {
            'net_income': net_income,
            'depreciation': depreciation,
            'capex': capex,
            'stock_based_comp': stock_comp,
            'working_capital_change': wc_change,
            'owner_earnings': owner_earnings_value
        }
    def _parse_period_from_column(self, col_str):
        """
    Parse a column string to extract (year, quarter_priority, month_part) or
    (year, 5, 'Annual').
    Returns (year, quarter_priority, month_part) or None if not found.
        """
        try:
            # Handle StockRow quarterly format like "Dec '24", "Jun '25", etc.
            if "'" in col_str:
                parts = col_str.split("'")
                if len(parts) == 2:
                    month_part = parts[0].strip()
                    year_str = parts[1].strip()
                    if len(year_str) == 2 and year_str.isdigit():
                        year_int = int(year_str)
                        if year_int <= 30:
                            year = 2000 + year_int
                        else:
                            year = 1900 + year_int
                        quarter_priority = self._get_quarter_priority(month_part)
                        return (year, quarter_priority, month_part)
            # Handle other year formats
            if any(char.isdigit() for char in col_str):
                # Extract 4-digit year from column name
                for part in col_str.split():
                    if len(part) == 4 and part.isdigit():
                        year = int(part)
                        if 2010 <= year <= 2030:
                            return (year, 5, "Annual")
                # Try to extract year from beginning of string
                if len(col_str) >= 4 and col_str[:4].isdigit():
                    year = int(col_str[:4])
                    if 2010 <= year <= 2030:
                        return (year, 5, "Annual")
        except (ValueError, TypeError, AttributeError):
            pass
        return None

    def _clean_numeric_value(self, value):
        """
        Clean and convert a value to float, handling commas, $, %, parentheses, and whitespace.
        """
        if isinstance(value, str):
            clean_value = value.replace(',', '').replace('$', '').replace('%', '').strip()
            # Handle negative values in parentheses
            if clean_value.startswith('(') and clean_value.endswith(')'):
                clean_value = '-' + clean_value[1:-1]
            try:
                return float(clean_value)
            except ValueError:
                return None
        else:
            try:
                return float(value)
            except (ValueError, TypeError):
                return None

    def _get_quarter_priority(self, month_part):
        if month_part.startswith('Jan') or month_part.startswith('Mar'):
            return 1  # March
        if month_part.startswith('Apr') or month_part.startswith('Jun'):
            return 2
        if month_part.startswith('Jul') or month_part.startswith('Sep'):
            return 3
        if month_part.startswith('Oct') or month_part.startswith('Dec'):
            return 4
        return 0

    def _build_owner_earnings_dataframe(self, owner_earnings, is_bank):
        """
        Build a DataFrame from owner earnings dictionary for both annual and quarterly calculations.
        """
        if not owner_earnings or not isinstance(owner_earnings, dict):
            print("[ERROR] No owner earnings data provided for DataFrame generation.")
            return None
        df_data = []
        for period, data in owner_earnings.items():
            if data is None or not isinstance(data, dict):
                print(f"[WARNING] Skipping period {period} due to missing or invalid data.")
                continue
            stock_comp = data.get('stock_based_comp', 0)
            print(f"DEBUG: Building row for period {period}")
            print(f"  stock_comp: {stock_comp}")
            print(f"  data: {data}")
            oe_bank = self._calculate_owner_earnings_value(
                data.get('net_income', 0), data.get('depreciation', 0), stock_comp, data.get('capex', 0),
                data.get('working_capital_change', 0), is_bank=True)
            oe_nonbank = self._calculate_owner_earnings_value(
                data.get('net_income', 0), data.get('depreciation', 0), stock_comp, data.get('capex', 0),
                data.get('working_capital_change', 0), is_bank=False, is_insurance=False)
            owner_earnings_value = oe_bank if is_bank else oe_nonbank
            row = {
                'Period': period,
                'Net Income': data.get('net_income', 0),
                'Depreciation': data.get('depreciation', 0),
                'Stock-Based Compensation': stock_comp,
                'Non-Cash Items': data.get('depreciation', 0) + stock_comp,
                'CapEx': data.get('capex', 0),
                'Working Capital Change': data.get('working_capital_change', 0),
                'Owner Earnings (Bank)': oe_bank,
                'Owner Earnings (Non-Bank)': oe_nonbank,
                'Owner Earnings': owner_earnings_value
            }
            df_data.append(row)
        if not df_data:
            print("[ERROR] No valid owner earnings rows to build DataFrame.")
            return None
        df = pd.DataFrame(df_data)
        if df.empty:
            print("[ERROR] Owner earnings DataFrame is empty after construction.")
            return None
        return df

    def _calculate_owner_earnings_value(
        self, net_income, depreciation, stock_comp, capex, wc_change,
        *, is_bank=False, is_insurance=False
    ):
        """
        Centralized calculation for owner earnings.
        For banks/insurance: OE = Net Income + Depreciation + Stock-Based Comp + CapEx
        For non-banks:
            OE = Net Income + Depreciation + Stock-Based Comp + CapEx - Working Capital Changes

        Note: CapEx is typically negative in financials when investment is made (cash outflow),
        so we add it to the formula to get the correct effect (reduce owner earnings).
        This matches Buffett's definition and standard financial statement conventions.
        """
        non_cash = depreciation + stock_comp
        if is_bank or is_insurance:
            return net_income + non_cash + capex
        return net_income + non_cash + capex - wc_change


    def load_financial_data(self, xlsx_file_path):
        """
        Load financial data from an XLSX file.

        Args:
            xlsx_file_path (str): Path to the XLSX file with financial data
        """
        self.meta['file_path'] = xlsx_file_path
        file_basename = os.path.basename(xlsx_file_path)

        # Extract company name and ticker from filename
        if '_' in file_basename:
            parts = file_basename.split('_')
            # For standard format "financials_export_TICKER_date", ticker is at index 2
            if len(parts) >= 3 and parts[0] == "financials" and parts[1] == "export":
                self.meta['ticker'] = parts[2].upper()
                self.meta['company_name'] = self.meta['ticker']  # Use ticker as company name
            else:
                # Look for ticker in filename (usually after 'export' and before date)
                for part in parts:
                    if 'export' in part.lower():
                        idx = parts.index(part)
                        if idx + 1 < len(parts):
                            self.meta['ticker'] = parts[idx + 1].upper()
                            self.meta['company_name'] = self.meta['ticker']
                            break
                else:
                    # Fallback: use first part as ticker
                    self.meta['ticker'] = parts[0].upper() if parts else "UNKNOWN"
                    self.meta['company_name'] = self.meta['ticker']
        else:
            self.meta['company_name'] = file_basename.split('.')[0]
            self.meta['ticker'] = self.meta['company_name'].upper()

        # Ensure company_name is always a string
        if not self.meta.get('company_name'):
            self.meta['company_name'] = file_basename.split('.')[0] if file_basename else "UNKNOWN"

    def load_financial_statements(self):
        """Load all financial statement tabs from the XLSX file."""
        try:
            print(f"[DATA] Loading financial data from: {os.path.basename(self.meta['file_path'])}")

            # Get all sheet names
            xl_file = pd.ExcelFile(self.meta['file_path'])
            sheet_names = xl_file.sheet_names
            print(f"[INFO] Available sheets: {sheet_names}")

            # Try to identify sheets by common names - prefer Annual (A) over Quarterly (Q)
            # Look for annual data first, then fall back to quarterly
            income_sheet = (
                self._find_sheet(sheet_names, ['Income Statement, A']) or
                self._find_sheet(sheet_names, ['Income Statement, Q']) or
                self._find_sheet(sheet_names, ['income', 'profit', 'earnings', 'statement'])
            )

            balance_sheet = (
                self._find_sheet(sheet_names, ['Balance Sheet, A']) or
                self._find_sheet(sheet_names, ['Balance Sheet, Q']) or
                self._find_sheet(sheet_names, ['balance', 'position', 'sheet'])
            )

            cashflow_sheet = (
                self._find_sheet(sheet_names, ['Cash Flow, A']) or
                self._find_sheet(sheet_names, ['Cash Flow, Q']) or
                self._find_sheet(sheet_names, ['cash', 'flow', 'cashflow'])
            )

            # Load the sheets
            if income_sheet:
                self.statements['income_statement'] = pd.read_excel(self.meta['file_path'], sheet_name=income_sheet)
                print(f"[OK] Loaded Income Statement: {income_sheet}")
                if self.statements['income_statement'] is not None:
                    print(f"   [DATA] Shape: {self.statements['income_statement'].shape}")
                else:
                    print("   [ERROR] Income Statement DataFrame is None!")
                data_type = (
                    "Annual" if ", A" in income_sheet else (
                        "Quarterly" if ", Q" in income_sheet else "Unknown"
                    )
                )
                print(f"   [DATE] Data type: {data_type}")

            if balance_sheet:
                self.statements['balance_sheet'] = pd.read_excel(self.meta['file_path'], sheet_name=balance_sheet)
                print(f"[OK] Loaded Balance Sheet: {balance_sheet}")
                if self.statements['balance_sheet'] is not None:
                    print(f"   [DATA] Shape: {self.statements['balance_sheet'].shape}")
                else:
                    print("   [ERROR] Balance Sheet DataFrame is None!")
                data_type = (
                    "Annual" if ", A" in balance_sheet else (
                        "Quarterly" if ", Q" in balance_sheet else "Unknown"
                    )
                )
                print(f"   [DATE] Data type: {data_type}")

            if cashflow_sheet:
                self.statements['cash_flow'] = pd.read_excel(self.meta['file_path'], sheet_name=cashflow_sheet)
                print(f"[OK] Loaded Cash Flow Statement: {cashflow_sheet}")
                if self.statements['cash_flow'] is not None:
                    print(f"   [DATA] Shape: {self.statements['cash_flow'].shape}")
                else:
                    print("   [ERROR] Cash Flow DataFrame is None!")
                data_type = (
                    "Annual" if ", A" in cashflow_sheet else (
                        "Quarterly" if ", Q" in cashflow_sheet else "Unknown"
                    )
                )
                print(f"   [DATE] Data type: {data_type}")

            return True

        except (
            FileNotFoundError, ValueError, KeyError,
            pd.errors.EmptyDataError, pd.errors.ParserError, OSError
        ) as e:
            print(
                f"[ERROR] Error loading financial statements: {e}"
            )
            return False

    def load_financial_statements_by_type(self, data_type):
        """Load financial statements of a specific type (Annual or Quarterly)."""
        print(
            f"[DATA] Loading {data_type.lower()} financial data from: "
            f"{os.path.basename(self.meta['file_path'])}"
        )

        xl_file = pd.ExcelFile(self.meta['file_path'])
        sheet_names = xl_file.sheet_names
        suffix = ', A' if data_type == 'Annual' else ', Q'
        sheet_types = {
            'income_statement': [f'Income Statement{suffix}'],
            'balance_sheet': [f'Balance Sheet{suffix}'],
            'cash_flow': [f'Cash Flow{suffix}']
        }
        loaded_sheets = {}
        for key, possible_names in sheet_types.items():
            sheet_name = self._find_sheet(sheet_names, possible_names)
            if sheet_name:
                loaded_sheets[key] = pd.read_excel(self.meta['file_path'], sheet_name=sheet_name)
                print(
                    f"[OK] Loaded {key.replace('_', ' ').title()}: {sheet_name}"
                )
            else:
                loaded_sheets[key] = None
                print(
                    f"[ERROR] Could not find {key.replace('_', ' ').title()} "
                    f"sheet for type: {data_type}"
                )
        self.statements['income_statement'] = loaded_sheets['income_statement']
        self.statements['balance_sheet'] = loaded_sheets['balance_sheet']
        self.statements['cash_flow'] = loaded_sheets['cash_flow']

        if self.statements['balance_sheet'] is None:
            print("[ERROR] Balance sheet not loaded, cannot extract working capital components.")
            return {}

        periods_to_extract = 40
        print(
            "   [DATA] Extracting working capital components from balance sheet..."
        )
        working_capital_changes = self._get_working_capital_changes_from_balance_sheet(periods_to_extract)
        return working_capital_changes

    def _get_working_capital_changes_from_balance_sheet(self, periods_to_extract):
        current_assets = self._find_financial_item(
            self.statements['balance_sheet'],
            ['total current assets', 'current assets'],
            periods_to_extract
        )
        current_liabilities = self._find_financial_item(
            self.statements['balance_sheet'],
            ['total current liabilities', 'current liabilities'],
            periods_to_extract
        )
        if not current_assets and not current_liabilities:
            print("   [ERROR] Could not find current assets or liabilities in balance sheet")
            return {}
        # all_years = set(current_assets.keys()) | set(current_liabilities.keys())
        all_periods = set(current_assets.keys()) | set(current_liabilities.keys())
        if current_assets:
            print(
                f"   [CHART] Current Assets: {current_assets}"
            )
        if current_liabilities:
            print(f"   [DECLINE] Current Liabilities: {current_liabilities}")
        working_capital_levels = {
            period: current_assets.get(period, 0) - current_liabilities.get(period, 0)
            for period in all_periods
        }
        print(f"   [MONEY] Working Capital Levels: {working_capital_levels}")
        self._print_debt_analysis(self.statements['balance_sheet'], periods_to_extract)
        print("\n   [DATA] WORKING CAPITAL CHANGES:")
        # sorted_years = sorted(working_capital_levels.keys())
        sorted_periods = sorted(working_capital_levels.keys())
        working_capital_changes = {}
        for i in range(1, len(sorted_periods)):
            current_period = sorted_periods[i]
            previous_period = sorted_periods[i-1]
            current_wc = working_capital_levels[current_period]
            previous_wc = working_capital_levels[previous_period]
            wc_change = current_wc - previous_wc
            working_capital_changes[current_period] = wc_change
            print(
                f"   [YEAR] {current_period}: WC change from ${previous_wc:,.0f} "
                f"to ${current_wc:,.0f} = ${wc_change:,.0f}"
            )
        return working_capital_changes

    def _print_debt_analysis(self, balance_sheet, periods_to_extract):
        print("\n   [SEARCH] DEBT ANALYSIS FOR RESTRUCTURING CHECK:")
        debt_search_terms = ['long term debt', 'long-term debt', 'total debt', 'debt total']
        for search_term in debt_search_terms:
            debt_data = self._find_financial_item(balance_sheet, [search_term], periods_to_extract)
            if debt_data:
                print(f"   [DATA] Long-term Debt Levels: {debt_data}")
                debt_periods = sorted(debt_data.keys())
                for i in range(1, min(len(debt_periods), 8)):
                    prev_period = debt_periods[i-1]
                    curr_period = debt_periods[i]
                    debt_change = debt_data[curr_period] - debt_data[prev_period]
                    print(
                        f"   [CREDIT] {curr_period}: Debt change from "
                        f"${debt_data[prev_period]:,.0f} to ${debt_data[curr_period]:,.0f} = "
                        f"${debt_change:,.0f}"
                    )
                return
        print("   [ERROR] Could not find long-term debt information")

    def debug_financial_data(self):
        """Print available financial line items for debugging."""
        print("\n[SEARCH] DEBUG: Available financial line items...")

        if self.statements['income_statement'] is not None:
            if self.statements['income_statement'] is not None:
                print(f"\n[DATA] INCOME STATEMENT ({self.statements['income_statement'].shape}):")
            else:
                print("\n[ERROR] INCOME STATEMENT DataFrame is None!")
            print(f"   Columns: {list(self.statements['income_statement'].columns)}")
            print("   First few rows of first column:")
            try:
                first_col = self.statements['income_statement'].iloc[:, 0]
                for i, item in enumerate(first_col.head(15)):
                    if pd.notna(item):
                        print(f"   {i}: {item}")
            except (KeyError, IndexError, ValueError, TypeError) as e:
                print(f"   Error reading income statement: {e}")

        if self.statements['cash_flow'] is not None:
            if self.statements['cash_flow'] is not None:
                print(f"\n[MONEY] CASH FLOW STATEMENT ({self.statements['cash_flow'].shape}):")
            else:
                print("\n[ERROR] CASH FLOW DataFrame is None!")
            print(f"   Columns: {list(self.statements['cash_flow'].columns)}")
            print("   First few rows of first column:")
            try:
                first_col = self.statements['cash_flow'].iloc[:, 0]
                for i, item in enumerate(first_col.head(15)):
                    if pd.notna(item):
                        print(f"   {i}: {item}")
            except (KeyError, IndexError, ValueError, TypeError) as e:
                print(f"   Error reading cash flow: {e}")

        if self.statements['balance_sheet'] is not None:
            if self.statements['balance_sheet'] is not None:
                print(f"\n[INFO] BALANCE SHEET ({self.statements['balance_sheet'].shape}):")
            else:
                print("\n[ERROR] BALANCE SHEET DataFrame is None!")
            print(f"   Columns: {list(self.statements['balance_sheet'].columns)}")
            print("   First few rows of first column:")
            try:
                first_col = self.statements['balance_sheet'].iloc[:, 0]
                for i, item in enumerate(first_col.head(15)):
                    if pd.notna(item):
                        print(f"   {i}: {item}")
            except (KeyError, IndexError, ValueError, TypeError) as e:
                print(f"   Error reading balance sheet: {e}")

    def _find_financial_item(self, df, search_terms, years_to_extract=40):
        """
        Find a financial line item in a dataframe and extract values for recent years.

        Args:
            df: DataFrame to search
            search_terms: List of terms to search for in the first column
            years_to_extract: Number of recent periods to extract (40 for ~10 years quarterly)

        Returns:
            dict: Period -> Value mapping
        """

        if df is None or df.empty:
            return {}

        print(f"   [SEARCH] Searching for: {search_terms}")

        def get_year_cols(search_df):
            period_cols = []
            for col in search_df.columns:
                col_str = str(col)
                try:
                    period_info = self._parse_period_from_column(col_str)
                    if period_info is not None:
                        year, quarter_priority, month_part = period_info
                        if quarter_priority == 5:
                            period_key = str(year)
                        else:
                            period_key = f"{year}Q{quarter_priority}"
                        period_cols.append((col, period_key, year, quarter_priority, month_part))
                except (ValueError, TypeError, AttributeError):
                    continue
            period_cols.sort(key=lambda x: (x[2], x[3]), reverse=True)
            return period_cols

        # Prefer exact, case-insensitive match first, then fallback to partial match
        first_col = df.iloc[:, 0].astype(str).str.strip().str.lower()
        search_terms_lower = [term.strip().lower() for term in search_terms]
        # Try exact match first
        matches = first_col[first_col.isin(search_terms_lower)]
        if not matches.empty:
            row_idx = matches.index[0]
        else:
            # Fallback: partial match
            mask = first_col.apply(lambda x: any(term in x for term in search_terms_lower))
            matches = mask[mask].index
            if len(matches) == 0:
                print(f"   [WARNING] No match found for search terms: {search_terms}")
                return {}
            row_idx = matches[0]

        # Defensive check: ensure row_idx is within bounds
        if row_idx >= len(df):
            print(f"   [WARNING] Row index {row_idx} out of bounds for search terms: {search_terms}")
            return {}

        # Extract values for the found row
        row = df.iloc[row_idx]
        period_cols = get_year_cols(df)
        result = {}
        for col, period_key, _, _, _ in period_cols[:years_to_extract]:
            try:
                value = row[col]
                if pd.isna(value) or (isinstance(value, str) and not value.replace('.', '', 1).replace('-', '', 1).isdigit()):
                    value = 0
                result[period_key] = float(value)
            except Exception:
                continue
        print("DEBUG: Extracted financial item results:", result)
        return result

    def _calculate_working_capital_from_components(self, periods_to_extract):
        # Get individual working capital components
        receivables_change = self._find_or_empty(
            self.statements['cash_flow'],
            [
                'accounts receivable',
                'change in accounts receivable',
                'receivables',
                'change in receivables'
            ],
            periods_to_extract
        )
        inventory_change = self._find_or_empty(
            self.statements['cash_flow'],
            [
                'inventory',
                'change in inventory',
                'change in inventories',
                'inventories'
            ],
            periods_to_extract
        )
        payables_change = self._find_or_empty(
            self.statements['cash_flow'],
            [
                'accounts payable',
                'payables change',
                'change in payables',
                'change in payables and accrued'
            ],
            periods_to_extract
        )
        if not (receivables_change or inventory_change or payables_change):
            return {}
        print("   [DATA] Found working capital components:")
        if receivables_change:
            print(f"      - Receivables changes: {receivables_change}")
        if inventory_change:
            print(f"      - Inventory changes: {inventory_change}")
        if payables_change:
            print(f"      - Payables changes: {payables_change}")
        working_capital_change = {}
        for year in set(receivables_change) | set(inventory_change) | set(payables_change):
            wc_change = 0
            components = []
            if year in receivables_change:
                wc_change += receivables_change[year]
                components.append(f"Receivables: {receivables_change[year]:,.0f}")
            if year in inventory_change:
                wc_change += inventory_change[year]
                components.append(f"Inventory: {inventory_change[year]:,.0f}")
            if year in payables_change:
                wc_change += payables_change[year]
                components.append(f"Payables: {payables_change[year]:,.0f}")
            working_capital_change[year] = wc_change
            print(
                f"      [YEAR] {year}: "
                f"{' + '.join(components)} = ${wc_change:,.0f}"
            )
        return working_capital_change

    def _calculate_working_capital_from_balance_sheet(self, periods_to_extract=40):
        """
        Calculate working capital changes from balance sheet data.
        Working Capital = Current Assets - Current Liabilities
        """

        print("   [DATA] Extracting working capital components from balance sheet...")

        def get_assets_liabilities(balance_sheet, periods_to_extract):
            asset_terms = ['total current assets', 'current assets']
            assets = self._find_financial_item(balance_sheet, asset_terms, periods_to_extract)
            liability_terms = ['total current liabilities', 'current liabilities']
            liabilities = self._find_financial_item(
                balance_sheet, liability_terms, periods_to_extract
            )
            return assets, liabilities

        def get_working_capital_levels(assets, liabilities):
            if assets:
                print(f"   [CHART] Current Assets: {assets}")
            if liabilities:
                print(f"   [DECLINE] Current Liabilities: {liabilities}")
            years = set()
            if assets:
                years.update(assets.keys())
            if liabilities:
                years.update(liabilities.keys())
            levels = {
                year: assets.get(year, 0) - liabilities.get(year, 0)
                for year in years
            }
            print(f"   [MONEY] Working Capital Levels: {levels}")
            return levels

        def analyze_debt(balance_sheet, periods_to_extract):
            debt_search_terms = [
                'long term debt', 'long-term debt', 'total debt', 'debt total'
            ]
            for search_term in debt_search_terms:
                debt_data = self._find_financial_item(
                    balance_sheet,
                    [search_term],
                    periods_to_extract
                )
                if debt_data:
                    print(f"   [DATA] Long-term Debt Levels: {debt_data}")
                    debt_periods = sorted(debt_data.keys())
                    for i in range(1, min(len(debt_periods), 8)):
                        prev_period = debt_periods[i-1]
                        curr_period = debt_periods[i]
                        debt_change = debt_data[curr_period] - debt_data[prev_period]
                        print(
                            f"   [CREDIT] {curr_period}: Debt change from "
                            f"${debt_data[prev_period]:,.0f} to "
                            f"${debt_data[curr_period]:,.0f} = "
                            f"${debt_change:,.0f}"
                        )
                    return True
            print("   [ERROR] Could not find long-term debt information")
            return False

        def get_working_capital_changes(levels):
            changes = {}
            years = sorted(levels.keys())
            for i in range(1, len(years)):
                current_year = years[i]
                previous_year = years[i-1]
                current_wc = levels[current_year]
                previous_wc = levels[previous_year]
                wc_change = current_wc - previous_wc
                changes[current_year] = wc_change
                print(
                    f"   [YEAR] {current_year}: WC change from ${previous_wc:,.0f} "
                    f"to ${current_wc:,.0f} = ${wc_change:,.0f}"
                )
            return changes

        assets, liabilities = get_assets_liabilities(self.statements['balance_sheet'], periods_to_extract)
        if not assets and not liabilities:
            print("   [ERROR] Could not find current assets or liabilities in balance sheet")
            return {}

        levels = get_working_capital_levels(assets, liabilities)
        print("\n   [SEARCH] DEBT ANALYSIS FOR RESTRUCTURING CHECK:")
        analyze_debt(self.statements['balance_sheet'], periods_to_extract)
        print("\n   [DATA] WORKING CAPITAL CHANGES:")
        changes = get_working_capital_changes(levels)
        return changes

    def _detect_insurance_company(self):
        """
        Detect if this appears to be an insurance company based on financial patterns.

        Returns:
            bool: True if appears to be insurance company
        """
        # Check for typical insurance company indicators
        indicators = 0

        # 1. Company name contains insurance-related terms
        if self.meta['company_name']:
            insurance_terms = [
                'insurance', 'life', 'health', 'casualty', 'assurance', 'reinsurance', 'lnc'
            ]
            company_lower = self.meta['company_name'].lower()
            for term in insurance_terms:
                if term in company_lower:
                    indicators += 1
                    print(f"   [DETECT] Found insurance term '{term}' in company name")
                    break

        # 2. Ticker symbol indicates insurance (LNC, AIG, MET, etc.)
        if self.meta['ticker']:
            insurance_tickers = ['lnc', 'aig', 'met', 'pru', 'afl', 'unh', 'hum', 'ci']
            if self.meta['ticker'].lower() in insurance_tickers:
                indicators += 1
                print(f"   [DETECT] Insurance ticker detected: {self.meta['ticker']}")

        # 3. Very large working capital changes relative to net income
        # (typical of insurance reserves)
        if hasattr(self, 'owner_earnings_data') and self.owner_earnings_data:
            wc_changes = self.owner_earnings_data.get('working_capital_change', {})
            net_incomes = self.owner_earnings_data.get('net_income', {})

            if wc_changes and net_incomes:
                large_wc_count = 0
                total_years = len(wc_changes)

                for year in wc_changes:
                    wc_change = wc_changes.get(year, 0)
                    net_income = net_incomes.get(year, 1)  # Avoid division by zero

                    if net_income > 0 and wc_change > 2 * net_income:  # WC change > 2x net income
                        large_wc_count += 1

                if total_years > 0 and large_wc_count / total_years > 0.3:  # 30% of years
                    indicators += 1
                    print(
                        f"[DETECT] Large working capital pattern detected"
                        f"({large_wc_count}/{total_years} years)"
                    )
        return indicators > 0


    def _detect_bank(self):
        """
        Detect if this appears to be a bank based on financial patterns and identifiers.

        Returns:
            bool: True if appears to be a bank
        """
        def has_banking_term(company_name):
            banking_terms = [
                'bank', 'bancorp', 'financial', 'credit union', 'savings',
                'trust', 'bancshares'
            ]
            company_lower = company_name.lower()
            for term in banking_terms:
                if term in company_lower:
                    print(f"   [DETECT] Found banking term '{term}' in company name")
                    return True
            return False

        def has_banking_ticker(ticker):
            bank_tickers = [
                'jpm', 'bac', 'wfc', 'c', 'gs', 'ms', 'usb', 'pnc', 'td', 'bk',
                'tfc', 'cof', 'schw', 'zion', 'rf', 'hban', 'fitb', 'mtb', 'stl', 'cma'
            ]
            if ticker.lower() in bank_tickers:
                print(f"   [DETECT] Banking ticker detected: {ticker}")
                return True
            return False

        def has_massive_wc_changes(owner_earnings_data):
            wc_changes = owner_earnings_data.get('working_capital_change', {})
            net_incomes = owner_earnings_data.get('net_income', {})
            if wc_changes and net_incomes:
                large_wc_count = 0
                total_years = len(wc_changes)
                for year in wc_changes:
                    wc_change = wc_changes.get(year, 0)
                    net_income = net_incomes.get(year, 1)
                    if net_income > 0 and wc_change > 5 * net_income:
                        large_wc_count += 1
                if total_years > 0 and large_wc_count / total_years > 0.5:
                    print(
                        f"   [DETECT] Banking working capital pattern detected "
                        f"({large_wc_count}/{total_years} years)"
                    )
                    return True
            return False

        def has_low_capex(owner_earnings_data):
            capex_data = owner_earnings_data.get('capex', {})
            net_incomes = owner_earnings_data.get('net_income', {})
            if capex_data and net_incomes:
                low_capex_count = 0
                total_years = len(capex_data)
                for year in capex_data:
                    capex = capex_data.get(year, 0)
                    net_income = net_incomes.get(year, 1)
                    if net_income > 0 and capex < 0.2 * net_income:
                        low_capex_count += 1
                if total_years > 0 and low_capex_count / total_years > 0.6:
                    print(
                        f"   [DETECT] Banking low-CapEx pattern detected "
                        f"({low_capex_count}/{total_years} years)"
                    )
                    return True
            return False

        indicators = 0
        if self.meta['company_name'] and has_banking_term(self.meta['company_name']):
            indicators += 1
        if self.meta['ticker'] and has_banking_ticker(self.meta['ticker']):
            indicators += 1
        if hasattr(self, 'owner_earnings_data') and self.owner_earnings_data:
            if has_massive_wc_changes(self.owner_earnings_data):
                indicators += 1
            if has_low_capex(self.owner_earnings_data):
                indicators += 1
        return indicators > 0

    def calculate_owner_earnings_by_period(self, period_type='Annual'):
        """
        Calculate owner earnings using specified period type ('Annual' or 'Quarterly').
        Args:
            period_type (str): 'Annual' or 'Quarterly'
        Returns:
            pd.DataFrame or None: Owner earnings DataFrame for the specified period type, or None if unavailable.
        """
        self.preferred_data_type = period_type
        self.load_financial_statements_by_type(period_type)
        owner_earnings = self.calculate_owner_earnings()
        is_bank = self.force_bank or self._detect_bank()
        if not owner_earnings:
            print(f"[ERROR] No owner earnings data for {period_type} period. Returning None.")
            return None
        df = self._build_owner_earnings_dataframe(owner_earnings, is_bank)
        if df is None or getattr(df, 'empty', True):
            print(f"[ERROR] Owner earnings DataFrame for {period_type} period is None or empty.")
            return None
        return df

    def calculate_alternative_owner_earnings_methods(self):
        def build_maintenance_capex_runrate(data):
            # Use the average of the last 10 quarters of CapEx as maintenance CapEx
            maintenance_capex = self._get_maintenance_capex_run_rate(periods=10)
            print(f"[DEBUG] Year: {data.get('year', 'N/A')} | Operating Cash Flow: {data.get('operating_cash_flow', 'N/A')} | Maintenance CapEx (10Q avg): {maintenance_capex}")
            if data['operating_cash_flow'] != 0:
                value = data['operating_cash_flow'] - maintenance_capex
                return {
                    'value': value,
                    'method': 'Operating Cash Flow - Maintenance CapEx (10Q avg)',
                    'note': f'Maintenance CapEx assumed as 10-quarter average: {maintenance_capex:,.0f}',
                    'components': {
                        'operating_cash_flow': data['operating_cash_flow'],
                        'maintenance_capex': maintenance_capex
                    }
                }
            return None
        """
        Calculate Owner Earnings using multiple methodologies for comparison.

        Returns a dictionary with different calculation methods:
        1. Buffett Owner Earnings: Net Income + Depreciation + Stock-Based Comp - CapEx - Working Capital Changes
        2. Operating Cash Flow Method: Operating Cash Flow - CapEx
        3. Free Cash Flow Method: Operating Cash Flow - CapEx (same as above, for comparison)

        This provides multiple perspectives on the true cash generation of the business.
        """

        if not self.owner_earnings_data:
            self.extract_owner_earnings_components()

        print(f"\n[ALTERNATIVE] Calculating Alternative Owner Earnings for {self.meta['company_name']}...")
        print("[INFO] These methods provide different perspectives on cash generation")

        def get_all_years(owner_earnings_data):
            all_years = set()
            for component in owner_earnings_data.values():
                if component:
                    all_years.update(component.keys())
            return all_years

        def build_buffett(data, is_insurance_company, is_bank):
            # Buffett's definition: Net Income + Depreciation + Stock Comp + CapEx - Working Capital Changes
            # CapEx is negative for investment (cash outflow), so adding it reduces owner earnings.
            if is_insurance_company or is_bank:
                value = data['net_income'] + data['depreciation'] + data['stock_based_comp'] + data['capex']
                note = (
                    "Insurance methodology (excludes working capital; CapEx is added as a negative)"
                    if is_insurance_company else
                    "Banking methodology (excludes working capital; CapEx is added as a negative)"
                )
            else:
                value = (
                    data['net_income']
                    + data['depreciation']
                    + data['stock_based_comp']
                    + data['capex']
                    - data['working_capital_change']
                )
                note = "Buffett methodology (includes stock comp and working capital; CapEx is added as a negative)"
            return {
                'value': value,
                'method': 'Net Income + Depreciation + Stock Comp + CapEx - Working Capital Changes',
                'note': note,
                'components': {
                    'net_income': data['net_income'],
                    'depreciation': data['depreciation'],
                    'stock_based_comp': data['stock_based_comp'],
                    'capex': data['capex'],
                    'working_capital_change': data['working_capital_change']
                }
            }

        def build_ocf(data):
            if data['operating_cash_flow'] != 0:
                print(f"[DEBUG] Year: {data.get('year', 'N/A')} | Operating Cash Flow: {data.get('operating_cash_flow', 'N/A')} | CapEx: {data.get('capex', 'N/A')}")
                value = data['operating_cash_flow'] - (data['capex'])
                return {
                    'value': value,
                    'method': 'Operating Cash Flow - CapEx',
                    'note': 'Uses actual cash flow from operations',
                    'components': {
                        'operating_cash_flow': data['operating_cash_flow'],
                        'capex': data['capex']
                    }
                }
            return None

        def build_fcf(data):
            if data['operating_cash_flow'] != 0:
                print(f"[DEBUG] Year: {data.get('year', 'N/A')} | Operating Cash Flow: {data.get('operating_cash_flow', 'N/A')} | CapEx: {data.get('capex', 'N/A')}")
                value = data['operating_cash_flow'] - (data['capex'])
                return {
                    'value': value,
                    'method': 'Free Cash Flow (Operating Cash Flow - CapEx)',
                    'note': 'Standard free cash flow definition',
                    'components': {
                        'operating_cash_flow': data['operating_cash_flow'],
                        'capex': data['capex']
                    }
                }
            return None

        all_years = get_all_years(self.owner_earnings_data)
        alternative_methods = {}

        for year in sorted(all_years, reverse=True):
            try:
                data = self._gather_components_for_year(year)
                data['year'] = year  # Add year for debug output
                is_insurance_company = self._detect_insurance_company()
                is_bank = self._detect_bank()
                year_methods = {}
                self._assemble_owner_earnings_row(data, is_bank=is_bank, is_insurance=is_insurance_company)
                year_methods['buffett_owner_earnings'] = build_buffett(data, is_insurance_company, is_bank)
                ocf_method = build_ocf(data)
                if ocf_method:
                    year_methods['operating_cash_flow'] = ocf_method
                fcf_method = build_fcf(data)
                if fcf_method:
                    year_methods['free_cash_flow'] = fcf_method
                maint_method = build_maintenance_capex_runrate(data)
                if maint_method:
                    year_methods['maintenance_capex_runrate'] = maint_method
                alternative_methods[year] = year_methods
            except (KeyError, ValueError, TypeError) as e:
                print(
                    f"[WARNING] Error calculating alternative methods for {year}: {e}"
                )
                continue
        return alternative_methods

    def print_alternative_methods_analysis(self):
        """Print a comprehensive comparison of alternative Owner Earnings methods."""

        alternative_methods = self.calculate_alternative_owner_earnings_methods()
        if not alternative_methods:
            print("[ERROR] No alternative methods data could be calculated.")
            return

        def print_methodology():
            print("\n" + "=" * 80)
            print(f"[ALTERNATIVE] OWNER EARNINGS METHODS COMPARISON - {self.meta['company_name'].upper()}")
            print("=" * 80)
            print("\n[METHODOLOGY] Alternative Approaches to Owner Earnings:")
            print("1. TRADITIONAL: Net Income + Depreciation - CapEx - Working Capital Changes")
            print("2. OPERATING CASH FLOW: Operating Cash Flow - CapEx")
            print("3. FREE CASH FLOW: Operating Cash Flow - CapEx (alternative perspective)")
            print("4. MAINTENANCE CAPEX RUN-RATE: Operating Cash Flow - Maintenance CapEx (10-quarter avg)")
            print("   - Maintenance CapEx is estimated as the average CapEx over the last 10 quarters (run-rate), as a proxy for the capital needed to sustain operations. This is a common practical approach when true maintenance CapEx is not disclosed.")
            print("\nWarren Buffett and others have discussed both traditional and OCF-based approaches depending on the business type. The maintenance CapEx run-rate method is a modern enhancement for more nuanced analysis.")

        def print_comparison(alternative_methods):
            print("\n[COMPARISON] YEAR-BY-YEAR BREAKDOWN:")
            print("-" * 80)
            for year in sorted(alternative_methods.keys(), reverse=True):
                year_data = alternative_methods[year]
                print(f"\n[YEAR] {year}:")
                for method_name, method_data in year_data.items():
                    value = method_data['value']
                    method_desc = method_data['method']
                    note = method_data.get('note', '')
                    print(f"   {method_name.upper():20s}: ${value:>15,.0f}  ({method_desc})")
                    if note:
                        print(f"   {' '*20}   Note: {note}")

        def calculate_averages(alternative_methods):
            method_averages = {}
            for method_name in ['traditional', 'operating_cash_flow', 'free_cash_flow', 'maintenance_capex_runrate']:
                values = [
                    year_data[method_name]['value']
                    for year_data in alternative_methods.values()
                    if method_name in year_data
                ]
                if values:
                    avg_value = sum(values) / len(values)
                    method_averages[method_name] = avg_value
                    # method_desc is unused, so removed
                    print(
                        f"{method_name.upper():20s}: ${avg_value:>15,.0f}  "
                        f"(Average of {len(values)} years)"
                    )
            return method_averages

        def print_analysis(method_averages):
            if len(method_averages) > 1:
                print("\n[ANALYSIS] DIFFERENCES BETWEEN METHODS:")
                print("-" * 80)
                traditional_avg = method_averages.get('traditional', 0)
                ocf_avg = method_averages.get('operating_cash_flow', 0)
                if traditional_avg != 0 and ocf_avg != 0:
                    diff_pct = (ocf_avg - traditional_avg) / abs(traditional_avg) * 100
                    print(
                        f"Operating Cash Flow vs Traditional: "
                        f"{diff_pct:+.1f}% difference"
                    )
                    print("   If positive: OCF method shows higher cash generation")
                    print("   If negative: Traditional method shows higher cash generation")
                    if abs(diff_pct) > 20:
                        print("   [WARNING] Large difference suggests reviewing working capital assumptions")
                    elif abs(diff_pct) < 5:
                        print("   [OK] Methods are very consistent")

        def print_recommendations():
            print("\n[RECOMMENDATIONS] WHICH METHOD TO USE:")
            print("-" * 80)
            is_insurance = self._detect_insurance_company()
            is_bank = self._detect_bank()
            if is_insurance:
                print("   For insurance companies: Use TRADITIONAL method (working capital excluded)")
                print("   Reason: Working capital changes reflect insurance float, not operations")
            elif is_bank:
                print("   For banks: Use TRADITIONAL method (working capital excluded)")
                print("   Reason: Working capital changes reflect deposits/loans, not operations")
            else:
                print(
                    "   For traditional businesses: Compare TRADITIONAL vs OPERATING CASH FLOW"
                )
                print("   - If similar: Either method works well")
                print("   - If different: OCF method may be more accurate for cash generation")
                print(
                    "   - Traditional method: Better for businesses with predictable working capital"
                )
                print(
                    "   - OCF method: Better for businesses with volatile working capital"
                )

        print_methodology()
        print_comparison(alternative_methods)
        print("\n[AVERAGES] 10-YEAR AVERAGE COMPARISON:")
        print("-" * 80)
        method_averages = calculate_averages(alternative_methods)
        print_analysis(method_averages)
        print_recommendations()



    def calculate_annual_owner_earnings(self):
        """Calculate owner earnings using annual financial data only (mechanical extraction)."""
        self.preferred_data_type = 'Annual'
        self.load_financial_statements_by_type('Annual')
        owner_earnings = self.calculate_owner_earnings()
        is_bank = self.force_bank or self._detect_bank()
        if not owner_earnings:
            print("[ERROR] No owner earnings data for annual period. Returning None.")
            return None
        df = self._build_owner_earnings_dataframe(owner_earnings, is_bank)
        if df is None or getattr(df, 'empty', True):
            print("[ERROR] Owner earnings DataFrame for annual period is None or empty.")
            return None
            # Debug: print all periods before filtering
        print("[DEBUG] All periods in DataFrame before annual filtering:", df['Period'].tolist())

        # Map periods like '2025Q1' (Jan 25 fiscal year end) or '2024Q4' (Dec 24) to annual periods for the previous year
        def map_to_annual(period):
            # Accepts 'YYYYQ1', 'YYYYQ4', etc. Returns the fiscal year for Q1 (Jan) and Q4 (Dec) as previous year
            if isinstance(period, str):
                import re
                m = re.match(r"(\d{4})Q([1-4])", period)
                if m:
                    year = int(m.group(1))
                    q = int(m.group(2))
                    # Q1 (Jan fiscal year end) and Q4 (Dec fiscal year end) are common for annual reporting
                    if q == 1:
                        return str(year - 1)  # Jan 25 = FY2024
                    if q == 4:
                        return str(year)      # Dec 24 = FY2024
            # Also accept plain 4-digit years
            if len(period) == 4 and period.isdigit():
                return period
            return None

        # Build a new DataFrame with mapped annual periods
        df['AnnualPeriod'] = df['Period'].apply(map_to_annual)
        df_annual = df.dropna(subset=['AnnualPeriod']).copy()
        if df_annual.empty:
            print("[ERROR] No annual periods found in DataFrame. Periods were:", df['Period'].tolist())
            return None
        # Group by AnnualPeriod and aggregate (sum or mean as appropriate)
        # Here, we take the row with the latest Period for each AnnualPeriod (since it's the fiscal year end)
        df_annual = df_annual.sort_values('Period', ascending=False).drop_duplicates('AnnualPeriod', keep='first')
        df_annual = df_annual.set_index('AnnualPeriod')
        return df_annual

    def calculate_quarterly_owner_earnings(self):
        """Calculate owner earnings using quarterly financial data only (mechanical extraction)."""
        self.preferred_data_type = 'Quarterly'
        self.load_financial_statements_by_type('Quarterly')
        owner_earnings = self.calculate_owner_earnings()
        is_bank = self.force_bank or self._detect_bank()
        if not owner_earnings:
            print("[ERROR] No owner earnings data for quarterly period. Returning None.")
            return None
        df = self._build_owner_earnings_dataframe(owner_earnings, is_bank)
        if df is None or getattr(df, 'empty', True):
            print("[ERROR] Owner earnings DataFrame for quarterly period is None or empty.")
            return None
        # Filter DataFrame to only quarterly periods (quarter_priority in 1-4 or month in period string)
        def is_quarterly(period):
            if isinstance(period, str):
                return any(m in period for m in ['Mar', 'Jun', 'Sep', 'Dec', 'Q1', 'Q2', 'Q3', 'Q4']) or ', Q' in period
            return False
        df_quarterly = df[df['Period'].apply(is_quarterly)].copy()
        if df_quarterly.empty:
            print("[ERROR] No quarterly periods found in DataFrame.")
            return None
        return df_quarterly


    def print_analysis_report(self):
        """Print a comprehensive analysis report."""
        owner_earnings = self.calculate_owner_earnings()

        if not owner_earnings:
            print("[ERROR] No owner earnings data could be calculated.")
            return

        print("\n" + "=" * 60)
        print(f"[DATA] OWNER EARNINGS ANALYSIS - {self.meta['company_name'].upper()}")
        print("=" * 60)

        print("\n[TIP] Owner Earnings Formula:")
        print("   Net Income + Depreciation/Amortization - CapEx - Working Capital Changes")

        print("\n[CHART] DETAILED BREAKDOWN BY YEAR:")
        print("-" * 60)

        for year in sorted(owner_earnings.keys(), reverse=True):
            data = owner_earnings[year]
            print(f"\n[YEAR] {year}:")
            print(f"   Net Income:           ${data['net_income']:>15,.0f}")
            print(f"   + Depreciation:       ${data['depreciation']:>15,.0f}")
            print(f"   + CapEx:              ${data['capex']:>15,.0f}")
            print(f"   + WC Change:          ${data['working_capital_change']:>15,.0f}")
            print(f"   = Owner Earnings:     ${data['owner_earnings']:>15,.0f}")

            # Calculate margin
            if data['net_income'] != 0:
                margin = data['owner_earnings'] / data['net_income'] * 100
                print(f"   Owner Earnings/NI:    {margin:>15.1f}%")

        # Calculate trends
        years_list = sorted(owner_earnings.keys(), reverse=True)
        if len(years_list) >= 2:
            recent_oe = owner_earnings[years_list[0]]['owner_earnings']
            older_oe = owner_earnings[years_list[1]]['owner_earnings']

            if older_oe != 0:
                growth = (recent_oe - older_oe) / abs(older_oe) * 100
                print("\n[DATA] YEAR-OVER-YEAR GROWTH:")
                print(f"   {years_list[1]} to {years_list[0]}: {growth:+.1f}%")

        # Calculate average
        oe_values = [data['owner_earnings'] for data in owner_earnings.values()]
        avg_oe = sum(oe_values) / len(oe_values)
        print("\n[DATA] SUMMARY STATISTICS:")
        print(f"   Average Owner Earnings: ${avg_oe:,.0f}")

        # Show correct period type based on data type
        period_type = (
            "Quarters" if (
                hasattr(self, 'preferred_data_type') and self.preferred_data_type == 'Quarterly'
            )
            else "Years"
        )
        print(f"   {period_type} analyzed: {len(owner_earnings)}")

def find_recent_xlsx_file(directory="./downloaded_files"):
    """Find the most recently modified XLSX file in the directory."""
    if not os.path.exists(directory):
        return None

    xlsx_files = glob.glob(os.path.join(directory, "*.xlsx"))
    if not xlsx_files:
        return None

    # Sort by modification time (most recent first)
    xlsx_files.sort(key=os.path.getmtime, reverse=True)
    return xlsx_files[0]

def find_ticker_xlsx_file(ticker, directory="./downloaded_files"):
    """Find the most recent XLSX file for a specific ticker."""
    if not os.path.exists(directory):
        return None

    # Clean ticker (replace dots with underscores, make lowercase)
    clean_ticker = ticker.replace('.', '_').lower()

    # Look for files matching the ticker pattern
    pattern = os.path.join(directory, f"*{clean_ticker}*.xlsx")
    xlsx_files = glob.glob(pattern)

    if not xlsx_files:
        print(f"[ERROR] No XLSX files found for ticker '{ticker}' in {directory}")
        print(f"[SEARCH] Looked for pattern: *{clean_ticker}*.xlsx")
        return None

    # Sort by modification time (most recent first)
    xlsx_files.sort(key=os.path.getmtime, reverse=True)
    print(f"[FOUND] Using ticker-specific file: {os.path.basename(xlsx_files[0])}")
    return xlsx_files[0]

def main():
    """Main function to run the owner earnings analysis."""
    print("Warren Buffett Owner Earnings Calculator")
    print("=" * 45)

    # Get XLSX file path
    xlsx_file = None

    if len(sys.argv) > 1:
        # Check if argument is a ticker or file path
        arg = sys.argv[1]

        if arg.endswith('.xlsx') and os.path.exists(arg):
            # Direct file path provided
            xlsx_file = arg
            print(f"[FILE] Using specified file: {os.path.basename(xlsx_file)}")
        else:
            # Treat as ticker symbol
            ticker = arg.upper()
            print(f"[TICKER] Looking for files for ticker: {ticker}")
            xlsx_file = find_ticker_xlsx_file(ticker)

            if not xlsx_file:
                print("[FALLBACK] No ticker-specific files found, using most recent file...")
                xlsx_file = find_recent_xlsx_file()
    else:
        # Look for recent file in downloaded_files directory
        xlsx_file = find_recent_xlsx_file()
        if not xlsx_file:
            print("[ERROR] No XLSX files found in ./downloaded_files directory")
            print("[TIP] Usage: python owner_earnings_fixed.py <TICKER_SYMBOL>")
            print("[TIP] Usage: python owner_earnings_fixed.py <path_to_xlsx_file>")
            print("[TIP] Or place XLSX files in ./downloaded_files directory")
            return

        print(f"[FILE] Using most recent file: {os.path.basename(xlsx_file)}")

    if not xlsx_file:
        print("[ERROR] No suitable XLSX file found")
        return
    # Process both Annual and Quarterly data
    data_types = ['Annual', 'Quarterly']

    for data_type in data_types:
        print(f"\n{'='*60}")
        print(f"[DATA] PROCESSING {data_type.upper()} DATA")
        print(f"{'='*60}")

        # Create calculator and configure for specific data type
        calculator = OwnerEarningsCalculator(xlsx_file)
        calculator.preferred_data_type = data_type

        if calculator.load_financial_statements_by_type(data_type):
            # Show debug info to understand the data structure
            if data_type == 'Annual':  # Only show debug for first run
                calculator.debug_financial_data()

            calculator.print_analysis_report()
            # If you want to save results, modify print_analysis_report to return data.
        else:
            print(f"[ERROR] Failed to load {data_type.lower()} financial statements")

if __name__ == "__main__":
    main()
