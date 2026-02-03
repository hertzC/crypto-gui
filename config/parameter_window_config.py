"""
Configuration for Parameter Window
Defines column layout, field types, and formatting rules for retreat multiplier tables
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from widgets.field_types import ValueType, FontStyle
from config.column_config import ColumnConfig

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
    "risk_retreat":       (65, 0, ValueType.FLOAT,  FontStyle.THOUSANDS, None),
    "value":              (65, 2, ValueType.FLOAT,  FontStyle.THOUSANDS, None),
    "edit":               (50, 6, ValueType.FLOAT,  FontStyle.NONE,      None),
    "expiry":             (75, 0, ValueType.STRING, FontStyle.BOLD,      None),
}

# Column configuration for vol retreat table using ColumnConfig dataclass
VOL_RETREAT_COLUMN_CONFIG = [
    ColumnConfig(name="Expiry", field_type="expiry", field_name=None, editable=False, color=QColor(Qt.GlobalColor.yellow), tooltip="Expiry date"),
    ColumnConfig(name="vega_risk", field_type="risk_retreat", field_name=None, editable=False, tooltip="Vega Risk for 1 unit of vol point adjusmtment (0.01 vol => 1 point)"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit vega risk"),
    ColumnConfig(name="slope_risk", field_type="risk_retreat", field_name=None, editable=False, tooltip="Slope Risk for 1 unit (0.01) of slope point adjustment"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit slope risk"),
    ColumnConfig(name="PC_risk", field_type="risk_retreat", field_name=None, editable=False, tooltip="PC Risk for 1 unit (0.01) of put curve point adjustment"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit put curve risk"),
    ColumnConfig(name="CC_risk", field_type="risk_retreat", field_name=None, editable=False, tooltip="CC Risk for 1 unit (0.01) of call curve point adjustment"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit call curve risk"),
    ColumnConfig(name="pos_mult", field_type="value", field_name=None, editable=False, tooltip="Position Multiplier"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit position multiplier"),
    ColumnConfig(name="pos_pow", field_type="value", field_name=None, editable=False, tooltip="Position Power"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit position power"),
]

# Width parameters (per expiry) - similar structure to vol retreat
# Param name mapping:
#   base_inst_width_mult   -> base_inst_width_mult_{expiry}
#   cost_width             -> cost_width_{expiry}
#   delta_width_multiplier -> delta_width_multiplier_{expiry}
#   max_width              -> max_width_{expiry}
WIDTH_COLUMNS = ['base_inst_width_mult', 'cost_width', 'delta_width_multiplier', 'vol_width_multiplier', 'max_width']

# Mapping from column name to param prefix pattern (same as column name for width params)
WIDTH_PARAM_PATTERNS = {
    'base_inst_width_mult': 'base_inst_width_mult',
    'cost_width': 'cost_width',
    'delta_width_multiplier': 'delta_width_multiplier',
    'vol_width_multiplier': 'vol_width_multiplier',
    'max_width': 'max_width',
}

# Column configuration for width table using ColumnConfig dataclass
WIDTH_COLUMN_CONFIG = [
    ColumnConfig(name="Expiry", field_type="expiry", field_name=None, editable=False, color=QColor(Qt.GlobalColor.yellow), tooltip="Expiry date"),
    ColumnConfig(name="base_inst_width", field_type="value", field_name=None, editable=False, tooltip="Base instrument width multiplier"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit base instrument width"),
    ColumnConfig(name="cost_width", field_type="value", field_name=None, editable=False, tooltip="Cost width"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit cost width"),
    ColumnConfig(name="delta_width_mult", field_type="value", field_name=None, editable=False, tooltip="Delta width multiplier"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit delta width multiplier"),
    ColumnConfig(name="vol_width_mult", field_type="value", field_name=None, editable=False, tooltip="Vol width multiplier"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit vol width multiplier"),
    ColumnConfig(name="max_width", field_type="value", field_name=None, editable=False, tooltip="Max width"),
    ColumnConfig(name="edit", field_type="edit", field_name=None, editable=True, tooltip="Edit max width"),
]