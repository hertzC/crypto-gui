"""
ParameterTableWidget: CopyableTableWidget subclass with parameter window-specific keyboard interactions
Supports multi-cell selection and batch value updates similar to OptionTableWidget
"""

from PyQt6.QtWidgets import QTableWidgetItem
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtCore import Qt, pyqtSignal

from widgets.copyable_table_widget import CopyableTableWidget


class ParameterTableWidget(CopyableTableWidget):
    """
    Table widget for the Parameter Window with specific keyboard interactions:
    - Value columns: Type digits to input value, Enter to apply to all selected cells
    - Supports multi-cell selection via Shift+Arrow keys or Ctrl+Click
    - Escape clears input buffer
    """

    # Signal emitted when a parameter value is changed
    # Arguments: (row_index, col_index, new_value)
    value_changed = pyqtSignal(int, int, str)

    def __init__(self, parent=None, **kwargs):
        super().__init__(parent=parent, **kwargs)
        # Input buffer for direct value entry
        self.input_buffer = ""
        # Column indices that are editable (value columns, not expiry)
        self.editable_columns = set()

    def set_editable_columns(self, columns: set):
        """Set which column indices are editable for batch updates."""
        self.editable_columns = columns

    def keyPressEvent(self, event: QKeyEvent):
        """Handle keyboard interactions for parameter value editing."""
        current_row = self.currentRow()
        current_col = self.currentColumn()

        if current_row < 0 or current_col < 0:
            super().keyPressEvent(event)
            return

        # Check if current column is editable
        if current_col not in self.editable_columns:
            super().keyPressEvent(event)
            return

        item = self.item(current_row, current_col)
        if not item:
            super().keyPressEvent(event)
            return

        # Get all selected editable cells
        selected_indexes = self.selectedIndexes()
        editable_cells = [(idx.row(), idx.column()) for idx in selected_indexes
                         if idx.column() in self.editable_columns]

        # Handle Escape - Clear input buffer
        if event.key() == Qt.Key.Key_Escape:
            if self.input_buffer:
                print(f"Parameter input cancelled: {self.input_buffer}")
                self.input_buffer = ""
                return
            super().keyPressEvent(event)
            return

        # Handle Backspace - Remove last character from buffer
        if event.key() == Qt.Key.Key_Backspace:
            if self.input_buffer:
                self.input_buffer = self.input_buffer[:-1]
                print(f"Parameter input buffer: {self.input_buffer}")
                return
            super().keyPressEvent(event)
            return

        # Handle Enter - Apply buffered value to all selected editable cells
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if self.input_buffer:
                try:
                    # Validate it's a number
                    float(self.input_buffer)
                    new_val = self.input_buffer

                    target_cells = editable_cells if len(editable_cells) > 1 else [(current_row, current_col)]
                    print(f"Parameter batch set: {len(target_cells)} cells to {new_val}")

                    for row, col in target_cells:
                        cell_item = self.item(row, col)
                        if cell_item:
                            # Emit signal for each cell update
                            self.value_changed.emit(row, col, new_val)

                    # Clear buffer
                    self.input_buffer = ""
                except ValueError:
                    print(f"Invalid parameter input: {self.input_buffer}")
                    self.input_buffer = ""
                return

            # No buffer - single cell direct editing
            if len(editable_cells) <= 1:
                if not (item.flags() & Qt.ItemFlag.ItemIsEditable):
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                    self.editItem(item)
            return

        # Handle digit, decimal point, and minus sign input - accumulate for batch update
        key_text = event.text()
        if key_text and (key_text.isdigit() or key_text == '.' or (key_text == '-' and not self.input_buffer)):
            # Accumulate if multiple cells selected OR buffer already started
            if len(editable_cells) > 1 or self.input_buffer:
                self.input_buffer += key_text
                print(f"Parameter input buffer: {self.input_buffer}")
                return
            # Single cell - let default editing handle it
            else:
                if not (item.flags() & Qt.ItemFlag.ItemIsEditable):
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                super().keyPressEvent(event)
                return

        # Default behavior for other keys
        super().keyPressEvent(event)
