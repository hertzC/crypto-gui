"""
Configuration for Risk Window
Defines column layout, field types, and formatting rules for risk display
"""

from PyQt6.QtCore import Qt
from widgets.field_types import ValueType, FontStyle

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

# Column configuration for risk table
# Format: (name, field_type, field_name, color, tooltip)
RISK_COLUMN_CONFIG = [
    ("Expiry",     "expiry", None,                 Qt.GlobalColor.yellow,   "Expiry date"),
    ("Delta",      "delta",  "mDelta",             None,                    "Delta exposure"),
    ("C. Delta",   "cash",   "mCashDelta",         Qt.GlobalColor.cyan,     "Cash delta exposure"),
    ("C. Gamma",   "gamma",  "mGamma",             None,                    "Gamma exposure"),
    ("Theta",      "theta",  "mTheta",             None,                    "Theta (time decay)"),
    ("Vega",       "vega",   "mVega",              None,                    "Vega (volatility sensitivity)"),
    ("Slope Risk", "risk",   "mSlopeRisk",         None,                    "Volatility slope risk"),
    ("CC Risk",    "risk",   "mCallCurvatureRisk", None,                    "Call curvature risk"),
    ("PC Risk",    "risk",   "mPutCurvatureRisk",  None,                    "Put curvature risk"),
]

def calculate_cash_gamma(delta, cash_delta, gamma):
    spot = cash_delta / delta if delta != 0 else 0
    return spot * 0.01 * gamma * spot
    

CALCULATED_FIELDS = {
    "C. Gamma": calculate_cash_gamma,
}