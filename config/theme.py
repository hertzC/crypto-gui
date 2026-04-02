# Dark theme stylesheet (Catppuccin Mocha palette)
# Colors loaded from visual_config.json via palette.py

from config.palette import (
    THEME_BASE, THEME_SURFACE, THEME_OVERLAY, THEME_SELECTION, THEME_TEXT,
)

# ── Additional Catppuccin Mocha palette values for gradients/accents ──
_MANTLE = "#181825"
_CRUST = "#11111b"
_SURFACE0 = "#313244"
_SURFACE1 = "#45475a"
_SURFACE2 = "#585b70"
_OVERLAY0 = "#6c7086"
_OVERLAY1 = "#7f849c"
_SUBTEXT0 = "#a6adc8"
_SUBTEXT1 = "#bac2de"
_LAVENDER = "#b4befe"
_BLUE = "#89b4fa"
_RED = "#f38ba8"

DARK_THEME = f"""

/* ═══════════════════════════════════════════════════════════════════
   BASE WIDGET
   ═══════════════════════════════════════════════════════════════════ */

QWidget {{
    background-color: {THEME_BASE};
    color: {THEME_TEXT};
}}


/* ═══════════════════════════════════════════════════════════════════
   TABLE WIDGETS — polished data grid
   ═══════════════════════════════════════════════════════════════════ */

QTableWidget, QTableView {{
    background-color: {THEME_SURFACE};
    alternate-background-color: {_SURFACE0};
    gridline-color: {_SURFACE1};
    border: 1px solid {_SURFACE0};
    selection-background-color: {THEME_SELECTION};
    selection-color: {THEME_TEXT};
}}

QTableWidget::item:selected, QTableView::item:selected {{
    background-color: {THEME_SELECTION};
}}

QHeaderView {{
    background-color: transparent;
    border: none;
}}

QHeaderView::section {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 {_SURFACE1}, stop:1 {_SURFACE0}
    );
    color: {_SUBTEXT1};
    border: none;
    border-right: 1px solid {_CRUST};
    border-bottom: 1px solid {_CRUST};
    padding: 3px 6px;
    font-weight: bold;
    font-size: 11px;
}}

QHeaderView::section:hover {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 {_SURFACE2}, stop:1 {_SURFACE1}
    );
    color: {THEME_TEXT};
}}


/* ═══════════════════════════════════════════════════════════════════
   MENU BAR & MENUS
   ═══════════════════════════════════════════════════════════════════ */

QMenuBar {{
    background-color: {_CRUST};
    color: {_SUBTEXT1};
    border-bottom: 1px solid {_SURFACE0};
    padding: 1px 0px;
}}

QMenuBar::item {{
    background-color: transparent;
    padding: 4px 10px;
    border-radius: 3px;
    margin: 1px 1px;
}}

QMenuBar::item:selected {{
    background-color: {_SURFACE1};
    color: {THEME_TEXT};
}}

QMenu {{
    background-color: {_MANTLE};
    color: {THEME_TEXT};
    border: 1px solid {_SURFACE1};
    border-radius: 4px;
    padding: 4px 0px;
}}

QMenu::item {{
    padding: 5px 28px 5px 20px;
    border-radius: 2px;
    margin: 1px 4px;
}}

QMenu::item:selected {{
    background-color: {_SURFACE1};
    color: {THEME_TEXT};
}}

QMenu::separator {{
    height: 1px;
    background-color: {_SURFACE0};
    margin: 4px 8px;
}}


/* ═══════════════════════════════════════════════════════════════════
   BUTTONS
   ═══════════════════════════════════════════════════════════════════ */

QPushButton {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 {_SURFACE1}, stop:1 {_SURFACE0}
    );
    color: {THEME_TEXT};
    border: 1px solid {_SURFACE2};
    padding: 4px 14px;
    border-radius: 4px;
    min-height: 18px;
}}

QPushButton:hover {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 {_SURFACE2}, stop:1 {_SURFACE1}
    );
    border: 1px solid {_OVERLAY0};
}}

QPushButton:pressed {{
    background-color: {_CRUST};
    border: 1px solid {_LAVENDER};
}}

QPushButton:disabled {{
    background-color: {_MANTLE};
    color: {_OVERLAY0};
    border: 1px solid {_SURFACE0};
}}

QPushButton:checked {{
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #394060, stop:1 #2e3450
    );
    border: 1px solid {_LAVENDER};
    color: {_LAVENDER};
}}


/* ═══════════════════════════════════════════════════════════════════
   COMBOBOX
   ═══════════════════════════════════════════════════════════════════ */

QComboBox {{
    background-color: {_SURFACE1};
    color: {THEME_TEXT};
    border: 1px solid {_OVERLAY0};
    border-radius: 4px;
    padding: 3px 8px;
    min-height: 18px;
}}

QComboBox:hover {{
    border: 1px solid {_LAVENDER};
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid {_OVERLAY0};
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
    background-color: {_SURFACE2};
}}

QComboBox QAbstractItemView {{
    background-color: {_MANTLE};
    color: {THEME_TEXT};
    selection-background-color: {_SURFACE1};
    border: 1px solid {_SURFACE1};
    border-radius: 4px;
    padding: 2px;
    outline: none;
}}

QComboBox QAbstractItemView::item {{
    padding: 4px 8px;
    min-height: 20px;
}}

QComboBox QAbstractItemView::item:hover {{
    background-color: {_SURFACE0};
}}

QComboBox::down-arrow {{
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {_SUBTEXT1};
}}


/* ═══════════════════════════════════════════════════════════════════
   SPINBOXES
   ═══════════════════════════════════════════════════════════════════ */

QSpinBox, QDoubleSpinBox {{
    background-color: {_SURFACE1};
    color: {THEME_TEXT};
    border: 1px solid {_OVERLAY0};
    border-radius: 3px;
    padding: 2px 4px;
    selection-background-color: {THEME_SELECTION};
}}

QSpinBox:hover, QDoubleSpinBox:hover {{
    border: 1px solid {_LAVENDER};
}}

QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {_LAVENDER};
}}

QSpinBox::up-button, QDoubleSpinBox::up-button {{
    background-color: {_SURFACE2};
    border-left: 1px solid {_OVERLAY0};
    border-bottom: 1px solid {_SURFACE2};
    border-top-right-radius: 3px;
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 16px;
}}

QSpinBox::down-button, QDoubleSpinBox::down-button {{
    background-color: {_SURFACE2};
    border-left: 1px solid {_OVERLAY0};
    border-bottom-right-radius: 3px;
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 16px;
}}

QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid {_SUBTEXT1};
}}

QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {_SUBTEXT1};
}}

QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: {_OVERLAY0};
}}


/* ═══════════════════════════════════════════════════════════════════
   SCROLLBARS — slim, modern
   ═══════════════════════════════════════════════════════════════════ */

QScrollBar:vertical {{
    background-color: {_MANTLE};
    width: 10px;
    border: none;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background-color: {_SURFACE2};
    border-radius: 5px;
    min-height: 24px;
    margin: 2px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {_OVERLAY0};
}}

QScrollBar:horizontal {{
    background-color: {_MANTLE};
    height: 10px;
    border: none;
    border-radius: 5px;
}}

QScrollBar::handle:horizontal {{
    background-color: {_SURFACE2};
    border-radius: 5px;
    min-width: 24px;
    margin: 2px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {_OVERLAY0};
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0px;
    width: 0px;
    background: none;
    border: none;
}}

QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
}}


/* ═══════════════════════════════════════════════════════════════════
   LABELS, CHECKBOXES, LINE EDITS
   ═══════════════════════════════════════════════════════════════════ */

QLabel {{
    color: {THEME_TEXT};
    background-color: transparent;
}}

QCheckBox {{
    color: {THEME_TEXT};
    spacing: 6px;
}}

QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {_SURFACE2};
    border-radius: 3px;
    background-color: {_SURFACE0};
}}

QCheckBox::indicator:hover {{
    border: 1px solid {_OVERLAY0};
}}

QCheckBox::indicator:checked {{
    background-color: {_LAVENDER};
    border: 1px solid {_LAVENDER};
}}

QLineEdit {{
    background-color: {_SURFACE0};
    color: {THEME_TEXT};
    border: 1px solid {_SURFACE2};
    border-radius: 4px;
    padding: 3px 6px;
    selection-background-color: {THEME_SELECTION};
}}

QLineEdit:hover {{
    border: 1px solid {_OVERLAY0};
}}

QLineEdit:focus {{
    border: 1px solid {_LAVENDER};
}}


/* ═══════════════════════════════════════════════════════════════════
   TOOLTIPS
   ═══════════════════════════════════════════════════════════════════ */

QToolTip {{
    background-color: {_SURFACE0};
    color: {THEME_TEXT};
    border: 1px solid {_SURFACE2};
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 11px;
}}


/* ═══════════════════════════════════════════════════════════════════
   LISTS
   ═══════════════════════════════════════════════════════════════════ */

QListView, QListWidget {{
    background-color: {_MANTLE};
    color: {THEME_TEXT};
    border: 1px solid {_SURFACE0};
    border-radius: 3px;
    outline: none;
}}

QListView::item, QListWidget::item {{
    padding: 3px 6px;
    border-radius: 2px;
    margin: 1px 2px;
}}

QListView::item:selected, QListWidget::item:selected {{
    background-color: {_SURFACE1};
    color: {THEME_TEXT};
}}

QListView::item:hover, QListWidget::item:hover {{
    background-color: {_SURFACE0};
}}


/* ═══════════════════════════════════════════════════════════════════
   SPLITTER
   ═══════════════════════════════════════════════════════════════════ */

QSplitter::handle {{
    background-color: {_CRUST};
}}

QSplitter::handle:hover {{
    background-color: {_SURFACE2};
}}

QSplitter::handle:horizontal {{
    width: 3px;
}}

QSplitter::handle:vertical {{
    height: 3px;
}}


/* ═══════════════════════════════════════════════════════════════════
   SLIDER
   ═══════════════════════════════════════════════════════════════════ */

QSlider::groove:horizontal {{
    border: none;
    height: 4px;
    background-color: {_SURFACE1};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background-color: {_LAVENDER};
    border: none;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}

QSlider::handle:horizontal:hover {{
    background-color: {_BLUE};
}}

QSlider::sub-page:horizontal {{
    background-color: {_LAVENDER};
    border-radius: 2px;
}}


/* ═══════════════════════════════════════════════════════════════════
   DIALOG
   ═══════════════════════════════════════════════════════════════════ */

QDialog {{
    background-color: {THEME_BASE};
    border: 1px solid {_SURFACE1};
}}

"""
