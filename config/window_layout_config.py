"""
Centralized Window Layout Configuration

This module defines the position and size of all application windows.
Centralizing window layout makes it easier to adjust the overall
application layout for different screen sizes and configurations.

Window geometry format: {"x": int, "y": int, "width": int, "height": int}
- x, y: Top-left corner position on screen
- width, height: Window dimensions in pixels
"""

# Window layout configurations
WINDOW_LAYOUTS = {
    "base_price": {
        "x": 5,
        "y": 10,
        "width": 730,
        "height": 650,
        "description": "Base price and forward price display with interest rate plots"
    },
    "option_trading": {
        "x": 100,
        "y": 100,
        "width": 1320,
        "height": 650,
        "description": "Option trading interface with strike prices and Greeks"
    },
    "execution": {
        "x": 1478,
        "y": 288,
        "width": 397,
        "height": 92,
        "description": "Execution control panel for quoter safety"
    },
    "log": {
        "x": 910,
        "y": 745,
        "width": 460,
        "height": 250,
        "description": "Execution activity log"
    },
    "risk": {
        "x": 1375,
        "y": 50,
        "width": 500,
        "height": 200,
        "description": "Risk metrics by expiry with totals"
    },
    "parameter": {
        "x": 1375,
        "y": 500,
        "width": 500,
        "height": 500,
        "description": "Vol retreat and width parameters configuration"
    },
    "vol_plotting": {
        "x": 0,
        "y": 0,
        "width": 800,
        "height": 600,
        "description": "Volatility curve visualization and fitting"
    },
    "fitted_vol_params": {
        "x": 0,
        "y": 1000,
        "width": 900,
        "height": 600,
        "description": "Fitted volatility parameters with manual editing"
    },
    "fair_vol_params": {
        "x": 0,
        "y": 500,
        "width": 900,
        "height": 600,
        "description": "Fair volatility parameters (read-only)"
    }
}


def get_window_geometry(window_name: str) -> dict:
    """
    Get the geometry configuration for a window by name.

    Args:
        window_name: The window identifier (e.g., "base_price", "risk")

    Returns:
        Dictionary with keys: x, y, width, height

    Raises:
        ValueError: If window_name is not found in configuration

    Example:
        >>> geom = get_window_geometry("base_price")
        >>> geom
        {'x': 5, 'y': 100, 'width': 730, 'height': 650, 'description': '...'}
    """
    if window_name not in WINDOW_LAYOUTS:
        available = ", ".join(WINDOW_LAYOUTS.keys())
        raise ValueError(
            f"Unknown window: '{window_name}'. "
            f"Available windows: {available}"
        )
    return WINDOW_LAYOUTS[window_name]


def get_window_position(window_name: str) -> tuple[int, int, int, int]:
    """
    Get window geometry as a tuple (x, y, width, height).

    Args:
        window_name: The window identifier

    Returns:
        Tuple of (x_pos, y_pos, width, height)

    Example:
        >>> get_window_position("risk")
        (1375, 50, 500, 300)
    """
    geom = get_window_geometry(window_name)
    return geom["x"], geom["y"], geom["width"], geom["height"]


def list_windows() -> list[str]:
    """
    Get a list of all configured window names.

    Returns:
        List of window identifiers
    """
    return list(WINDOW_LAYOUTS.keys())


# Convenience exports for backward compatibility
BASE_PRICE_GEOMETRY = get_window_geometry("base_price")
OPTION_TRADING_GEOMETRY = get_window_geometry("option_trading")
RISK_GEOMETRY = get_window_geometry("risk")
PARAMETER_GEOMETRY = get_window_geometry("parameter")
VOL_PLOTTING_GEOMETRY = get_window_geometry("vol_plotting")
FITTED_VOL_PARAMS_GEOMETRY = get_window_geometry("fitted_vol_params")
FAIR_VOL_PARAMS_GEOMETRY = get_window_geometry("fair_vol_params")
