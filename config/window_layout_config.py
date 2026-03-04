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
        "x": 148,
        "y": 56,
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
        "x": 915,
        "y": 995,
        "width": 498,
        "height": 200,
        "description": "Execution activity log"
    },
    "risk": {
        "x": 1468,
        "y": 56,
        "width": 407,
        "height": 198,
        "description": "Risk metrics by expiry with totals"
    },
    "parameter": {
        "x": 1415,
        "y": 695,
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
        "y": 1025,
        "width": 850,
        "height": 170,
        "description": "Fitted volatility parameters with manual editing"
    },
    "fair_vol_params": {
        "x": 0,
        "y": 840,
        "width": 850,
        "height": 150,
        "description": "Fair volatility parameters (read-only)"
    },
    "market_trade": {
        "x": 1243,
        "y": 408,
        "width": 672,
        "height": 199,
        "description": "Market trades display (newest at the top)"
    },
    "own_trade": {
        "x": 838,
        "y": 787,
        "width": 608,
        "height": 173,
        "description": "Own trades display (newest at the top)"
    }
}


# Maps layout config keys to gui.py _window_registry names
LAYOUT_KEY_TO_REGISTRY_NAME = {
    "base_price": "Base Price",
    "option_trading": "Option Trading",
    "execution": "Execution Control",
    "log": "Execution Log",
    "risk": "Risk",
    "parameter": "Parameters",
    "vol_plotting": "Vol Plotting",
    "fitted_vol_params": "Fitted Vol Params",
    "fair_vol_params": "Fair Vol Params",
    "market_trade": "Market Trades",
    "own_trade": "Own Trades",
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
MARKET_TRADE_GEOMETRY = get_window_geometry("market_trade")
OWN_TRADE_GEOMETRY = get_window_geometry("own_trade")
