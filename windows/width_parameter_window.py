"""
Width Parameter Window
Displays and edits width parameters (per expiry).
Split from the combined ParameterWindow.
"""

import logging
import re
from typing import Any

from PyQt6.QtWidgets import QVBoxLayout, QLabel, QTableWidgetItem
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QColor

from widgets.parameter_table_widget import ParameterTableWidget
from widgets.base_table_window import BaseTableWindow
from widgets.render_throttler import RenderThrottler
from config.parameter_window_config import (
    WIDTH_COLUMNS, WIDTH_PARAM_PATTERNS, WIDTH_COLUMN_CONFIG, FIELD_TYPES
)
from config.gui_config_manager import get_window_position
from config.fonts import FONT_SIZE_TABLE_LARGE, FONT_SIZE_HINT

_logger = logging.getLogger(__name__)

EDIT_DEFAULT_TEXT = ""


class WidthParameterWindow(BaseTableWindow):
    parameter_changed_signal = pyqtSignal(str)

    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("width_parameter")
        super().__init__(window_title_name="Width Parameters", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        self._render_throttler = RenderThrottler(interval=1.0)
        self.width_data: dict = {}

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(2, 2, 2, 2)
        self.main_layout.setSpacing(2)

        label = QLabel("Width Parameters (per Expiry):")
        label.setWordWrap(True)
        self.main_layout.addWidget(label)
        hint = QLabel("Click cells to select, type value, Enter to apply")
        hint.setStyleSheet(f"color: #888; font-size: {FONT_SIZE_HINT}pt;")
        self.main_layout.addWidget(hint)

        self.table_widget = self.create_table_widget()
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.set_editable_columns(set(range(1, len(WIDTH_COLUMN_CONFIG))))
        self.table_widget.value_changed.connect(self.handle_width_value_changed)
        self.main_layout.addWidget(self.table_widget)

    def create_table_widget(self) -> ParameterTableWidget:
        return ParameterTableWidget(
            column_config=WIDTH_COLUMN_CONFIG,
            font_size=FONT_SIZE_TABLE_LARGE,
            field_types=FIELD_TYPES
        )

    def get_cell_value(self, col_config, data_obj, **context) -> Any:
        return context.get('value')

    def get_cell_color(self, col_config, value, data_obj, **context) -> QColor | None:
        return None

    def get_table_widget(self) -> ParameterTableWidget:
        return self.table_widget

    # ─── Parsing and table helpers ────────────────────────────────

    def _parse_expiry_param(self, param_name: str) -> tuple[str | None, str | None]:
        param_lower = param_name.lower()
        for col, pattern in WIDTH_PARAM_PATTERNS.items():
            if param_lower.startswith(pattern.lower() + '_'):
                match = re.search(r'(\d{8})$', param_name)
                if match:
                    return match.group(1), col
        return None, None

    def parse_width_param(self, param_name: str) -> tuple[str | None, str | None]:
        return self._parse_expiry_param(param_name)

    def update_width_table(self) -> None:
        expiries = sorted(self.width_data.keys())
        self.table_widget.setRowCount(len(expiries))
        expiry_col_config = WIDTH_COLUMN_CONFIG[0]
        for row, expiry in enumerate(expiries):
            expiry_item = self.table_widget.create_styled_item(
                str(expiry), expiry_col_config.field_type, decimals=expiry_col_config.decimals or 0)
            expiry_item.setFlags(expiry_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            if expiry_col_config.color is not None:
                expiry_item.setBackground(expiry_col_config.color)
            self.table_widget.setItem(row, 0, expiry_item)
            for col_idx, col in enumerate(WIDTH_COLUMNS):
                value = self.width_data.get(expiry, {}).get(col, EDIT_DEFAULT_TEXT)
                value_col_index = 1 + col_idx
                col_config = WIDTH_COLUMN_CONFIG[value_col_index]
                col_decimals = col_config.decimals or 0
                if value != EDIT_DEFAULT_TEXT:
                    try:
                        value_item = self.table_widget.create_styled_item(float(value), col_config.field_type, decimals=col_decimals)
                    except (ValueError, TypeError):
                        value_item = QTableWidgetItem(str(value))
                else:
                    value_item = QTableWidgetItem(EDIT_DEFAULT_TEXT)
                value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col_config.color is not None:
                    value_item.setBackground(col_config.color)
                self.table_widget.setItem(row, value_col_index, value_item)

    def update_width_cell(self, expiry: str, col: str, value: str) -> None:
        expiries = sorted(self.width_data.keys())
        if expiry not in expiries:
            return
        row = expiries.index(expiry)
        if col not in WIDTH_COLUMNS:
            return
        col_idx = WIDTH_COLUMNS.index(col)
        value_col_index = 1 + col_idx
        col_config = WIDTH_COLUMN_CONFIG[value_col_index]
        col_decimals = col_config.decimals or 0
        value_item = self.table_widget.item(row, value_col_index)
        if value_item:
            try:
                formatted = self.table_widget.format_cell_value(float(value), col_config.field_type, decimals=col_decimals)
            except (ValueError, TypeError):
                formatted = str(value)
            value_item.setText(formatted)
        else:
            try:
                value_item = self.table_widget.create_styled_item(float(value), col_config.field_type, decimals=col_decimals)
            except (ValueError, TypeError):
                value_item = QTableWidgetItem(str(value))
            value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table_widget.setItem(row, value_col_index, value_item)

    def handle_width_value_changed(self, row: int, col: int, new_value: str) -> None:
        expiries = sorted(self.width_data.keys())
        if row >= len(expiries):
            return
        expiry = expiries[row]
        col_idx = col - 1
        if col_idx < 0 or col_idx >= len(WIDTH_COLUMNS):
            return
        col_name = WIDTH_COLUMNS[col_idx]
        pattern = WIDTH_PARAM_PATTERNS.get(col_name, col_name)
        param_name = f"{pattern}_{expiry}"
        message = f"param$set${param_name}${new_value}"
        _logger.info("Width update: %s", message)
        self.parameter_changed_signal.emit(message)

    def update_param(self, param_name: str, param_value: str, full_rebuild: bool = False) -> bool:
        """Try to handle a param update. Returns True if handled."""
        expiry, col = self.parse_width_param(param_name)
        if expiry and col:
            if expiry not in self.width_data:
                self.width_data[expiry] = {}
            self.width_data[expiry][col] = param_value
            if not full_rebuild:
                self.update_width_cell(expiry, col, param_value)
            return True
        return False

    def rebuild(self) -> None:
        self.update_width_table()
