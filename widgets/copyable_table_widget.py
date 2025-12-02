"""
CopyableTableWidget: QTableWidget subclass with copy/paste functionality
"""

from PyQt6.QtWidgets import QTableWidget, QPushButton, QApplication, QHeaderView
from PyQt6.QtGui import QKeySequence, QShortcut, QFont


class CopyableTableWidget(QTableWidget):
    """
    QTableWidget with built-in copy/paste functionality using Ctrl+C and Ctrl+V.
    Supports automatic column width and tooltip configuration.
    """
    
    def __init__(self, columns: list, parent=None, row_size=20, font_type:str ="Arial", font_size: int=8, 
                 background_color: str="white", column_config: list=None, field_types_getter=None):
        """
        Args:
            columns: List of column names
            parent: Parent widget
            row_size: Default row height
            font_type: Font for the table
            background_color: Background color
            column_config: Optional column configuration list (name, field_type, ..., tooltip)
            field_types_getter: Optional function to get (width, decimals, type) from field_type
        """
        super().__init__(parent)
        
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
        if column_config and field_types_getter:
            self._configure_columns(column_config, field_types_getter)
    
    def _configure_columns(self, column_config, field_types_getter):
        """Set column widths and tooltips based on configuration."""
        from PyQt6.QtWidgets import QTableWidgetItem
        
        for i, col_config in enumerate(column_config):
            field_type = col_config[1]
            # Get tooltip from the last element if it exists
            tooltip = col_config[-1] if len(col_config) > 2 and isinstance(col_config[-1], str) else ""
            
            # Get width from field type
            width, _, _ = field_types_getter(field_type)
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
