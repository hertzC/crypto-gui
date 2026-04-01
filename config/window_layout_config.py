"""
Window layout configuration.

Maps layout keys (used in window code) to registry names (used in config JSON)
and provides default geometry values.
"""

# Layout keys used by window files → registry names used in gui_config.json
LAYOUT_KEY_TO_REGISTRY_NAME: dict[str, str] = {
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

# Default window geometries (keyed by layout key)
WINDOW_LAYOUTS: dict[str, dict[str, int]] = {
    "base_price": {"x": 5, "y": 145, "width": 642, "height": 527},
    "option_trading": {"x": 528, "y": 56, "width": 1521, "height": 977},
    "execution": {"x": 5, "y": 896, "width": 377, "height": 80},
    "log": {"x": 2012, "y": 56, "width": 477, "height": 201},
    "risk": {"x": 1974, "y": 289, "width": 515, "height": 210},
    "parameter": {"x": 2012, "y": 523, "width": 477, "height": 455},
    "vol_plotting": {"x": 5, "y": 500, "width": 644, "height": 365},
    "fitted_vol_params": {"x": 5, "y": 1003, "width": 956, "height": 170},
    "fair_vol_params": {"x": 5, "y": 1188, "width": 957, "height": 152},
    "market_trade": {"x": 1682, "y": 974, "width": 807, "height": 366},
    "own_trade": {"x": 975, "y": 996, "width": 772, "height": 344},
}
