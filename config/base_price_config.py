"""
Configuration for Base Price Window
Defines column layout, field types, and formatting rules
"""

from widgets.field_types import ValueType, FontStyle
from config.column_config import ColumnConfig, display_column, calculated_column
from config.gui_config_manager import apply_width_overrides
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
    "set_carry":        (ValueType.STRING,     FontStyle.NONE,                              None),
    "clear_carry":      (ValueType.STRING,     FontStyle.NONE,                              None),
}

# Column configuration using ColumnConfig dataclass
# Benefits: Named access, IDE autocomplete, self-documenting, type hints
COLUMN_CONFIG = [
    display_column(
        name="Expiry Date", field_type="date", field_name="mExpiryDate",
        width=75, decimals=0, color=COL_EXPIRY, tooltip="Option expiry date (YYYYMMDD)"
    ),
    display_column(
        name="Spot Price", field_type="price", field_name="mSpotPrice",
        width=100, decimals=1, tooltip="Current spot price of the underlying (USD)"
    ),
    display_column(
        name="Forward Price", field_type="price", field_name="mForwardPrice",
        width=100, decimals=1, tooltip="Forward price at this expiry, reflecting funding/carry (USD)"
    ),
    calculated_column(
        name="Basis", field_type="basis",
        calculator=lambda obj: obj.mForwardPrice - obj.mSpotPrice,
        width=100, decimals=2, tooltip="Forward minus spot: reflects funding/carry cost (USD)"
    ),
    display_column(
        name="Discount Factor", field_type="discount_factor", field_name="mDiscountFactor",
        width=120, decimals=4, tooltip="PV discount factor (e.g., 0.9950 = 0.50% discount to present value)"
    ),
    calculated_column(
        name="Actual Rate", field_type="actual_rate",
        calculator=lambda obj: (obj.mForwardPrice - obj.mSpotPrice) / obj.mSpotPrice if obj.mSpotPrice != 0 else 0,
        width=110, decimals=2, tooltip="Implied rate for this tenor: (Forward - Spot) / Spot (%)"
    ),
    display_column(
        name="Annualized Rate", field_type="annualized_rate", field_name="mInterestRate",
        width=110, decimals=2, tooltip="Implied interest rate annualized to 365-day basis (%)"
    ),
    display_column(
        name="Time to Expiry", field_type="time", field_name="mTimeToExpiry",
        width=120, decimals=4, tooltip="Time remaining until expiry (years, e.g., 0.0833 = ~1 month)"
    ),
    ColumnConfig(
        name="Set Carry", field_type="set_carry", field_name=None,
        width=110, tooltip="Enter a carry value and press Enter to apply (df-fit$set-carry)",
    ),
    ColumnConfig(
        name="Clear Carry", field_type="clear_carry", field_name=None,
        width=90, tooltip="Clear manual carry (enabled only when manual fit is active)",
    ),
]
COLUMN_CONFIG = apply_width_overrides(COLUMN_CONFIG, "base_price")
