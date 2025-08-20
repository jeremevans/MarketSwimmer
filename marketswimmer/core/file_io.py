
"""
file_io.py: Handles reading XLSX files and generating CSV files for MarketSwimmer.
"""
import os
import pandas as pd

def extract_company_meta_from_filename(xlsx_file_path):
    """
    Extract company name and ticker from the XLSX filename.
    Returns a dict with 'company_name', 'ticker', and 'file_path'.
    """
    meta = {'file_path': xlsx_file_path}
    file_basename = os.path.basename(xlsx_file_path)
    if '_' in file_basename:
        parts = file_basename.split('_')
        if len(parts) >= 3 and parts[0] == "financials" and parts[1] == "export":
            meta['ticker'] = parts[2].upper()
            meta['company_name'] = meta['ticker']
        else:
            for part in parts:
                if part.isalpha() and len(part) <= 5:
                    meta['ticker'] = part.upper()
                    meta['company_name'] = meta['ticker']
                    break
            else:
                meta['company_name'] = file_basename.split('.')[0]
                meta['ticker'] = meta['company_name'].upper()
    else:
        meta['company_name'] = file_basename.split('.')[0]
        meta['ticker'] = meta['company_name'].upper()
    if not meta.get('company_name'):
        meta['company_name'] = file_basename.split('.')[0] if file_basename else "UNKNOWN"
    return meta

def load_financial_statements(xlsx_file_path):
    """
    Load all financial statement tabs from the XLSX file.
    Returns a dict with DataFrames for 'income_statement', 'balance_sheet', 'cash_flow'.
    """
    xl_file = pd.ExcelFile(xlsx_file_path)
    sheet_names = xl_file.sheet_names
    def find_sheet(sheet_names, possible_names):
        sheet_names_lower = [s.lower() for s in sheet_names]
        for name in possible_names:
            for sheet in sheet_names:
                if name.lower() in sheet.lower():
                    return sheet
        return None
    income_sheet = (
        find_sheet(sheet_names, ['Income Statement, A']) or
        find_sheet(sheet_names, ['Income Statement, Q']) or
        find_sheet(sheet_names, ['income', 'profit', 'earnings', 'statement'])
    )
    balance_sheet = (
        find_sheet(sheet_names, ['Balance Sheet, A']) or
        find_sheet(sheet_names, ['Balance Sheet, Q']) or
        find_sheet(sheet_names, ['balance', 'position', 'sheet'])
    )
    cashflow_sheet = (
        find_sheet(sheet_names, ['Cash Flow, A']) or
        find_sheet(sheet_names, ['Cash Flow, Q']) or
        find_sheet(sheet_names, ['cash', 'flow', 'cashflow'])
    )
    statements = {}
    if income_sheet:
        statements['income_statement'] = pd.read_excel(xlsx_file_path, sheet_name=income_sheet)
    else:
        statements['income_statement'] = None
    if balance_sheet:
        statements['balance_sheet'] = pd.read_excel(xlsx_file_path, sheet_name=balance_sheet)
    else:
        statements['balance_sheet'] = None
    if cashflow_sheet:
        statements['cash_flow'] = pd.read_excel(xlsx_file_path, sheet_name=cashflow_sheet)
    else:
        statements['cash_flow'] = None
    return statements

def save_owner_earnings_to_csv(df, output_path):
    """
    Save the owner earnings DataFrame to a CSV file.
    """
    df.to_csv(output_path, index=False)
