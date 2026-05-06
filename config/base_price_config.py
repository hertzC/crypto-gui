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
    "df_status":        (ValueType.STRING,     FontStyle.BOLD,                              None),
}

# Column configuration using ColumnConfig dataclass
# Benefits: Named access, IDE autocomplete, self-documenting, type hints
COLUMN_CONFIG = [
    display_column(
        name="Expiry Date", field_type="date", field_name="mExpiryDate",
        width=75, decimals=0, color=COL_EXPIRY, tooltip="Option expiry date (YYYYMMDD)"
    ),
    display_column(
        name="Base", field_type="price", field_name="mSpotPrice",
        width=100, decimals=1, tooltip="perpMid + EMA(spot - perp)"
    ),
    display_column(
        name="Forward", field_type="price", field_name="mForwardPrice",
        width=100, decimals=1, tooltip="Forward price at this expiry, reflecting funding/carry (USD)"
    ),
    calculated_column(
        name="Basis", field_type="basis",
        calculator=lambda obj: obj.mForwardPrice - obj.mSpotPrice,
        width=100, decimals=2, tooltip="Forward minus spot: reflects funding/carry cost (USD)"
    ),
    display_column(
        name="DF", field_type="discount_factor", field_name="mDiscountFactor",
        width=120, decimals=4, tooltip="PV discount factor (e.g., 0.9950 = 0.50% discount to present value)"
    ),
    calculated_column(
        name="ImpliedR", field_type="actual_rate",
        calculator=lambda obj: (obj.mForwardPrice - obj.mSpotPrice) / obj.mSpotPrice if obj.mSpotPrice != 0 else 0,
        width=110, decimals=2, tooltip="(Forward - Base) / Base: implied carry rate for this tenor (%)"
    ),
    display_column(
        name="Annual R", field_type="annualized_rate", field_name="mInterestRate",
        width=110, decimals=2, tooltip="WLS-fitted rate: −ln(DF) / TTE where DF is from put-call parity fit (%)"
    ),
    display_column(
        name="Tte", field_type="time", field_name="mTimeToExpiry",
        width=120, decimals=4, tooltip="Time remaining until expiry (years, e.g., 0.0833 = ~1 month)"
    ),
    display_column(
        name="DF Status", field_type="df_status", field_name="mDfStatus",
        width=70, decimals=0, tooltip="BO discount-factor fit status (GOOD/STALE/LOW STK/BAD FIT/NO PRIOR/DISABLED/LOW DISP)"
    ),
    ColumnConfig(
        name="Set Carry", field_type="set_carry", field_name=None,
        width=90, tooltip="Enter carry value and press Enter to apply (df-fit$set-carry)",
    ),
    ColumnConfig(
        name="Clear Carry", field_type="clear_carry", field_name=None,
        width=80, tooltip="Clear manual carry override (enabled when manual carry is active)",
    ),
]
COLUMN_CONFIG = apply_width_overrides(COLUMN_CONFIG, "base_price")
