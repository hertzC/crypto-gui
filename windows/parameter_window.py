import logging
import time
from typing import Any

from PyQt6.QtWidgets import QVBoxLayout, QLabel, QHBoxLayout, QTableWidgetItem, QHeaderView, QScrollArea, QWidget
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QColor

from widgets.parameter_table_widget import ParameterTableWidget
from widgets.base_table_window import BaseTableWindow
from widgets.render_throttler import RenderThrottler

_logger = logging.getLogger(__name__)
from config.parameter_window_config import (
    VOL_RETREAT_COLUMNS,
    VOL_RETREAT_PARAM_PATTERNS,
    OTHER_RETREAT_PARAMS,
    OTHER_RETREAT_COLUMN_CONFIG,
    VOL_RETREAT_COLUMN_CONFIG,
    WIDTH_COLUMNS,
    WIDTH_PARAM_PATTERNS,
    WIDTH_COLUMN_CONFIG,
    FIELD_TYPES
)
from config.window_layout_config import get_window_position
from config.fonts import FONT_SIZE_TABLE_LARGE, FONT_SIZE_HINT

EDIT_DEFAULT_TEXT = ""


class ParameterWindow(BaseTableWindow):
    # Class-level signal definition (must be at class level for PyQt6)
    parameter_changed_signal = pyqtSignal(str)

    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("parameter")
        super().__init__(window_title_name="Parameters", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        # Initialize instance-level data storage (avoid mutable class-level defaults)
        self._render_throttler = RenderThrottler(interval=1.0)
        self.params_layout = {}
        self.width_data = {}  # {expiry: {col: value}}
        self.expiry_list = []
        self.vol_retreat_data = {}  # {expiry: {col: value}}

        self.parameter_layout = QVBoxLayout(self)

        # Vol Retreat Multiplier Table (per expiry)
        vol_retreat_label = QLabel("Risk Reference Size for each parameter (per Expiry).  Larger size => smaller risk adjustment")
        vol_retreat_label.setWordWrap(True)
        self.parameter_layout.addWidget(vol_retreat_label)
        vol_retreat_hint = QLabel("Select cells with Shift+Click, type value, press Enter to apply")
        vol_retreat_hint.setStyleSheet(f"color: #888; font-size: {FONT_SIZE_HINT}pt;")
        self.parameter_layout.addWidget(vol_retreat_hint)

        # Create column headers from config - using ParameterTableWidget for multi-cell editing
        self.table_widget = self.create_table_widget()
        # Hide vertical header since we have an Expiry column
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.setMaximumHeight(300)
        # Set editable columns (all except Expiry at index 0)
        self.table_widget.set_editable_columns(set(range(1, len(VOL_RETREAT_COLUMN_CONFIG))))
        # Connect value changed signal
        self.table_widget.value_changed.connect(self.handle_vol_retreat_value_changed)
        self.parameter_layout.addWidget(self.table_widget)

        # Other Retreat Multipliers (roll, delta) - same table format
        other_retreat_label = QLabel("Other Retreat Multipliers:")
        self.parameter_layout.addWidget(other_retreat_label)

        self.other_retreat_table = ParameterTableWidget(
            column_config=OTHER_RETREAT_COLUMN_CONFIG,
            font_size=FONT_SIZE_TABLE_LARGE,
            field_types=FIELD_TYPES
        )
        self.other_retreat_table.verticalHeader().setVisible(False)
        self.other_retreat_table.setMaximumHeight(100)
        # Column 1 (Value) is editable
        self.other_retreat_table.set_editable_columns({1})
        self.other_retreat_table.value_changed.connect(self.handle_other_retreat_value_changed)
        # Populate rows for each param
        self.other_retreat_table.setRowCount(len(OTHER_RETREAT_PARAMS))
        for row, param in enumerate(OTHER_RETREAT_PARAMS):
            name_item = QTableWidgetItem(param)
            name_item.setFlags(name_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.other_retreat_table.setItem(row, 0, name_item)
            value_item = QTableWidgetItem(EDIT_DEFAULT_TEXT)
            value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.other_retreat_table.setItem(row, 1, value_item)
        self.parameter_layout.addWidget(self.other_retreat_table)

        # Separator
        separator = QLabel("─" * 50)
        self.parameter_layout.addWidget(separator)

        # Width Parameters table (per expiry, like vol retreat)
        width_params_label = QLabel("Width Parameters (per Expiry):")
        width_params_label.setWordWrap(True)
        self.parameter_layout.addWidget(width_params_label)
        width_hint = QLabel("Select cells with Shift+Click, type value, press Enter to apply")
        width_hint.setStyleSheet(f"color: #888; font-size: {FONT_SIZE_HINT}pt;")
        self.parameter_layout.addWidget(width_hint)

        self.width_table = ParameterTableWidget(
            column_config=WIDTH_COLUMN_CONFIG,
            font_size=FONT_SIZE_TABLE_LARGE,
            field_types=FIELD_TYPES
        )
        self.width_table.verticalHeader().setVisible(False)
        self.width_table.setMaximumHeight(300)
        # Set editable columns (all except Expiry at index 0)
        self.width_table.set_editable_columns(set(range(1, len(WIDTH_COLUMN_CONFIG))))
        # Connect value changed signal
        self.width_table.value_changed.connect(self.handle_width_value_changed)
        self.parameter_layout.addWidget(self.width_table)

    # === BaseTableWindow abstract method implementations ===
    
    def create_table_widget(self) -> ParameterTableWidget:
        return ParameterTableWidget(
            column_config=VOL_RETREAT_COLUMN_CONFIG,
            font_size=FONT_SIZE_TABLE_LARGE,
            field_types=FIELD_TYPES
        )
    
    def get_cell_value(self, col_config: tuple, data_obj, **context) -> Any:
        """Get the value for a parameter cell."""
        return context.get('value')
    
    def get_cell_color(self, col_config: tuple, value, data_obj, **context) -> QColor | None:
        """Parameter cells use default colors."""
        return None
    
    def create_cell_item(self, value, col_config: tuple, color: QColor | None, **context) -> QTableWidgetItem:
        """Create a styled table item for parameter values."""
        field_type = context.get('field_type', 'string')
        editable = context.get('editable', False)
        
        if value is not None and value != "":
            try:
                decimals = col_config.decimals or 0 if hasattr(col_config, 'decimals') else 0
                item = self.table_widget.create_styled_item(float(value) if field_type != 'expiry' else value, field_type, decimals=decimals)
            except (ValueError, TypeError):
                item = QTableWidgetItem(str(value))
        else:
            item = QTableWidgetItem(EDIT_DEFAULT_TEXT)
        
        if not editable:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        
        if color is not None:
            item.setBackground(color)
        
        return item
    
    def get_table_widget(self) -> ParameterTableWidget:
        """Return the vol retreat table widget."""
        return self.table_widget
    
    def parse_vol_retreat_param(self, param_name):
        """Parse vol retreat param name to extract expiry and column type
        Expected formats:
            vega_per_vol_{expiry}              -> col: vol
            slope_risk_per_point_{expiry}      -> col: slope
            call_curve_risk_per_point_{expiry} -> col: call_curve
            put_curve_risk_per_point_{expiry}  -> col: put_curve
        Returns (expiry, col_type) or (None, None)
        """
        import re
        
        param_lower = param_name.lower()
        
        # Check each column's pattern
        for col, pattern in VOL_RETREAT_PARAM_PATTERNS.items():
            # Match pattern: {pattern}_{expiry} where expiry is 8 digits
            if param_lower.startswith(pattern.lower() + '_'):
                # Extract expiry date (8 digits at the end)
                match = re.search(r'(\d{8})$', param_name)
                if match:
                    return match.group(1), col
        
        return None, None
    
    def parse_other_retreat_param(self, param_name):
        """Parse other retreat param name to extract type (roll/delta)
        Expected format: {param}_risk_per_{param}_point
        e.g., roll_risk_per_roll_point, delta_risk_per_delta_point
        """
        param_lower = param_name.lower()
        for param in OTHER_RETREAT_PARAMS:
            # Match pattern: {param}_risk_per_{param}_point (without expiry date)
            if param_lower == f"{param}_risk_per_{param}_point":
                return param
        return None

    def update_table_widget(self):
        """Update the vol retreat multiplier table"""
        expiries = sorted(self.vol_retreat_data.keys())
        self.table_widget.setRowCount(len(expiries))

        # Get expiry column config using named access
        expiry_col_config = VOL_RETREAT_COLUMN_CONFIG[0]
        expiry_field_type = expiry_col_config.field_type
        expiry_color = expiry_col_config.color

        for row, expiry in enumerate(expiries):
            # Expiry column (first column, index 0)
            expiry_item = self.table_widget.create_styled_item(str(expiry), expiry_field_type, decimals=expiry_col_config.decimals or 0)
            expiry_item.setFlags(expiry_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            if expiry_color is not None:
                expiry_item.setBackground(expiry_color)
            self.table_widget.setItem(row, 0, expiry_item)

            for col_idx, col in enumerate(VOL_RETREAT_COLUMNS):
                value = self.vol_retreat_data.get(expiry, {}).get(col, EDIT_DEFAULT_TEXT)

                # Get the field_type and color from column config using named access
                # Value columns are at positions: 1, 2, 3... (1 + col_idx) - no more edit columns
                value_col_index = 1 + col_idx
                col_config = VOL_RETREAT_COLUMN_CONFIG[value_col_index]
                field_type = col_config.field_type
                color = col_config.color
                col_decimals = col_config.decimals or 0

                # Value cell - now editable via multi-cell selection
                if value != EDIT_DEFAULT_TEXT:
                    try:
                        value_item = self.table_widget.create_styled_item(float(value), field_type, decimals=col_decimals)
                    except (ValueError, TypeError):
                        value_item = QTableWidgetItem(str(value))
                else:
                    value_item = QTableWidgetItem(EDIT_DEFAULT_TEXT)
                # Keep cells non-editable by default - ParameterTableWidget enables editing via keyboard
                value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if color is not None:
                    value_item.setBackground(color)
                self.table_widget.setItem(row, value_col_index, value_item)
    
    def update_vol_retreat_cell(self, expiry, col, value):
        """Update only a specific value cell in the vol retreat table"""
        expiries = sorted(self.vol_retreat_data.keys())
        if expiry not in expiries:
            return
        row = expiries.index(expiry)
        if col not in VOL_RETREAT_COLUMNS:
            return
        col_idx = VOL_RETREAT_COLUMNS.index(col)

        # Get the field_type from column config using named access
        # Value columns are at positions: 1, 2, 3... (1 + col_idx) - no more edit columns
        value_col_index = 1 + col_idx
        col_config = VOL_RETREAT_COLUMN_CONFIG[value_col_index]
        field_type = col_config.field_type

        # Update the value cell
        col_decimals = col_config.decimals or 0
        value_item = self.table_widget.item(row, value_col_index)
        if value_item:
            # Format the value using format_cell_value
            try:
                formatted = self.table_widget.format_cell_value(float(value), field_type, decimals=col_decimals)
            except (ValueError, TypeError):
                formatted = str(value)
            value_item.setText(formatted)
        else:
            # Create new styled item if it doesn't exist
            try:
                value_item = self.table_widget.create_styled_item(float(value), field_type, decimals=col_decimals)
            except (ValueError, TypeError):
                value_item = QTableWidgetItem(str(value))
            value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table_widget.setItem(row, value_col_index, value_item)

    def handle_vol_retreat_value_changed(self, row: int, col: int, new_value: str):
        """Handle value change from multi-cell selection in vol retreat table"""
        expiries = sorted(self.vol_retreat_data.keys())
        if row >= len(expiries):
            return

        expiry = expiries[row]
        # Column index maps to VOL_RETREAT_COLUMNS: col 1 -> index 0, col 2 -> index 1, etc.
        col_idx = col - 1
        if col_idx < 0 or col_idx >= len(VOL_RETREAT_COLUMNS):
            return

        col_name = VOL_RETREAT_COLUMNS[col_idx]
        # Construct param name using the pattern mapping
        pattern = VOL_RETREAT_PARAM_PATTERNS.get(col_name, col_name)
        param_name = f"{pattern}_{expiry}"
        message = f"param$set${param_name}${new_value}"
        _logger.info("Vol retreat update: %s", message)
        self.parameter_changed_signal.emit(message)

    def handle_other_retreat_value_changed(self, row: int, col: int, new_value: str):
        """Handle value change from the other retreat table (roll/delta)"""
        if row >= len(OTHER_RETREAT_PARAMS):
            return
        param_type = OTHER_RETREAT_PARAMS[row]
        param_name = f"{param_type}_risk_per_{param_type}_point"
        message = f"param$set${param_name}${new_value}"
        _logger.info("Other retreat update: %s", message)
        self.parameter_changed_signal.emit(message)

    def parse_width_param(self, param_name):
        """Parse width param name to extract expiry and column type
        Expected formats:
            base_inst_width_mult_{expiry}      -> col: base_inst_width_mult
            cost_width_{expiry}                -> col: cost_width
            delta_width_multiplier_{expiry}    -> col: delta_width_multiplier
            max_width_{expiry}                 -> col: max_width
        Returns (expiry, col_type) or (None, None)
        """
        import re
        
        param_lower = param_name.lower()
        
        # Check each column's pattern
        for col, pattern in WIDTH_PARAM_PATTERNS.items():
            # Match pattern: {pattern}_{expiry} where expiry is 8 digits
            if param_lower.startswith(pattern.lower() + '_'):
                # Extract expiry date (8 digits at the end)
                match = re.search(r'(\d{8})$', param_name)
                if match:
                    return match.group(1), col
        
        return None, None

    def update_width_table(self):
        """Update the width parameters table (per expiry)"""
        expiries = sorted(self.width_data.keys())
        self.width_table.setRowCount(len(expiries))

        # Get expiry column config using named access
        expiry_col_config = WIDTH_COLUMN_CONFIG[0]
        expiry_field_type = expiry_col_config.field_type
        expiry_color = expiry_col_config.color

        for row, expiry in enumerate(expiries):
            # Expiry column (first column, index 0)
            expiry_item = self.width_table.create_styled_item(str(expiry), expiry_field_type, decimals=expiry_col_config.decimals or 0)
            expiry_item.setFlags(expiry_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            if expiry_color is not None:
                expiry_item.setBackground(expiry_color)
            self.width_table.setItem(row, 0, expiry_item)

            for col_idx, col in enumerate(WIDTH_COLUMNS):
                value = self.width_data.get(expiry, {}).get(col, EDIT_DEFAULT_TEXT)

                # Value columns are at positions: 1, 2, 3... (1 + col_idx) - no more edit columns
                value_col_index = 1 + col_idx
                col_config = WIDTH_COLUMN_CONFIG[value_col_index]
                field_type = col_config.field_type
                color = col_config.color
                col_decimals = col_config.decimals or 0

                # Value cell - now editable via multi-cell selection
                if value != EDIT_DEFAULT_TEXT:
                    try:
                        value_item = self.width_table.create_styled_item(float(value), field_type, decimals=col_decimals)
                    except (ValueError, TypeError):
                        value_item = QTableWidgetItem(str(value))
                else:
                    value_item = QTableWidgetItem(EDIT_DEFAULT_TEXT)
                # Keep cells non-editable by default - ParameterTableWidget enables editing via keyboard
                value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if color is not None:
                    value_item.setBackground(color)
                self.width_table.setItem(row, value_col_index, value_item)

    def update_width_cell(self, expiry, col, value):
        """Update only a specific value cell in the width table"""
        expiries = sorted(self.width_data.keys())
        if expiry not in expiries:
            return
        row = expiries.index(expiry)
        if col not in WIDTH_COLUMNS:
            return
        col_idx = WIDTH_COLUMNS.index(col)

        # Get the field_type from column config using named access
        # Value columns are at positions: 1, 2, 3... (1 + col_idx) - no more edit columns
        value_col_index = 1 + col_idx
        col_config = WIDTH_COLUMN_CONFIG[value_col_index]
        field_type = col_config.field_type

        # Update the value cell
        col_decimals = col_config.decimals or 0
        value_item = self.width_table.item(row, value_col_index)
        if value_item:
            try:
                formatted = self.width_table.format_cell_value(float(value), field_type, decimals=col_decimals)
            except (ValueError, TypeError):
                formatted = str(value)
            value_item.setText(formatted)
        else:
            try:
                value_item = self.width_table.create_styled_item(float(value), field_type, decimals=col_decimals)
            except (ValueError, TypeError):
                value_item = QTableWidgetItem(str(value))
            value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.width_table.setItem(row, value_col_index, value_item)

    def handle_width_value_changed(self, row: int, col: int, new_value: str):
        """Handle value change from multi-cell selection in width table"""
        expiries = sorted(self.width_data.keys())
        if row >= len(expiries):
            return

        expiry = expiries[row]
        # Column index maps to WIDTH_COLUMNS: col 1 -> index 0, col 2 -> index 1, etc.
        col_idx = col - 1
        if col_idx < 0 or col_idx >= len(WIDTH_COLUMNS):
            return

        col_name = WIDTH_COLUMNS[col_idx]
        # Construct param name using the pattern mapping
        pattern = WIDTH_PARAM_PATTERNS.get(col_name, col_name)
        param_name = f"{pattern}_{expiry}"
        message = f"param$set${param_name}${new_value}"
        _logger.info("Width update: %s", message)
        self.parameter_changed_signal.emit(message)

    def update_param_list(self, param_list_count, param_list_data):
        _logger.info("Updating param list: %d", param_list_count)
        params = {}
        for i in range(param_list_count):
            entry = param_list_data[i].mData.split(b'\x00', 1)[0].decode('utf-8')
            _logger.debug("Entry: %s", entry)
            split_entry = entry.split('$', 1)
            if len(split_entry) == 2:
                param_name, param_value = split_entry
                _logger.debug("Split entry: %s, %s", param_name, param_value)
                params[param_name] = param_value
        self.repaint_all(params, full_rebuild=True)

    def update_param_update(self, param_update):
        param_name = param_update.mParamName.split(b'\x00', 1)[0].decode('utf-8')
        param_value = param_update.mValue.split(b'\x00', 1)[0].decode('utf-8')
        
        _logger.debug("update_param_update: param_name=%s, param_value=%s", param_name, param_value)
        
        # Use repaint_all with a single param dict for consistent handling
        self.repaint_all({param_name: param_value}, full_rebuild=False)

    def handle_parameter_update(self, param_name, edit):
        new_value = edit.text()
        message = f"param$set${param_name}${new_value}"
        self.parameter_changed_signal.emit(message)

    def repaint_all(self, params, full_rebuild=False):
        if not full_rebuild and not self._render_throttler.should_render():
            return

        for param_name, param_value in params.items():
            # Check if it's a vol retreat param (per expiry)
            expiry, col = self.parse_vol_retreat_param(param_name)
            if expiry and col:
                if expiry not in self.vol_retreat_data:
                    self.vol_retreat_data[expiry] = {}
                self.vol_retreat_data[expiry][col] = param_value
                # If not a full rebuild, update just the cell
                if not full_rebuild:
                    self.update_vol_retreat_cell(expiry, col, param_value)
                continue
            
            # Check if it's other retreat param (roll/delta)
            retreat_type = self.parse_other_retreat_param(param_name)
            if retreat_type and retreat_type in OTHER_RETREAT_PARAMS:
                _logger.debug("Updating other retreat param: %s = %s", retreat_type, param_value)
                row = OTHER_RETREAT_PARAMS.index(retreat_type)
                value_item = self.other_retreat_table.item(row, 1)
                if value_item:
                    text = f"{float(param_value):,.2f}"
                    value_item.setText(text)
                continue

            # Check if it's a width param (per expiry)
            width_expiry, width_col = self.parse_width_param(param_name)
            if width_expiry and width_col:
                if width_expiry not in self.width_data:
                    self.width_data[width_expiry] = {}
                self.width_data[width_expiry][width_col] = param_value
                # If not a full rebuild, update just the cell
                if not full_rebuild:
                    self.update_width_cell(width_expiry, width_col, param_value)
                continue

            _logger.debug("Unknown parameter: %s", param_name)
            
        # Update tables after processing all params
        self.update_table_widget()
        self.update_width_table()
            