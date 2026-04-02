"""
Configuration for Parameter Window
Defines column layout, field types, and formatting rules for retreat multiplier tables
"""

from widgets.field_types import ValueType, FontStyle
from config.column_config import ColumnConfig
from config.gui_config_manager import apply_width_overrides
from config.palette import COL_EXPIRY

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
# Actual param format: {param}_risk_per_{param}_point
OTHER_RETREAT_PARAMS = ['roll', 'delta']

# Column configuration for other retreat table
OTHER_RETREAT_COLUMN_CONFIG = [
    ColumnConfig(name="Param", field_type="expiry", field_name=None, width=75, decimals=0, editable=False, color=COL_EXPIRY, tooltip="Retreat parameter name (roll/delta)"),
    ColumnConfig(name="Value", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Risk reference size. Shift+Click to select, type value, Enter to apply."),
]
OTHER_RETREAT_COLUMN_CONFIG = apply_width_overrides(OTHER_RETREAT_COLUMN_CONFIG, "parameter_other_retreat")

# Field type definitions: (value_type, style, text_color)
FIELD_TYPES = {
    "risk_retreat":       (ValueType.FLOAT,  FontStyle.THOUSANDS, None),
    "value":              (ValueType.FLOAT,  FontStyle.THOUSANDS, None),
    "edit":               (ValueType.FLOAT,  FontStyle.NONE,      None),
    "expiry":             (ValueType.STRING, FontStyle.BOLD,      None),
}

# Column configuration for vol retreat table using ColumnConfig dataclass
# Value columns are now directly editable - select cells, type value, press Enter to apply
VOL_RETREAT_COLUMN_CONFIG = [
    ColumnConfig(name="Expiry", field_type="expiry", field_name=None, width=75, decimals=0, editable=False, color=COL_EXPIRY, tooltip="Expiry date (YYYYMMDD)"),
    ColumnConfig(name="vega", field_type="risk_retreat", field_name=None, width=65, decimals=0, editable=True, tooltip="Vega risk ref size: position size (in vega) that triggers full retreat per 0.01 vol change"),
    ColumnConfig(name="slope", field_type="risk_retreat", field_name=None, width=65, decimals=0, editable=True, tooltip="Slope risk ref size: position size that triggers full retreat per 0.01 slope change"),
    ColumnConfig(name="PC", field_type="risk_retreat", field_name=None, width=65, decimals=0, editable=True, tooltip="Put curve risk ref size: position size that triggers full retreat per 0.01 PC change"),
    ColumnConfig(name="CC", field_type="risk_retreat", field_name=None, width=65, decimals=0, editable=True, tooltip="Call curve risk ref size: position size that triggers full retreat per 0.01 CC change"),
    ColumnConfig(name="pos_mult", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Position multiplier for retreat calc. Higher=more aggressive retreat per contract."),
    ColumnConfig(name="pos_pow", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Position exponent for retreat calc. >1 makes retreat scale non-linearly with size."),
]
VOL_RETREAT_COLUMN_CONFIG = apply_width_overrides(VOL_RETREAT_COLUMN_CONFIG, "parameter_vol_retreat")

# Width parameters (per expiry) - similar structure to vol retreat
# Param name mapping:
#   base_inst_width_mult   -> base_inst_width_mult_{expiry}
#   cost_width             -> cost_width_{expiry}
#   delta_width_multiplier -> delta_width_multiplier_{expiry}
#   max_width              -> max_width_{expiry}
WIDTH_COLUMNS = ['base_inst_width', 'cost', 'delta_width', 'vol_width', 'max_width']

# Mapping from display column name to server param prefix pattern
WIDTH_PARAM_PATTERNS = {
    'base_inst_width': 'base_inst_width_mult',
    'cost': 'cost_width',
    'delta_width': 'delta_width_multiplier',
    'vol_width': 'vol_width_multiplier',
    'max_width': 'max_width',
}

# Column configuration for width table using ColumnConfig dataclass
# Value columns are now directly editable - select cells, type value, press Enter to apply
WIDTH_COLUMN_CONFIG = [
    ColumnConfig(name="Expiry", field_type="expiry", field_name=None, width=75, decimals=0, editable=False, color=COL_EXPIRY, tooltip="Expiry date (YYYYMMDD)"),
    ColumnConfig(name="base_inst_width", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Base spread width multiplier. Higher=wider quoted spread."),
    ColumnConfig(name="cost", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Fixed cost component added to quoted spread width (USD)"),
    ColumnConfig(name="delta_width", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Delta-based width multiplier. Widens quotes on high-delta strikes."),
    ColumnConfig(name="vol_width", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Vol-based width multiplier. Higher vol=wider spreads."),
    ColumnConfig(name="max_width", field_type="value", field_name=None, width=65, decimals=2, editable=True, tooltip="Maximum allowed quoted spread width (hard cap, USD)"),
]
WIDTH_COLUMN_CONFIG = apply_width_overrides(WIDTH_COLUMN_CONFIG, "parameter_width")