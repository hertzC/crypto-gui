"""
OptionTableWidget: CopyableTableWidget subclass with option window-specific keyboard interactions
"""

from PyQt6.QtWidgets import QTableWidgetItem
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtCore import Qt, pyqtSignal

from widgets.copyable_table_widget import CopyableTableWidget

# DimeQ tick size for increment/decrement
DIMEQ_TICK_SIZE = 0.1


class OptionTableWidget(CopyableTableWidget):
    """
    Table widget for the Option Window with specific keyboard interactions:
    - Mode column: B/D/J keys to set Base/Dime/Join directly, Enter to cycle B -> J -> D
    - DimeQ column: +/- to increment/decrement all selected (0.1 per press), type value directly to set all
    - Q-Flag column: Enter/Space to toggle, +/- to enable/disable all selected
    - B/S columns: Enter to trigger buy/sell actions for all selected
    All columns support multi-cell selection via Shift+Arrow keys
    """

    # Signals for option-specific user interactions
    mode_toggled = pyqtSignal(str, int)  # token, new_mode (1=B/BASE, 2=J/JOIN, 3=D/DIME)
    dime_quantity_changed = pyqtSignal(str, float)  # token, new_quantity
    trade_toggled = pyqtSignal(str, bool)  # token, is_tradeable
    trade_action = pyqtSignal(str, bool)  # token, is_buy (True=buy, False=sell)

    # Signal to apply a column preset by key (e.g. "F1", "F2", "F3")
    preset_requested = pyqtSignal(str)

    def __init__(self, parent=None, **kwargs):
        super().__init__(parent=parent, **kwargs)
        self.setAlternatingRowColors(False)
        # Input buffer for direct DimeQ value entry
        self.dimeq_input_buffer = ""

    def _add_preset_menu_items(self, menu) -> None:
        """Add F1/F2/F3 column preset actions to the header context menu."""
        from PyQt6.QtGui import QAction
        from config.option_window import COLUMN_PRESETS
        menu.addSeparator()
        for key in COLUMN_PRESETS:
            label = "Show All" if COLUMN_PRESETS[key] is None else f"Preset {key}"
            action = QAction(f"{key}: {label}", menu)
            action.triggered.connect(lambda _, k=key: self.preset_requested.emit(k))
            menu.addAction(action)

    def keyPressEvent(self, event: QKeyEvent):
        """Handle keyboard interactions for option-specific editable cells."""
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
        
        # Handle Mode column (B=Base, J=Join, D=Dime)
        if "Mode" in col_name and item:
            mode_map = {"B": 1, "J": 2, "D": 3}
            reverse_map = {1: "B", 2: "J", 3: "D"}

            # Get all selected mode cells
            selected_indexes = self.selectedIndexes()
            mode_cells = [(idx.row(), idx.column()) for idx in selected_indexes
                         if self.horizontalHeaderItem(idx.column()) and
                         "Mode" in self.horizontalHeaderItem(idx.column()).text()]

            # Handle direct key shortcuts: B, D, J
            key_text = event.text().upper()
            if key_text in ["B", "D", "J"]:
                new_mode = mode_map[key_text]
                new_text = key_text
                target_cells = mode_cells if len(mode_cells) > 1 else [(current_row, current_col)]

                print(f"Mode set to {new_text} for {len(target_cells)} cells")

                for row, col in target_cells:
                    cell_item = self.item(row, col)
                    if cell_item:
                        cell_item.setText(new_text)
                        token = cell_item.data(Qt.ItemDataRole.UserRole)
                        if token:
                            self.mode_toggled.emit(str(token), new_mode)
                return

            # Handle Enter - Cycle through modes
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                if len(mode_cells) > 1:
                    # Batch mode cycle: cycle all selected Mode cells
                    current_mode_text = item.text()
                    current_mode = mode_map.get(current_mode_text, 1)
                    new_mode = (current_mode % 3) + 1
                    new_text = reverse_map[new_mode]

                    print(f"Batch Mode toggle: {len(mode_cells)} cells to {new_text}")

                    for row, col in mode_cells:
                        cell_item = self.item(row, col)
                        if cell_item:
                            cell_item.setText(new_text)
                            token = cell_item.data(Qt.ItemDataRole.UserRole)
                            if token:
                                self.mode_toggled.emit(str(token), new_mode)
                else:
                    # Single mode cycle
                    current_mode_text = item.text()
                    current_mode = mode_map.get(current_mode_text, 1)
                    new_mode = (current_mode % 3) + 1
                    new_text = reverse_map[new_mode]

                    item.setText(new_text)

                    token = item.data(Qt.ItemDataRole.UserRole)
                    if token:
                        self.mode_toggled.emit(str(token), new_mode)
                return

        # Handle DimeQ column (increment/decrement or direct value input)
        elif "DimeQ" in col_name and item:
            # Get all selected cells in DimeQ columns
            selected_indexes = self.selectedIndexes()
            dimeq_cells = [(idx.row(), idx.column()) for idx in selected_indexes
                          if self.horizontalHeaderItem(idx.column()) and
                          "DimeQ" in self.horizontalHeaderItem(idx.column()).text()]

            # Handle + key - Increment all selected
            if event.key() == Qt.Key.Key_Plus or event.text() == '+':
                target_cells = dimeq_cells if len(dimeq_cells) > 1 else [(current_row, current_col)]

                for row, col in target_cells:
                    cell_item = self.item(row, col)
                    if cell_item:
                        try:
                            current_val = float(cell_item.text() or "0")
                            new_val = current_val + DIMEQ_TICK_SIZE
                            cell_item.setText(f"{new_val:.1f}")

                            token = cell_item.data(Qt.ItemDataRole.UserRole)
                            if token:
                                self.dime_quantity_changed.emit(str(token), new_val)
                        except ValueError:
                            pass
                return

            # Handle - key - Decrement all selected
            elif event.key() == Qt.Key.Key_Minus or event.text() == '-':
                target_cells = dimeq_cells if len(dimeq_cells) > 1 else [(current_row, current_col)]

                for row, col in target_cells:
                    cell_item = self.item(row, col)
                    if cell_item:
                        try:
                            current_val = float(cell_item.text() or "0")
                            new_val = max(0.0, current_val - DIMEQ_TICK_SIZE)
                            cell_item.setText(f"{new_val:.1f}")

                            token = cell_item.data(Qt.ItemDataRole.UserRole)
                            if token:
                                self.dime_quantity_changed.emit(str(token), new_val)
                        except ValueError:
                            pass
                return

            # Handle Escape - Clear input buffer
            elif event.key() == Qt.Key.Key_Escape:
                if self.dimeq_input_buffer:
                    print(f"DimeQ input cancelled: {self.dimeq_input_buffer}")
                    self.dimeq_input_buffer = ""
                    return
                # If no buffer, let default escape handling proceed
                super().keyPressEvent(event)
                return

            # Handle Enter - Apply buffered value or allow direct editing
            elif event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                # If we have accumulated input, apply to all selected cells
                if self.dimeq_input_buffer:
                    try:
                        new_val = float(self.dimeq_input_buffer)
                        target_cells = dimeq_cells if len(dimeq_cells) > 1 else [(current_row, current_col)]

                        print(f"DimeQ batch set: {len(target_cells)} cells to {new_val}")

                        for row, col in target_cells:
                            cell_item = self.item(row, col)
                            if cell_item:
                                cell_item.setText(f"{new_val:.1f}")
                                token = cell_item.data(Qt.ItemDataRole.UserRole)
                                if token:
                                    self.dime_quantity_changed.emit(str(token), new_val)

                        # Clear buffer
                        self.dimeq_input_buffer = ""
                    except ValueError:
                        print(f"Invalid DimeQ input: {self.dimeq_input_buffer}")
                        self.dimeq_input_buffer = ""
                    return

                # No buffer - single cell direct editing
                if len(dimeq_cells) <= 1:
                    if not (item.flags() & Qt.ItemFlag.ItemIsEditable):
                        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                        self.editItem(item)
                return

            # Handle digit and decimal point input - accumulate for multi-cell override
            key_text = event.text()
            if key_text and (key_text.isdigit() or key_text == '.'):
                # Only accumulate if multiple cells selected OR buffer already started
                if len(dimeq_cells) > 1 or self.dimeq_input_buffer:
                    self.dimeq_input_buffer += key_text
                    print(f"DimeQ input buffer: {self.dimeq_input_buffer}")
                    return
                # Single cell - let default editing handle it
                else:
                    if not (item.flags() & Qt.ItemFlag.ItemIsEditable):
                        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                    super().keyPressEvent(event)
                    return

        # Handle Trade/Q-Flag columns (toggle T/X)
        # Column names are like "Qᶜ" or "Qₚ" (Q + unicode subscript)
        elif col_name.startswith("Q") and len(col_name) <= 2 and item:
            # Get all selected cells in Q-Flag columns
            selected_indexes = self.selectedIndexes()
            q_flag_cells = [(idx.row(), idx.column()) for idx in selected_indexes
                           if self.horizontalHeaderItem(idx.column()) and
                           self.horizontalHeaderItem(idx.column()).text().startswith("Q") and
                           len(self.horizontalHeaderItem(idx.column()).text()) <= 2]

            # Handle Enter/Space - Toggle
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter or event.key() == Qt.Key.Key_Space:
                if len(q_flag_cells) > 1:
                    # Batch toggle: toggle all selected Q-Flag cells
                    current_text = item.text()
                    new_text = "T" if current_text == "X" else "X"
                    is_tradeable = new_text == "T"

                    print(f"Batch Q-Flag toggle: {len(q_flag_cells)} cells to {new_text}")

                    for row, col in q_flag_cells:
                        cell_item = self.item(row, col)
                        if cell_item:
                            cell_item.setText(new_text)
                            token = cell_item.data(Qt.ItemDataRole.UserRole)
                            if token:
                                self.trade_toggled.emit(str(token), is_tradeable)
                else:
                    # Single toggle
                    current_text = item.text()
                    new_text = "T" if current_text == "X" else "X"
                    is_tradeable = new_text == "T"
                    item.setText(new_text)

                    token = item.data(Qt.ItemDataRole.UserRole)
                    print(f"Q-Flag toggle: col={col_name}, token={token}, is_tradeable={is_tradeable}")
                    if token:
                        self.trade_toggled.emit(str(token), is_tradeable)
                    else:
                        print(f"WARNING: No token found for Q-Flag column {col_name}")
                return

            # Handle + key - Enable all selected (set to T)
            elif event.key() == Qt.Key.Key_Plus or event.text() == '+':
                target_cells = q_flag_cells if len(q_flag_cells) > 1 else [(current_row, current_col)]
                print(f"Batch Q-Flag enable: {len(target_cells)} cells to T")

                for row, col in target_cells:
                    cell_item = self.item(row, col)
                    if cell_item:
                        cell_item.setText("T")
                        token = cell_item.data(Qt.ItemDataRole.UserRole)
                        if token:
                            self.trade_toggled.emit(str(token), True)
                return

            # Handle - key - Disable all selected (set to X)
            elif event.key() == Qt.Key.Key_Minus or event.text() == '-':
                target_cells = q_flag_cells if len(q_flag_cells) > 1 else [(current_row, current_col)]
                print(f"Batch Q-Flag disable: {len(target_cells)} cells to X")

                for row, col in target_cells:
                    cell_item = self.item(row, col)
                    if cell_item:
                        cell_item.setText("X")
                        token = cell_item.data(Qt.ItemDataRole.UserRole)
                        if token:
                            self.trade_toggled.emit(str(token), False)
                return
        
        # Handle B/S (Buy/Sell) simulation buttons
        # Column names are like "Bᶜ", "Sᶜ", "Bₚ", "Sₚ"
        elif (col_name.startswith("B") or col_name.startswith("S")) and len(col_name) <= 2 and item:
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                # Get all selected cells in B/S columns
                selected_indexes = self.selectedIndexes()
                trade_cells = [(idx.row(), idx.column()) for idx in selected_indexes
                              if self.horizontalHeaderItem(idx.column()) and
                              (self.horizontalHeaderItem(idx.column()).text().startswith("B") or
                               self.horizontalHeaderItem(idx.column()).text().startswith("S")) and
                              len(self.horizontalHeaderItem(idx.column()).text()) <= 2]

                if len(trade_cells) > 1:
                    # Batch trade action
                    print(f"Batch trade action: {len(trade_cells)} cells")

                    for row, col in trade_cells:
                        cell_item = self.item(row, col)
                        if cell_item:
                            cell_col_name = self.horizontalHeaderItem(col).text()
                            is_buy = cell_col_name.startswith("B")
                            token = cell_item.data(Qt.ItemDataRole.UserRole)
                            if token:
                                print(f"Trade action: {'Buy' if is_buy else 'Sell'} for token {token}")
                                self.trade_action.emit(str(token), is_buy)
                else:
                    # Single trade action
                    token = item.data(Qt.ItemDataRole.UserRole)
                    if token:
                        is_buy = col_name.startswith("B")
                        print(f"Trade action: {'Buy' if is_buy else 'Sell'} for token {token}")
                        self.trade_action.emit(str(token), is_buy)
                return
        
        # Default behavior for other keys/columns
        super().keyPressEvent(event)
