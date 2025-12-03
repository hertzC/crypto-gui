"""
Configuration for Base Price Window
Defines column layout, field types, and formatting rules
"""

from widgets.copyable_table_widget import ValueType, FontStyle
from PyQt6.QtCore import Qt

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style)
FIELD_TYPES = {
    "date":             (75, 0, ValueType.STRING, FontStyle.BOLD),
    "price":            (100, 1, ValueType.FLOAT, FontStyle.THOUSANDS),
    "basis":            (100, 2, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
    "discount_factor":  (120, 4, ValueType.FLOAT, FontStyle.NONE),
    "actual_rate":      (110, 2, ValueType.PERCENTAGE, FontStyle.NONE),
    "annualized_rate":  (110, 2, ValueType.PERCENTAGE, FontStyle.NONE),
    "time":             (120, 4, ValueType.FLOAT, FontStyle.NONE),
}

# Column configuration: (name, field_type, field_name, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# field_name: Attribute name from base price struct or 'calculated' for computed values
# tooltip: Description shown on hover
COLUMN_CONFIG = [
    ("Expiry Date",      "date",                "mExpiryDate",      Qt.GlobalColor.yellow, "Option expiry date"),
    ("Spot Price",       "price",               "mSpotPrice",       None, "Current spot price of the underlying"),
    ("Forward Price",    "price",               "mForwardPrice",    None, "Forward price for this expiry"),
    ("Basis",            "basis",               "calculated",       None, "Difference between forward and spot price"),
    ("Discount Factor",  "discount_factor",     "mDiscountFactor",  None, "Present value discount factor"),
    ("Actual Rate",      "actual_rate",          "calculated",      None, "Actual implied interest rate"),
    ("Annualized Rate",  "annualized_rate",     "mInterestRate",    None, "Annauzlied Implied interest rate"),
    ("Time to Expiry",   "time",                "mTimeToExpiry",    None, "Time remaining until expiry (years)"),
]
