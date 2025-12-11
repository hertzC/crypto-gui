"""
Field type definitions for table cell formatting and styling.
"""

from enum import Enum, Flag, auto
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor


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
# These can be used in field_types tuple as a 5th element: (width, decimals, value_type, style, text_color)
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
    
    # Custom colors (add more as needed)
    DARK_GREEN = QColor(0, 128, 0)
    DARK_RED = QColor(139, 0, 0)
    ORANGE = QColor(255, 165, 0)
    LIGHT_BLUE = QColor(173, 216, 230)
    DARK_BLUE = QColor(0, 0, 139)


# Default field type definitions: (width, decimal_places, value_type, style, text_color)
DEFAULT_FIELD_TYPES = {
    "string":       (70, 0, ValueType.STRING,     FontStyle.NONE,                            None),
    "float":        (70, 2, ValueType.FLOAT,      FontStyle.THOUSANDS,                       None),
    "percentage":   (70, 2, ValueType.PERCENTAGE, FontStyle.NONE,                            None),
    "price":        (70, 4, ValueType.FLOAT,      FontStyle.THOUSANDS,                       None),
    "price_empty":  (70, 4, ValueType.FLOAT,      FontStyle.THOUSANDS | FontStyle.EMPTY_ZERO, None),
    "delta":        (50, 2, ValueType.FLOAT,      FontStyle.NONE,                            None),
    "gamma":        (50, 4, ValueType.FLOAT,      FontStyle.NONE,                            None),
    "vega":         (50, 2, ValueType.FLOAT,      FontStyle.NONE,                            None),
    "theta":        (50, 1, ValueType.FLOAT,      FontStyle.NONE,                            None),
    "volatility":   (50, 1, ValueType.PERCENTAGE, FontStyle.NONE,                            None),
    "expiry":       (80, 0, ValueType.STRING,     FontStyle.NONE,                            None),
    "position":     (40, 1, ValueType.FLOAT,      FontStyle.EMPTY_ZERO,                      None),
}
