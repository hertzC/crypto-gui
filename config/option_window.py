"""
Configuration for Instruments Info Window
Defines column layout, field types, and formatting rules
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from config.occ_option_code import OCC_MONTH_CODE
from widgets.field_types import TextColor, ValueType, FontStyle
from config.column_config import option_column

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

# Column configuration using ColumnConfig dataclass with option_column() helper
# Benefits: Named access, IDE autocomplete, type-safe source/apply_multiplier fields
COLUMN_CONFIG = [
    # Call side action columns
    option_column(f"B{CALL_SUBSCRIPT_UNICODE}", "button", "call", tooltip="Buy call option"),
    option_column(f"S{CALL_SUBSCRIPT_UNICODE}", "button", "call", tooltip="Sell call option"),
    option_column(f"Mode{CALL_SUBSCRIPT_UNICODE}", "drop", "call", tooltip="Quote mode Call (B: Base, J: Join, D: Dime)"),
    option_column(f"DimeQ{CALL_SUBSCRIPT_UNICODE}", "fill", "call", tooltip="Dime quantity Call"),
    option_column(f"Expiry{CALL_SUBSCRIPT_UNICODE}", "expiry", "call", "mExpiryDate", tooltip="option expiry date"),
    option_column(f"Strike{CALL_SUBSCRIPT_UNICODE}", "strike", "call", "mStrikePrice", tooltip="Strike price"),
    option_column("Base", "uly_price", "strike", "mBasePrice", tooltip="Underlying base spot price"),
    option_column("Forward", "uly_price", "strike", "mForwardPrice", tooltip="Underlying forward price at expiry"),
    # Call Greeks and pricing
    option_column(f"Gamma{CALL_SUBSCRIPT_UNICODE}", "gamma", "call", "mGamma", tooltip="Call Gamma: rate of change of delta"),
    option_column(f"Theta{CALL_SUBSCRIPT_UNICODE}", "theta", "call", "mTheta", tooltip="Call Theta: time decay per day"),
    option_column(f"Credit{CALL_SUBSCRIPT_UNICODE}", "price", "call", tooltip="Offset added on top to the TVBid/ TVAsk"),
    option_column(f"TvBid{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFairBidPrice", apply_multiplier=True, color=QColor(233, 233, 233), tooltip="Call theoretical value (fair bid price)"),
    option_column(f"TvAsk{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFairAskPrice", apply_multiplier=True, color=QColor(233, 233, 233), tooltip="Call theoretical value (fair ask price)"),
    option_column(f"Adj{CALL_SUBSCRIPT_UNICODE}", "adjustment", "call", apply_multiplier=True, color=QColor(Qt.GlobalColor.lightGray), tooltip="Adjustment on the call option (from vol retreat and delta retreat)"),
    option_column(f"TvFit{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFittedPrice", apply_multiplier=True, color=QColor(Qt.GlobalColor.lightGray), tooltip="Call theoretical value (without retreats)"),

    # Call market data
    option_column(f"BidQ{CALL_SUBSCRIPT_UNICODE}", "quantity", "call", "mBidQty", apply_multiplier=True, tooltip="Call bid quantity"),
    option_column(f"BidP{CALL_SUBSCRIPT_UNICODE}", "price_empty", "call", "mBidPrice", apply_multiplier=True, tooltip="Call bid price (green if TV < bid)"),
    option_column(f"TvFair{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFairPrice", apply_multiplier=True, color=QColor(Qt.GlobalColor.lightGray), tooltip="Call theoretical value (fair price)"),
    option_column(f"AskP{CALL_SUBSCRIPT_UNICODE}", "price_empty", "call", "mAskPrice", apply_multiplier=True, tooltip="Call ask price (red if TV > ask)"),
    option_column(f"AskQ{CALL_SUBSCRIPT_UNICODE}", "quantity", "call", "mAskQty", apply_multiplier=True, tooltip="Call ask quantity"),

    # Call risk metrics and position
    option_column(f"Vega{CALL_SUBSCRIPT_UNICODE}", "vega", "call", "mVega", color=QColor(173, 216, 230), tooltip="Call Vega: sensitivity to volatility"),
    option_column(f"Delta{CALL_SUBSCRIPT_UNICODE}", "delta", "call", "mDelta", color=QColor(173, 216, 230), tooltip="Call Delta: price sensitivity to underlying"),
    option_column(f"Pos{CALL_SUBSCRIPT_UNICODE}", "position", "call", "mPositionSize", tooltip="Call position (green=long, red=short)"),
    option_column(f"Q{CALL_SUBSCRIPT_UNICODE}", "button", "callTrade", "mIsTradeable", tooltip="Q-Flag quote button Call"),

    # Strike divider
    option_column("Divider", "divider", "strike", color=QColor(Qt.GlobalColor.yellow), tooltip="Strike Divider (ATM strikes highlighted)"),

    # Put side starts
    option_column(f"Q{PUT_SUBSCRIPT_UNICODE}", "button", "putTrade", "mIsTradeable", tooltip="Q-Flag quote button Put"),
    option_column(f"Pos{PUT_SUBSCRIPT_UNICODE}", "position", "put", "mPositionSize", tooltip="Put position (green=long, red=short)"),
    option_column("StrikePos", "position", "strike", tooltip="Call + Put position at this strike"),
    option_column(f"BidIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mTargetIvBid", tooltip="Put target implied volatility at bid price"),
    option_column(f"FitIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mFittedIv", color=QColor(173, 116, 230, 100), tooltip="Put fitted implied volatility"),
    option_column(f"FairIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mFairIv", color=QColor(173, 116, 230, 120), tooltip="Put fair implied volatility"),
    option_column("VolRetreat", "vol_retreat", "strike", tooltip="Volatility retreat amount"),
    option_column(f"AskIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mTargetIvAsk", tooltip="Put target implied volatility at ask price"),

    # Strike sensitivities
    option_column("STS", "vega", "strike", "mSensitivityToSlope", color=QColor(173, 216, 230, 120), tooltip="Sensitivity to slope (for 0.01 slope change)"),
    option_column("STPC", "vega", "strike", "mSensitivityToPutCurve", color=QColor(173, 216, 230, 120), tooltip="Sensitivity to put curve (for 0.01 PC change)"),
    option_column("STCC", "vega", "strike", "mSensitivityToCallCurve", color=QColor(173, 216, 230, 120), tooltip="Sensitivity to call curve (for 0.01 CC change)"),

    # Put Greeks
    option_column(f"Delta{PUT_SUBSCRIPT_UNICODE}", "delta", "put", "mDelta", color=QColor(173, 216, 230), tooltip="Put Delta: price sensitivity to underlying"),
    option_column(f"Vega{PUT_SUBSCRIPT_UNICODE}", "vega", "put", "mVega", color=QColor(173, 216, 230), tooltip="Put Vega: sensitivity to volatility"),

    # Put market data
    option_column(f"BidQ{PUT_SUBSCRIPT_UNICODE}", "quantity", "put", "mBidQty", apply_multiplier=True, tooltip="Put bid quantity"),
    option_column(f"BidP{PUT_SUBSCRIPT_UNICODE}", "price_empty", "put", "mBidPrice", apply_multiplier=True, tooltip="Put bid price (green if TV < bid)"),
    option_column(f"TvFair{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFairPrice", apply_multiplier=True, color=QColor(Qt.GlobalColor.lightGray), tooltip="Put theoretical value (fair price)"),
    option_column(f"AskP{PUT_SUBSCRIPT_UNICODE}", "price_empty", "put", "mAskPrice", apply_multiplier=True, tooltip="Put ask price (red if TV > ask)"),
    option_column(f"AskQ{PUT_SUBSCRIPT_UNICODE}", "quantity", "put", "mAskQty", apply_multiplier=True, tooltip="Put ask quantity"),

    # Put pricing details
    option_column(f"TvFit{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFittedPrice", apply_multiplier=True, color=QColor(Qt.GlobalColor.lightGray), tooltip="Put theoretical value (without retreats)"),
    option_column(f"Adj{PUT_SUBSCRIPT_UNICODE}", "adjustment", "put", apply_multiplier=True, color=QColor(Qt.GlobalColor.lightGray), tooltip="Adjustment on the put option (from vol retreat and delta retreat)"),
    option_column(f"TvBid{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFairBidPrice", apply_multiplier=True, color=QColor(233, 233, 233), tooltip="Put theoretical value (fair bid price)"),
    option_column(f"TvAsk{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFairAskPrice", apply_multiplier=True, color=QColor(233, 233, 233), tooltip="Put theoretical value (fair ask price)"),

    # Put action columns
    option_column(f"Credit{PUT_SUBSCRIPT_UNICODE}", "price", "put", tooltip="Offset added on top to the TVBid/ TVAsk"),
    option_column(f"DimeQ{PUT_SUBSCRIPT_UNICODE}", "fill", "put", tooltip="Dime quantity Put"),
    option_column(f"Mode{PUT_SUBSCRIPT_UNICODE}", "drop", "put", tooltip="Quote mode Put (B: Base, J: Join, D: Dime)"),
    option_column(f"B{PUT_SUBSCRIPT_UNICODE}", "button", "put", tooltip="Buy put option"),
    option_column(f"S{PUT_SUBSCRIPT_UNICODE}", "button", "put", tooltip="Sell put option"),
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
