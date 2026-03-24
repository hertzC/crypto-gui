# Dark theme stylesheet (Catppuccin Mocha palette)
# Base: #1e1e2e, Surface: #181825, Overlay: #313244, Text: #cdd6f4

from config.fonts import FONT_FAMILY_CSS

DARK_THEME = f"""
QWidget {{
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: {FONT_FAMILY_CSS};
}}
QTableWidget {{
    background-color: #181825;
    alternate-background-color: #1e1e2e;
    gridline-color: #313244;
}}
QTableWidget::item:selected {{
    background-color: #45475a;
}}
QHeaderView::section {{
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    padding: 2px;
}}
QMenuBar {{
    background-color: #181825;
    color: #cdd6f4;
}}
QMenuBar::item:selected {{
    background-color: #45475a;
}}
QMenu {{
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #45475a;
}}
QMenu::item:selected {{
    background-color: #45475a;
}}
QPushButton {{
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    padding: 4px 8px;
}}
QPushButton:hover {{
    background-color: #45475a;
}}
QCheckBox {{
    color: #cdd6f4;
}}
QLabel {{
    color: #cdd6f4;
}}
QComboBox {{
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
}}
QComboBox QAbstractItemView {{
    background-color: #1e1e2e;
    color: #cdd6f4;
    selection-background-color: #45475a;
}}
QSpinBox, QDoubleSpinBox {{
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
}}
QScrollBar:vertical {{
    background-color: #181825;
    width: 12px;
}}
QScrollBar::handle:vertical {{
    background-color: #45475a;
    border-radius: 4px;
    min-height: 20px;
}}
QScrollBar:horizontal {{
    background-color: #181825;
    height: 12px;
}}
QScrollBar::handle:horizontal {{
    background-color: #45475a;
    border-radius: 4px;
    min-width: 20px;
}}
QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0px;
    width: 0px;
}}
QToolTip {{
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
}}
QListView {{
    background-color: #1e1e2e;
    color: #cdd6f4;
}}
QListView::item:selected {{
    background-color: #45475a;
}}
"""
