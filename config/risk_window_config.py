"""
Configuration for Risk Window
Defines column layout, field types, and formatting rules for risk display
"""

from PyQt6.QtCore import Qt
from widgets.field_types import ValueType, FontStyle

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style, text_color)
FIELD_TYPES = {
    "expiry":   (80, 0, ValueType.STRING, FontStyle.BOLD,                             None),
    "delta":    (80, 2, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "cash":     (90, 0, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "gamma":    (80, 4, ValueType.FLOAT,  FontStyle.THOUSANDS,                         None),
    "theta":    (80, 2, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "vega":     (80, 1, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
    "risk":     (90, 2, ValueType.FLOAT,  FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE, None),
}

# Column configuration for risk table
# Format: (name, field_type, field_name, color, tooltip)
RISK_COLUMN_CONFIG = [
    ("Expiry",     "expiry", None,                 Qt.GlobalColor.yellow,   "Expiry date"),
    ("Delta",      "delta",  "mDelta",             None,                    "Delta exposure"),
    ("Cash Delta", "cash",   "mCashDelta",         Qt.GlobalColor.cyan,     "Cash delta exposure"),
    ("Gamma",      "gamma",  "mGamma",             None,                    "Gamma exposure"),
    ("Theta",      "theta",  "mTheta",             None,                    "Theta (time decay)"),
    ("Vega",       "vega",   "mVega",              None,                    "Vega (volatility sensitivity)"),
    ("IV Risk",    "risk",   "mIVRisk",            None,                    "Implied volatility risk"),
    ("Slope Risk", "risk",   "mSlopeRisk",         None,                    "Volatility slope risk"),
    ("Call Curv",  "risk",   "mCallCurvatureRisk", None,                    "Call curvature risk"),
    ("Put Curv",   "risk",   "mPutCurvatureRisk",  None,                    "Put curvature risk"),
]
