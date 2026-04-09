"""
ParameterTableWidget: CopyableTableWidget subclass with parameter window-specific keyboard interactions
Supports multi-cell selection and batch value updates similar to OptionTableWidget
"""

from PyQt6.QtWidgets import QTableWidgetItem
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtCore import Qt, pyqtSignal

from widgets.copyable_table_widget import CopyableTableWidget
from config.palette import CELL_TYPING


class ParameterTableWidget(CopyableTableWidget):
    """
    Table widget for the Parameter Window with specific keyboard interactions:
    - Value columns: Select cells, type value, press Enter to apply to all selected cells
    - Supports multi-cell selection via Shift+Arrow keys or Ctrl+Click
    - Escape clears input buffer and restores original value
    """

    # Signal emitted when a parameter value is changed
    # Arguments: (row_index, col_index, new_value)
    value_changed = pyqtSignal(int, int, str)

    def __init__(self, parent=None, **kwargs):
        super().__init__(parent=parent, **kwargs)
        # Use MultiSelection so a plain left-click toggles a cell into the
        # selection without requiring Shift or Ctrl. Lets traders pick
        # several scattered cells and apply one value to all of them.
        from PyQt6.QtWidgets import QTableWidget
        self.setSelectionMode(QTableWidget.SelectionMode.MultiSelection)
        # Input buffer for direct value entry
        self.input_buffer = ""
        # Column indices that are editable (value columns, not expiry)
        self.editable_columns = set()
        # Original cell text before typing started (for restore on Escape)
        self._original_text = ""
        # Original cell background before typing started
        self._original_bg = None

    def set_editable_columns(self, columns: set):
        """Set which column indices are editable for batch updates."""
        self.editable_columns = columns

    def mousePressEvent(self, event):
        """Start a fresh selection on each new mouse press unless the user
        is explicitly extending it with Ctrl (toggle) or Shift (range).

        With MultiSelection mode, Qt would otherwise *add* the new
        click/drag to whatever was already selected — so a trader who
        drag-selected one block of cells, applied a value, then started
        another drag elsewhere, would end up with both blocks selected
        and accidentally re-update the old ones.
        """
        from PyQt6.QtCore import Qt
        modifiers = event.modifiers()
        if not (modifiers & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)):
            self.clearSelection()
        super().mousePressEvent(event)

    def _format_value_for_column(self, value: float, col_idx: int) -> str:
        """Format a numeric value using the target column's field_type and
        decimal config, falling back to ``str(value)`` if no config exists.
        """
        if col_idx < 0 or col_idx >= len(self.column_config):
            return str(value)
        col_config = self.column_config[col_idx]
        field_type = getattr(col_config, "field_type", None)
        decimals = getattr(col_config, "decimals", None) or 0
        if field_type is None:
            return str(value)
        return self.format_cell_value(value, field_type, decimals=decimals)

    def _save_original(self, item):
        """Save original cell state before typing starts."""
        self._original_text = item.text()
        self._original_bg = item.background()

    def _restore_original(self, item):
        """Restore cell to original state (on Escape)."""
        item.setText(self._original_text)
        if self._original_bg is not None:
            item.setBackground(self._original_bg)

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

        # Handle Escape - Clear input buffer and restore original value
        if event.key() == Qt.Key.Key_Escape:
            if self.input_buffer:
                self._restore_original(item)
                self.input_buffer = ""
                return
            super().keyPressEvent(event)
            return

        # Handle Backspace - Remove last character from buffer
        if event.key() == Qt.Key.Key_Backspace:
            if self.input_buffer:
                self.input_buffer = self.input_buffer[:-1]
                if self.input_buffer:
                    item.setText(self.input_buffer)
                else:
                    # Buffer empty, restore original
                    self._restore_original(item)
                return
            super().keyPressEvent(event)
            return

        # Handle Enter - Apply buffered value to all selected editable cells
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if self.input_buffer:
                try:
                    # Validate it's a number
                    float_val = float(self.input_buffer)
                    new_val = self.input_buffer

                    target_cells = editable_cells if len(editable_cells) > 1 else [(current_row, current_col)]
                    print(f"Parameter batch set: {len(target_cells)} cells to {new_val}")

                    for row, col in target_cells:
                        cell_item = self.item(row, col)
                        if cell_item:
                            # Re-format using the column's own field_type
                            # and decimals so the displayed value matches
                            # the rest of the column instead of the raw
                            # input string ("2.1" vs "2.10").
                            display_text = self._format_value_for_column(float_val, col)
                            cell_item.setText(display_text)
                            # Restore background color
                            if self._original_bg is not None:
                                cell_item.setBackground(self._original_bg)
                            self.value_changed.emit(row, col, new_val)

                    # Clear buffer and selection. Without clearing the
                    # selection, the next batch edit would unintentionally
                    # re-update these cells alongside the newly clicked ones.
                    self.input_buffer = ""
                    self.clearSelection()
                except ValueError:
                    print(f"Invalid parameter input: {self.input_buffer}")
                    self._restore_original(item)
                    self.input_buffer = ""
                return
            return

        # Handle digit, decimal point, and minus sign input
        key_text = event.text()
        if key_text and (key_text.isdigit() or key_text == '.' or (key_text == '-' and not self.input_buffer)):
            # Save original on first keystroke
            if not self.input_buffer:
                self._save_original(item)

            self.input_buffer += key_text
            # Show typed value in the current cell with yellow background
            item.setText(self.input_buffer)
            item.setBackground(CELL_TYPING)
            return

        # Default behavior for other keys (arrows, shift+arrow for selection, etc.)
        super().keyPressEvent(event)
