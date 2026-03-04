"""
CopyableTableWidget: QTableWidget subclass with copy/paste functionality and formatting
"""

from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QPushButton, QApplication, QHeaderView, QDialog
from PyQt6.QtGui import QKeySequence, QShortcut, QFont, QBrush
from PyQt6.QtCore import Qt

from widgets.field_types import ValueType, FontStyle, TextColor, DEFAULT_FIELD_TYPES
from widgets.column_visibility_dialog import ColumnVisibilityDialog


class CopyableTableWidget(QTableWidget):
    """
    QTableWidget with built-in copy/paste functionality using Ctrl+C and Ctrl+V.
    Supports automatic column width, tooltip configuration, and cell value formatting.
    """
    
    def __init__(self, column_config: list, parent=None, row_size=20, font_type: str = "Arial", font_size: int = 8, header_font_size: int = 8,
                 background_color: str = "white", field_types: dict|None = None, usd_price_decimals: int|None = None):
        """
        Args:
            columns: List of column names
            parent: Parent widget
            row_size: Default row height
            font_type: Font for the table
            background_color: Background color
            column_config: Optional column configuration list (name, field_type, ..., tooltip)
            field_types: Optional dict mapping field_type -> (width, decimals, value_type).
                         Merged with DEFAULT_FIELD_TYPES (window-specific types override defaults).
            usd_price_decimals: Optional decimal places for prices in USD mode.
        """
        super().__init__(parent)
        # Support both ColumnConfig dataclass and legacy tuple format
        columns = [col.name if hasattr(col, 'name') else col[0] for col in column_config]
        
        # Price display mode: True = USD, False = BTC (uses field_type decimals)
        self.is_usd_mode = True
        self.usd_price_decimals = usd_price_decimals
        
        # Merge default field types with window-specific ones
        self.field_types = {**DEFAULT_FIELD_TYPES, **(field_types or {})}
        
        # Setup copy/paste shortcuts
        copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self)
        copy_shortcut.activated.connect(self.copy_selection)
        paste_shortcut = QShortcut(QKeySequence.StandardKey.Paste, self)
        paste_shortcut.activated.connect(self.paste_selection)
        
        # Column visibility dialog shortcut (Ctrl+H)
        column_visibility_shortcut = QShortcut(QKeySequence("Ctrl+H"), self)
        column_visibility_shortcut.activated.connect(self.show_column_visibility_dialog)
        
        # set the horizontal columns
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)
        if header_font_size is not None:
            self.horizontalHeader().setFont(QFont(font_type, header_font_size))
        
        self.horizontalHeader().setSectionsMovable(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        # set the vertical rows
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(row_size)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        self.setFont(QFont(font_type, font_size))
        self.setStyleSheet(f"background-color: {background_color};")

        # Enable multi-cell selection (keyboard Shift+Arrow for range)
        self.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectItems)

        # Configure column widths and tooltips if configuration is provided
        if column_config:
            self._configure_columns(column_config)
    
    def get_field_type_info(self, field_type):
        """Get (width, decimals, value_type, style, text_color) for a field type.
        
        Returns:
            Tuple of (width, decimals, value_type, style, text_color)
            text_color can be None, a TextColor enum, Qt.GlobalColor, or QColor
        """
        info = self.field_types.get(field_type, (70, 2, ValueType.FLOAT, FontStyle.NONE, None))
        # Handle backward compatibility with older tuple formats
        if len(info) == 3:
            return (*info, FontStyle.NONE, None)
        elif len(info) == 4:
            return (*info, None)
        return info
    
    def set_price_mode(self, is_usd: bool):
        """Set price display mode: True = USD (1 d.p.), False = BTC (field_type decimals)."""
        self.is_usd_mode = is_usd
    
    def format_cell_value(self, value, field_type):
        """
        Format a cell value based on the field type configuration.
        
        Args:
            value: The value to format
            field_type: Key into field_types dict
        
        Returns:
            Formatted string representation of the value
        """
        width, decimal_places, value_type, style, text_color = self.get_field_type_info(field_type)
        
        # For price types in USD mode, use configured decimal places
        if self.is_usd_mode and self.usd_price_decimals is not None and field_type in ('price', 'price_empty', 'adjustment'):
            decimal_places = self.usd_price_decimals
        
        # Check for empty zero
        if (style & FontStyle.EMPTY_ZERO) and value == 0:
            return ""
        
        if value_type == ValueType.STRING:
            return str(value)
        elif value_type == ValueType.PERCENTAGE:
            return f"{value * 100:.{decimal_places}f}%"
        elif value_type == ValueType.FLOAT_EMPTY:
            # Legacy support for FLOAT_EMPTY value type
            return f"{value:,.{decimal_places}f}" if value != 0 else ""
        else:
            # Float formatting with optional thousands separator
            if style & FontStyle.THOUSANDS:
                return f"{value:,.{decimal_places}f}"
            else:
                return f"{value:.{decimal_places}f}"
    
    def _apply_style(self, item: QTableWidgetItem, value, field_type, reset: bool = False):
        """Apply font and foreground color styling to a table item.

        Args:
            item: The table item to style
            value: The cell value (used for RED_NEGATIVE check)
            field_type: Key into field_types dict
            reset: If True, reset styles that don't apply (needed for item reuse)
        """
        _, _, _, style, text_color = self.get_field_type_info(field_type)

        font = item.font()
        font.setBold(bool(style & FontStyle.BOLD))
        font.setItalic(bool(style & FontStyle.ITALIC))
        item.setFont(font)

        if (style & FontStyle.RED_NEGATIVE) and isinstance(value, (int, float)) and value < 0:
            item.setForeground(Qt.GlobalColor.red)
        elif text_color is not None:
            if isinstance(text_color, TextColor):
                if text_color.value is not None:
                    item.setForeground(text_color.value)
                elif reset:
                    item.setForeground(QBrush())
            else:
                item.setForeground(text_color)
        elif reset:
            item.setForeground(QBrush())

    def create_styled_item(self, value, field_type):
        """Create a QTableWidgetItem with proper formatting and styling based on field type."""
        item = QTableWidgetItem(self.format_cell_value(value, field_type))
        self._apply_style(item, value, field_type)
        return item

    def update_styled_item(self, item: QTableWidgetItem, value, field_type):
        """Update an existing QTableWidgetItem with formatted text and styles."""
        item.setText(self.format_cell_value(value, field_type))
        self._apply_style(item, value, field_type, reset=True)
    
    def _configure_columns(self, column_config):
        """Set column widths and tooltips based on configuration."""
        for i, col_config in enumerate(column_config):
            # Support both ColumnConfig dataclass and legacy tuple format
            if hasattr(col_config, 'field_type'):
                # ColumnConfig dataclass
                field_type = col_config.field_type
                tooltip = col_config.tooltip if hasattr(col_config, 'tooltip') else ""
            else:
                # Legacy tuple format
                field_type = col_config[1]
                # Get tooltip from the last element if it exists
                tooltip = col_config[-1] if len(col_config) > 2 and isinstance(col_config[-1], str) else ""
            
            # Get width from field type
            width, *_ = self.get_field_type_info(field_type)
            self.setColumnWidth(i, width)
            
            # Set tooltip for the header item
            if tooltip and not tooltip.startswith("m"):  # Skip if it looks like a field name
                header_item = self.horizontalHeaderItem(i)
                if header_item is None:
                    header_item = QTableWidgetItem(col_config[0])
                    self.setHorizontalHeaderItem(i, header_item)
                header_item.setToolTip(tooltip) 
    
    def copy_selection(self):
        """
        Copy selected cells to clipboard in tab-delimited format.
        Copies raw data without thousand separators.
        """
        selection = self.selectedRanges()
        if not selection:
            return
        
        # Get the selected range (use first range if multiple selections)
        selected_range = selection[0]
        rows = range(selected_range.topRow(), selected_range.bottomRow() + 1)
        cols = range(selected_range.leftColumn(), selected_range.rightColumn() + 1)
        
        # Build tab-delimited text
        copied_data = []
        for row in rows:
            row_data = []
            for col in cols:
                item = self.item(row, col)
                if item:
                    # Remove thousand separators (commas) for raw data
                    raw_text = item.text().replace(",", "")
                    row_data.append(raw_text)
                else:
                    # Check if it's a cell widget (button)
                    widget = self.cellWidget(row, col)
                    if widget and isinstance(widget, QPushButton):
                        row_data.append(widget.text())
                    else:
                        row_data.append("")
            copied_data.append("\t".join(row_data))
        
        clipboard_text = "\n".join(copied_data)
        QApplication.clipboard().setText(clipboard_text)
        print(f"Copied {len(rows)} rows x {len(cols)} columns to clipboard")
    
    def paste_selection(self):
        """
        Paste clipboard data into selected cells.
        Note: This only updates the table widget display, not the underlying data.
        """
        clipboard_text = QApplication.clipboard().text()
        if not clipboard_text:
            return
        
        # Get current selection starting point
        selection = self.selectedRanges()
        if not selection:
            return
        
        start_row = selection[0].topRow()
        start_col = selection[0].leftColumn()
        
        # Parse clipboard data (tab-delimited, newline-separated)
        rows = clipboard_text.split("\n")
        for row_idx, row_text in enumerate(rows):
            if not row_text:  # Skip empty lines
                continue
            cols = row_text.split("\t")
            for col_idx, cell_text in enumerate(cols):
                target_row = start_row + row_idx
                target_col = start_col + col_idx
                
                # Check bounds
                if target_row >= self.rowCount():
                    break
                if target_col >= self.columnCount():
                    continue
                
                # Only paste into regular cells, not buttons
                item = self.item(target_row, target_col)
                if item:
                    item.setText(cell_text)
        
        print(f"Pasted data starting at row {start_row}, col {start_col}")

    def show_column_visibility_dialog(self):
        """
        Show dialog to select which columns to display.
        Triggered by Ctrl+H hotkey.
        """
        # Build column data: (index, name, is_visible)
        column_data = []
        for col_idx in range(self.columnCount()):
            header_item = self.horizontalHeaderItem(col_idx)
            col_name = header_item.text() if header_item else f"Column {col_idx}"
            is_visible = not self.isColumnHidden(col_idx)
            column_data.append((col_idx, col_name, is_visible))
        
        # Show dialog
        dialog = ColumnVisibilityDialog(column_data, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Apply selected states
            for col_idx, is_visible in dialog.get_selected_states().items():
                self.setColumnHidden(col_idx, not is_visible)
