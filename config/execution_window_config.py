from config.column_config import ColumnConfig
from config.visual_config_loader import apply_width_overrides
from widgets.field_types import ValueType, FontStyle
from config.palette import STATUS_QUOTER_ON, STATUS_QUOTER_OFF

QUOTER_ON_COLOR = STATUS_QUOTER_ON
QUOTER_OFF_COLOR = STATUS_QUOTER_OFF

CONTROL_FIELD_TYPES = {
    "quoter": (ValueType.STRING, FontStyle.NONE, None),
    "dms": (ValueType.STRING, FontStyle.NONE, None),
    "status": (ValueType.STRING, FontStyle.NONE, None),
    "countdown": (ValueType.STRING, FontStyle.NONE, None),
    "reset": (ValueType.STRING, FontStyle.NONE, None)
}

CONTROL_COLUMN_CONFIG = [
    ColumnConfig(name="Quoter", field_type="quoter", width=70, decimals=0),
    ColumnConfig(name="Dead-man's Switch", field_type="dms", width=90, decimals=0),
    ColumnConfig(name="Status", field_type="status", width=70, decimals=0),
    ColumnConfig(name="Countdown", field_type="countdown", width=70, decimals=0),
    ColumnConfig(name="Reset", field_type="reset", width=50, decimals=0),
]
CONTROL_COLUMN_CONFIG = apply_width_overrides(CONTROL_COLUMN_CONFIG, "execution")