"""
Unified Column Configuration System

Provides a standardized dataclass-based approach for defining table columns
across all windows. This replaces the inconsistent tuple-based configurations.

Benefits:
- Type safety and IDE autocomplete
- Clear, self-documenting field names
- Consistent structure across all config files
- Easy to extend with new fields
"""

from dataclasses import dataclass, field
from typing import Optional, Callable
from PyQt6.QtGui import QColor


@dataclass(frozen=True)
class ColumnConfig:
    """
    Standard column configuration for table widgets.

    This dataclass provides a unified structure for all table columns,
    replacing the varied tuple formats used across different config files.

    Attributes:
        name: Display name for the column header
        field_type: Formatting type (maps to FIELD_TYPES)
        field_name: Attribute name from data object, or None for special columns
        color: Background color for the column cells, or None for default
        tooltip: Description shown on hover, or empty string for none
        editable: Whether cells in this column can be edited
        is_spinbox: Whether to use spinbox widget (for numeric editable fields)
        source: Data source identifier (used by OptionWindow: "call"/"put"/"strike")
        apply_multiplier: Whether to apply price/quantity multipliers (OptionWindow)
        calculator: Function to calculate derived values (for computed fields)

    Usage Examples:
        # Simple display column
        ColumnConfig(
            name="Expiry Date",
            field_type="date",
            field_name="mExpiryDate",
            tooltip="Option expiry date"
        )

        # Editable spinbox column
        ColumnConfig(
            name="Vol Ref",
            field_type="vol_ref",
            field_name="mVolRef",
            editable=True,
            is_spinbox=True,
            tooltip="Reference volatility level"
        )

        # Calculated field
        ColumnConfig(
            name="Basis",
            field_type="basis",
            field_name="calculated",
            calculator=lambda obj: obj.mForwardPrice - obj.mSpotPrice,
            tooltip="Forward - Spot"
        )
    """
    name: str
    field_type: str
    field_name: Optional[str] = None
    color: Optional[QColor] = None
    tooltip: str = ""
    editable: bool = False
    is_spinbox: bool = False
    source: Optional[str] = None  # For OptionWindow: "call", "put", "strike", etc.
    apply_multiplier: bool = False  # For OptionWindow price/quantity columns
    calculator: Optional[Callable] = field(default=None, repr=False)  # For calculated fields


# Convenience factory functions for common column types

