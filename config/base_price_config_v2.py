"""
Configuration for Base Price Window (v2 - using ColumnConfig dataclass)
Defines column layout, field types, and formatting rules

This is an example migration showing how to use the new ColumnConfig dataclass
instead of tuples. Compare with base_price_config.py to see the benefits.
"""

from widgets.field_types import ValueType, FontStyle
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from config.column_config import ColumnConfig, display_column, calculated_column

# Field type definitions for consistent formatting (unchanged)
# Format: field_type: (width, decimal_places, value_type, style)
FIELD_TYPES = {
    "date":             (75,  0, ValueType.STRING,          FontStyle.BOLD, None),
    "price":            (100, 1, ValueType.FLOAT,           FontStyle.THOUSANDS, None),
    "basis":            (100, 2, ValueType.FLOAT,           FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "discount_factor":  (120, 4, ValueType.FLOAT,           FontStyle.NONE, None),
    "actual_rate":      (110, 2, ValueType.PERCENTAGE,      FontStyle.NONE, None),
    "annualized_rate":  (110, 2, ValueType.PERCENTAGE,      FontStyle.NONE, None),
    "time":             (120, 4, ValueType.FLOAT,           FontStyle.NONE, None),
}

# Column configuration using ColumnConfig dataclass
# Benefits over tuples:
# - Named access: config.field_name instead of config[2]
# - IDE autocomplete and type checking
# - Self-documenting structure
# - Easier to extend with new fields
COLUMN_CONFIG = [
    display_column(
        name="Expiry Date",
        field_type="date",
        field_name="mExpiryDate",
        color=QColor(Qt.GlobalColor.yellow),
        tooltip="Option expiry date"
    ),
    display_column(
        name="Spot Price",
        field_type="price",
        field_name="mSpotPrice",
        tooltip="Current spot price of the underlying"
    ),
    display_column(
        name="Forward Price",
        field_type="price",
        field_name="mForwardPrice",
        tooltip="Forward price for this expiry"
    ),
    calculated_column(
        name="Basis",
        field_type="basis",
        calculator=lambda obj: obj.mForwardPrice - obj.mSpotPrice,
        tooltip="Difference between forward and spot price"
    ),
    display_column(
        name="Discount Factor",
        field_type="discount_factor",
        field_name="mDiscountFactor",
        tooltip="Present value discount factor"
    ),
    calculated_column(
        name="Actual Rate",
        field_type="actual_rate",
        calculator=lambda obj: (obj.mForwardPrice - obj.mSpotPrice) / obj.mSpotPrice if obj.mSpotPrice != 0 else 0,
        tooltip="Actual implied interest rate"
    ),
    display_column(
        name="Annualized Rate",
        field_type="annualized_rate",
        field_name="mInterestRate",
        tooltip="Annualized implied interest rate"
    ),
    display_column(
        name="Time to Expiry",
        field_type="time",
        field_name="mTimeToExpiry",
        tooltip="Time remaining until expiry (years)"
    ),
]

# For backwards compatibility with code expecting tuples
# This allows gradual migration without breaking existing code
COLUMN_CONFIG_TUPLES = [
    (config.name, config.field_type, config.field_name, config.color, config.tooltip)
    for config in COLUMN_CONFIG
]
