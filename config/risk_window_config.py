"""
Configuration for Risk Window
Defines column layout, field types, and formatting rules for risk display
"""

from widgets.copyable_table_widget import ValueType, FontStyle

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style)
FIELD_TYPES = {
    "expiry":   (80, 0, ValueType.STRING, FontStyle.NONE),
    "delta":    (80, 2, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
    "cash":     (90, 0, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
    "gamma":    (80, 4, ValueType.FLOAT, FontStyle.THOUSANDS),
    "theta":    (80, 2, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
    "vega":     (80, 1, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
    "risk":     (90, 2, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
}

# Risk fields: (display_name, field_name, field_type, tooltip)
RISK_FIELDS = [
    ("Delta",      "mDelta",             "delta", "Delta exposure"),
    ("Cash Delta", "mCashDelta",         "cash", "Cash delta exposure"),
    ("Gamma",      "mGamma",             "gamma", "Gamma exposure"),
    ("Theta",      "mTheta",             "theta", "Theta (time decay)"),
    ("Vega",       "mVega",              "vega", "Vega (volatility sensitivity)"),
    ("IV Risk",    "mIVRisk",            "risk", "Implied volatility risk"),
    ("Slope Risk", "mSlopeRisk",         "risk", "Volatility slope risk"),
    ("Call Curv",  "mCallCurvatureRisk", "risk", "Call curvature risk"),
    ("Put Curv",   "mPutCurvatureRisk",  "risk", "Put curvature risk"),
]

# Column configuration for risk table
# Format: (name, field_type, field_name, tooltip)
RISK_COLUMN_CONFIG = [
    ("Expiry", "expiry", None, "Expiry date"),
]
for display_name, field_name, field_type, tooltip in RISK_FIELDS:
    RISK_COLUMN_CONFIG.append((display_name, field_type, field_name, tooltip))
