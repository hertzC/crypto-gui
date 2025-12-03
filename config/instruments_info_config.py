"""
Configuration for Instruments Info Window
Defines column layout, field types, and formatting rules
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

# Unicode subscripts for call and put
CALL_SUBSCRIPT_UNICODE = "\u1D9C"
PUT_SUBSCRIPT_UNICODE = "\u209A"

# Field type definitions for consistent formatting
# Format: field_type: (width, decimal_places, value_type)
FIELD_TYPES = {
    "gamma":        (46, 4, 'float'),       # Gamma values
    "delta":        (45, 2, 'float'),       # Delta values
    "vega":         (45, 2, 'float'),       # Vega values
    "theta":        (45, 1, 'float'),       # Theta values
    "volatility":   (45, 1, 'percentage'),  # IV, Fair IV values
    "price":        (50, 4, 'float'),       # Fair Price (always show)
    "price_empty":  (50, 4, 'float_empty'), # Bid, Ask prices (empty for zero)
    "position":     (35, 1, 'float_empty'), # Position size (empty for zero)
    "strike":       (60, 0, 'string'),      # Strike price (special formatting)
    "button":       (42, 0, 'string'),      # Trade buttons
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
    (f"TvBid{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairBidPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair bid price)"),
    (f"TvFit{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFittedPrice",  True,  Qt.GlobalColor.lightGray, "Call theoretical value (without retreats)"),
    (f"TvAsk{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairAskPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair ask price)"),
    (f"BidP{CALL_SUBSCRIPT_UNICODE}",     "price_empty", "call",  "mBidPrice",     True,  None, "Call bid price (green if TV < bid)"),
    (f"TvFair{CALL_SUBSCRIPT_UNICODE}",   "price",      "call",   "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair price)"),
    (f"AskP{CALL_SUBSCRIPT_UNICODE}",     "price_empty", "call",  "mAskPrice",     True,  None, "Call ask price (red if TV > ask)"),
    (f"Vega{CALL_SUBSCRIPT_UNICODE}",     "vega",       "call",   "mVega",         False, QColor(173, 216, 230), "Call Vega: sensitivity to volatility"),
    (f"Delta{CALL_SUBSCRIPT_UNICODE}",    "delta",      "call",   "mDelta",        False, QColor(173, 216, 230), "Call Delta: price sensitivity to underlying"),
    (f"Pos{CALL_SUBSCRIPT_UNICODE}",      "position",   "call",   "mPositionSize", False, None, "Call position (green=long, red=short)"),
    ("Strike",                            "strike",     "strike", None,            False, Qt.GlobalColor.yellow, "Strike price (ATM strikes highlighted)"),
    (f"BidIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mTargetIvBid",  False, None, "Put target implied volatility at bid price"),
    (f"FitIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mFittedIv",     False, None, "Put fitted implied volatility"),
    (f"FairIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFairIv",       False, None, "Put fair implied volatility"),
    (f"AskIV{PUT_SUBSCRIPT_UNICODE}",     "volatility", "put",    "mTargetIvAsk",  False, None, "Put target implied volatility at ask price"),
    (f"Pos{PUT_SUBSCRIPT_UNICODE}",       "position",   "put",    "mPositionSize", False, None, "Put position (green=long, red=short)"),
    (f"Delta{PUT_SUBSCRIPT_UNICODE}",     "delta",      "put",    "mDelta",        False, None, "Put Delta: price sensitivity to underlying"),
    (f"Vega{PUT_SUBSCRIPT_UNICODE}",      "vega",       "put",    "mVega",         False, QColor(173, 216, 230), "Put Vega: sensitivity to volatility"),
    (f"BidP{PUT_SUBSCRIPT_UNICODE}",      "price_empty", "put",   "mBidPrice",     True,  None, "Put bid price (green if TV < bid)"),
    (f"TvFair{PUT_SUBSCRIPT_UNICODE}",    "price",      "put",    "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair price)"),
    (f"AskP{PUT_SUBSCRIPT_UNICODE}",      "price_empty", "put",   "mAskPrice",     True,  None, "Put ask price (red if TV > ask)"),
    (f"TvBid{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairBidPrice", True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair bid price)"),
    (f"TvFit{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFittedPrice",  True,  Qt.GlobalColor.lightGray, "Put theoretical value (without retreats)"),
    (f"TvAsk{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairAskPrice", True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair ask price)"),
    (f"Theta{PUT_SUBSCRIPT_UNICODE}",     "theta",      "put",    "mTheta",        False, None, "Put Theta: time decay per day"),
    (f"Buy{PUT_SUBSCRIPT_UNICODE}",       "button",     "put",    None,            None,  None, "Buy put option"),
    (f"Sell{PUT_SUBSCRIPT_UNICODE}",      "button",     "put",    None,            None,  None, "Sell put option"),
]

# Default filter settings
DEFAULT_DELTA_MIN = 0.0
DEFAULT_DELTA_MAX = 1.0

# Price display settings
USD_MODE_PRICE_DECIMALS = 1  # Decimal places for prices in USD mode

# UI update settings
REFRESH_INTERVAL = 1.0  # seconds
