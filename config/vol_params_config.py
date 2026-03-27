"""
Configuration for Vol Parameters Windows
Defines column layout, field types, and formatting rules for fitted and fair vol params tables.
"""

from widgets.field_types import TextColor, ValueType, FontStyle
from config.column_config import ColumnConfig, display_column, spinbox_column
from config.gui_config_manager import apply_width_overrides
from config.palette import COL_EXPIRY, COL_SWIMMING, COL_COMPUTED

# Field type definitions: (value_type, style, text_color)
FIELD_TYPES = {
    "expiry":           (ValueType.STRING,   FontStyle.BOLD,      None),
    "manual_fitting":   (ValueType.STRING,   FontStyle.NONE,      None),
    "vol_ref":          (ValueType.FLOAT,    FontStyle.NONE,      None),
    "slope":            (ValueType.FLOAT,    FontStyle.NONE,      None),
    "curve":            (ValueType.FLOAT,    FontStyle.NONE,      None),
    "cutoff":           (ValueType.FLOAT,    FontStyle.NONE,      None),
    "smoothing":        (ValueType.FLOAT,    FontStyle.NONE,      None),
    "swimming":         (ValueType.FLOAT,    FontStyle.NONE,      TextColor.BLUE),
    "ref_price":        (ValueType.FLOAT,    FontStyle.THOUSANDS, None),
    "last_updated":     (ValueType.STRING,   FontStyle.NONE,      TextColor.GRAY),
    "error_fit":        (ValueType.FLOAT,    FontStyle.NONE,      None),
}

# Column configuration for vol params table using ColumnConfig dataclass
COLUMN_CONFIG = [
    display_column(
        name="Expiry", field_type="expiry", field_name=None,
        width=65, decimals=0, color=COL_EXPIRY, tooltip="Expiry date"
    ),
    display_column(
        name="Manual", field_type="manual_fitting", field_name=None,
        width=45, decimals=0, tooltip="Enable/disable manual fitting for this expiry"
    ),
    spinbox_column(
        name="Vol Ref", field_type="vol_ref", field_name="mVolRef",
        width=70, decimals=4, tooltip="Reference volatility level"
    ),
    spinbox_column(
        name="Slope", field_type="slope", field_name="mSlope",
        width=65, decimals=4, tooltip="Volatility smile slope"
    ),
    spinbox_column(
        name="PC", field_type="curve", field_name="mPutCurve",
        width=67, decimals=4, tooltip="Put side curvature"
    ),
    spinbox_column(
        name="CC", field_type="curve", field_name="mCallCurve",
        width=67, decimals=4, tooltip="Call side curvature"
    ),
    spinbox_column(
        name="DCO", field_type="cutoff", field_name="mDownCutoff",
        width=60, decimals=3, tooltip="Lower cutoff point"
    ),
    spinbox_column(
        name="UCO", field_type="cutoff", field_name="mUpCutoff",
        width=60, decimals=3, tooltip="Upper cutoff point"
    ),
    spinbox_column(
        name="DSm", field_type="smoothing", field_name="mDownSmoothing",
        width=55, decimals=2, tooltip="Lower smoothing factor"
    ),
    spinbox_column(
        name="USm", field_type="smoothing", field_name="mUpSmoothing",
        width=55, decimals=2, tooltip="Upper smoothing factor"
    ),
    spinbox_column(
        name="VCR", field_type="swimming", field_name=None,
        width=55, decimals=1, color=COL_SWIMMING, tooltip="Vol Change Rate"
    ),
    spinbox_column(
        name="SCR", field_type="swimming", field_name=None,
        width=55, decimals=1, color=COL_SWIMMING, tooltip="Slope Change Rate"
    ),
    spinbox_column(
        name="SSR", field_type="swimming", field_name=None,
        width=55, decimals=1, color=COL_SWIMMING, tooltip="Smile Shape Rate"
    ),
    display_column(
        name="Ref Price", field_type="ref_price", field_name=None,
        width=60, decimals=1, color=COL_COMPUTED, tooltip="Reference price for this expiry"
    ),
    display_column(
        name="Last Updated", field_type="last_updated", field_name=None,
        width=110, decimals=0, color=COL_COMPUTED, tooltip="Last update timestamp"
    ),
    display_column(
        name="Err", field_type="error_fit", field_name=None,
        width=55, decimals=5, color=COL_COMPUTED, tooltip="Vol fitting error (lower = better)"
    ),
]
COLUMN_CONFIG = apply_width_overrides(COLUMN_CONFIG, "vol_params")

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
