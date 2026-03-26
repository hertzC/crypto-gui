"""
Centralized font configuration for the trading GUI.
Optimized for VNC viewing with full hinting for crisp rendering.

Values are loaded from visual_config.json when available,
falling back to hardcoded defaults below.
"""

from PyQt6.QtGui import QFont
from config.visual_config_loader import get_font

# Font families
FONT_FAMILY = get_font("family", "DejaVu Sans Mono")
FONT_FAMILY_HEADER = get_font("family_header", "Ubuntu")
FONT_FAMILY_CSS = f'"{FONT_FAMILY}", "Consolas", "Courier New", monospace'

# Font sizes (pt) — per-window
FONT_SIZE_OPTION_GRID = get_font("size_option_grid", 9)
FONT_SIZE_TABLE_DEFAULT = get_font("size_table_default", 9)
FONT_SIZE_TABLE_LARGE = get_font("size_table_large", 10)
FONT_SIZE_SPINBOX = get_font("size_spinbox", 8)
FONT_SIZE_STATUS_LABEL = get_font("size_status_label", 11)
FONT_SIZE_STATUS_TIME = get_font("size_status_time", 14)
FONT_SIZE_HINT = get_font("size_hint", 9)

# Header font sizes
HEADER_SIZE_OPTION_GRID = get_font("header_size_option_grid", 7)
HEADER_SIZE_DEFAULT = get_font("header_size_default", 7)

# Hinting: PreferFullHinting produces the sharpest rendering over VNC
HINTING = QFont.HintingPreference.PreferFullHinting
