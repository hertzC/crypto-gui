"""
Configuration for Instruments Info Window
Defines column layout, field types, and formatting rules
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from config.occ_option_code import OCC_MONTH_CODE
from widgets.field_types import TextColor, ValueType, FontStyle

# Unicode subscripts for call and put
CALL_SUBSCRIPT_UNICODE = "\u1D9C"
PUT_SUBSCRIPT_UNICODE = "\u209A"

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type, style, text_color)
FIELD_TYPES = {     
    "gamma":        (46, 4, ValueType.FLOAT,        FontStyle.NONE,                                 None),
    "delta":        (40, 2, ValueType.FLOAT,        FontStyle.NONE,                                 None),
    "vega":         (38, 1, ValueType.FLOAT,        FontStyle.NONE,                                 None),
    "theta":        (40, 1, ValueType.FLOAT,        FontStyle.NONE,                                 None),
    "adjustment":   (45, 4, ValueType.FLOAT,        FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO,  TextColor.BLUE),
    "vol_retreat":  (45, 2, ValueType.PERCENTAGE,   FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO,  TextColor.BLUE),
    "volatility":   (45, 1, ValueType.PERCENTAGE,   FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO,  None),
    "quantity":     (38, 1, ValueType.FLOAT,        FontStyle.NONE,                                 TextColor.DARK_BLUE),
    "uly_price":    (45, 0, ValueType.FLOAT,        FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE,   None),
    "price":        (45, 4, ValueType.FLOAT,        FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE,   None),
    "price_empty":  (45, 4, ValueType.FLOAT,        FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO,     None),
    "position":     (30, 1, ValueType.FLOAT,        FontStyle.EMPTY_ZERO,                           None),
    "strike":       (46, 0, ValueType.FLOAT,        FontStyle.NONE,                                 None),
    "divider":      (80, 0, ValueType.STRING,       FontStyle.BOLD,                                 None),
    "expiry":       (60, 0, ValueType.STRING,       FontStyle.NONE,                                 None),
    "button":       (5, 0, ValueType.STRING,        FontStyle.NONE,                                 None),
    # Used for editable dime quantity inputs
    "fill":         (42, 0, ValueType.FLOAT,        FontStyle.NONE,                                 TextColor.DARK_BLUE),
    # Used for mode dropdown (B/D/J for BASE/DIME/JOIN)
    "drop":         (22, 0, ValueType.STRING,       FontStyle.NONE,                                 None),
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
    (f"B{CALL_SUBSCRIPT_UNICODE}",        "button",     "call",   None,                      None,  None, "Buy call option"),
    (f"S{CALL_SUBSCRIPT_UNICODE}",        "button",     "call",   None,                      None,  None, "Sell call option"),
    (f"Mode{CALL_SUBSCRIPT_UNICODE}",     "drop",       "call",   None,                      None,  None, "Quote mode Call (B: Base, J: Join, D: Dime)"),
    (f"DimeQ{CALL_SUBSCRIPT_UNICODE}",    "fill",      "call",   None,                      None,  None, "Dime quantity Call"),
    (f"Expiry{CALL_SUBSCRIPT_UNICODE}",   "expiry",     "call",   "mExpiryDate",             False, None, "option expiry date"),
    (f"Strike{CALL_SUBSCRIPT_UNICODE}",   "strike",     "call",   "mStrikePrice",            False, None, "Strike price"),
    ("Base",                              "uly_price",  "strike", "mBasePrice",              False, None, "Underlying base spot price"),  
    ("Forward",                           "uly_price",  "strike", "mForwardPrice",           False, None, "Underlying forward price at expiry"),
    (f"Gamma{CALL_SUBSCRIPT_UNICODE}",    "gamma",      "call",   "mGamma",                  False, None, "Call Gamma: rate of change of delta"),
    (f"Theta{CALL_SUBSCRIPT_UNICODE}",    "theta",      "call",   "mTheta",                  False, None, "Call Theta: time decay per day"),
    (f"Credit{CALL_SUBSCRIPT_UNICODE}",   "price",      "call",   None,                      False, None, "Offset added on top to the TVBid/ TVAsk"),
    (f"TvBid{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairBidPrice",           True,  QColor(233, 233, 233), "Call theoretical value (fair bid price)"),
    (f"TvAsk{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairAskPrice",           True,  QColor(233, 233, 233), "Call theoretical value (fair ask price)"),
    (f"Adj{CALL_SUBSCRIPT_UNICODE}",      "adjustment", "call",   None,                      True,  Qt.GlobalColor.lightGray, "Adjustment on the call option (from vol retreat and delta retreat)"),    
    (f"TvFit{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFittedPrice",            True,  Qt.GlobalColor.lightGray, "Call theoretical value (without retreats)"),    
    
    (f"BidQ{CALL_SUBSCRIPT_UNICODE}",     "quantity",   "call",   "mBidQty",                 True,  None, "Call bid quantity"),
    (f"BidP{CALL_SUBSCRIPT_UNICODE}",     "price_empty","call",   "mBidPrice",               True,  None, "Call bid price (green if TV < bid)"),
    (f"TvFair{CALL_SUBSCRIPT_UNICODE}",   "price",      "call",   "mFairPrice",              True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair price)"),
    (f"AskP{CALL_SUBSCRIPT_UNICODE}",     "price_empty","call",   "mAskPrice",               True,  None, "Call ask price (red if TV > ask)"),
    (f"AskQ{CALL_SUBSCRIPT_UNICODE}",     "quantity",   "call",   "mAskQty",                 True,  None, "Call ask quantity"),
    
    (f"Vega{CALL_SUBSCRIPT_UNICODE}",     "vega",       "call",   "mVega",                   False, QColor(173, 216, 230), "Call Vega: sensitivity to volatility"),
    (f"Delta{CALL_SUBSCRIPT_UNICODE}",    "delta",      "call",   "mDelta",                  False, QColor(173, 216, 230), "Call Delta: price sensitivity to underlying"),
    (f"Pos{CALL_SUBSCRIPT_UNICODE}",      "position",   "call",   "mPositionSize",           False, None, "Call position (green=long, red=short)"),
    (f"Q{CALL_SUBSCRIPT_UNICODE}",    "button",     "callTrade",   "mIsTradeable",           False, None, "Q-Flag quote button Call"),
    ("Divider",                           "divider",    "strike", None,                      False, Qt.GlobalColor.yellow, "Strike Divider (ATM strikes highlighted)"),
    (f"Q{PUT_SUBSCRIPT_UNICODE}",     "button",     "putTrade",    "mIsTradeable",            False, None, "Q-Flag quote button Put"),
    (f"Pos{PUT_SUBSCRIPT_UNICODE}",       "position",   "put",    "mPositionSize",           False, None, "Put position (green=long, red=short)"),
    ("StrikePos",                         "position",   "strike", None,                      False, None, "Call + Put position at this strike"),
    (f"BidIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mTargetIvBid",            False, None, "Put target implied volatility at bid price"),
    (f"FitIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mFittedIv",               False, QColor(173, 116, 230, 100), "Put fitted implied volatility"),
    (f"FairIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFairIv",                 False, QColor(173, 116, 230, 120), "Put fair implied volatility"), 
    ("VolRetreat",                        "vol_retreat", "strike", None,                     False, None, "Volatility retreat amount"),
    (f"AskIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mTargetIvAsk",            False, None, "Put target implied volatility at ask price"),   
    ("STS",                               "vega",       "strike", "mSensitivityToSlope",     False, QColor(173, 216, 230, 120), "Sensitivity to slope (for 0.01 slope change)"),
    ("STPC",                              "vega",       "strike", "mSensitivityToPutCurve",  False, QColor(173, 216, 230, 120), "Sensitivity to put curve (for 0.01 PC change)"),
    ("STCC",                              "vega",       "strike", "mSensitivityToCallCurve", False, QColor(173, 216, 230, 120), "Sensitivity to call curve (for 0.01 CC change)"),
    (f"Delta{PUT_SUBSCRIPT_UNICODE}",     "delta",      "put",    "mDelta",                  False, QColor(173, 216, 230), "Put Delta: price sensitivity to underlying"),
    (f"Vega{PUT_SUBSCRIPT_UNICODE}",      "vega",       "put",    "mVega",                   False, QColor(173, 216, 230), "Put Vega: sensitivity to volatility"),
    
    (f"BidQ{PUT_SUBSCRIPT_UNICODE}",      "quantity",   "put",    "mBidQty",                 True,  None, "Put bid quantity"),
    (f"BidP{PUT_SUBSCRIPT_UNICODE}",      "price_empty","put",    "mBidPrice",               True,  None, "Put bid price (green if TV < bid)"),
    (f"TvFair{PUT_SUBSCRIPT_UNICODE}",    "price",      "put",    "mFairPrice",              True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair price)"),    
    (f"AskP{PUT_SUBSCRIPT_UNICODE}",      "price_empty","put",    "mAskPrice",               True,  None, "Put ask price (red if TV > ask)"),
    (f"AskQ{PUT_SUBSCRIPT_UNICODE}",      "quantity",   "put",    "mAskQty",                 True,  None, "Put ask quantity"),
    
    (f"TvFit{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFittedPrice",            True,  Qt.GlobalColor.lightGray, "Put theoretical value (without retreats)"),
    (f"Adj{PUT_SUBSCRIPT_UNICODE}",       "adjustment", "put",    None,                      True,  Qt.GlobalColor.lightGray, "Adjustment on the put option (from vol retreat and delta retreat)"),    
    (f"TvBid{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairBidPrice",           True,  QColor(233, 233, 233), "Put theoretical value (fair bid price)"),    
    (f"TvAsk{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairAskPrice",           True,  QColor(233, 233, 233), "Put theoretical value (fair ask price)"),
    
    (f"Credit{PUT_SUBSCRIPT_UNICODE}",    "price",      "put",    None,                      False, None, "Offset added on top to the TVBid/ TVAsk"),
    (f"DimeQ{PUT_SUBSCRIPT_UNICODE}",     "fill",      "put",    None,                      None,  None, "Dime quantity Put"), 
    (f"Mode{PUT_SUBSCRIPT_UNICODE}",      "drop",      "put",    None,                      None,  None, "Quote mode Put (B: Base, J: Join, D: Dime)"),
    (f"B{PUT_SUBSCRIPT_UNICODE}",         "button",     "put",    None,                      None,  None, "Buy put option"),
    (f"S{PUT_SUBSCRIPT_UNICODE}",         "button",     "put",    None,                      None,  None, "Sell put option"),
]

# Default filter settings
DEFAULT_DELTA_MIN = 0.0
DEFAULT_DELTA_MAX = 1.0

# Price display settings
USD_MODE_PRICE_DECIMALS = 0  # Decimal places for prices in USD mode

# UI update settings
REFRESH_INTERVAL = 1.0  # seconds

DERIBIT_COIN_QUANTITY_MULTIPLIERS = 1 # from raw quantity to coin quantity (1 for BTC, 10 for ETH in Deribit)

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

def calc_call_credit(call_info, put_info, multiplier):
    """Calculate call adjustment (fair price - fitted price)"""
    return (call_info.mFairAskPrice - call_info.mFairBidPrice) * multiplier

def calc_put_credit(call_info, put_info, multiplier):
    """Calculate put adjustment (fair price - fitted price)"""
    return (put_info.mFairAskPrice - put_info.mFairBidPrice) * multiplier
    
def get_option_divider(call_info, put_info, multiplier):
    """Get strike price as divisor"""
    expiry_date = str(call_info.mExpiryDate)
    strike_price = str(int(call_info.mStrikePrice))
    month_code = OCC_MONTH_CODE[expiry_date[4:6]]
    return str(int(expiry_date[-2:])) + "-" + month_code[0] + strike_price + month_code[1]

CALCULATED_FIELDS = {
    "StrikePos": calc_strike_position,
    f"Adj{CALL_SUBSCRIPT_UNICODE}": calc_call_adjustment,
    f"Adj{PUT_SUBSCRIPT_UNICODE}": calc_put_adjustment,
    "VolRetreat": calc_vol_retreat,
    f"Credit{CALL_SUBSCRIPT_UNICODE}": calc_call_credit,
    f"Credit{PUT_SUBSCRIPT_UNICODE}": calc_put_credit,
    "Divider": get_option_divider,
}

# Column visibility presets
# Each preset is a set of column names to show (all others will be hidden)
# Hotkey: preset mapping
COLUMN_PRESETS = {
    # F1: Trading view - bid/ask prices, quantities, fair values, delta, position
    "F1": {
        f"Mode{CALL_SUBSCRIPT_UNICODE}", f"DimeQ{CALL_SUBSCRIPT_UNICODE}", f"Credit{CALL_SUBSCRIPT_UNICODE}",
        f"BidQ{CALL_SUBSCRIPT_UNICODE}", f"BidP{CALL_SUBSCRIPT_UNICODE}", f"TvFair{CALL_SUBSCRIPT_UNICODE}", f"TvFit{CALL_SUBSCRIPT_UNICODE}", f"Adj{CALL_SUBSCRIPT_UNICODE}", 
        f"AskP{CALL_SUBSCRIPT_UNICODE}", f"AskQ{CALL_SUBSCRIPT_UNICODE}", 
        f"Vega{CALL_SUBSCRIPT_UNICODE}", f"Delta{CALL_SUBSCRIPT_UNICODE}", f"Pos{CALL_SUBSCRIPT_UNICODE}",
        f"Q{CALL_SUBSCRIPT_UNICODE}", 
        "Divider", 
        f"Q{PUT_SUBSCRIPT_UNICODE}", 
        f"Pos{PUT_SUBSCRIPT_UNICODE}", "StrikePos", f"Delta{PUT_SUBSCRIPT_UNICODE}",
        f"FitIV{PUT_SUBSCRIPT_UNICODE}", f"FairIV{PUT_SUBSCRIPT_UNICODE}", "VolRetreat",
        f"BidQ{PUT_SUBSCRIPT_UNICODE}", f"BidP{PUT_SUBSCRIPT_UNICODE}", f"TvFair{PUT_SUBSCRIPT_UNICODE}", f"TvFit{PUT_SUBSCRIPT_UNICODE}", f"Adj{PUT_SUBSCRIPT_UNICODE}", 
        f"AskP{PUT_SUBSCRIPT_UNICODE}", f"AskQ{PUT_SUBSCRIPT_UNICODE}", f"Credit{PUT_SUBSCRIPT_UNICODE}",
        f"DimeQ{PUT_SUBSCRIPT_UNICODE}", f"Mode{PUT_SUBSCRIPT_UNICODE}"
    },
    # F2: Greeks view - delta, gamma, vega, theta
    "F2": {
        f"Gamma{CALL_SUBSCRIPT_UNICODE}", f"Theta{CALL_SUBSCRIPT_UNICODE}",
        f"Vega{CALL_SUBSCRIPT_UNICODE}", f"Delta{CALL_SUBSCRIPT_UNICODE}", f"Pos{CALL_SUBSCRIPT_UNICODE}",
        f"Trade{CALL_SUBSCRIPT_UNICODE}", "Divider", f"Trade{PUT_SUBSCRIPT_UNICODE}",
        f"BidIV{PUT_SUBSCRIPT_UNICODE}", f"FitIV{PUT_SUBSCRIPT_UNICODE}", f"FairIV{PUT_SUBSCRIPT_UNICODE}",
        "VolRetreat", f"AskIV{PUT_SUBSCRIPT_UNICODE}",
        f"Vega{PUT_SUBSCRIPT_UNICODE}", "STS", "STPC", "STCC",
        f"Gamma{PUT_SUBSCRIPT_UNICODE}", f"Theta{PUT_SUBSCRIPT_UNICODE}",
    },
    # F3: Show all columns
    "F3": None,  # None means show all    
}

DEFAULT_COLUMN_PRESET = "F1"
