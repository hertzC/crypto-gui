"""
Configuration for Risk Window
Defines column layout, field types, and formatting rules for risk display
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from widgets.field_types import ValueType, FontStyle
from config.column_config import ColumnConfig, display_column, calculated_column

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style, text_color)
FIELD_TYPES = {
    "expiry":   (68, 0, ValueType.STRING, FontStyle.BOLD,                             None),
    "delta":    (45, 2, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "cash":     (60, 0, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "gamma":    (60, 0, ValueType.FLOAT,  FontStyle.THOUSANDS,                         None),
    "theta":    (45, 0, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "vega":     (45, 0, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "risk":     (55, 2, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
}

# Helper function for calculated cash gamma
def calculate_cash_gamma(delta, cash_delta, gamma):
    spot = cash_delta / delta if delta != 0 else 0
    return spot * 0.01 * gamma * spot

# Column configuration for risk table using ColumnConfig dataclass
RISK_COLUMN_CONFIG = [
    display_column(
        name="Expiry",
        field_type="expiry",
        field_name=None,  # Special column populated separately
        color=QColor(Qt.GlobalColor.yellow),
        tooltip="Expiry date"
    ),
    display_column(
        name="Delta",
        field_type="delta",
        field_name="mDelta",
        tooltip="Delta exposure"
    ),
    display_column(
        name="C. Delta",
        field_type="cash",
        field_name="mCashDelta",
        color=QColor(Qt.GlobalColor.cyan),
        tooltip="Cash delta exposure"
    ),
    calculated_column(
        name="C. Gamma",
        field_type="gamma",
        calculator=lambda obj: calculate_cash_gamma(obj.mDelta, obj.mCashDelta, obj.mGamma),
        tooltip="Gamma exposure"
    ),
    display_column(
        name="Theta",
        field_type="theta",
        field_name="mTheta",
        tooltip="Theta (time decay)"
    ),
    display_column(
        name="Vega",
        field_type="vega",
        field_name="mVega",
        tooltip="Vega (volatility sensitivity)"
    ),
    display_column(
        name="Slope Risk",
        field_type="risk",
        field_name="mSlopeRisk",
        tooltip="Volatility slope risk"
    ),
    display_column(
        name="CC Risk",
        field_type="risk",
        field_name="mCallCurvatureRisk",
        tooltip="Call curvature risk"
    ),
    display_column(
        name="PC Risk",
        field_type="risk",
        field_name="mPutCurvatureRisk",
        tooltip="Put curvature risk"
    ),
]

# Backwards compatibility: CALCULATED_FIELDS for old code
CALCULATED_FIELDS = {
    "C. Gamma": calculate_cash_gamma,
}