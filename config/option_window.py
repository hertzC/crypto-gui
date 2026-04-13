"""
Configuration for Instruments Info Window
Defines column layout, field types, and formatting rules
"""

from config.occ_option_code import OCC_MONTH_CODE
from widgets.field_types import TextColor, ValueType, FontStyle
from config.column_config import option_column
from config.gui_config_manager import apply_width_overrides
from config.palette import (
    COL_THEORETICAL, COL_COMPUTED, COL_EXPIRY, COL_GREEK,
    COL_SENSITIVITY, COL_IV_FIT, COL_IV_FAIR,
    SIGNAL_HIGHLIGHT, SIGNAL_POSITION_LONG, SIGNAL_POSITION_SHORT,
)

# Unicode subscripts for call and put (empty to save header space)
CALL_SUBSCRIPT_UNICODE = ""
PUT_SUBSCRIPT_UNICODE = ""

# Field type definitions: (value_type, style, text_color)
FIELD_TYPES = {
    "gamma":        (ValueType.FLOAT,      FontStyle.NONE,                                 None),
    "delta":        (ValueType.FLOAT,      FontStyle.NONE,                                 None),
    "vega":         (ValueType.FLOAT,      FontStyle.NONE,                                 None),
    "theta":        (ValueType.FLOAT,      FontStyle.NONE,                                 None),
    "adjustment":   (ValueType.FLOAT,      FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO,  TextColor.CYAN),
    "vol_retreat":  (ValueType.PERCENTAGE, FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO,  TextColor.CYAN),
    "volatility":   (ValueType.PERCENTAGE, FontStyle.RED_NEGATIVE | FontStyle.EMPTY_ZERO,  None),
    "quantity":     (ValueType.FLOAT,      FontStyle.NONE,                                 None),
    "uly_price":    (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE,   None),
    "price":        (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.RED_NEGATIVE,   None),
    "bid_price":    (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO | FontStyle.RED_NEGATIVE, TextColor.GREEN),
    "ask_price":    (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO | FontStyle.RED_NEGATIVE, TextColor.RED),
    "price_empty":  (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO,     None),
    "position":     (ValueType.FLOAT,      FontStyle.EMPTY_ZERO,                           None),
    "strike":       (ValueType.FLOAT,      FontStyle.NONE,                                 None),
    "divider":      (ValueType.STRING,     FontStyle.BOLD,                                 None),
    "expiry":       (ValueType.STRING,     FontStyle.NONE,                                 None),
    "button":       (ValueType.STRING,     FontStyle.NONE,                                 None),
    # Used for editable dime quantity inputs
    "fill":         (ValueType.FLOAT,      FontStyle.NONE,                                 TextColor.DARK_BLUE),
    # Used for mode dropdown (B/D/J for BASE/DIME/JOIN)
    "drop":         (ValueType.STRING,     FontStyle.NONE,                                 None),
    # Edge indicator — always blank text, background-only via CONDITIONAL_COLORS
    "edge":         (ValueType.STRING,     FontStyle.NONE,                                 None),
}

