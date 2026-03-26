"""
Centralized Window Layout Configuration

Reads window positions and sizes from visual_config.json, falling back
to hardcoded defaults if the JSON file is missing or incomplete.

Window geometry format: {"x": int, "y": int, "width": int, "height": int}
"""

from config.visual_config_loader import get_window_layout

# Hardcoded defaults (used when visual_config.json is missing or incomplete)
_DEFAULTS = {
    "base_price": {"x": 5, "y": 10, "width": 730, "height": 650},
    "option_trading": {"x": 148, "y": 56, "width": 1320, "height": 650},
    "execution": {"x": 1478, "y": 288, "width": 397, "height": 92},
    "log": {"x": 915, "y": 995, "width": 498, "height": 200},
    "risk": {"x": 1468, "y": 56, "width": 407, "height": 198},
    "parameter": {"x": 1415, "y": 695, "width": 500, "height": 500},
    "vol_plotting": {"x": 0, "y": 0, "width": 800, "height": 600},
    "fitted_vol_params": {"x": 0, "y": 1025, "width": 850, "height": 170},
    "fair_vol_params": {"x": 0, "y": 840, "width": 850, "height": 150},
    "market_trade": {"x": 1243, "y": 408, "width": 672, "height": 199},
    "own_trade": {"x": 838, "y": 787, "width": 608, "height": 173},
}

# Build WINDOW_LAYOUTS by merging JSON overrides with defaults
WINDOW_LAYOUTS = {}
for _key, _default in _DEFAULTS.items():
    _override = get_window_layout(_key)
    WINDOW_LAYOUTS[_key] = _override if _override else _default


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
    """Get the geometry configuration for a window by name.

    Args:
        window_name: The window identifier (e.g., "base_price", "risk")

    Returns:
        Dictionary with keys: x, y, width, height

    Raises:
        ValueError: If window_name is not found in configuration
    """
    if window_name not in WINDOW_LAYOUTS:
        available = ", ".join(WINDOW_LAYOUTS.keys())
        raise ValueError(
            f"Unknown window: '{window_name}'. "
            f"Available windows: {available}"
        )
    return WINDOW_LAYOUTS[window_name]


def get_window_position(window_name: str) -> tuple[int, int, int, int]:
    """Get window geometry as a tuple (x, y, width, height)."""
    geom = get_window_geometry(window_name)
    return geom["x"], geom["y"], geom["width"], geom["height"]


def list_windows() -> list[str]:
    """Get a list of all configured window names."""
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
