# Dark theme stylesheet (Catppuccin Mocha palette)
# Colors loaded from visual_config.json via palette.py

from config.fonts import FONT_FAMILY_CSS
from config.palette import (
    THEME_BASE, THEME_SURFACE, THEME_OVERLAY, THEME_SELECTION, THEME_TEXT,
)

DARK_THEME = f"""
QWidget {{
    background-color: {THEME_BASE};
    color: {THEME_TEXT};
    font-family: {FONT_FAMILY_CSS};
}}
QTableWidget {{
    background-color: {THEME_SURFACE};
    alternate-background-color: {THEME_BASE};
    gridline-color: {THEME_OVERLAY};
}}
QTableWidget::item:selected {{
    background-color: {THEME_SELECTION};
}}
QHeaderView::section {{
    background-color: {THEME_OVERLAY};
    color: {THEME_TEXT};
    border: 1px solid {THEME_SELECTION};
    padding: 2px;
}}
QMenuBar {{
    background-color: {THEME_SURFACE};
    color: {THEME_TEXT};
}}
QMenuBar::item:selected {{
    background-color: {THEME_SELECTION};
}}
QMenu {{
    background-color: {THEME_BASE};
    color: {THEME_TEXT};
    border: 1px solid {THEME_SELECTION};
}}
QMenu::item:selected {{
    background-color: {THEME_SELECTION};
}}
QPushButton {{
    background-color: {THEME_OVERLAY};
    color: {THEME_TEXT};
    border: 1px solid {THEME_SELECTION};
    padding: 4px 8px;
}}
QPushButton:hover {{
    background-color: {THEME_SELECTION};
}}
QCheckBox {{
    color: {THEME_TEXT};
}}
QLabel {{
    color: {THEME_TEXT};
}}
QComboBox {{
    background-color: {THEME_OVERLAY};
    color: {THEME_TEXT};
    border: 1px solid {THEME_SELECTION};
}}
QComboBox QAbstractItemView {{
    background-color: {THEME_BASE};
    color: {THEME_TEXT};
    selection-background-color: {THEME_SELECTION};
}}
QSpinBox, QDoubleSpinBox {{
    background-color: {THEME_OVERLAY};
    color: {THEME_TEXT};
    border: 1px solid {THEME_SELECTION};
}}
QScrollBar:vertical {{
    background-color: {THEME_SURFACE};
    width: 12px;
}}
QScrollBar::handle:vertical {{
    background-color: {THEME_SELECTION};
    border-radius: 4px;
    min-height: 20px;
}}
QScrollBar:horizontal {{
    background-color: {THEME_SURFACE};
    height: 12px;
}}
QScrollBar::handle:horizontal {{
    background-color: {THEME_SELECTION};
    border-radius: 4px;
    min-width: 20px;
}}
QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0px;
    width: 0px;
}}
QToolTip {{
    background-color: {THEME_OVERLAY};
    color: {THEME_TEXT};
    border: 1px solid {THEME_SELECTION};
}}
QListView {{
    background-color: {THEME_BASE};
    color: {THEME_TEXT};
}}
QListView::item:selected {{
    background-color: {THEME_SELECTION};
}}
"""
