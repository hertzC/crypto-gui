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
VOL_RETREAT_COLUMNS = ['vol', 'slope', 'put_curve', 'call_curve', 'pos_mult', 'pos_pow']

# Mapping from column name to param prefix pattern
VOL_RETREAT_PARAM_PATTERNS = {
    'vol': 'vega_per_vol',
    'slope': 'slope_risk_per_point',
    'call_curve': 'call_curve_risk_per_point',
    'put_curve': 'put_curve_risk_per_point',
    'pos_mult': 'pos_mult',
    'pos_pow': 'pos_pow',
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
    ("pos_mult",                 "value",      False, None,                  "Position Multiplier"),
    ("pos_mult (edit)",          "edit",       True,  None,                  "Edit position multiplier"),
    ("pos_pow",                  "value",      False, None,                  "Position Power"),
    ("pos_pow (edit)",           "edit",       True,  None,                  "Edit position power"),
]

# Width parameters (per expiry) - similar structure to vol retreat
# Param name mapping:
#   base_inst_width_mult   -> base_inst_width_mult_{expiry}
#   cost_width             -> cost_width_{expiry}
#   delta_width_multiplier -> delta_width_multiplier_{expiry}
#   max_width              -> max_width_{expiry}
WIDTH_COLUMNS = ['base_inst_width_mult', 'cost_width', 'delta_width_multiplier', 'max_width']

# Mapping from column name to param prefix pattern (same as column name for width params)
WIDTH_PARAM_PATTERNS = {
    'base_inst_width_mult': 'base_inst_width_mult',
    'cost_width': 'cost_width',
    'delta_width_multiplier': 'delta_width_multiplier',
    'vol_width_multiplier': 'vol_width_multiplier',
    'max_width': 'max_width',
}

# Column configuration for width table (per expiry, like vol retreat)
# Format: (name, field_type, is_edit, color, tooltip)
WIDTH_COLUMN_CONFIG = [
    ("Expiry",                       "expiry",     False, Qt.GlobalColor.yellow, "Expiry date"),
    ("base_inst_width",              "value",      False, None,                  "Base instrument width multiplier"),
    ("base_inst_width (edit)",       "edit",       True,  None,                  "Edit base instrument width"),
    ("cost_width",                   "value",      False, None,                  "Cost width"),
    ("cost_width (edit)",            "edit",       True,  None,                  "Edit cost width"),
    ("delta_width_mult",             "value",      False, None,                  "Delta width multiplier"),
    ("delta_width_mult (edit)",      "edit",       True,  None,                  "Edit delta width multiplier"),
    ("vol_width_mult",               "value",      False, None,                  "Vol width multiplier"),
    ("vol_width_mult (edit)",        "edit",       True,  None,                  "Edit vol width multiplier"),
    ("max_width",                    "value",      False, None,                  "Max width"),
    ("max_width (edit)",             "edit",       True,  None,                  "Edit max width"),
]