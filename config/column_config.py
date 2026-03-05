"""
Unified Column Configuration System

Provides a standardized dataclass-based approach for defining table columns
across all windows. Each column is fully self-describing with its own width,
decimal places, formatting, and behavior.
"""

from dataclasses import dataclass, field
from typing import Optional, Callable
from PyQt6.QtGui import QColor


@dataclass(frozen=True)
class ColumnConfig:
    """
    Standard column configuration for table widgets.

    Each column carries its own width and decimals. When set to None,
    the widget falls back to the FIELD_TYPES default for that field_type.

    Attributes:
        name: Display name for the column header
        field_type: Formatting type (maps to FIELD_TYPES for value_type/style/text_color)
        field_name: Attribute name from data object, or None for special columns
        width: Column width in pixels, or None to use FIELD_TYPES default
        decimals: Decimal places for numeric display, or None to use FIELD_TYPES default
        color: Background color for the column cells, or None for default
        tooltip: Description shown on hover, or empty string for none
        editable: Whether cells in this column can be edited
        is_spinbox: Whether to use spinbox widget (for numeric editable fields)
        source: Data source identifier (used by OptionWindow: "call"/"put"/"strike")
        apply_multiplier: Whether to apply price/quantity multipliers (OptionWindow)
        calculator: Function to calculate derived values (for computed fields)
    """
    name: str
    field_type: str
    field_name: Optional[str] = None
    width: Optional[int] = None
    decimals: Optional[int] = None
    color: Optional[QColor] = None
    tooltip: str = ""
    editable: bool = False
    is_spinbox: bool = False
    source: Optional[str] = None  # For OptionWindow: "call", "put", "strike", etc.
    apply_multiplier: bool = False  # For OptionWindow price/quantity columns
    calculator: Optional[Callable] = field(default=None, repr=False)  # For calculated fields


# Convenience factory functions for common column types

def display_column(name: str, field_type: str, field_name: str,
                   width: Optional[int] = None, decimals: Optional[int] = None,
                   color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create a read-only display column."""
    return ColumnConfig(
        name=name, field_type=field_type, field_name=field_name,
        width=width, decimals=decimals,
        color=color, tooltip=tooltip, editable=False
    )


def editable_column(name: str, field_type: str, field_name: str,
                    width: Optional[int] = None, decimals: Optional[int] = None,
                    color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create an editable text column."""
    return ColumnConfig(
        name=name, field_type=field_type, field_name=field_name,
        width=width, decimals=decimals,
        color=color, tooltip=tooltip, editable=True, is_spinbox=False
    )


def spinbox_column(name: str, field_type: str, field_name: str,
                   width: Optional[int] = None, decimals: Optional[int] = None,
                   color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create an editable spinbox column for numeric values."""
    return ColumnConfig(
        name=name, field_type=field_type, field_name=field_name,
        width=width, decimals=decimals,
        color=color, tooltip=tooltip, editable=True, is_spinbox=True
    )


def calculated_column(name: str, field_type: str, calculator: Callable,
                      width: Optional[int] = None, decimals: Optional[int] = None,
                      color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create a calculated column with a computation function."""
    return ColumnConfig(
        name=name, field_type=field_type, field_name="calculated",
        width=width, decimals=decimals,
        color=color, tooltip=tooltip, calculator=calculator
    )


def option_column(name: str, field_type: str, source: str, field_name: Optional[str] = None,
                  apply_multiplier: bool = False,
                  width: Optional[int] = None, decimals: Optional[int] = None,
                  color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create a column configuration for OptionTradingWindow."""
    return ColumnConfig(
        name=name, field_type=field_type, field_name=field_name,
        width=width, decimals=decimals,
        color=color, tooltip=tooltip,
        source=source, apply_multiplier=apply_multiplier
    )
