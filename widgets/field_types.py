"""
Field type definitions for table cell formatting and styling.
"""

from enum import Enum, Flag, auto
from PyQt6.QtCore import Qt
from config.palette import TEXT_DARK_GREEN, TEXT_DARK_RED, TEXT_ORANGE, TEXT_LIGHT_BLUE, TEXT_DARK_BLUE


class ValueType(Enum):
    """Enum for cell value formatting types."""
    STRING = 'string'
    FLOAT = 'float'
    PERCENTAGE = 'percentage'
    FLOAT_EMPTY = 'float_empty'  # Shows empty string for zero values


class FontStyle(Flag):
    """Flag enum for cell font/display styles. Can be combined with |"""
    NONE = 0
    BOLD = auto()              # Bold text
    ITALIC = auto()            # Italic text
    THOUSANDS = auto()         # Add thousand separators
    RED_NEGATIVE = auto()      # Red text if value is negative
    EMPTY_ZERO = auto()        # Show empty string if value is 0


# Preset text colors for common use cases
class TextColor(Enum):
    """Preset text colors for cell styling."""
    NONE = None
    RED = Qt.GlobalColor.red
    GREEN = Qt.GlobalColor.green
    BLUE = Qt.GlobalColor.blue
    YELLOW = Qt.GlobalColor.yellow
    CYAN = Qt.GlobalColor.cyan
    MAGENTA = Qt.GlobalColor.magenta
    GRAY = Qt.GlobalColor.gray
    WHITE = Qt.GlobalColor.white
    BLACK = Qt.GlobalColor.black
    
    # Custom colors from centralized palette
    DARK_GREEN = TEXT_DARK_GREEN
    DARK_RED = TEXT_DARK_RED
    ORANGE = TEXT_ORANGE
    LIGHT_BLUE = TEXT_LIGHT_BLUE
    DARK_BLUE = TEXT_DARK_BLUE


# Default field type definitions: (value_type, style, text_color)
DEFAULT_FIELD_TYPES = {
    "string":       (ValueType.STRING,     FontStyle.NONE,                              None),
    "float":        (ValueType.FLOAT,      FontStyle.THOUSANDS,                         None),
    "percentage":   (ValueType.PERCENTAGE, FontStyle.NONE,                              None),
    "price":        (ValueType.FLOAT,      FontStyle.THOUSANDS,                         None),
    "price_empty":  (ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO,  None),
    "delta":        (ValueType.FLOAT,      FontStyle.NONE,                              None),
    "gamma":        (ValueType.FLOAT,      FontStyle.NONE,                              None),
    "vega":         (ValueType.FLOAT,      FontStyle.NONE,                              None),
    "theta":        (ValueType.FLOAT,      FontStyle.NONE,                              None),
    "volatility":   (ValueType.PERCENTAGE, FontStyle.NONE,                              None),
    "expiry":       (ValueType.STRING,     FontStyle.NONE,                              None),
    "position":     (ValueType.FLOAT,      FontStyle.EMPTY_ZERO,                        None),
}
