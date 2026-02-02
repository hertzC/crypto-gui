"""
Configuration for Vol Parameters Windows
Defines column layout, field types, and formatting rules for fitted and fair vol params tables.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from widgets.field_types import TextColor, ValueType, FontStyle
from config.column_config import ColumnConfig, display_column, spinbox_column

# Field type definitions for vol params
# Format: field_type: (width, decimal_places, value_type, style, text_color)
FIELD_TYPES = {
    "expiry":           (65, 0,  ValueType.STRING,   FontStyle.BOLD,         None),
    "manual_fitting":   (45, 0,  ValueType.STRING,   FontStyle.NONE,         None),
    "vol_ref":          (70, 4,  ValueType.FLOAT,    FontStyle.NONE,         None),
    "slope":            (65, 4,  ValueType.FLOAT,    FontStyle.NONE,         None),
    "curve":            (67, 4,  ValueType.FLOAT,    FontStyle.NONE,         None),
    "cutoff":           (60, 3,  ValueType.FLOAT,    FontStyle.NONE,         None),
    "smoothing":        (55, 2,  ValueType.FLOAT,    FontStyle.NONE,         None),
    "swimming":         (55, 1,  ValueType.FLOAT,    FontStyle.NONE,         TextColor.BLUE),
    "ref_price":        (60, 1,  ValueType.FLOAT,    FontStyle.THOUSANDS,    None),
    "last_updated":     (110, 0, ValueType.STRING,   FontStyle.NONE,         TextColor.GRAY),
}

# Column configuration for vol params table using ColumnConfig dataclass
COLUMN_CONFIG = [
    display_column(
        name="Expiry",
        field_type="expiry",
        field_name=None,
        color=QColor(Qt.GlobalColor.yellow),
        tooltip="Expiry date"
    ),
    display_column(
        name="Manual",
        field_type="manual_fitting",
        field_name=None,
        tooltip="Enable/disable manual fitting for this expiry"
    ),
    spinbox_column(
        name="Vol Ref",
        field_type="vol_ref",
        field_name="mVolRef",
        tooltip="Reference volatility level"
    ),
    spinbox_column(
        name="Slope",
        field_type="slope",
        field_name="mSlope",
        tooltip="Volatility smile slope"
    ),
    spinbox_column(
        name="PC",
        field_type="curve",
        field_name="mPutCurve",
        tooltip="Put side curvature"
    ),
    spinbox_column(
        name="CC",
        field_type="curve",
        field_name="mCallCurve",
        tooltip="Call side curvature"
    ),
    spinbox_column(
        name="DCO",
        field_type="cutoff",
        field_name="mDownCutoff",
        tooltip="Lower cutoff point"
    ),
    spinbox_column(
        name="UCO",
        field_type="cutoff",
        field_name="mUpCutoff",
        tooltip="Upper cutoff point"
    ),
    spinbox_column(
        name="DSm",
        field_type="smoothing",
        field_name="mDownSmoothing",
        tooltip="Lower smoothing factor"
    ),
    spinbox_column(
        name="USm",
        field_type="smoothing",
        field_name="mUpSmoothing",
        tooltip="Upper smoothing factor"
    ),
    spinbox_column(
        name="VCR",
        field_type="swimming",
        field_name=None,
        color=QColor(230, 240, 255),
        tooltip="Vol Change Rate"
    ),
    spinbox_column(
        name="SCR",
        field_type="swimming",
        field_name=None,
        color=QColor(230, 240, 255),
        tooltip="Slope Change Rate"
    ),
    spinbox_column(
        name="SSR",
        field_type="swimming",
        field_name=None,
        color=QColor(230, 240, 255),
        tooltip="Smile Shape Rate"
    ),
    display_column(
        name="Ref Price",
        field_type="ref_price",
        field_name=None,
        color=QColor(240, 240, 240),
        tooltip="Reference price for this expiry"
    ),
    display_column(
        name="Last Updated",
        field_type="last_updated",
        field_name=None,
        color=QColor(240, 240, 240),
        tooltip="Last update timestamp"
    ),
]

# Note: Default increment values are now stored in vol_config_{param_type}.json
# This eliminates duplication and makes JSON the single source of truth

# Default ranges for each spinbox column (min, max)
COLUMN_RANGES = {
    "Vol Ref": (0.1, 2),
    "Slope": (-2, 2),
    "PC": (0, 2),
    "CC": (0, 2),
    "DCO": (-5, 0),
    "UCO": (0, 5),
    "DSm": (0, 1),
    "USm": (0, 1),
    "VCR": (0, 10),
    "SCR": (0, 10),
    "SSR": (0, 10),
}

# Column to struct field mapping (for signal emission)
COLUMN_TO_FIELD = {
    "Vol Ref": "mVolRef",
    "Slope": "mSlope",
    "PC": "mPutCurve",
    "CC": "mCallCurve",
    "DCO": "mDownCutoff",
    "UCO": "mUpCutoff",
    "DSm": "mDownSmoothing",
    "USm": "mUpSmoothing",
    "VCR": "mVCR",
    "SCR": "mSCR",
    "SSR": "mSSR",
}

# Get list of spinbox column names
def get_spinbox_columns():
    """Return list of column names that use spinbox widgets."""
    return [col.name for col in COLUMN_CONFIG if col.is_spinbox]

# Get list of all column names
def get_column_names():
    """Return list of all column names."""
    return [col.name for col in COLUMN_CONFIG]
