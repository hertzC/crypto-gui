"""
Centralized color palette for the crypto-gui application.
Single source of truth — all other files import from here.

Based on Catppuccin Mocha theme.
"""
from PyQt6.QtGui import QColor


# ═══════════════════════════════════════════════════════════════════
# THEME / SURFACE COLORS (hex strings for CSS/plots)
# ═══════════════════════════════════════════════════════════════════
THEME_BASE = "#1e1e2e"
THEME_SURFACE = "#181825"
THEME_OVERLAY = "#313244"
THEME_SELECTION = "#45475a"
THEME_TEXT = "#cdd6f4"
THEME_SUBTEXT = "#888"


# ═══════════════════════════════════════════════════════════════════
# COLUMN BACKGROUND COLORS (QColor for ColumnConfig.color)
# ═══════════════════════════════════════════════════════════════════
COL_EXPIRY = QColor(100, 90, 30)            # Expiry / divider columns (gold-brown)
COL_THEORETICAL = QColor(40, 40, 50)        # TvBid / TvAsk columns
COL_COMPUTED = QColor(45, 45, 55)           # Adj / TvFit / TvFair / Ref Price / Last Updated
COL_GREEK = QColor(30, 50, 70)             # Delta / Vega columns
COL_SENSITIVITY = QColor(30, 50, 70, 120)  # STS / STPC / STCC (with alpha)
COL_IV_FIT = QColor(60, 35, 90, 100)       # Fitted IV
COL_IV_FAIR = QColor(60, 35, 90, 120)      # Fair IV
COL_SWIMMING = QColor(30, 40, 55)          # VCR / SCR / SSR
COL_CASH_DELTA = QColor(0, 90, 90)         # C. Delta (risk window)


# ═══════════════════════════════════════════════════════════════════
# CELL STATE COLORS (QColor for runtime cell coloring)
# ═══════════════════════════════════════════════════════════════════
CELL_ATM_ROW = QColor(200, 160, 40)
CELL_PENDING = QColor(120, 110, 40)
CELL_TRADE_ON = QColor(30, 100, 30)
CELL_TRADE_OFF = QColor(120, 40, 50)
CELL_MODE_DIME = QColor(120, 75, 30)
CELL_MODE_JOIN = QColor(40, 55, 100)
CELL_MODE_BASE = QColor(50, 50, 60)
CELL_DIME_QTY = QColor(80, 80, 50)
CELL_SEPARATOR = QColor(60, 60, 60)
CELL_SIM_BUTTON = QColor(40, 70, 90)
CELL_BULK_ROW = QColor(100, 70, 30)
CELL_TYPING = QColor(255, 255, 150)


# ═══════════════════════════════════════════════════════════════════
# CONDITIONAL / SIGNAL COLORS (option window highlights)
# ═══════════════════════════════════════════════════════════════════
SIGNAL_HIGHLIGHT = QColor(0, 120, 0)
SIGNAL_POSITION_LONG = QColor(0, 100, 0)
SIGNAL_POSITION_SHORT = QColor(120, 30, 30)


# ═══════════════════════════════════════════════════════════════════
# TEXT COLORS (for TextColor enum in field_types.py)
# ═══════════════════════════════════════════════════════════════════
TEXT_DARK_GREEN = QColor(0, 180, 0)
TEXT_DARK_RED = QColor(200, 60, 60)
TEXT_ORANGE = QColor(255, 165, 0)
TEXT_LIGHT_BLUE = QColor(100, 160, 200)
TEXT_DARK_BLUE = QColor(80, 80, 220)


# ═══════════════════════════════════════════════════════════════════
# STATUS / INDICATOR COLORS (hex strings for CSS)
# ═══════════════════════════════════════════════════════════════════
STATUS_QUOTER_ON = "#2d6b2d"
STATUS_QUOTER_OFF = "#8b2d3a"
STATUS_MODE_NORMAL = "#4CAF50"
STATUS_MODE_INCREMENT = "#FF9800"


# ═══════════════════════════════════════════════════════════════════
# SPINBOX / WIDGET CSS COLORS (hex strings)
# ═══════════════════════════════════════════════════════════════════
SPINBOX_BULK_BG = "#3d3520"
SPINBOX_BULK_BORDER = "#8b6914"
SPINBOX_INCREMENT_BORDER = "#FF9800"
SPINBOX_INCREMENT_FOCUS = "#F57C00"


# ═══════════════════════════════════════════════════════════════════
# PLOT COLORS (hex strings and tuples for pyqtgraph)
# ═══════════════════════════════════════════════════════════════════
PLOT_BACKGROUND = THEME_SURFACE
PLOT_FOREGROUND = THEME_TEXT
PLOT_GRID = "#585b70"
PLOT_TOOLTIP_FILL = (49, 50, 68, 200)
PLOT_RETREAT_LABEL = "#8B008B"
PLOT_RETREAT_BAR = "#FD9AFD"
PLOT_LEGEND_BRUSH = (125, 125, 25, 90)
