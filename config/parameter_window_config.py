"""
Configuration for Parameter Window
Defines column layout, field types, and formatting rules for retreat multiplier tables
"""

# Vol retreat multiplier columns (per expiry)
# Actual param format: {col}_retreat_multiplier_{expiry}
VOL_RETREAT_COLUMNS = ['vol', 'slope', 'put_curve', 'call_curve']

# Other retreat multipliers (separate rows, no expiry)
# Actual param format: {param}_retreat_multiplier
OTHER_RETREAT_PARAMS = ['roll', 'delta']

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type)
FIELD_TYPES = {
    "volatility":(70, 4, 'percentage'),   # Volatility retreat multiplier
    "value":     (70, 4, 'float'),   # Current value (read-only)
    "edit":      (70, 4, 'float'),   # Edit field
    "expiry":    (80, 0, 'string'),  # Expiry date
}

# Column configuration for vol retreat table
# Format: (name, field_type, is_edit, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# is_edit: Whether this is an editable column
# tooltip: Description shown on hover
VOL_RETREAT_COLUMN_CONFIG = [
    ("Expiry",        "expiry",     False, "Expiry date"),
    ("vol",           "volatility", False, "ATM Vol Retreat to 1 unit of vega"),
    ("vol (edit)",    "edit", True, "Edit vol retreat multiplier"),
]
for col in VOL_RETREAT_COLUMNS:
    if col != 'vol':        
        VOL_RETREAT_COLUMN_CONFIG.extend([
            (col, "value", False, f"{col} retreat multiplier value"),
            (f"{col} (edit)", "edit", True, f"Edit {col} retreat multiplier"),
        ])

def get_field_type_info(field_type):
    """Get (width, decimals, type) from field_type"""
    return FIELD_TYPES.get(field_type, (70, 2, 'float'))