# Column configuration using ColumnConfig dataclass with option_column() helper
# Benefits: Named access, IDE autocomplete, type-safe source/apply_multiplier fields
COLUMN_CONFIG = [
    # Call side action columns
    option_column(f"B{CALL_SUBSCRIPT_UNICODE}", "button", "call", width=5, decimals=0, tooltip="Sim buy call (simulation mode only)"),
    option_column(f"S{CALL_SUBSCRIPT_UNICODE}", "button", "call", width=5, decimals=0, tooltip="Sim sell call (simulation mode only)"),
    option_column(f"Mode{CALL_SUBSCRIPT_UNICODE}", "drop", "call", width=22, decimals=0, tooltip="Call quote mode: B=Base, J=Join best bid/ask, D=Dime inside best"),
    option_column(f"DimeQ{CALL_SUBSCRIPT_UNICODE}", "fill", "call", width=42, decimals=0, tooltip="Quantity to quote in Dime mode for calls"),
    option_column(f"Expiry{CALL_SUBSCRIPT_UNICODE}", "expiry", "call", "mExpiryDate", width=60, decimals=0, tooltip="Option expiry date (YYYYMMDD)"),
    option_column(f"Strike{CALL_SUBSCRIPT_UNICODE}", "strike", "call", "mStrikePrice", width=46, decimals=0, tooltip="Option strike price (USD)"),
    option_column("Base", "uly_price", "strike", "mBasePrice", width=45, decimals=0, tooltip="Current spot price of the underlying (USD)"),
    option_column("Forward", "uly_price", "strike", "mForwardPrice", width=45, decimals=0, tooltip="Forward price at this expiry, reflecting funding/carry (USD)"),
    # Call Greeks and pricing
    option_column(f"Gamma{CALL_SUBSCRIPT_UNICODE}", "gamma", "call", "mGamma", width=46, decimals=4, tooltip="Call gamma: delta change per 1 USD move in underlying"),
    option_column(f"Theta{CALL_SUBSCRIPT_UNICODE}", "theta", "call", "mTheta", width=40, decimals=1, tooltip="Call theta: daily time decay (USD, negative = paying theta)"),
    option_column(f"Credit{CALL_SUBSCRIPT_UNICODE}", "price", "call", width=45, decimals=4, tooltip="Credit spread added to TvBid/TvAsk to widen the quoted market (USD)"),
    option_column(f"TvBid{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFairBidPrice", apply_multiplier=True, width=45, decimals=4, color=COL_THEORETICAL, tooltip="Call target bid: TvFair minus half credit spread (USD)"),
    option_column(f"TvAsk{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFairAskPrice", apply_multiplier=True, width=45, decimals=4, color=COL_THEORETICAL, tooltip="Call target ask: TvFair plus half credit spread (USD)"),
    option_column(f"Adj{CALL_SUBSCRIPT_UNICODE}", "adjustment", "call", apply_multiplier=True, width=45, decimals=4, color=COL_COMPUTED, tooltip="Call price adjustment from vol retreat + delta retreat (USD)"),
    option_column(f"TvFit{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFittedPrice", apply_multiplier=True, width=45, decimals=4, color=COL_COMPUTED, tooltip="Call theo from fitted vol surface, before retreat adjustments (USD)"),

    # Call market data
    option_column(f"BidQ{CALL_SUBSCRIPT_UNICODE}", "quantity", "call", "mBidQty", apply_multiplier=True, width=38, decimals=1, tooltip="Call best bid quantity on exchange"),
    option_column("cEb", "edge", "call", width=2, decimals=0, tooltip="Edge: green when call TV < bid"),
    option_column(f"BidP{CALL_SUBSCRIPT_UNICODE}", "bid_price", "call", "mBidPrice", apply_multiplier=True, width=45, decimals=4, tooltip="Call best bid price on exchange"),
    option_column(f"TvFair{CALL_SUBSCRIPT_UNICODE}", "price", "call", "mFairPrice", apply_multiplier=True, width=45, decimals=4, color=COL_COMPUTED, tooltip="Call mid fair value after all retreat adjustments (USD)"),
    option_column(f"AskP{CALL_SUBSCRIPT_UNICODE}", "ask_price", "call", "mAskPrice", apply_multiplier=True, width=45, decimals=4, tooltip="Call best ask price on exchange"),
    option_column("cEa", "edge", "call", width=2, decimals=0, tooltip="Edge: green when call TV > ask"),
    option_column(f"AskQ{CALL_SUBSCRIPT_UNICODE}", "quantity", "call", "mAskQty", apply_multiplier=True, width=38, decimals=1, tooltip="Call best ask quantity on exchange"),

    # Call risk metrics and position
    option_column(f"Vega{CALL_SUBSCRIPT_UNICODE}", "vega", "call", "mVega", width=38, decimals=1, color=COL_GREEK, tooltip="Call vega: USD P&L per 1 percentage point IV change"),
    option_column(f"Delta{CALL_SUBSCRIPT_UNICODE}", "delta", "call", "mDelta", width=40, decimals=2, color=COL_GREEK, tooltip="Call delta: 0-1 (positive = long underlying exposure)"),
    option_column(f"Pos{CALL_SUBSCRIPT_UNICODE}", "position", "call", "mPositionSize", width=30, decimals=1, tooltip="Call position in contracts (green=long, red=short)"),
    option_column(f"Q{CALL_SUBSCRIPT_UNICODE}", "button", "callTrade", "mIsTradeable", width=5, decimals=0, tooltip="Toggle quoting on/off for this call strike"),

    # Strike divider
    option_column("Divider", "divider", "strike", width=80, decimals=0, color=COL_EXPIRY, tooltip="Expiry-Strike identifier. ATM strikes are highlighted."),

    # Put side starts
    option_column(f"Q{PUT_SUBSCRIPT_UNICODE}", "button", "putTrade", "mIsTradeable", width=5, decimals=0, tooltip="Toggle quoting on/off for this put strike"),
    option_column(f"Pos{PUT_SUBSCRIPT_UNICODE}", "position", "put", "mPositionSize", width=30, decimals=1, tooltip="Put position in contracts (green=long, red=short)"),
    option_column("StrikePos", "position", "strike", width=30, decimals=1, tooltip="Net position at this strike: call + put contracts combined"),
    option_column(f"BidIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mTargetIvBid", width=45, decimals=1, tooltip="IV level corresponding to the target bid price (%)"),
    option_column(f"FitIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mFittedIv", width=45, decimals=1, color=COL_IV_FIT, tooltip="Fitted IV from the vol surface model (%)"),
    option_column(f"FairIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mFairIv", width=45, decimals=1, color=COL_IV_FAIR, tooltip="Fair IV after retreat adjustments (%)"),
    option_column("VolRetreat", "vol_retreat", "strike", width=45, decimals=2, tooltip="Vol retreat: FairIV minus FittedIV at this strike (percentage points)"),
    option_column(f"AskIV{PUT_SUBSCRIPT_UNICODE}", "volatility", "put", "mTargetIvAsk", width=45, decimals=1, tooltip="IV level corresponding to the target ask price (%)"),

    # Strike sensitivities
    option_column("STS", "vega", "strike", "mSensitivityToSlope", width=38, decimals=1, color=COL_SENSITIVITY, tooltip="P&L impact per 0.01 change in vol slope parameter (USD)"),
    option_column("STPC", "vega", "strike", "mSensitivityToPutCurve", width=38, decimals=1, color=COL_SENSITIVITY, tooltip="P&L impact per 0.01 change in put curvature parameter (USD)"),
    option_column("STCC", "vega", "strike", "mSensitivityToCallCurve", width=38, decimals=1, color=COL_SENSITIVITY, tooltip="P&L impact per 0.01 change in call curvature parameter (USD)"),

    # Put Greeks
    option_column(f"Delta{PUT_SUBSCRIPT_UNICODE}", "delta", "put", "mDelta", width=40, decimals=2, color=COL_GREEK, tooltip="Put delta: -1 to 0 (negative = short underlying exposure)"),
    option_column(f"Vega{PUT_SUBSCRIPT_UNICODE}", "vega", "put", "mVega", width=38, decimals=1, color=COL_GREEK, tooltip="Put vega: USD P&L per 1 percentage point IV change"),

    # Put market data
    option_column(f"BidQ{PUT_SUBSCRIPT_UNICODE}", "quantity", "put", "mBidQty", apply_multiplier=True, width=38, decimals=1, tooltip="Put best bid quantity on exchange"),
    option_column("pEb", "edge", "put", width=2, decimals=0, tooltip="Edge: green when put TV < bid"),
    option_column(f"BidP{PUT_SUBSCRIPT_UNICODE}", "bid_price", "put", "mBidPrice", apply_multiplier=True, width=45, decimals=4, tooltip="Put best bid price on exchange"),
    option_column(f"TvFair{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFairPrice", apply_multiplier=True, width=45, decimals=4, color=COL_COMPUTED, tooltip="Put mid fair value after all retreat adjustments (USD)"),
    option_column(f"AskP{PUT_SUBSCRIPT_UNICODE}", "ask_price", "put", "mAskPrice", apply_multiplier=True, width=45, decimals=4, tooltip="Put best ask price on exchange"),
    option_column("pEa", "edge", "put", width=2, decimals=0, tooltip="Edge: green when put TV > ask"),
    option_column(f"AskQ{PUT_SUBSCRIPT_UNICODE}", "quantity", "put", "mAskQty", apply_multiplier=True, width=38, decimals=1, tooltip="Put best ask quantity on exchange"),

    # Put pricing details
    option_column(f"TvFit{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFittedPrice", apply_multiplier=True, width=45, decimals=4, color=COL_COMPUTED, tooltip="Put theo from fitted vol surface, before retreat adjustments (USD)"),
    option_column(f"Adj{PUT_SUBSCRIPT_UNICODE}", "adjustment", "put", apply_multiplier=True, width=45, decimals=4, color=COL_COMPUTED, tooltip="Put price adjustment from vol retreat + delta retreat (USD)"),
    option_column(f"TvBid{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFairBidPrice", apply_multiplier=True, width=45, decimals=4, color=COL_THEORETICAL, tooltip="Put target bid: TvFair minus half credit spread (USD)"),
    option_column(f"TvAsk{PUT_SUBSCRIPT_UNICODE}", "price", "put", "mFairAskPrice", apply_multiplier=True, width=45, decimals=4, color=COL_THEORETICAL, tooltip="Put target ask: TvFair plus half credit spread (USD)"),

    # Put action columns
    option_column(f"Credit{PUT_SUBSCRIPT_UNICODE}", "price", "put", width=45, decimals=4, tooltip="Credit spread added to TvBid/TvAsk to widen the quoted market (USD)"),
    option_column(f"DimeQ{PUT_SUBSCRIPT_UNICODE}", "fill", "put", width=42, decimals=0, tooltip="Quantity to quote in Dime mode for puts"),
    option_column(f"Mode{PUT_SUBSCRIPT_UNICODE}", "drop", "put", width=22, decimals=0, tooltip="Put quote mode: B=Base, J=Join best bid/ask, D=Dime inside best"),
    option_column(f"B{PUT_SUBSCRIPT_UNICODE}", "button", "put", width=5, decimals=0, tooltip="Buy put option"),
    option_column(f"S{PUT_SUBSCRIPT_UNICODE}", "button", "put", width=5, decimals=0, tooltip="Sell put option"),
]
COLUMN_CONFIG = apply_width_overrides(COLUMN_CONFIG, "option_trading")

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
    "cEb":                            (bid_highlight_condition, SIGNAL_HIGHLIGHT, None),
    "cEa":                            (ask_highlight_condition, SIGNAL_HIGHLIGHT, None),
    f"Pos{CALL_SUBSCRIPT_UNICODE}":   (position_long_condition, SIGNAL_POSITION_LONG, SIGNAL_POSITION_SHORT),
    "pEb":                            (bid_highlight_condition, SIGNAL_HIGHLIGHT, None),
    "pEa":                            (ask_highlight_condition, SIGNAL_HIGHLIGHT, None),
    f"Pos{PUT_SUBSCRIPT_UNICODE}":    (position_long_condition, SIGNAL_POSITION_LONG, SIGNAL_POSITION_SHORT),
    "StrikePos":                      (position_long_condition, SIGNAL_POSITION_LONG, SIGNAL_POSITION_SHORT),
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
    expiry_date = str(int(getattr(call_info, "mExpiryDate", 0) or 0))
    strike_price = str(int(getattr(call_info, "mStrikePrice", 0) or 0))

    # Guard against malformed/non-option rows (for example perp/future-like payloads)
    # so rendering never throws in production.
    if len(expiry_date) < 8:
        return "PERP" if expiry_date == "0" else f"UNK-{strike_price}"

    month_code = OCC_MONTH_CODE.get(expiry_date[4:6])
    if month_code is None:
        return f"{expiry_date[-2:]}-UNK{strike_price}"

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
        f"BidQ{CALL_SUBSCRIPT_UNICODE}", "cEb", f"BidP{CALL_SUBSCRIPT_UNICODE}",
        f"TvFair{CALL_SUBSCRIPT_UNICODE}", f"TvFit{CALL_SUBSCRIPT_UNICODE}", f"Adj{CALL_SUBSCRIPT_UNICODE}",
        f"AskP{CALL_SUBSCRIPT_UNICODE}", "cEa", f"AskQ{CALL_SUBSCRIPT_UNICODE}", 
        f"Vega{CALL_SUBSCRIPT_UNICODE}", f"Delta{CALL_SUBSCRIPT_UNICODE}", f"Pos{CALL_SUBSCRIPT_UNICODE}",
        f"Q{CALL_SUBSCRIPT_UNICODE}", 
        "Divider", 
        f"Q{PUT_SUBSCRIPT_UNICODE}", 
        f"Pos{PUT_SUBSCRIPT_UNICODE}", "StrikePos", f"Delta{PUT_SUBSCRIPT_UNICODE}",
        f"FitIV{PUT_SUBSCRIPT_UNICODE}", f"FairIV{PUT_SUBSCRIPT_UNICODE}", "VolRetreat",
        f"BidQ{PUT_SUBSCRIPT_UNICODE}", "pEb", f"BidP{PUT_SUBSCRIPT_UNICODE}",
        f"TvFair{PUT_SUBSCRIPT_UNICODE}", f"TvFit{PUT_SUBSCRIPT_UNICODE}", f"Adj{PUT_SUBSCRIPT_UNICODE}",
        f"AskP{PUT_SUBSCRIPT_UNICODE}", "pEa", f"AskQ{PUT_SUBSCRIPT_UNICODE}",
        f"Credit{PUT_SUBSCRIPT_UNICODE}",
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
