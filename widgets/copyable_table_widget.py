"""
CopyableTableWidget: QTableWidget subclass with copy/paste functionality and formatting
"""

from PyQt6.QtWidgets import QTableWidget, QPushButton, QApplication, QHeaderView
from PyQt6.QtGui import QKeySequence, QShortcut, QFont


# Default field type definitions: (width, decimal_places, value_type)
DEFAULT_FIELD_TYPES = {
    "string":       (70, 0, 'string'),
    "float":        (70, 2, 'float'),
    "percentage":   (70, 2, 'percentage'),
    "price":        (70, 4, 'float'),
    "price_empty":  (70, 4, 'float_empty'),  # Shows empty string for zero
    "delta":        (50, 2, 'float'),
    "gamma":        (50, 4, 'float'),
    "vega":         (50, 2, 'float'),
    "theta":        (50, 1, 'float'),
    "volatility":   (50, 1, 'percentage'),
    "expiry":       (80, 0, 'string'),
    "position":     (40, 1, 'float_empty'),  # Position: empty for zero
}


class CopyableTableWidget(QTableWidget):
    """
    QTableWidget with built-in copy/paste functionality using Ctrl+C and Ctrl+V.
    Supports automatic column width, tooltip configuration, and cell value formatting.
    """
    
    def __init__(self, columns: list, parent=None, row_size=20, font_type: str = "Arial", font_size: int = 8, 
                 background_color: str = "white", column_config: list = None, field_types: dict = None,
                 usd_price_decimals: int = None):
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
        
        # set the horizontal columns
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)

        # set the vertical rows
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(row_size)

        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        self.setFont(QFont(font_type, font_size))
        self.setStyleSheet(f"background-color: {background_color};")
        
        # Configure column widths and tooltips if configuration is provided
        if column_config:
            self._configure_columns(column_config)
    
    def get_field_type_info(self, field_type):
        """Get (width, decimals, value_type) for a field type."""
        return self.field_types.get(field_type, (70, 2, 'float'))
    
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
        width, decimal_places, value_type = self.get_field_type_info(field_type)
        
        # For price types in USD mode, use configured decimal places
        if self.is_usd_mode and self.usd_price_decimals is not None and field_type in ('price', 'price_empty'):
            decimal_places = self.usd_price_decimals
        
        if value_type == "string":
            return str(value)
        elif value_type == "percentage":
            return f"{value * 100:.{decimal_places}f}%"
        elif value_type == "float_empty":
            # Return empty string for zero values
            if value == 0:
                return ""
            return f"{value:.{decimal_places}f}"
        else:
            # Default float formatting
            return f"{value:.{decimal_places}f}"
    
    def _configure_columns(self, column_config):
        """Set column widths and tooltips based on configuration."""
        from PyQt6.QtWidgets import QTableWidgetItem
        
        for i, col_config in enumerate(column_config):
            field_type = col_config[1]
            # Get tooltip from the last element if it exists
            tooltip = col_config[-1] if len(col_config) > 2 and isinstance(col_config[-1], str) else ""
            
            # Get width from field type
            width, _, _ = self.get_field_type_info(field_type)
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
                    row_data.append(item.text())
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
