"""
CopyableTableWidget: QTableWidget subclass with copy/paste functionality and formatting
"""

from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QPushButton, QApplication, QHeaderView, QDialog
from PyQt6.QtGui import QKeySequence, QShortcut, QFont, QKeyEvent
from PyQt6.QtCore import Qt, pyqtSignal

from widgets.field_types import ValueType, FontStyle, TextColor, DEFAULT_FIELD_TYPES
from widgets.column_visiblity_dialog import ColumnVisibilityDialog


class CopyableTableWidget(QTableWidget):
    """
    QTableWidget with built-in copy/paste functionality using Ctrl+C and Ctrl+V.
    Supports automatic column width, tooltip configuration, and cell value formatting.
    """
    
    # Signals for user interactions
    mode_toggled = pyqtSignal(str, int)  # token, new_mode (1=BASE, 2=JOIN, 3=DIME)
    dime_quantity_changed = pyqtSignal(str, float)  # token, new_quantity
    trade_toggled = pyqtSignal(str, bool)  # token, is_tradeable
    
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
        columns = [col[0] for col in column_config]
        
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
    
    def create_styled_item(self, value, field_type):
        """
        Create a QTableWidgetItem with proper formatting and styling based on field type.
        
        Args:
            value: The value to format
            field_type: Key into field_types dict
        
        Returns:
            QTableWidgetItem with formatted text and applied styles
        """
        width, decimal_places, value_type, style, text_color = self.get_field_type_info(field_type)
        
        # Format the text
        text = self.format_cell_value(value, field_type)
        item = QTableWidgetItem(text)
        
        # Apply font styles
        font = item.font()
        if style & FontStyle.BOLD:
            font.setBold(True)
        if style & FontStyle.ITALIC:
            font.setItalic(True)
        if font.bold() or font.italic():
            item.setFont(font)
        
        # Apply text color (RED_NEGATIVE takes precedence if value is negative)
        if (style & FontStyle.RED_NEGATIVE) and isinstance(value, (int, float)) and value < 0:
            item.setForeground(Qt.GlobalColor.red)
        elif text_color is not None:
            # Handle TextColor enum, Qt.GlobalColor, or QColor
            if isinstance(text_color, TextColor):
                if text_color.value is not None:
                    item.setForeground(text_color.value)
            else:
                item.setForeground(text_color)
        
        return item
    
    def _configure_columns(self, column_config):
        """Set column widths and tooltips based on configuration."""
        for i, col_config in enumerate(column_config):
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

    def keyPressEvent(self, event: QKeyEvent):
        """Handle keyboard interactions for editable cells."""
        current_row = self.currentRow()
        current_col = self.currentColumn()
        
        if current_row < 0 or current_col < 0:
            super().keyPressEvent(event)
            return
            
        # Get the column header to determine column type
        header_item = self.horizontalHeaderItem(current_col)
        if not header_item:
            super().keyPressEvent(event)
            return
            
        col_name = header_item.text()
        item = self.item(current_row, current_col)
        
        # Handle Mode column (cycling through BASE, JOIN, DIME)
        if "Mode" in col_name and item:
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                # Cycle through modes: BASE(1) -> JOIN(2) -> DIME(3) -> BASE(1)
                current_mode_text = item.text()
                mode_map = {"BASE": 1, "JOIN": 2, "DIME": 3}
                reverse_map = {1: "BASE", 2: "JOIN", 3: "DIME"}
                
                current_mode = mode_map.get(current_mode_text, 1)
                new_mode = (current_mode % 3) + 1
                new_text = reverse_map[new_mode]
                
                item.setText(new_text)
                
                # Extract token from row data (assuming it's stored in a hidden column or via data)
                token = item.data(Qt.ItemDataRole.UserRole)
                if token:
                    self.mode_toggled.emit(token, new_mode)
                return

        # Handle DimeQ column (increment/decrement)
        elif "DimeQ" in col_name and item:
            if event.key() == Qt.Key.Key_Plus or event.text() == '+':
                try:
                    current_val = float(item.text() or "0")
                    new_val = current_val + 0.1  # Increment by 0.1
                    item.setText(f"{new_val:.1f}")
                    
                    token = item.data(Qt.ItemDataRole.UserRole)
                    if token:
                        self.dime_quantity_changed.emit(token, new_val)
                except ValueError:
                    pass
                return
            elif event.key() == Qt.Key.Key_Minus or event.text() == '-':
                try:
                    current_val = float(item.text() or "0")
                    new_val = max(0.0, current_val - 0.1)  # Decrement by 0.1, min 0
                    item.setText(f"{new_val:.1f}")
                    
                    token = item.data(Qt.ItemDataRole.UserRole)
                    if token:
                        self.dime_quantity_changed.emit(token, new_val)
                except ValueError:
                    pass
                return
            elif event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                # Allow direct editing by making the cell temporarily editable
                if not (item.flags() & Qt.ItemFlag.ItemIsEditable):
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                    self.editItem(item)
                return

        # Handle Trade columns (toggle T/X)
        elif col_name.startswith(("T", "Tc", "Tp")) and item:
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                current_text = item.text()
                new_text = "T" if current_text == "X" else "X"
                is_tradeable = new_text == "T"
                item.setText(new_text)
                
                # Don't set colors directly - let the parent handle proper conditional coloring
                token = item.data(Qt.ItemDataRole.UserRole)
                if token:
                    self.trade_toggled.emit(token, is_tradeable)
                return
        
        # Default behavior for other keys/columns
        super().keyPressEvent(event)
