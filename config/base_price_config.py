"""
Configuration for Base Price Window
Defines column layout, field types, and formatting rules
"""

from widgets.field_types import ValueType, FontStyle
from PyQt6.QtCore import Qt
from config.column_config import ColumnConfig, display_column, calculated_column
from config.visual_config_loader import apply_width_overrides
from config.palette import COL_EXPIRY

# Field type definitions: (value_type, style, text_color)
FIELD_TYPES = {
    "date":             (ValueType.STRING,     FontStyle.BOLD,                              None),
    "price":            (ValueType.FLOAT,      FontStyle.THOUSANDS,                         None),
    "basis":            (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "discount_factor":  (ValueType.FLOAT,      FontStyle.NONE,                              None),
    "actual_rate":      (ValueType.PERCENTAGE, FontStyle.NONE,                              None),
    "annualized_rate":  (ValueType.PERCENTAGE, FontStyle.NONE,                              None),
    "time":             (ValueType.FLOAT,      FontStyle.NONE,                              None),
}

# Column configuration using ColumnConfig dataclass
# Benefits: Named access, IDE autocomplete, self-documenting, type hints
COLUMN_CONFIG = [
    display_column(
        name="Expiry Date", field_type="date", field_name="mExpiryDate",
        width=75, decimals=0, color=COL_EXPIRY, tooltip="Option expiry date"
    ),
    display_column(
        name="Spot Price", field_type="price", field_name="mSpotPrice",
        width=100, decimals=1, tooltip="Current spot price of the underlying"
    ),
    display_column(
        name="Forward Price", field_type="price", field_name="mForwardPrice",
        width=100, decimals=1, tooltip="Forward price for this expiry"
    ),
    calculated_column(
        name="Basis", field_type="basis",
        calculator=lambda obj: obj.mForwardPrice - obj.mSpotPrice,
        width=100, decimals=2, tooltip="Difference between forward and spot price"
    ),
    display_column(
        name="Discount Factor", field_type="discount_factor", field_name="mDiscountFactor",
        width=120, decimals=4, tooltip="Present value discount factor"
    ),
    calculated_column(
        name="Actual Rate", field_type="actual_rate",
        calculator=lambda obj: (obj.mForwardPrice - obj.mSpotPrice) / obj.mSpotPrice if obj.mSpotPrice != 0 else 0,
        width=110, decimals=2, tooltip="Actual implied interest rate"
    ),
    display_column(
        name="Annualized Rate", field_type="annualized_rate", field_name="mInterestRate",
        width=110, decimals=2, tooltip="Annualized implied interest rate"
    ),
    display_column(
        name="Time to Expiry", field_type="time", field_name="mTimeToExpiry",
        width=120, decimals=4, tooltip="Time remaining until expiry (years)"
    ),
]
COLUMN_CONFIG = apply_width_overrides(COLUMN_CONFIG, "base_price")
