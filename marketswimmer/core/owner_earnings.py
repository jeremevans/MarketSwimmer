"""
Owner earnings calculation and financial analysis utilities for MarketSwimmer.
"""
import os
import sys
import glob
import pandas as pd

class OwnerEarningsCalculator:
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
        self.ticker = None
        self.company_name = None
        self.file_path = xlsx_file_path
        self.owner_earnings_data = {}
        self.force_bank = force_bank
        self.force_insurance = force_insurance
        self.preferred_data_type = None
        self.income_statement = None
        self.balance_sheet = None
        self.cash_flow = None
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
        """Calculate owner earnings for each available year."""
        if not self.owner_earnings_data:
            self.extract_owner_earnings_components()

        print(f"\n[MONEY] Calculating Owner Earnings for {self.company_name}...")
        # Get all available years
        all_years = set()
        for component in self.owner_earnings_data.values():
            all_years.update(component.keys())

        owner_earnings = {}

        for year in sorted(all_years, reverse=True):
            try:
                data = self._gather_components_for_year(year)
                owner_earnings[year] = self._assemble_owner_earnings_row(data)
            except (KeyError, ValueError, TypeError) as e:
                print(f"[WARNING]  Error calculating owner earnings for {year}: {e}")
                continue

        return owner_earnings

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
        """Return a numeric quarter priority for a given month abbreviation."""
        if month_part.startswith('Jan') or month_part.startswith('Mar'):
            return 1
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
        df_data = []
        for period, data in owner_earnings.items():
            stock_comp = data.get('stock_based_comp', 0)
            oe_bank = self._calculate_owner_earnings_value(
                data['net_income'], data['depreciation'], stock_comp, data['capex'],
                data['working_capital_change'], is_bank=True)
            oe_nonbank = self._calculate_owner_earnings_value(
                data['net_income'], data['depreciation'], stock_comp, data['capex'],
                data['working_capital_change'], is_bank=False, is_insurance=False)
            owner_earnings_value = oe_bank if is_bank else oe_nonbank
            row = {
                'Period': period,
                'Net Income': data['net_income'],
                'Depreciation': data['depreciation'],
                'CapEx': data['capex'],
                'Working Capital Change': data['working_capital_change'],
                'Owner Earnings (Bank)': oe_bank,
                'Owner Earnings (Non-Bank)': oe_nonbank,
                'Owner Earnings': owner_earnings_value
            }
            df_data.append(row)
        return pd.DataFrame(df_data)

    def _calculate_owner_earnings_value(
        self, net_income, depreciation, stock_comp, capex, wc_change,
        *, is_bank=False, is_insurance=False
    ):
        """
        Centralized calculation for owner earnings.
        For banks/insurance: OE = Net Income + Depreciation + Stock-Based Comp - CapEx
        For non-banks:
            OE = Net Income + Depreciation + Stock-Based Comp - CapEx - WC Change
        """
        non_cash = depreciation + stock_comp
        if is_bank or is_insurance:
            return net_income + non_cash - capex
        return net_income + non_cash - capex - wc_change


    def load_financial_data(self, xlsx_file_path):
        """
        Load financial data from an XLSX file.

        Args:
            xlsx_file_path (str): Path to the XLSX file with financial data
        """
        self.file_path = xlsx_file_path
        file_basename = os.path.basename(xlsx_file_path)

        # Extract company name and ticker from filename
        if '_' in file_basename:
            parts = file_basename.split('_')
            # For standard format "financials_export_TICKER_date", ticker is at index 2
            if len(parts) >= 3 and parts[0] == "financials" and parts[1] == "export":
                self.ticker = parts[2].upper()
                self.company_name = self.ticker  # Use ticker as company name
            else:
                # Look for ticker in filename (usually after 'export' and before date)
                for part in parts:
                    if 'export' in part.lower():
                        idx = parts.index(part)
                        if idx + 1 < len(parts):
                            self.ticker = parts[idx + 1].upper()
                            self.company_name = self.ticker
                            break
                else:
                    # Fallback: use first part as ticker
                    self.ticker = parts[0].upper() if parts else "UNKNOWN"
                    self.company_name = self.ticker
        else:
            self.company_name = file_basename.split('.')[0]
            self.ticker = self.company_name.upper()

    def load_financial_statements(self):
        """Load all financial statement tabs from the XLSX file."""
        try:
            print(f"[DATA] Loading financial data from: {os.path.basename(self.file_path)}")

            # Get all sheet names
            xl_file = pd.ExcelFile(self.file_path)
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
                self.income_statement = pd.read_excel(self.file_path, sheet_name=income_sheet)
                print(f"[OK] Loaded Income Statement: {income_sheet}")
                print(f"   [DATA] Shape: {self.income_statement.shape}")
                data_type = (
                    "Annual" if ", A" in income_sheet else (
                        "Quarterly" if ", Q" in income_sheet else "Unknown"
                    )
                )
                print(f"   [DATE] Data type: {data_type}")

            if balance_sheet:
                self.balance_sheet = pd.read_excel(self.file_path, sheet_name=balance_sheet)
                print(f"[OK] Loaded Balance Sheet: {balance_sheet}")
                print(f"   [DATA] Shape: {self.balance_sheet.shape}")
                data_type = (
                    "Annual" if ", A" in balance_sheet else (
                        "Quarterly" if ", Q" in balance_sheet else "Unknown"
                    )
                )
                print(f"   [DATE] Data type: {data_type}")

            if cashflow_sheet:
                self.cash_flow = pd.read_excel(self.file_path, sheet_name=cashflow_sheet)
                print(f"[OK] Loaded Cash Flow Statement: {cashflow_sheet}")
                print(f"   [DATA] Shape: {self.cash_flow.shape}")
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
            f"{os.path.basename(self.file_path)}"
        )

        xl_file = pd.ExcelFile(self.file_path)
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
                loaded_sheets[key] = pd.read_excel(self.file_path, sheet_name=sheet_name)
                print(
                    f"[OK] Loaded {key.replace('_', ' ').title()}: {sheet_name}"
                )
            else:
                loaded_sheets[key] = None
                print(
                    f"[ERROR] Could not find {key.replace('_', ' ').title()} "
                    f"sheet for type: {data_type}"
                )
        self.income_statement = loaded_sheets['income_statement']
        self.balance_sheet = loaded_sheets['balance_sheet']
        self.cash_flow = loaded_sheets['cash_flow']

        if self.balance_sheet is None:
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
            self.balance_sheet,
            ['total current assets', 'current assets'],
            periods_to_extract
        )
        current_liabilities = self._find_financial_item(
            self.balance_sheet,
            ['total current liabilities', 'current liabilities'],
            periods_to_extract
        )
        if not current_assets and not current_liabilities:
            print("   [ERROR] Could not find current assets or liabilities in balance sheet")
            return {}
        all_years = set(current_assets.keys()) | set(current_liabilities.keys())
        if current_assets:
            print(
                f"   [CHART] Current Assets: {current_assets}"
            )
        if current_liabilities:
            print(f"   [DECLINE] Current Liabilities: {current_liabilities}")
        working_capital_levels = {
            year: current_assets.get(year, 0) - current_liabilities.get(year, 0)
            for year in all_years
        }
        print(f"   [MONEY] Working Capital Levels: {working_capital_levels}")
        self._print_debt_analysis(self.balance_sheet, periods_to_extract)
        print("\n   [DATA] WORKING CAPITAL CHANGES:")
        sorted_years = sorted(working_capital_levels.keys())
        working_capital_changes = {}
        for i in range(1, len(sorted_years)):
            current_year = sorted_years[i]
            previous_year = sorted_years[i-1]
            current_wc = working_capital_levels[current_year]
            previous_wc = working_capital_levels[previous_year]
            wc_change = current_wc - previous_wc
            working_capital_changes[current_year] = wc_change
            print(
                f"   [YEAR] {current_year}: WC change from ${previous_wc:,.0f} "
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

        if self.income_statement is not None:
            print(f"\n[DATA] INCOME STATEMENT ({self.income_statement.shape}):")
            print(f"   Columns: {list(self.income_statement.columns)}")
            print("   First few rows of first column:")
            try:
                first_col = self.income_statement.iloc[:, 0]
                for i, item in enumerate(first_col.head(15)):
                    if pd.notna(item):
                        print("   {}: {}".format(i, item))
            except (KeyError, IndexError, ValueError, TypeError) as e:
                print(f"   Error reading income statement: {e}")

        if self.cash_flow is not None:
            print(f"\n[MONEY] CASH FLOW STATEMENT ({self.cash_flow.shape}):")
            print(f"   Columns: {list(self.cash_flow.columns)}")
            print("   First few rows of first column:")
            try:
                first_col = self.cash_flow.iloc[:, 0]
                for i, item in enumerate(first_col.head(15)):
                    if pd.notna(item):
                        print(f"   {i}: {item}")
            except (KeyError, IndexError, ValueError, TypeError) as e:
                print(f"   Error reading cash flow: {e}")

        if self.balance_sheet is not None:
            print(f"\n[INFO] BALANCE SHEET ({self.balance_sheet.shape}):")
            print(f"   Columns: {list(self.balance_sheet.columns)}")
            print("   First few rows of first column:")
            try:
                first_col = self.balance_sheet.iloc[:, 0]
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
            year_cols = []
            for col in search_df.columns:
                col_str = str(col)
                try:
                    period_info = self._parse_period_from_column(col_str)
                    if period_info is not None:
                        year, quarter_priority, month_part = period_info
                        year_cols.append((col, year, quarter_priority, month_part))
                except Exception:
                    continue
            year_cols.sort(key=lambda x: (x[1], x[2]), reverse=True)
            return year_cols

        def extract_result(row_data, year_cols):
            result = {}
            processed_periods = set()
            for col, year, _, period in year_cols:
                try:
                    value = row_data[col]
                    if pd.notna(value):
                        numeric_value = self._clean_numeric_value(value)
                        if numeric_value is None:
                            continue
                        if (
                            hasattr(self, 'preferred_data_type') and
                            self.preferred_data_type == 'Quarterly'
                        ):
                            period_key = (
                                f"{year}Q{self._quarter_to_number(period)}"
                                if period != "Annual" else year
                            )
                        else:
                            period_key = year
                        if period_key not in processed_periods:
                            result[period_key] = numeric_value
                            processed_periods.add(period_key)
                            if len(processed_periods) >= years_to_extract:
                                break
                except (KeyError, IndexError, ValueError, TypeError) as e:
                    print(f"      [WARNING]  Error processing {col}: {e}")
                    continue
            return result

        try:
            search_df = df.copy()
            if len(search_df.columns) > 0:
                search_df = search_df.set_index(search_df.columns[0])
        except Exception:
            search_df = df.copy()

        for search_term in search_terms:
            print(f"      Looking for: '{search_term}'")
            for idx in search_df.index:
                if pd.notna(idx) and search_term.lower() in str(idx).lower():
                    print(f"      [OK] Found match: '{idx}'")
                    row_data = search_df.loc[idx]
                    year_cols = get_year_cols(search_df)
                    year_col_labels = [
                        f"{col}({year}-{quarter})" if len(col_data) > 3 else f"{col}({year})"
                        for col_data in year_cols[:10]
                        for col, year, priority, quarter in [col_data]
                    ]
                    print(f"      [DATES] Found year columns: {year_col_labels}")
                    result = extract_result(row_data, year_cols)
                    if result:
                        print(f"      [CHART] Extracted data: {result}")
                        return result
                    else:
                        print("      [ERROR] No valid numeric data found")
        print("      [ERROR] No matches found for any search terms")
        return {}


    def extract_owner_earnings_components(self):
        """Extract all components needed for owner earnings calculation."""
        print(f"\n[SEARCH] Extracting Owner Earnings components for {self.company_name}...")

        periods_to_extract = 40 if getattr(self, 'preferred_data_type', None) == 'Quarterly' else 10

        # Define all terms for each component
        component_terms = {
            'net_income': [
                'net income', 'net earnings', 'profit after tax', 'net profit',
                'income from continuing operations', 'earnings'
            ],
            'operating_cash_flow': [
                'cash flow from operating activities', 'operating cash flow',
                'net cash from operations', 'cash flow from operations',
                'operating activities', 'cash from operations'
            ],
            'depreciation': [
                'depreciation', 'amortization', 'depreciation and amortization',
                'depletion', 'depreciation & amortization'
            ],
            'stock_based_comp': [
                'stock-based compensation', 'share-based compensation', 'stock compensation',
                'stock option expense', 'equity compensation', 'stock-based comp', 'stock options'
            ],
            'capex': [
                'capital expenditures', 'capex', 'capital expenditure',
                'purchase of property', 'investments in property', 'additions to property'
            ],
            'working_capital_change': [
                'working capital', 'change in working capital', 'changes in working capital',
                'working capital changes', 'change in net working capital'
            ]
        }

        # Map of which DataFrame to use for each component
        component_sources = {
            'net_income': self.income_statement,
            'operating_cash_flow': self.cash_flow,
            'depreciation': self.cash_flow,
            'stock_based_comp': self.cash_flow,
            'capex': self.cash_flow,
            'working_capital_change': self.cash_flow
        }

        # Extract components
        data = {}
        for key, terms in component_terms.items():
            data[key] = self._find_or_empty(component_sources[key], terms, periods_to_extract)

        # Fallback for depreciation
        if not data['depreciation']:
            data['depreciation'] = self._find_or_empty(
                self.income_statement, component_terms['depreciation'], periods_to_extract
            )
        # Fallback for stock_based_comp
        if not data['stock_based_comp']:
            data['stock_based_comp'] = self._find_or_empty(
                self.income_statement, component_terms['stock_based_comp'], periods_to_extract
            )

        # Working capital logic
        if not data['working_capital_change'] and self.balance_sheet is not None:
            print("   [TIP] Calculating working capital changes from balance sheet...")
            data['working_capital_change'] = (
                self._calculate_working_capital_from_balance_sheet(periods_to_extract) or {}
            )
        if not data['working_capital_change']:
            print(
                "   [TIP] Direct working capital not found, "
                "calculating from cash flow components..."
            )
            data['working_capital_change'] = self._calculate_working_capital_from_components(
                periods_to_extract
            )

        self.owner_earnings_data = data
        return self.owner_earnings_data

    def _calculate_working_capital_from_components(self, periods_to_extract):
        # Get individual working capital components
        receivables_change = self._find_or_empty(
            self.cash_flow,
            [
                'accounts receivable',
                'change in accounts receivable',
                'receivables',
                'change in receivables'
            ],
            periods_to_extract
        )
        inventory_change = self._find_or_empty(
            self.cash_flow,
            [
                'inventory',
                'change in inventory',
                'change in inventories',
                'inventories'
            ],
            periods_to_extract
        )
        payables_change = self._find_or_empty(
            self.cash_flow,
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
        all_years = set(receivables_change) | set(inventory_change) | set(payables_change)
        working_capital_change = {}
        for year in all_years:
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
            all_years = set()
            if assets:
                all_years.update(assets.keys())
                print(f"   [CHART] Current Assets: {assets}")
            if liabilities:
                all_years.update(liabilities.keys())
                print(f"   [DECLINE] Current Liabilities: {liabilities}")
            levels = {
                year: assets.get(year, 0) - liabilities.get(year, 0)
                for year in all_years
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
            sorted_years = sorted(levels.keys())
            for i in range(1, len(sorted_years)):
                current_year = sorted_years[i]
                previous_year = sorted_years[i-1]
                current_wc = levels[current_year]
                previous_wc = levels[previous_year]
                wc_change = current_wc - previous_wc
                changes[current_year] = wc_change
                print(
                    f"   [YEAR] {current_year}: WC change from ${previous_wc:,.0f} "
                    f"to ${current_wc:,.0f} = ${wc_change:,.0f}"
                )
            return changes

        assets, liabilities = get_assets_liabilities(self.balance_sheet, periods_to_extract)
        if not assets and not liabilities:
            print("   [ERROR] Could not find current assets or liabilities in balance sheet")
            return {}

        levels = get_working_capital_levels(assets, liabilities)
        print("\n   [SEARCH] DEBT ANALYSIS FOR RESTRUCTURING CHECK:")
        analyze_debt(self.balance_sheet, periods_to_extract)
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
        if self.company_name:
            insurance_terms = [
                'insurance', 'life', 'health', 'casualty', 'assurance', 'reinsurance', 'lnc'
            ]
            company_lower = self.company_name.lower()
            for term in insurance_terms:
                if term in company_lower:
                    indicators += 1
                    print(f"   [DETECT] Found insurance term '{term}' in company name")
                    break

        # 2. Ticker symbol indicates insurance (LNC, AIG, MET, etc.)
        if hasattr(self, 'ticker') and self.ticker:
            insurance_tickers = ['lnc', 'aig', 'met', 'pru', 'afl', 'unh', 'hum', 'ci']
            if self.ticker.lower() in insurance_tickers:
                indicators += 1
                print(f"   [DETECT] Insurance ticker detected: {self.ticker}")

        # 3. Very large working capital changes relative to net income
        # (typical of insurance reserves)
        if hasattr(self, 'owner_earnings_data') and self.owner_earnings_data:
            wc_changes = self.owner_earnings_data.get('working_capital_change', {})
            net_incomes = self.owner_earnings_data.get('net_income', {})

            if wc_changes and net_incomes:
                large_wc_count = 0
                total_years = len(wc_changes)

                for year in wc_changes:
                    wc_change = abs(wc_changes.get(year, 0))
                    net_income = abs(net_incomes.get(year, 1))  # Avoid division by zero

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
                    wc_change = abs(wc_changes.get(year, 0))
                    net_income = abs(net_incomes.get(year, 1))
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
                    capex = abs(capex_data.get(year, 0))
                    net_income = abs(net_incomes.get(year, 1))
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
        if self.company_name and has_banking_term(self.company_name):
            indicators += 1
        if hasattr(self, 'ticker') and self.ticker and has_banking_ticker(self.ticker):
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
            pd.DataFrame: Owner earnings DataFrame for the specified period type.
        """
        self.preferred_data_type = period_type
        self.load_financial_statements_by_type(period_type)
        owner_earnings = self.calculate_owner_earnings()
        is_bank = self.force_bank or self._detect_bank()
        if owner_earnings:
            return self._build_owner_earnings_dataframe(owner_earnings, is_bank)
        return None

    def calculate_alternative_owner_earnings_methods(self):
        """
        Calculate Owner Earnings using multiple methodologies for comparison.

        Returns a dictionary with different calculation methods:
        1. Traditional Method: Net Income + Depreciation - CapEx - Working Capital Changes
        2. Operating Cash Flow Method: Operating Cash Flow - CapEx
        3. Free Cash Flow Method: Operating Cash Flow - CapEx (simplified)

        This provides multiple perspectives on the true cash generation of the business.
        """
        if not self.owner_earnings_data:
            self.extract_owner_earnings_components()

        print(f"\n[ALTERNATIVE] Calculating Alternative Owner Earnings for {self.company_name}...")
        print("[INFO] These methods provide different perspectives on cash generation")

        def get_all_years(owner_earnings_data):
            all_years = set()
            for component in owner_earnings_data.values():
                if component:
                    all_years.update(component.keys())
            return all_years

        def build_traditional(data, is_insurance_company, is_bank):
            if is_insurance_company or is_bank:
                value = data['net_income'] + data['depreciation'] - abs(data['capex'])
                note = (
                    "Insurance methodology (excludes working capital)"
                    if is_insurance_company else
                    "Banking methodology (excludes working capital)"
                )
            else:
                value = (
                    data['net_income']
                    + data['depreciation']
                    - abs(data['capex'])
                    - data['working_capital_change']
                )
                note = "Standard methodology"
            return {
                'value': value,
                'method': 'Net Income + Depreciation - CapEx - Working Capital Changes',
                'note': note,
                'components': {
                    'net_income': data['net_income'],
                    'depreciation': data['depreciation'],
                    'capex': data['capex'],
                    'working_capital_change': data['working_capital_change']
                }
            }

        def build_ocf(data):
            if data['operating_cash_flow'] != 0:
                value = data['operating_cash_flow'] - abs(data['capex'])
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
                value = data['operating_cash_flow'] - abs(data['capex'])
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
                is_insurance_company = self._detect_insurance_company()
                is_bank = self._detect_bank()
                year_methods = {}
                self._assemble_owner_earnings_row(data, is_bank=is_bank, is_insurance=is_insurance_company)
                year_methods['traditional'] = build_traditional(data, is_insurance_company, is_bank)
                ocf_method = build_ocf(data)
                if ocf_method:
                    year_methods['operating_cash_flow'] = ocf_method
                fcf_method = build_fcf(data)
                if fcf_method:
                    year_methods['free_cash_flow'] = fcf_method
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
            print(f"[ALTERNATIVE] OWNER EARNINGS METHODS COMPARISON - {self.company_name.upper()}")
            print("=" * 80)
            print("\n[METHODOLOGY] Three Approaches to Owner Earnings:")
            print("1. TRADITIONAL: Net Income + Depreciation - CapEx - Working Capital Changes")
            print("2. OPERATING CASH FLOW: Operating Cash Flow - CapEx")
            print("3. FREE CASH FLOW: Operating Cash Flow - CapEx (alternative perspective)")
            print("\nWarren Buffett has discussed both approaches depending on the business type.")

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
            for method_name in ['traditional', 'operating_cash_flow', 'free_cash_flow']:
                values = [
                    year_data[method_name]['value']
                    for year_data in alternative_methods.values()
                    if method_name in year_data
                ]
                if values:
                    avg_value = sum(values) / len(values)
                    method_averages[method_name] = avg_value
                    method_desc = next(
                        (
                            data[method_name]['method']
                            for data in alternative_methods.values()
                            if method_name in data
                        ),
                        method_name
                    )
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
        """Calculate owner earnings using annual financial data."""
        # Not yet implemented

    def calculate_quarterly_owner_earnings(self):
        """Calculate owner earnings using quarterly financial data."""
        # Not yet implemented


    def print_analysis_report(self):
        """Print a comprehensive analysis report."""
        owner_earnings = self.calculate_owner_earnings()

        if not owner_earnings:
            print("[ERROR] No owner earnings data could be calculated.")
            return

        print("\n" + "=" * 60)
        print(f"[DATA] OWNER EARNINGS ANALYSIS - {self.company_name.upper()}")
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
