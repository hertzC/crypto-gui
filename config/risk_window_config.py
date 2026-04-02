"""
Configuration for Risk Window
Defines column layout, field types, and formatting rules for risk display
"""

from widgets.field_types import ValueType, FontStyle
from config.column_config import ColumnConfig, display_column, calculated_column
from config.gui_config_manager import apply_width_overrides
from config.palette import COL_EXPIRY, COL_CASH_DELTA

# Field type definitions: (value_type, style, text_color)
FIELD_TYPES = {
    "expiry":   (ValueType.STRING, FontStyle.BOLD,                              None),
    "delta":    (ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "cash":     (ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "gamma":    (ValueType.FLOAT,  FontStyle.THOUSANDS,                          None),
    "theta":    (ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "vega":     (ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "risk":     (ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
}

# Helper function for calculated cash gamma
def calculate_cash_gamma(delta, cash_delta, gamma):
    spot = cash_delta / delta if delta != 0 else 0
    return spot * 0.01 * gamma * spot

# Column configuration for risk table using ColumnConfig dataclass
RISK_COLUMN_CONFIG = [
    display_column(
        name="Expiry", field_type="expiry", field_name=None,
        width=68, decimals=0, color=COL_EXPIRY, tooltip="Expiry date (YYYYMMDD)"
    ),
    display_column(
        name="Delta", field_type="delta", field_name="mDelta",
        width=45, decimals=2, tooltip="Net delta in coin units (positive=long underlying)"
    ),
    display_column(
        name="C. Delta", field_type="cash", field_name="mCashDelta",
        width=60, decimals=0, color=COL_CASH_DELTA, tooltip="Cash delta: net delta exposure in USD"
    ),
    calculated_column(
        name="C. Gamma", field_type="gamma",
        calculator=lambda obj: calculate_cash_gamma(obj.mDelta, obj.mCashDelta, obj.mGamma),
        width=60, decimals=0, tooltip="Cash gamma: estimated USD P&L for a 1% move in spot"
    ),
    display_column(
        name="Theta", field_type="theta", field_name="mTheta",
        width=45, decimals=0, tooltip="Daily time decay in USD (negative=paying theta)"
    ),
    display_column(
        name="Vega", field_type="vega", field_name="mVega",
        width=45, decimals=0, tooltip="Vega: USD P&L per 1 percentage point change in IV"
    ),
    display_column(
        name="Slope Risk", field_type="risk", field_name="mSlopeRisk",
        width=55, decimals=2, tooltip="P&L exposure per 0.01 change in vol slope (USD)"
    ),
    display_column(
        name="CC Risk", field_type="risk", field_name="mCallCurvatureRisk",
        width=55, decimals=2, tooltip="P&L exposure per 0.01 change in call curvature (USD)"
    ),
    display_column(
        name="PC Risk", field_type="risk", field_name="mPutCurvatureRisk",
        width=55, decimals=2, tooltip="P&L exposure per 0.01 change in put curvature (USD)"
    ),
]
RISK_COLUMN_CONFIG = apply_width_overrides(RISK_COLUMN_CONFIG, "risk")

# Backwards compatibility: CALCULATED_FIELDS for old code
CALCULATED_FIELDS = {
    "C. Gamma": calculate_cash_gamma,
}