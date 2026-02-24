from config.column_config import ColumnConfig
from widgets.field_types import ValueType, FontStyle

QUOTER_ON_COLOR = "#90EE90"
QUOTER_OFF_COLOR = "#FFB6C1"

CONTROL_FIELD_TYPES = {
    "quoter": (70, 0, ValueType.STRING, FontStyle.NONE, None),
    "dms": (90, 0, ValueType.STRING, FontStyle.NONE, None),
    "status": (70, 0, ValueType.STRING, FontStyle.NONE, None),
    "countdown": (70, 0, ValueType.STRING, FontStyle.NONE, None),
    "reset": (50, 0, ValueType.STRING, FontStyle.NONE, None)
}

CONTROL_COLUMN_CONFIG = [
    ColumnConfig(name="Quoter", field_type="quoter"),
    ColumnConfig(name="Dead-man's Switch", field_type="dms"),
    ColumnConfig(name="Status", field_type="status"),
    ColumnConfig(name="Countdown", field_type="countdown"),
    ColumnConfig(name="Reset", field_type="reset")
]