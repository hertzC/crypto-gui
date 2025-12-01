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
    "gamma":        (46, 4, 'float'),      # Gamma values
    "delta":        (45, 2, 'float'),      # Delta values
    "vega":         (45, 2, 'float'),      # Vega values
    "theta":        (45, 1, 'float'),      # Theta values
    "volatility":   (45, 1, 'percentage'), # IV, Fair IV values
    "price":        (50, 4, 'float'),      # Bid, Ask, Fair Price
    "position":     (35, 1, 'float'),      # Position size
    "strike":       (60, 0, 'string'),     # Strike price (special formatting)
    "button":       (50, 0, 'string'),     # Trade buttons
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
    (f"TbidIV{CALL_SUBSCRIPT_UNICODE}",   "volatility", "call",   "mTargetIvBid",  False, None, "Call target implied volatility at bid price"),
    (f"BidP{CALL_SUBSCRIPT_UNICODE}",     "price",      "call",   "mBidPrice",     True,  None, "Call bid price (green if TV < bid)"),
    (f"TVFit{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFittedPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (without retreats)"),
    (f"TVBid{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairBidPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair bid price)"),
    (f"TV{CALL_SUBSCRIPT_UNICODE}",       "price",      "call",   "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair price)"),
    (f"TVAsk{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairAskPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair ask price)"),
    (f"AskP{CALL_SUBSCRIPT_UNICODE}",     "price",      "call",   "mAskPrice",     True,  None, "Call ask price (red if TV > ask)"),
    (f"TAskIV{CALL_SUBSCRIPT_UNICODE}",   "volatility", "call",   "mTargetIvAsk",  False, None, "Call target implied volatility at ask price"),
    (f"Vega{CALL_SUBSCRIPT_UNICODE}",     "vega",       "call",   "mVega",         False, QColor(173, 216, 230), "Call Vega: sensitivity to volatility"),
    (f"Delta{CALL_SUBSCRIPT_UNICODE}",    "delta",      "call",   "mDelta",        False, QColor(173, 216, 230), "Call Delta: price sensitivity to underlying"),
    (f"Pos{CALL_SUBSCRIPT_UNICODE}",      "position",   "call",   "mPositionSize", False, None, "Call position (green=long, red=short)"),
    ("Strike",                            "strike",     "strike", None,            False, Qt.GlobalColor.yellow, "Strike price (ATM strikes highlighted)"),
    (f"Fit_IV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFittedIv",     False, None, "Put fitted implied volatility"),
    (f"FairIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFairIv",       False, None, "Put fair implied volatility"),
    (f"Pos{PUT_SUBSCRIPT_UNICODE}",       "position",   "put",    "mPositionSize", False, None, "Put position (green=long, red=short)"),
    (f"Delta{PUT_SUBSCRIPT_UNICODE}",     "delta",      "put",    "mDelta",        False, None, "Put Delta: price sensitivity to underlying"),
    (f"Vega{PUT_SUBSCRIPT_UNICODE}",      "vega",       "put",    "mVega",         False, QColor(173, 216, 230), "Put Vega: sensitivity to volatility"),
    (f"TbidIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mTargetIvBid",  False, None, "Put target implied volatility at bid price"),
    (f"BidP{PUT_SUBSCRIPT_UNICODE}",      "price",      "put",    "mBidPrice",     True,  None, "Put bid price (green if TV < bid)"),
    (f"TVFit{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFittedPrice",  True,  Qt.GlobalColor.lightGray, "Put theoretical value (without retreats)"),
    (f"TVBid{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairBidPrice", True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair bid price)"),
    (f"TV{PUT_SUBSCRIPT_UNICODE}",        "price",      "put",    "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair price)"),
    (f"TVAsk{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairAskPrice", True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair ask price)"),
    (f"AskP{PUT_SUBSCRIPT_UNICODE}",      "price",      "put",    "mAskPrice",     True,  None, "Put ask price (red if TV > ask)"),
    (f"TAskIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mTargetIvAsk",  False, None, "Put target implied volatility at ask price"),
    (f"Theta{PUT_SUBSCRIPT_UNICODE}",     "theta",      "put",    "mTheta",        False, None, "Put Theta: time decay per day"),
    (f"Buy{PUT_SUBSCRIPT_UNICODE}",       "button",     "put",    None,            None,  None, "Buy put option"),
    (f"Sell{PUT_SUBSCRIPT_UNICODE}",      "button",     "put",    None,            None,  None, "Sell put option"),
]

# Default filter settings
DEFAULT_DELTA_MIN = 0.0
DEFAULT_DELTA_MAX = 1.0

# UI update settings
REFRESH_INTERVAL = 1.0  # seconds
