
"""
Fair value calculation utilities.
"""

def calculate_fair_value(avg_owner_earnings, rate=0.045):
    """Calculate fair value using a simple capitalization formula."""
    # Fair Value = Average Owner Earnings / Discount Rate
    return avg_owner_earnings / rate if rate else None
