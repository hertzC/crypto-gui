"""
Configuration for Instruments Info Window
Defines column layout, field types, and formatting rules
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from widgets.copyable_table_widget import ValueType, FontStyle

# Unicode subscripts for call and put
CALL_SUBSCRIPT_UNICODE = "\u1D9C"
PUT_SUBSCRIPT_UNICODE = "\u209A"

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style)
FIELD_TYPES = {
    "gamma":        (46, 4, ValueType.FLOAT, FontStyle.NONE),
    "delta":        (45, 2, ValueType.FLOAT, FontStyle.NONE),
    "vega":         (45, 2, ValueType.FLOAT, FontStyle.NONE),
    "theta":        (45, 1, ValueType.FLOAT, FontStyle.NONE),
    "volatility":   (45, 1, ValueType.PERCENTAGE, FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO),
    "price":        (50, 4, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE),
    "price_empty":  (50, 4, ValueType.FLOAT, FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO),
    "position":     (5, 1, ValueType.FLOAT, FontStyle.EMPTY_ZERO),
    "strike":       (60, 0, ValueType.STRING, FontStyle.NONE),
    "button":       (5, 0, ValueType.STRING, FontStyle.NONE),
}

# Column configuration: (name, field_type, source, field_name, apply_multiplier, color, tooltip)
# name: Display name for the column header
# field_type: One of the keys from FIELD_TYPES
# source: 'call', 'put', or 'strike' - where to get the data
# field_name: Attribute name from InstrumentInfoUI struct (None for special columns)
# apply_multiplier: Whether to apply USD/BTC multiplier
# color: Background color for the column (None for default)
# tooltip: Description shown on hover
COLUMN_CONFIG = [
    (f"Buy{CALL_SUBSCRIPT_UNICODE}",      "button",     "call",   None,            None,  None, "Buy call option"),
    (f"Sell{CALL_SUBSCRIPT_UNICODE}",     "button",     "call",   None,            None,  None, "Sell call option"),
    (f"Gamma{CALL_SUBSCRIPT_UNICODE}",    "gamma",      "call",   "mGamma",        False, None, "Call Gamma: rate of change of delta"),
    (f"Theta{CALL_SUBSCRIPT_UNICODE}",    "theta",      "call",   "mTheta",        False, None, "Call Theta: time decay per day"),
    (f"TvBid{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairBidPrice", True,  QColor(233, 233, 233), "Call theoretical value (fair bid price)"),
    (f"TvAsk{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairAskPrice", True,  QColor(233, 233, 233), "Call theoretical value (fair ask price)"),
    (f"Adj{CALL_SUBSCRIPT_UNICODE}",      "price",      "call",   None,            True,  Qt.GlobalColor.lightGray, "Adjustment on the call option (from vol retreat and delta retreat)"),    
    (f"TvFit{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFittedPrice",  True,  Qt.GlobalColor.lightGray, "Call theoretical value (without retreats)"),    
    (f"BidP{CALL_SUBSCRIPT_UNICODE}",     "price_empty","call",   "mBidPrice",     True,  None, "Call bid price (green if TV < bid)"),
    (f"TvFair{CALL_SUBSCRIPT_UNICODE}",   "price",      "call",   "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair price)"),
    (f"AskP{CALL_SUBSCRIPT_UNICODE}",     "price_empty","call",   "mAskPrice",     True,  None, "Call ask price (red if TV > ask)"),
    (f"Vega{CALL_SUBSCRIPT_UNICODE}",     "vega",       "call",   "mVega",         False, QColor(173, 216, 230), "Call Vega: sensitivity to volatility"),
    (f"Delta{CALL_SUBSCRIPT_UNICODE}",    "delta",      "call",   "mDelta",        False, QColor(173, 216, 230), "Call Delta: price sensitivity to underlying"),
    (f"Pos{CALL_SUBSCRIPT_UNICODE}",      "position",   "call",   "mPositionSize", False, None, "Call position (green=long, red=short)"),
    ("Strike",                            "strike",     "strike", None,            False, Qt.GlobalColor.yellow, "Strike price (ATM strikes highlighted)"),
    ("Trade",                             "button",     "trade",  "mIsTradeable",  False, None, "Trade button"),
    (f"Pos{PUT_SUBSCRIPT_UNICODE}",       "position",   "put",    "mPositionSize", False, None, "Put position (green=long, red=short)"),
    ("StrikePos",                         "position",   "strike", None,            False, None, "Call + Put position at this strike"),
    (f"BidIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mTargetIvBid",  False, None, "Put target implied volatility at bid price"),
    (f"FitIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mFittedIv",     False, None, "Put fitted implied volatility"),
    (f"FairIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFairIv",       False, None, "Put fair implied volatility"),
    ("VolRetreat",                        "volatility", "strike", None,            False, None, "Volatility retreat amount"),
    ("STVolRef",                          "strike",     "strike", "mSensitivityToVolRef",    False, None, "Sensitivity to vol ref"),
    ("STS",                               "strike",     "strike", "mSensitivityToSlope",     False, None, "Sensitivity to slope"),
    ("STPC",                              "strike",     "strike", "mSensitivityToPutCurve",  False, None, "Sensitivity to put curve"),
    ("STCC",                              "strike",     "strike", "mSensitivityToCallCurve", False, None, "Sensitivity to call curve"),
    (f"AskIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mTargetIvAsk",  False, None, "Put target implied volatility at ask price"),    
    (f"Delta{PUT_SUBSCRIPT_UNICODE}",     "delta",      "put",    "mDelta",        False, QColor(173, 216, 230), "Put Delta: price sensitivity to underlying"),
    (f"Vega{PUT_SUBSCRIPT_UNICODE}",      "vega",       "put",    "mVega",         False, QColor(173, 216, 230), "Put Vega: sensitivity to volatility"),
    (f"BidP{PUT_SUBSCRIPT_UNICODE}",      "price_empty","put",    "mBidPrice",     True,  None, "Put bid price (green if TV < bid)"),
    (f"TvFair{PUT_SUBSCRIPT_UNICODE}",    "price",      "put",    "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair price)"),
    (f"AskP{PUT_SUBSCRIPT_UNICODE}",      "price_empty","put",    "mAskPrice",     True,  None, "Put ask price (red if TV > ask)"),
    (f"TvFit{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFittedPrice",  True,  Qt.GlobalColor.lightGray, "Put theoretical value (without retreats)"),
    (f"Adj{PUT_SUBSCRIPT_UNICODE}",       "price",      "put",    None,            True,  Qt.GlobalColor.lightGray, "Adjustment on the put option (from vol retreat and delta retreat)"),    
    (f"TvBid{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairBidPrice", True,  QColor(233, 233, 233), "Put theoretical value (fair bid price)"),    
    (f"TvAsk{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairAskPrice", True,  QColor(233, 233, 233), "Put theoretical value (fair ask price)"),
    (f"Theta{PUT_SUBSCRIPT_UNICODE}",     "theta",      "put",    "mTheta",        False, None, "Put Theta: time decay per day"),
    (f"Buy{PUT_SUBSCRIPT_UNICODE}",       "button",     "put",    None,            None,  None, "Buy put option"),
    (f"Sell{PUT_SUBSCRIPT_UNICODE}",      "button",     "put",    None,            None,  None, "Sell put option"),
]

# Default filter settings
DEFAULT_DELTA_MIN = 0.0
DEFAULT_DELTA_MAX = 1.0

# Price display settings
USD_MODE_PRICE_DECIMALS = 0  # Decimal places for prices in USD mode

# UI update settings
REFRESH_INTERVAL = 1.0  # seconds


# Conditional coloring rules for cells
# Format: field_name -> (condition_func, true_color, false_color)
# condition_func receives (info_obj, value) and returns True/False
def bid_highlight_condition(info_obj, value):
    """Highlight bid if TV < bid (can sell above fair value)"""
    return info_obj.mFairPrice < info_obj.mBidPrice

def ask_highlight_condition(info_obj, value):
    """Highlight ask if TV > ask (can buy below fair value)"""
    return info_obj.mFairPrice > info_obj.mAskPrice and info_obj.mAskPrice != 0

def position_long_condition(info_obj, value):
    """Check if position is long (positive)"""
    return value > 0


CONDITIONAL_COLORS = {
    f"BidP{CALL_SUBSCRIPT_UNICODE}":  (bid_highlight_condition, Qt.GlobalColor.darkGreen, None),
    f"AskP{CALL_SUBSCRIPT_UNICODE}":  (ask_highlight_condition, Qt.GlobalColor.darkGreen, None),
    f"Pos{CALL_SUBSCRIPT_UNICODE}":   (position_long_condition, Qt.GlobalColor.green, Qt.GlobalColor.red),
    f"BidP{PUT_SUBSCRIPT_UNICODE}":   (bid_highlight_condition, Qt.GlobalColor.darkGreen, None),
    f"AskP{PUT_SUBSCRIPT_UNICODE}":   (ask_highlight_condition, Qt.GlobalColor.darkGreen, None),
    f"Pos{PUT_SUBSCRIPT_UNICODE}":    (position_long_condition, Qt.GlobalColor.green, Qt.GlobalColor.red),
    "StrikePos":                      (position_long_condition, Qt.GlobalColor.green, Qt.GlobalColor.red),
}


# Calculated field definitions
# Format: col_name -> calculation_func(call_info, put_info, multiplier)
def calc_strike_position(call_info, put_info, multiplier):
    """Calculate combined position at strike"""
    return call_info.mPositionSize + put_info.mPositionSize

def calc_call_adjustment(call_info, put_info, multiplier):
    """Calculate call adjustment (fair price - fitted price)"""
    return (call_info.mFairPrice - call_info.mFittedPrice) * multiplier

def calc_put_adjustment(call_info, put_info, multiplier):
    """Calculate put adjustment (fair price - fitted price)"""
    return (put_info.mFairPrice - put_info.mFittedPrice) * multiplier

def calc_vol_retreat(call_info, put_info, multiplier):
    """Calculate vol retreat amount (placeholder)"""
    return call_info.mFairIv - call_info.mFittedIv

CALCULATED_FIELDS = {
    "StrikePos": calc_strike_position,
    f"Adj{CALL_SUBSCRIPT_UNICODE}": calc_call_adjustment,
    f"Adj{PUT_SUBSCRIPT_UNICODE}": calc_put_adjustment,
    "VolRetreat": calc_vol_retreat,
}
