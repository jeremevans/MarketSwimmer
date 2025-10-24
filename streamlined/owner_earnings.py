
"""
Owner earnings calculation utilities.
"""

def calculate_owner_earnings(owner_earnings_series):
    """Calculate the average owner earnings from a pandas Series."""
    return owner_earnings_series.mean()
