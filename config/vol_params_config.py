"""
Configuration for Vol Parameters Windows
Defines column layout, field types, and formatting rules for fitted and fair vol params tables.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from widgets.field_types import TextColor, ValueType, FontStyle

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

# Column configuration for vol params table
# Format: (name, field_type, field_name, editable, is_spinbox, color, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# field_name: Attribute name from VolParamsUI struct (None for special columns like Expiry)
# editable: Whether the column is editable
# is_spinbox: Whether to use a spinbox widget for editing
# color: Background color for the column (None for default)
# tooltip: Description shown on hover

COLUMN_CONFIG = [
    ("Expiry",          "expiry",           None,               False, False, Qt.GlobalColor.yellow,      "Expiry date"),
    ("Manual",          "manual_fitting",   None,               False, False, None,                       "Enable/disable manual fitting for this expiry"),
    ("Vol Ref",         "vol_ref",          "mVolRef",          True,  True,  None,                       "Reference volatility level"),
    ("Slope",           "slope",            "mSlope",           True,  True,  None,                       "Volatility smile slope"),
    ("PC",              "curve",            "mPutCurve",        True,  True,  None,                       "Put side curvature"),
    ("CC",              "curve",            "mCallCurve",       True,  True,  None,                       "Call side curvature"),
    ("DCO",             "cutoff",           "mDownCutoff",      True,  True,  None,                       "Lower cutoff point"),
    ("UCO",             "cutoff",           "mUpCutoff",        True,  True,  None,                       "Upper cutoff point"),
    ("DSm",             "smoothing",        "mDownSmoothing",   True,  True,  None,                       "Lower smoothing factor"),
    ("USm",             "smoothing",        "mUpSmoothing",     True,  True,  None,                       "Upper smoothing factor"),
    ("VCR",             "swimming",         None,               True,  True,  QColor(230, 240, 255),      "Vol Change Rate"),
    ("SCR",             "swimming",         None,               True,  True,  QColor(230, 240, 255),      "Slope Change Rate"),
    ("SSR",             "swimming",         None,               True,  True,  QColor(230, 240, 255),      "Smile Shape Rate"),
    ("Ref Price",       "ref_price",        None,               False, False, QColor(240, 240, 240),      "Reference price for this expiry"),
    ("Last Updated",    "last_updated",     None,               False, False, QColor(240, 240, 240),      "Last update timestamp"),
]

# Default increments for each spinbox column
DEFAULT_INCREMENTS = {
    "Vol Ref": 0.0005,
    "Slope": 0.001,
    "PC": 0.005,
    "CC": 0.005,
    "DCO": 0.01,
    "UCO": 0.01,
    "DSm": 0.05,
    "USm": 0.05,
    "VCR": 0.1,
    "SCR": 0.1,
    "SSR": 0.1,
}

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
    return [col[0] for col in COLUMN_CONFIG if col[4]]  # col[4] is is_spinbox

# Get list of all column names
def get_column_names():
    """Return list of all column names."""
    return [col[0] for col in COLUMN_CONFIG]
