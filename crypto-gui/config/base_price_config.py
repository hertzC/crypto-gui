"""
Configuration for Base Price Window
Defines column layout, field types, and formatting rules
"""

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type)
FIELD_TYPES = {
    "date":             (75, 0, 'string'),     # Expiry date
    "price":            (100, 1, 'float'),      # Spot/Forward prices
    "basis":            (100, 2, 'float'),      # Price difference
    "discount_factor":  (120, 4, 'float'),      # Discount factor
    "actual_rate":      (110, 2, 'percentage'),      # Actual interest rate
    "annualized_rate":  (110, 2, 'percentage'),      # Interest rate
    "time":             (120, 4, 'float'),      # Time to expiry
}

# Column configuration: (name, field_type, field_name, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# field_name: Attribute name from base price struct or 'calculated' for computed values
# tooltip: Description shown on hover
COLUMN_CONFIG = [
    ("Expiry Date",      "date",                "mExpiryDate",      "Option expiry date"),
    ("Spot Price",       "price",               "mSpotPrice",       "Current spot price of the underlying"),
    ("Forward Price",    "price",               "mForwardPrice",    "Forward price for this expiry"),
    ("Basis",            "basis",               "calculated",       "Difference between forward and spot price"),
    ("Discount Factor",  "discount_factor",     "mDiscountFactor",  "Present value discount factor"),
    ("Actual Rate",      "actual_rate",          "calculated",       "Actual implied interest rate"),
    ("Annualized Rate",  "annualized_rate",     "mInterestRate",    "Annauzlied Implied interest rate"),
    ("Time to Expiry",   "time",                "mTimeToExpiry",    "Time remaining until expiry (years)"),
]
