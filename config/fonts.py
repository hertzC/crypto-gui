"""
Centralized font configuration for the trading GUI.
Optimized for VNC viewing with full hinting for crisp rendering.
"""

from PyQt6.QtGui import QFont

# Font family (DejaVu Sans Mono has excellent hinting for VNC)
FONT_FAMILY = "DejaVu Sans Mono"
FONT_FAMILY_CSS = '"DejaVu Sans Mono", "Consolas", "Courier New", monospace'

# Font sizes (pt) — per-window
FONT_SIZE_OPTION_GRID = 9        # option trading grid (was 7)
FONT_SIZE_TABLE_DEFAULT = 9      # most tables (was 8)
FONT_SIZE_TABLE_LARGE = 10       # base_price, parameter tables
FONT_SIZE_SPINBOX = 8            # dual spinbox widgets
FONT_SIZE_STATUS_LABEL = 11      # gui.py status labels
FONT_SIZE_STATUS_TIME = 14       # gui.py server time
FONT_SIZE_HINT = 9               # hint/helper text

# Header font sizes
HEADER_SIZE_OPTION_GRID = 9      # option grid headers (was 7)
HEADER_SIZE_DEFAULT = 9          # most table headers (was 8)

# Hinting: PreferFullHinting produces the sharpest rendering over VNC
HINTING = QFont.HintingPreference.PreferFullHinting
