"""
Centralized color palette for the crypto-gui application.
Single source of truth — all other files import from here.

Colors are loaded from visual_config.json when available,
falling back to hardcoded defaults below.

Based on Catppuccin Mocha theme.
"""
from PyQt6.QtGui import QColor
from config.gui_config_manager import get_color


def _qcolor(section: str, key: str, default: list | str) -> QColor:
    """Load a QColor from visual_config.json, falling back to default."""
    val = get_color(section, key, default)
    if isinstance(val, str):
        return QColor(val)
    return QColor(*val)


def _hex(section: str, key: str, default: str) -> str:
    """Load a hex color string from visual_config.json."""
    return get_color(section, key, default)


def _tuple(section: str, key: str, default: list) -> tuple:
    """Load a color tuple from visual_config.json."""
    val = get_color(section, key, default)
    return tuple(val)


# ═══════════════════════════════════════════════════════════════════
# THEME / SURFACE COLORS (hex strings for CSS/plots)
# ═══════════════════════════════════════════════════════════════════
THEME_BASE = _hex("theme", "base", "#1e1e2e")
THEME_SURFACE = _hex("theme", "surface", "#181825")
THEME_OVERLAY = _hex("theme", "overlay", "#313244")
THEME_SELECTION = _hex("theme", "selection", "#45475a")
THEME_TEXT = _hex("theme", "text", "#cdd6f4")
THEME_SUBTEXT = _hex("theme", "subtext", "#888")


# ═══════════════════════════════════════════════════════════════════
# COLUMN BACKGROUND COLORS (QColor for ColumnConfig.color)
# ═══════════════════════════════════════════════════════════════════
COL_EXPIRY = _qcolor("columns", "expiry", [100, 90, 30])
COL_THEORETICAL = _qcolor("columns", "theoretical", [40, 40, 50])
COL_COMPUTED = _qcolor("columns", "computed", [45, 45, 55])
COL_GREEK = _qcolor("columns", "greek", [30, 50, 70])
COL_SENSITIVITY = _qcolor("columns", "sensitivity", [30, 50, 70, 120])
COL_IV_FIT = _qcolor("columns", "iv_fit", [60, 35, 90, 100])
COL_IV_FAIR = _qcolor("columns", "iv_fair", [60, 35, 90, 120])
COL_SWIMMING = _qcolor("columns", "swimming", [30, 40, 55])
COL_CASH_DELTA = _qcolor("columns", "cash_delta", [0, 90, 90])
COL_FIT_QUALITY = _qcolor("columns", "fit_quality", [45, 45, 55])


# ═══════════════════════════════════════════════════════════════════
# CELL STATE COLORS (QColor for runtime cell coloring)
# ═══════════════════════════════════════════════════════════════════
CELL_ATM_ROW = _qcolor("cells", "atm_row", [200, 160, 40])
CELL_PENDING = _qcolor("cells", "pending", [120, 110, 40])
CELL_TRADE_ON = _qcolor("cells", "trade_on", [30, 100, 30])
CELL_TRADE_OFF = _qcolor("cells", "trade_off", [120, 40, 50])
CELL_MODE_DIME = _qcolor("cells", "mode_dime", [120, 75, 30])
CELL_MODE_JOIN = _qcolor("cells", "mode_join", [40, 55, 100])
CELL_MODE_BASE = _qcolor("cells", "mode_base", [50, 50, 60])
CELL_DIME_QTY = _qcolor("cells", "dime_qty", [80, 80, 50])
CELL_SEPARATOR = _qcolor("cells", "separator", [60, 60, 60])
CELL_SIM_BUTTON = _qcolor("cells", "sim_button", [40, 70, 90])
CELL_BULK_ROW = _qcolor("cells", "bulk_row", [100, 70, 30])
CELL_TYPING = _qcolor("cells", "typing", [255, 255, 150])


# ═══════════════════════════════════════════════════════════════════
# CONDITIONAL / SIGNAL COLORS (option window highlights)
# ═══════════════════════════════════════════════════════════════════
SIGNAL_HIGHLIGHT = _qcolor("signals", "highlight", [0, 120, 0])
SIGNAL_POSITION_LONG = _qcolor("signals", "position_long", [0, 100, 0])
SIGNAL_POSITION_SHORT = _qcolor("signals", "position_short", [120, 30, 30])


# ═══════════════════════════════════════════════════════════════════
# TEXT COLORS (for TextColor enum in field_types.py)
# ═══════════════════════════════════════════════════════════════════
TEXT_DARK_GREEN = _qcolor("text", "dark_green", [0, 180, 0])
TEXT_DARK_RED = _qcolor("text", "dark_red", [200, 60, 60])
TEXT_ORANGE = _qcolor("text", "orange", [255, 165, 0])
TEXT_LIGHT_BLUE = _qcolor("text", "light_blue", [100, 160, 200])
TEXT_DARK_BLUE = _qcolor("text", "dark_blue", [120, 140, 230])


# ═══════════════════════════════════════════════════════════════════
# STATUS / INDICATOR COLORS (hex strings for CSS)
# ═══════════════════════════════════════════════════════════════════
STATUS_QUOTER_ON = _hex("status", "quoter_on", "#2d6b2d")
STATUS_QUOTER_OFF = _hex("status", "quoter_off", "#8b2d3a")
STATUS_MODE_NORMAL = _hex("status", "mode_normal", "#4CAF50")
STATUS_MODE_INCREMENT = _hex("status", "mode_increment", "#FF9800")


# ═══════════════════════════════════════════════════════════════════
# SPINBOX / WIDGET CSS COLORS (hex strings)
# ═══════════════════════════════════════════════════════════════════
SPINBOX_BULK_BG = _hex("spinbox", "bulk_bg", "#3d3520")
SPINBOX_BULK_BORDER = _hex("spinbox", "bulk_border", "#8b6914")
SPINBOX_INCREMENT_BORDER = _hex("spinbox", "increment_border", "#FF9800")
SPINBOX_INCREMENT_FOCUS = _hex("spinbox", "increment_focus", "#F57C00")


# ═══════════════════════════════════════════════════════════════════
# PLOT COLORS (hex strings and tuples for pyqtgraph)
# ═══════════════════════════════════════════════════════════════════
PLOT_BACKGROUND = THEME_SURFACE
PLOT_FOREGROUND = THEME_TEXT
PLOT_GRID = _hex("plot", "grid", "#585b70")
PLOT_GRID_ALPHA = 0.5
PLOT_TOOLTIP_FILL = _tuple("plot", "tooltip_fill", [49, 50, 68, 220])
PLOT_RETREAT_LABEL = _hex("plot", "retreat_label", "#CBA6F7")   # soft lavender
PLOT_RETREAT_BAR = _hex("plot", "retreat_bar", "#CBA6F7")       # matching lavender
PLOT_LEGEND_BRUSH = _tuple("plot", "legend_brush", [49, 50, 68, 180])

# Series colors — named for semantic role, not raw hue
PLOT_BID_ASK = _hex("plot", "bid_ask", "#F38BA8")       # soft red (Catppuccin red)
PLOT_FITTED = _hex("plot", "fitted", "#89B4FA")          # soft blue (Catppuccin blue)
PLOT_FAIR = _hex("plot", "fair", "#A6E3A1")              # soft green (Catppuccin green)
PLOT_ANNUALIZED = _hex("plot", "annualized", "#89B4FA")  # soft blue
PLOT_ACTUAL = _hex("plot", "actual", "#F38BA8")          # soft red