def display_column(name: str, field_type: str, field_name: str,
                   color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create a read-only display column."""
    return ColumnConfig(
        name=name,
        field_type=field_type,
        field_name=field_name,
        color=color,
        tooltip=tooltip,
        editable=False
    )


def editable_column(name: str, field_type: str, field_name: str,
                    color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create an editable text column."""
    return ColumnConfig(
        name=name,
        field_type=field_type,
        field_name=field_name,
        color=color,
        tooltip=tooltip,
        editable=True,
        is_spinbox=False
    )


def spinbox_column(name: str, field_type: str, field_name: str,
                   color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create an editable spinbox column for numeric values."""
    return ColumnConfig(
        name=name,
        field_type=field_type,
        field_name=field_name,
        color=color,
        tooltip=tooltip,
        editable=True,
        is_spinbox=True
    )


def calculated_column(name: str, field_type: str, calculator: Callable,
                      color: Optional[QColor] = None, tooltip: str = "") -> ColumnConfig:
    """Create a calculated column with a computation function."""
    return ColumnConfig(
        name=name,
        field_type=field_type,
        field_name="calculated",  # Standard marker for calculated fields
        color=color,
        tooltip=tooltip,
        calculator=calculator
    )


def option_column(name: str, field_type: str, source: str, field_name: Optional[str] = None,
                  apply_multiplier: bool = False, color: Optional[QColor] = None,
                  tooltip: str = "") -> ColumnConfig:
    """
    Create a column configuration for OptionTradingWindow.

    Args:
        name: Display name for column header
        field_type: Formatting type (from FIELD_TYPES)
        source: Data source - "call", "put", "strike", "callTrade", "putTrade"
        field_name: Attribute name from InstrumentInfoUI, or None for special columns
        apply_multiplier: Whether to apply USD/BTC price multipliers
        color: Background color or None
        tooltip: Hover description

    Returns:
        ColumnConfig configured for option trading
    """
    return ColumnConfig(
        name=name,
        field_type=field_type,
        field_name=field_name,
        color=color,
        tooltip=tooltip,
        source=source,
        apply_multiplier=apply_multiplier
    )


# Helper function to convert legacy tuple configs to ColumnConfig
def from_tuple(config_tuple: tuple, config_type: str = "auto") -> ColumnConfig:
    """
    Convert legacy tuple-based configs to ColumnConfig dataclass.

    Supports automatic detection of tuple format or explicit type specification.

    Args:
        config_tuple: Legacy tuple configuration
        config_type: Config format type:
            - "auto": Auto-detect based on tuple length and structure
            - "base_price": (name, field_type, field_name, color, tooltip)
            - "risk": (name, field_type, field_name, color, tooltip)
            - "vol_params": (name, field_type, field_name, editable, is_spinbox, color, tooltip)
            - "parameter": (name, field_type, is_editable, color, tooltip)
            - "option": (name, field_type, source, field_name, apply_multiplier, color, tooltip)

    Returns:
        ColumnConfig instance
    """
    tuple_len = len(config_tuple)

    # Auto-detect format
    if config_type == "auto":
        if tuple_len == 5 and isinstance(config_tuple[2], str) and config_tuple[2] in ["call", "put", "strike"]:
            config_type = "option_short"
        elif tuple_len == 7 and isinstance(config_tuple[3], bool):
            config_type = "vol_params"
        elif tuple_len == 7:
            config_type = "option"
        elif tuple_len == 5:
            # Could be base_price, risk, or parameter - check third element
            if isinstance(config_tuple[2], bool):
                config_type = "parameter"
            else:
                config_type = "base_price"

    # Convert based on detected/specified type
    if config_type == "base_price" or config_type == "risk":
        return ColumnConfig(
            name=config_tuple[0],
            field_type=config_tuple[1],
            field_name=config_tuple[2],
            color=config_tuple[3] if tuple_len > 3 else None,
            tooltip=config_tuple[4] if tuple_len > 4 else ""
        )

    elif config_type == "vol_params":
        return ColumnConfig(
            name=config_tuple[0],
            field_type=config_tuple[1],
            field_name=config_tuple[2],
            editable=config_tuple[3],
            is_spinbox=config_tuple[4],
            color=config_tuple[5] if tuple_len > 5 else None,
            tooltip=config_tuple[6] if tuple_len > 6 else ""
        )

    elif config_type == "parameter":
        return ColumnConfig(
            name=config_tuple[0],
            field_type=config_tuple[1],
            editable=config_tuple[2],
            color=config_tuple[3] if tuple_len > 3 else None,
            tooltip=config_tuple[4] if tuple_len > 4 else ""
        )

    elif config_type == "option" or config_type == "option_short":
        return ColumnConfig(
            name=config_tuple[0],
            field_type=config_tuple[1],
            source=config_tuple[2],
            field_name=config_tuple[3] if tuple_len > 3 else None,
            apply_multiplier=config_tuple[4] if tuple_len > 4 else False,
            color=config_tuple[5] if tuple_len > 5 else None,
            tooltip=config_tuple[6] if tuple_len > 6 else ""
        )

    else:
        raise ValueError(f"Unknown config_type: {config_type}")


def to_tuple(config: ColumnConfig, config_type: str = "base_price") -> tuple:
    """
    Convert ColumnConfig back to legacy tuple format (for backwards compatibility).

    Args:
        config: ColumnConfig instance
        config_type: Target tuple format ("base_price", "risk", "vol_params", "parameter", "option")

    Returns:
        Tuple in the specified legacy format
    """
    if config_type == "base_price" or config_type == "risk":
        return (config.name, config.field_type, config.field_name, config.color, config.tooltip)

    elif config_type == "vol_params":
        return (config.name, config.field_type, config.field_name,
                config.editable, config.is_spinbox, config.color, config.tooltip)

    elif config_type == "parameter":
        return (config.name, config.field_type, config.editable, config.color, config.tooltip)

    elif config_type == "option":
        return (config.name, config.field_type, config.source, config.field_name,
                config.apply_multiplier, config.color, config.tooltip)

    else:
        raise ValueError(f"Unknown config_type: {config_type}")
