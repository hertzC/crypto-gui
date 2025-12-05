"""
Configuration for Parameter Window
Defines column layout, field types, and formatting rules for retreat multiplier tables
"""

from PyQt6.QtCore import Qt
from widgets.field_types import ValueType, FontStyle

# Vol retreat multiplier columns (per expiry)
# Param name mapping:
#   vol        -> vega_per_vol_{expiry}
#   slope      -> slope_risk_per_point_{expiry}
#   call_curve -> call_curve_risk_per_point_{expiry}
#   put_curve  -> put_curve_risk_per_point_{expiry}
VOL_RETREAT_COLUMNS = ['vol', 'slope', 'put_curve', 'call_curve']

# Mapping from column name to param prefix pattern
VOL_RETREAT_PARAM_PATTERNS = {
    'vol': 'vega_per_vol',
    'slope': 'slope_risk_per_point',
    'call_curve': 'call_curve_risk_per_point',
    'put_curve': 'put_curve_risk_per_point',
}

# Other retreat multipliers (separate rows, no expiry)
# Actual param format: {param}_retreat_multiplier
OTHER_RETREAT_PARAMS = ['roll', 'delta']

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style, text_color)
FIELD_TYPES = {
    "value":     (70, 0, ValueType.FLOAT,  FontStyle.THOUSANDS, None),
    "edit":      (70, 6, ValueType.FLOAT,  FontStyle.NONE,      None),
    "expiry":    (80, 0, ValueType.STRING, FontStyle.BOLD,      None),
}

# Column configuration for vol retreat table
# Format: (name, field_type, is_edit, color, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# is_edit: Whether this is an editable column
# color: Background color for the column (None for default)
# tooltip: Description shown on hover
VOL_RETREAT_COLUMN_CONFIG = [
    ("Expiry",                   "expiry",     False, Qt.GlobalColor.yellow, "Expiry date"),
    ("vega_risk",                "value",      False, None,                  "Vega Risk for 1 unit of vol point adjusmtment (0.01 vol => 1 point)"),
    ("vega_risk (edit)",         "edit",       True,  None,                  "Edit vega risk"),
    ("slope_risk",               "value",      False, None,                  "Slope Risk for 1 unit (0.01) of slope point adjustment"),
    ("slope_risk (edit)",        "edit",       True,  None,                  "Edit slope risk"),
    ("put_curve_risk",           "value",      False, None,                  "PC Risk for 1 unit (0.01) of put curve point adjustment"),
    ("put_curve_risk (edit)",    "edit",       True,  None,                  "Edit put curve risk"),
    ("call_curve_risk",          "value",      False, None,                  "CC Risk for 1 unit (0.01) of call curve point adjustment"),
    ("call_curve_risk (edit)",   "edit",       True,  None,                  "Edit call curve risk"),
]