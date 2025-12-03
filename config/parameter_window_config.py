"""
Configuration for Parameter Window
Defines column layout, field types, and formatting rules for retreat multiplier tables
"""

from PyQt6.QtCore import Qt
from widgets.copyable_table_widget import ValueType, FontStyle

# Vol retreat multiplier columns (per expiry)
# Actual param format: {col}_retreat_multiplier_{expiry}
VOL_RETREAT_COLUMNS = ['vol', 'slope', 'put_curve', 'call_curve']

# Other retreat multipliers (separate rows, no expiry)
# Actual param format: {param}_retreat_multiplier
OTHER_RETREAT_PARAMS = ['roll', 'delta']

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style)
FIELD_TYPES = {
    "volatility":(70, 6, ValueType.FLOAT, FontStyle.NONE),
    "value":     (70, 6, ValueType.FLOAT, FontStyle.NONE),
    "edit":      (70, 6, ValueType.FLOAT, FontStyle.NONE),
    "expiry":    (80, 0, ValueType.STRING, FontStyle.BOLD),
}

# Column configuration for vol retreat table
# Format: (name, field_type, is_edit, color, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# is_edit: Whether this is an editable column
# color: Background color for the column (None for default)
# tooltip: Description shown on hover
VOL_RETREAT_COLUMN_CONFIG = [
    ("Expiry",        "expiry",     False, Qt.GlobalColor.yellow, "Expiry date"),
    ("vol",           "volatility", False, None, "ATM Vol Retreat to 1 unit of vega"),
    ("vol (edit)",    "edit",       True,  None, "Edit vol retreat multiplier"),
]
for col in VOL_RETREAT_COLUMNS:
    if col != 'vol':        
        VOL_RETREAT_COLUMN_CONFIG.extend([
            (col, "value", False, None, f"{col} retreat multiplier value"),
            (f"{col} (edit)", "edit", True, None, f"Edit {col} retreat multiplier"),
        ])
