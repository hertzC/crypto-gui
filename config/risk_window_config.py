"""
Configuration for Risk Window
Defines column layout, field types, and formatting rules for risk display
"""

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type)
FIELD_TYPES = {
    "expiry":   (80, 0, 'string'),    # Expiry date
    "delta":    (80, 2, 'float'),     # Delta values
    "cash":     (90, 2, 'float'),     # Cash delta
    "gamma":    (80, 4, 'float'),     # Gamma values
    "theta":    (80, 2, 'float'),     # Theta values
    "vega":     (80, 2, 'float'),     # Vega values
    "risk":     (90, 2, 'float'),     # Risk values (IV, Slope, Curvature)
}

# Risk fields: (display_name, field_name, field_type, tooltip)
RISK_FIELDS = [
    ("Delta", "mDelta", "delta", "Delta exposure"),
    ("Cash Delta", "mCashDelta", "cash", "Cash delta exposure"),
    ("Gamma", "mGamma", "gamma", "Gamma exposure"),
    ("Theta", "mTheta", "theta", "Theta (time decay)"),
    ("Vega", "mVega", "vega", "Vega (volatility sensitivity)"),
    ("IV Risk", "mIVRisk", "risk", "Implied volatility risk"),
    ("Slope Risk", "mSlopeRisk", "risk", "Volatility slope risk"),
    ("Call Curv", "mCallCurvatureRisk", "risk", "Call curvature risk"),
    ("Put Curv", "mPutCurvatureRisk", "risk", "Put curvature risk"),
]

# Column configuration for risk table
# Format: (name, field_type, field_name, tooltip)
RISK_COLUMN_CONFIG = [
    ("Expiry", "expiry", None, "Expiry date"),
]
for display_name, field_name, field_type, tooltip in RISK_FIELDS:
    RISK_COLUMN_CONFIG.append((display_name, field_type, field_name, tooltip))

def get_field_type_info(field_type):
    """Get (width, decimals, type) from field_type"""
    return FIELD_TYPES.get(field_type, (80, 2, 'float'))
