import logging
import time

from PyQt6.QtWidgets import QVBoxLayout, QTableWidgetItem, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import pyqtSignal, Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut, QColor, QBrush

from widgets.dropdown_selector import MultiSelectComboBox
from widgets.range_slider import RangeSlider
from widgets.option_table_widget import OptionTableWidget
from widgets.base_table_window import BaseTableWindow
from config.option_window import DEFAULT_COLUMN_PRESET, DERIBIT_COIN_QUANTITY_MULTIPLIERS, FIELD_TYPES, COLUMN_CONFIG, DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX, USD_MODE_PRICE_DECIMALS, REFRESH_INTERVAL, CONDITIONAL_COLORS, CALCULATED_FIELDS, COLUMN_PRESETS
from config.palette import (
    CELL_ATM_ROW, CELL_PENDING, CELL_TRADE_ON, CELL_TRADE_OFF,
    CELL_MODE_DIME, CELL_MODE_JOIN, CELL_MODE_BASE, CELL_DIME_QTY,
    CELL_SEPARATOR, CELL_SIM_BUTTON,
)
from config.gui_config_manager import get_window_position
from cpp_structs import InstrumentInfoExpiryUI

_logger = logging.getLogger(__name__)

# Timeout for pending changes (in milliseconds)
PENDING_TIMEOUT_MS = 5000


class OptionTradingWindow(BaseTableWindow):
    # Class-level signal definition (must be at class level for PyQt6)
    tab_change_signal = pyqtSignal(str)
    quoter_state_updated = pyqtSignal(bool)

    def _create_pending_timer(self, token, field):
        """Create a timer that will revert the pending change on timeout."""
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self._handle_pending_timeout(token, field))
        return timer

    def _handle_pending_timeout(self, token, field):
        """Handle timeout - revert to original value."""
        key = (token, field)
        if key in self.pending_changes:
            pending_info = self.pending_changes[key]
            original_value = pending_info['original']
            pending_value = pending_info['pending']
            _logger.warning("Pending change timeout for token %s field %s, reverting to %s", token, field, original_value)

            # Track this timed-out change to see if it arrives later
            self.recently_timed_out[key] = {
                'timestamp': time.time(),
                'pending_value': pending_value
            }

            # Revert in data structures
            if field == 'mQuotingType':
                self._update_quoting_type_in_data(token, original_value, is_pending=False)
            elif field == 'mIsTradeable':
                self._update_tradeable_status_in_data(token, original_value, is_pending=False)

            # Clean up pending state
            del self.pending_changes[key]
            self._render(force=True)

    def _set_pending_change(self, token, field, original_value, pending_value):
        """Register a pending change with timeout."""
        key = (token, field)

        # If there's already a pending change for this token/field, stop the old timer
        if key in self.pending_changes:
            self.pending_changes[key]['timer'].stop()

        # Create new pending entry
        timer = self._create_pending_timer(token, field)
        self.pending_changes[key] = {
            'original': original_value,
            'pending': pending_value,
            'timer': timer,
            'timestamp': time.time(),
            'seen_in_update': False  # Track if token appears in any server update
        }
        timer.start(PENDING_TIMEOUT_MS)

    def _confirm_pending_change(self, token, field, confirmed_value):
        """Server confirmed the change - clear pending state. Returns True if confirmed, False otherwise."""
        key = (token, field)
        if key in self.pending_changes:
            pending_info = self.pending_changes[key]

            if pending_info['pending'] == confirmed_value:
                # Server value matches our pending value - confirm the change
                pending_info['timer'].stop()
                _logger.debug("Server confirmed change for token %s field %s: %s", token, field, confirmed_value)
                del self.pending_changes[key]
                return True
            else:
                # Server hasn't processed the change yet - keep pending
                _logger.debug("Server returned stale value for token %s field %s: expected %s, got %s, keeping pending", token, field, pending_info['pending'], confirmed_value)
                return False
        return True  # No pending change, so accept server value

    def _is_pending(self, token, field):
        """Check if a token/field has a pending change."""
        return (token, field) in self.pending_changes

    def handle_mode_toggled(self, token, new_mode):
        """Handle mode toggle from table interaction."""
        # Convert token to int to ensure consistency with server data
        token = int(token) if isinstance(token, str) else token
        _logger.info("Mode toggled for token %s to mode %s", token, new_mode)

        # Get original value before updating
        original_mode = self._get_quoting_type_for_token(token)

        # Set pending state and emit signal to server
        self._set_pending_change(token, 'mQuotingType', original_mode, new_mode)

        # Convert numeric mode to string for server (server expects "BASE", "JOIN", "DIME")
        mode_map = {1: "BASE", 2: "JOIN", 3: "DIME"}
        mode_string = mode_map.get(new_mode, "BASE")
        signal_message = f"param$set-inst$quoting_type${token}${mode_string}"
        self.tab_change_signal.emit(signal_message)

        # Update the underlying data with pending flag
        self._update_quoting_type_in_data(token, new_mode, is_pending=True)
        self._render(force=True)
    
    def handle_dime_quantity_changed(self, token, new_quantity):
        """Handle dime quantity change from table interaction."""
        _logger.info("Dime quantity changed for token %s to %s", token, new_quantity)
        signal_message = f"param$set-inst$min_dime_quantity${token}${new_quantity}"
        self.tab_change_signal.emit(signal_message)
        
    def handle_trade_toggled(self, token, is_tradeable):
        """Handle trade status toggle from table interaction."""
        # Convert token to int to ensure consistency with server data
        token = int(token) if isinstance(token, str) else token
        _logger.info("Trade status toggled for token %s to %s", token, is_tradeable)

        # Get original value before updating
        original_tradeable = self._get_tradeable_for_token(token)

        # Set pending state and emit signal to server
        self._set_pending_change(token, 'mIsTradeable', original_tradeable, is_tradeable)
        signal_message = f"trade-status${token}${str(is_tradeable).lower()}"
        self.tab_change_signal.emit(signal_message)

        # Update the underlying data with pending flag
        self._update_tradeable_status_in_data(token, is_tradeable, is_pending=True)
        self._render(force=True)

    def handle_trade_action(self, token, is_buy):
        """Handle buy/sell button clicks from table interaction."""
        token = int(token) if isinstance(token, str) else token
        action = 'buy' if is_buy else 'sell'
        signal_message = f"ui$trade${action}${token}"
        self.tab_change_signal.emit(signal_message)

    def handle_item_changed(self, item):
        """Handle direct edits to table items (e.g., DimeQ column)."""
        if not item:
            return

        # Get column header to determine if this is a DimeQ column
        col = item.column()
        header_item = self.table_widget.horizontalHeaderItem(col)
        if not header_item:
            return

        col_name = header_item.text()
        if "DimeQ" in col_name:
            token = item.data(Qt.ItemDataRole.UserRole)
            if token:
                try:
                    new_value = float(item.text())
                    self.handle_dime_quantity_changed(token, new_value)
                except ValueError:
                    # Reset to 0 if invalid input
                    item.setText("0.0")
    
    def _find_option_by_token(self, token, field: str, default=None):
        """Find an option by token and return the specified field value."""
        token_int = int(token) if isinstance(token, str) else token
        for expiry_data in self.data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    return getattr(call_info, field)
                if put_info and put_info.mToken == token_int:
                    return getattr(put_info, field)
        return default

    def _get_quoting_type_for_token(self, token):
        """Get the current quoting type for a token."""
        return self._find_option_by_token(token, 'mQuotingType', default=1)

    def _get_tradeable_for_token(self, token):
        """Get the current tradeable status for a token."""
        return self._find_option_by_token(token, 'mIsTradeable', default=False)

    def _update_tradeable_status_in_data(self, token, is_tradeable, is_pending=False):
        """Update the tradeable status in the underlying data structures."""
        found = False
        # Convert token to int if it's a string (signals pass strings)
        token_int = int(token) if isinstance(token, str) else token
        # Update in both raw data and filtered data
        for expiry_data in self.data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    call_info.mIsTradeable = is_tradeable
                    found = True
                    _logger.debug("Updated call mIsTradeable for %s to %s", token_int, is_tradeable)
                if put_info and put_info.mToken == token_int:
                    put_info.mIsTradeable = is_tradeable
                    found = True
                    _logger.debug("Updated put mIsTradeable for %s to %s", token_int, is_tradeable)
        
        for expiry_data in self.filtered_data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    call_info.mIsTradeable = is_tradeable
                if put_info and put_info.mToken == token_int:
                    put_info.mIsTradeable = is_tradeable
        
        if not found:
            _logger.warning("Token %s not found in data!", token_int)

    def _update_quoting_type_in_data(self, token, new_mode, is_pending=False):
        """Update the quoting type in the underlying data structures."""
        found = False
        # Convert token to int if it's a string (signals pass strings)
        token_int = int(token) if isinstance(token, str) else token
        # Update in both raw data and filtered data
        for expiry_data in self.data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    call_info.mQuotingType = new_mode
                    found = True
                    _logger.debug("Updated call mQuotingType for %s to %s", token_int, new_mode)
                if put_info and put_info.mToken == token_int:
                    put_info.mQuotingType = new_mode
                    found = True
                    _logger.debug("Updated put mQuotingType for %s to %s", token_int, new_mode)
        
        for expiry_data in self.filtered_data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    call_info.mQuotingType = new_mode
                if put_info and put_info.mToken == token_int:
                    put_info.mQuotingType = new_mode
        
        if not found:
            _logger.warning("Token %s not found in data for quoting type update!", token_int)
        
    def handle_trade_button_clicked(self, row, token, buy):
        # This is the method triggered by the Trade Put button
        _logger.info("Trade button clicked in row %d for token %s and buy %s", row, token, buy)
        # Insert any logic you'd like to execute here
        self.tab_change_signal.emit(f"ui$trade${'buy' if buy else 'sell'}${token}")

    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("option_trading")
        super().__init__(window_title_name="Option Windows", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        # Initialize instance-level data storage (avoid mutable class-level defaults)
        self.data = {}  # Raw data from server
        self.filtered_data = {}  # Cached filtered data (by delta range)
        self.atm_strikes = {}  # Cached ATM strikes per expiry
        self.futures_info = {}  # Same-expiry future instrument per expiry
        self.selected_expiry_dates = set()
        self._pending_expiry_selection = None  # Set by _restore_settings, consumed by add_expiry_dropdown
        self.last_render_updated = 0  # Track last render time separately
        self.is_simulation = False
        # Delta filter range (min, max)
        self.delta_min, self.delta_max = DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX
        self.usd_price_mode = True  # DEFAULT to USD mode for prices (normalized)
        self.coin_quantity_mode = True  # DEFAULT to not show coin quantity, otherwise raw quantity
        # Pending changes tracking
        self.pending_changes = {}
        # Track recently timed-out changes
        self.recently_timed_out = {}
        # Track previous tradeable state per token for change logging
        self._prev_tradeable_state = {}
        self._prev_global_trading_on = None

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_layout = QHBoxLayout()
        from config.gui_config_manager import get_font
        dropdown_font_size = get_font("size_dropdown", 9)
        self.expiry_dropdown = MultiSelectComboBox()
        self.expiry_dropdown.setFixedWidth(100)
        self.expiry_dropdown.setStyleSheet(f"font-size: {dropdown_font_size}pt;")
        # Connect to handle selection changes
        self.expiry_dropdown.list_view.itemChanged.connect(self.on_expiry_dropdown_changed)
        self.expiry_layout.addWidget(self.expiry_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)

        self.expiry_layout.addWidget(QLabel("Price Mode:"), alignment=Qt.AlignmentFlag.AlignLeft)
        self.price_mode_button = QPushButton("USD" if self.usd_price_mode else "BTC")
        self.price_mode_button.setFixedWidth(60)
        self.price_mode_button.clicked.connect(self.on_multiplier_changed)
        self.expiry_layout.addWidget(self.price_mode_button, alignment=Qt.AlignmentFlag.AlignLeft)

        self.expiry_layout.addWidget(QLabel("Qty Mode:"), alignment=Qt.AlignmentFlag.AlignLeft)
        self.quantity_mode_button = QPushButton("Coin" if self.coin_quantity_mode else "Raw")
        self.quantity_mode_button.setFixedWidth(60)
        self.quantity_mode_button.clicked.connect(self.on_quantity_mode_changed)
        self.expiry_layout.addWidget(self.quantity_mode_button, alignment=Qt.AlignmentFlag.AlignLeft)

        # Delta filter using RangeSlider widget
        self.delta_range_slider = RangeSlider(
            label_text="Call Δ",
            min_range=0.0,
            max_range=1.0,
            initial_min=self.delta_min,
            initial_max=self.delta_max
        )
        self.delta_range_slider.range_changed.connect(self.on_delta_range_changed)
        self.expiry_layout.addWidget(self.delta_range_slider)

        self.instrument_info_layout.addLayout(self.expiry_layout)

        self.table_widget = self.create_table_widget()
        # Connect table signals for user interactions
        self.table_widget.mode_toggled.connect(self.handle_mode_toggled)
        self.table_widget.dime_quantity_changed.connect(self.handle_dime_quantity_changed)
        self.table_widget.trade_toggled.connect(self.handle_trade_toggled)
        self.table_widget.trade_action.connect(self.handle_trade_action)
        # Connect itemChanged for direct edits to DimeQ columns
        self.table_widget.itemChanged.connect(self.handle_item_changed)
        self.instrument_info_layout.addWidget(self.table_widget)

        save_shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        save_shortcut.activated.connect(self.on_multiplier_changed)

        # Column preset hotkeys (F1, F2, F3, F4, etc.)
        for key in COLUMN_PRESETS.keys():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda k=key: self.apply_column_preset(k))
        self.apply_column_preset(DEFAULT_COLUMN_PRESET)

    def create_table_widget(self) -> OptionTableWidget:
        from config.fonts import FONT_SIZE_OPTION_GRID, HEADER_SIZE_OPTION_GRID
        return OptionTableWidget(
            column_config=COLUMN_CONFIG,
            field_types=FIELD_TYPES,
            font_size=FONT_SIZE_OPTION_GRID,
            header_font_size=HEADER_SIZE_OPTION_GRID,
            usd_price_decimals=USD_MODE_PRICE_DECIMALS
        )

    def update_instruments_info(self, instruments_info: InstrumentInfoExpiryUI) -> bool:
        """Parse server data and update filtered data in a single pass.

        Returns True if the expiry was selected and data was processed,
        False if the expiry was skipped (not selected).
        """
        expiry = instruments_info.mExpiryDate

        is_trading_on = instruments_info.mGlobalTradingOn == 1
        # Log global trading state changes
        prev_trading = getattr(self, '_prev_global_trading_on', None)
        if prev_trading is not None and prev_trading != is_trading_on:
            _logger.warning("mGlobalTradingOn changed: %s -> %s (expiry=%s)",
                            prev_trading, is_trading_on, expiry)
        self._prev_global_trading_on = is_trading_on
        self.quoter_state_updated.emit(is_trading_on)

        # Only process if this expiry is selected
        is_selected = expiry in self.selected_expiry_dates

        if not is_selected:
            return False

        self.filtered_data[expiry] = {}
        self.futures_info.pop(expiry, None)
        deltas = []

        # Single loop: parse server data AND filter simultaneously
        for i in range(instruments_info.mCount):
            instrument_info = instruments_info.mInstrumentInfo[i]
            if instrument_info.mIsOption == 0:
                self.futures_info[expiry] = instrument_info
                continue
            if instrument_info.mIsOption != 1:
                continue
            
            strike = int(100 * instrument_info.mStrikePrice)
            is_call = int(instrument_info.mIsCall)
            token = instrument_info.mToken

            # Check if this token recently timed out and clean up
            if self.recently_timed_out:
                for field in ['mQuotingType', 'mIsTradeable']:
                    key = (token, field)
                    if key in self.recently_timed_out:
                        del self.recently_timed_out[key]

            # Store in raw data first
            self.data.setdefault(expiry, {}).setdefault(strike, {0: None, 1: None})[1 - is_call] = instrument_info

            # Handle pending changes - check if server confirmed our changes
            # Check for pending quoting type change
            if self._is_pending(token, 'mQuotingType'):
                confirmed = self._confirm_pending_change(token, 'mQuotingType', instrument_info.mQuotingType)
                if not confirmed:
                    # Server data is stale, restore our pending value
                    pending_value = self.pending_changes[(token, 'mQuotingType')]['pending']
                    instrument_info.mQuotingType = pending_value

            # Check for pending tradeable status change
            if self._is_pending(token, 'mIsTradeable'):
                confirmed = self._confirm_pending_change(token, 'mIsTradeable', instrument_info.mIsTradeable)
                if not confirmed:
                    pending_value = self.pending_changes[(token, 'mIsTradeable')]['pending']
                    instrument_info.mIsTradeable = pending_value

            # Track Q-flag state changes per instrument
            prev_tradeable = self._prev_tradeable_state.get(token)
            curr_tradeable = bool(instrument_info.mIsTradeable)
            if prev_tradeable is not None and prev_tradeable != curr_tradeable:
                side = "Call" if is_call else "Put"
                _logger.warning("Q-flag %s->%s: expiry=%s strike=%.0f %s token=%s",
                                "T" if prev_tradeable else "X",
                                "T" if curr_tradeable else "X",
                                expiry, instrument_info.mStrikePrice, side, token)
            self._prev_tradeable_state[token] = curr_tradeable

            # update filtered data (only process call side for filtering)
            if is_call == 1:
                call_info = instrument_info
                call_delta = call_info.mDelta
                deltas.append((abs(call_delta - 0.50), strike))
                # Add/keep in filtered data with hysteresis to prevent flickering
                already_visible = strike in self.filtered_data.get(expiry, {})
                margin = 0.005 if already_visible else 0.0
                if (self.delta_min - margin) <= call_delta <= (self.delta_max + margin):
                    if strike not in self.filtered_data[expiry]:
                        self.filtered_data[expiry][strike] = self.data[expiry][strike]
        
        # Find ATM strike for this expiry
        if deltas:
            deltas.sort()
            self.atm_strikes[expiry] = deltas[0][1]

        self._render()
        return True

    def on_multiplier_changed(self):
        self.usd_price_mode = not self.usd_price_mode
        self.price_mode_button.setText("USD" if self.usd_price_mode else "BTC")
        self.table_widget.set_price_mode(self.usd_price_mode)
        self._render(force=True)

    def on_quantity_mode_changed(self):
        self.coin_quantity_mode = not self.coin_quantity_mode
        self.quantity_mode_button.setText("Coin" if self.coin_quantity_mode else "Raw")
        self._render(force=True)

    def set_simulation(self):
        self.is_simulation = True

    def add_expiry_dropdown(self, expiry_date: str):
        """
        Updates the expiry dropdown with available expiry dates.
        Restores saved expiry selection if available.
        """
        if expiry_date not in self.expiry_dropdown.get_all_items():
            self.expiry_dropdown.addItem(expiry_date)
            idx = self.expiry_dropdown.list_view.count() - 1
            item = self.expiry_dropdown.list_view.item(idx)

            if self._pending_expiry_selection is not None:
                # Restore saved selection — block itemChanged to avoid
                # on_expiry_dropdown_changed firing per-item (which would
                # emit redundant tab_change_signal and refilter each time).
                if int(expiry_date) in self._pending_expiry_selection:
                    self.expiry_dropdown.list_view.blockSignals(True)
                    item.setCheckState(Qt.CheckState.Checked)
                    self.expiry_dropdown.list_view.blockSignals(False)
                    self.selected_expiry_dates.add(int(expiry_date))
                    count = len(self.selected_expiry_dates)
                    if count == 1:
                        self.expiry_dropdown.set_text(expiry_date)
                    else:
                        self.expiry_dropdown.set_text(f"{count} Exp")
            elif idx == 0:
                # No saved selection — auto-select first item
                item.setCheckState(Qt.CheckState.Checked)
                self.selected_expiry_dates.add(int(expiry_date))

    def on_expiry_dropdown_changed(self):
        """
        Slot called when the expiry dropdown selection changes.
        """
        selected_items = self.expiry_dropdown.getCheckedItems()
        if selected_items:
            # Store single selected expiry date
            self.selected_expiry_dates = set(int(item) for item in selected_items)
            
            # Update dropdown display text to show count
            if (count:=len(selected_items)) == 1:
                self.expiry_dropdown.set_text(selected_items[0])
            else:
                self.expiry_dropdown.set_text(f"{count} Exp")
            
            # Re-filter and render (expiry selection changed)
            self._refilter_and_render()
            self.tab_change_signal.emit(f"ui$instrument_info${','.join(str(item) for item in selected_items)}")
        else:
            # No items selected - show default text
            self.expiry_dropdown.set_text("Select Exp")
            self.selected_expiry_dates.clear()
            self._render(force=True)

    def on_delta_range_changed(self, min_val, max_val):
        """Called when delta range changes"""
        self.delta_min = min_val
        self.delta_max = max_val
        # Re-filter and render (delta range changed)
        self._refilter_and_render()

    def _get_cell_value(self, col_name, field_type, field_name, source, apply_multiplier, call_info, put_info, strike_price, price_multiplier, qty_multiplier):
        """Get the value for a cell, handling calculated fields and regular fields."""
        # Check if this is a calculated field
        if col_name in CALCULATED_FIELDS:
            return CALCULATED_FIELDS[col_name](call_info, put_info, price_multiplier)
        
        # Regular field from info object
        if field_name is None:
            return None
            
        info_obj = call_info if source == "call" else put_info
        value = getattr(info_obj, field_name)
        
        # Apply multiplier if needed
        if apply_multiplier:
            value = value * (qty_multiplier if field_type == "quantity" else price_multiplier)
        
        return value

    def _get_cell_color(self, col_name, source, base_color, call_info, put_info, value, is_atm_strike):
        """Determine cell color based on conditional rules and ATM status.

        ATM highlight is only applied to the Divider column.
        All other columns keep their normal base_color regardless of ATM status.
        """
        # Check if there's a conditional color rule for this column
        if col_name in CONDITIONAL_COLORS:
            condition_func, true_color, false_color = CONDITIONAL_COLORS[col_name]
            info_obj = call_info if source == "call" else put_info

            # Skip coloring if value is 0 (for position-type columns)
            if value == 0:
                return base_color

            if condition_func(info_obj, value):
                return true_color if true_color else base_color
            else:
                return false_color if false_color else base_color

        # Only the Divider column gets ATM highlight
        if is_atm_strike and col_name == "Divider":
            return CELL_ATM_ROW
        return base_color
    
    def _create_cell_item(self, value, field_type, field_name, color, is_atm_strike, col_name, decimals=0):
        """Create a QTableWidgetItem with proper formatting and styling."""
        # Handle empty values for position fields
        if field_name == "mPositionSize" and value == 0:
            item = QTableWidgetItem("")
        elif col_name == "Divider":
            item = QTableWidgetItem(str(value))
            if is_atm_strike:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
                item.setForeground(QColor(0, 0, 0))
        else:
            item = self.table_widget.create_styled_item(value, field_type, decimals=decimals)
        
        # Apply background color (all logic handled by _get_cell_color)
        if color is not None:
            item.setBackground(color)
        
        return item
    
    def _render_trade_button(self, index, col_idx, col_name, source, color, info_obj, call_info, put_info, is_atm_strike):
        """Render a callTrade/putTrade toggle button cell."""
        button_text = "T" if info_obj.mIsTradeable else "X"
        item = self.table_widget.item(index, col_idx)
        if item is None:
            item = QTableWidgetItem(button_text)
            self.table_widget.setItem(index, col_idx, item)
        else:
            item.setText(button_text)
        item.setData(Qt.ItemDataRole.UserRole, info_obj.mToken)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

        if self._is_pending(info_obj.mToken, 'mIsTradeable'):
            item.setBackground(CELL_PENDING)
        else:
            cell_color = self._get_cell_color(col_name, source, color, call_info, put_info, info_obj.mIsTradeable, is_atm_strike)
            if cell_color:
                item.setBackground(cell_color)
            elif info_obj.mIsTradeable:
                item.setBackground(CELL_TRADE_ON)
            else:
                item.setBackground(CELL_TRADE_OFF)

        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _create_separator_row(self, row_idx):
        """Create a thin dark grey separator row between expiries."""
        self.table_widget.setRowHeight(row_idx, 3)
        for col_idx in range(self.table_widget.columnCount()):
            item = QTableWidgetItem("")
            item.setBackground(CELL_SEPARATOR)
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.table_widget.setItem(row_idx, col_idx, item)

    # === BaseTableWindow abstract method implementations ===
    
    def get_cell_value(self, col_config, data_obj, **context) -> any:
        """Implementation of BaseTableWindow.get_cell_value for instruments info."""
        # ColumnConfig has named attributes
        call_info = context.get('call_info')
        put_info = context.get('put_info')
        strike_price = context.get('strike_price')
        multiplier = context.get('multiplier', 1)

        return self._get_cell_value(col_config.name, col_config.field_name, col_config.source, col_config.apply_multiplier,
            call_info, put_info, strike_price, multiplier)
    
    def get_cell_color(self, col_config, value, data_obj, **context) -> QColor | None:
        """Implementation of BaseTableWindow.get_cell_color for instruments info."""
        # ColumnConfig has named attributes
        call_info = context.get('call_info')
        put_info = context.get('put_info')
        is_atm_strike = context.get('is_atm_strike', False)

        return self._get_cell_color(col_config.name, col_config.source, col_config.color, call_info, put_info, value, is_atm_strike)
    
    def create_cell_item(self, value, col_config, color: QColor | None, **context) -> QTableWidgetItem:
        """Implementation of BaseTableWindow.create_cell_item for instruments info."""
        # ColumnConfig has named attributes
        is_atm_strike = context.get('is_atm_strike', False)

        return self._create_cell_item(value, col_config.field_type, col_config.field_name, color, is_atm_strike, col_config.name)
    
    def get_table_widget(self) -> OptionTableWidget:
        """Return the option trading table widget."""
        return self.table_widget

    def _update_filtered_expiry(self, expiry_date):
        """Update filtered data and ATM strike for a single expiry."""
        expiry_key = int(expiry_date)
        if expiry_key not in self.data:
            return
        
        expiry_data = self.data[expiry_key]
        self.filtered_data[expiry_date] = {}
        
        # Track deltas for ATM calculation while filtering
        deltas = []
        self.atm_strikes[expiry_date] = None
        
        for strike_price, strike_data in expiry_data.items():
            call_info = strike_data[0]
            if call_info and hasattr(call_info, 'mDelta'):
                call_delta = call_info.mDelta
                deltas.append((abs(call_delta - 0.50), strike_price))
                # Only include strikes within delta range (with hysteresis)
                already_visible = strike_price in self.filtered_data.get(expiry_date, {})
                margin = 0.005 if already_visible else 0.0
                if (self.delta_min - margin) <= call_delta <= (self.delta_max + margin):
                    self.filtered_data[expiry_date][strike_price] = strike_data
        
        # Find ATM strike for this expiry (closest to delta 0.50)
        if deltas:
            deltas.sort()
            self.atm_strikes[expiry_date] = deltas[0][1]
    
    def _refilter_and_render(self):
        """Re-filter all selected expiries and render. Called when filter/expiry changes."""
        # Clear and rebuild filtered data
        self.filtered_data = {}
        self.atm_strikes = {}
        
        for expiry_date in self.selected_expiry_dates:
            self._update_filtered_expiry(expiry_date)
        
        self._render(force=True)


    def _render(self, force=False):
        """Render the cached filtered data to the table. No filtering here."""
        if time.time() - self.last_render_updated < REFRESH_INTERVAL and not force:
            return
        self.last_render_updated = time.time()

        # Block itemChanged signals during rendering to prevent spurious dime quantity updates
        self.table_widget.blockSignals(True)
        try:
            with self.batch_table_updates():
                if len(self.selected_expiry_dates) == 0 or len(self.filtered_data) == 0:
                    self.table_widget.setRowCount(0)
                    return

                index = 0

                # Calculate total rows including separator rows between expiries
                num_expiries = len(self.filtered_data)
                num_separator_rows = max(0, num_expiries - 1)  # Separators between expiries (not after last)
                total_rows = sum(len(expiry_data) for expiry_data in self.filtered_data.values()) + num_separator_rows
                total_rows += sum(1 for expiry_date in self.filtered_data if expiry_date in self.futures_info)

                if self.table_widget.rowCount() != total_rows:
                    self.table_widget.setRowCount(total_rows)

                # Pre-compute visible columns to skip hidden ones
                visible_columns = [(col_idx, col_config) for col_idx, col_config in enumerate(COLUMN_CONFIG)
                                   if not self.table_widget.isColumnHidden(col_idx)]

                expiry_list = sorted(self.filtered_data.keys())  # Sort expiries for consistent ordering
                for expiry_idx, expiry_date in enumerate(expiry_list):
                    future_info = self.futures_info.get(expiry_date)
                    if future_info is not None:
                        for col_idx in range(self.table_widget.columnCount()):
                            self.table_widget.takeItem(index, col_idx)
                        call_info = future_info
                        put_info = future_info
                        strike_price = 0
                        price_multiplier = call_info.mBasePrice if self.usd_price_mode else 1
                        qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1
                        is_atm_strike = False

                        for col_idx, col_config in visible_columns:
                            col_name = col_config.name
                            field_type = col_config.field_type
                            source = col_config.source
                            field_name = col_config.field_name
                            apply_multiplier = col_config.apply_multiplier
                            color = col_config.color

                            if source in ("put", "putTrade"):
                                continue
                            if source == "strike" and col_name not in ("Base", "Forward", "Divider"):
                                continue

                            if field_type == "button":
                                continue

                            if field_type == "drop":
                                continue

                            if field_type == "fill":
                                continue

                            value = "FUT" if col_name == "Divider" else self._get_cell_value(
                                col_name, field_type, field_name, source, apply_multiplier,
                                call_info, put_info, strike_price, price_multiplier, qty_multiplier
                            )

                            if value is None or (field_name == "mStrikePrice" and value == 0):
                                continue

                            cell_color = self._get_cell_color(col_name, source, color, call_info, put_info, value, is_atm_strike)

                            col_decimals = col_config.decimals or 0
                            item = self.table_widget.item(index, col_idx)
                            if item is None:
                                item = self._create_cell_item(value, field_type, field_name, cell_color, is_atm_strike, col_name, decimals=col_decimals)
                                self.table_widget.setItem(index, col_idx, item)
                            else:
                                self.table_widget.update_styled_item(item, value, field_type, decimals=col_decimals)

                            if cell_color is not None:
                                item.setBackground(cell_color)
                            else:
                                item.setBackground(QBrush())

                            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

                        index += 1

                    for strike_price in sorted(self.filtered_data[expiry_date].keys()):
                        call_info = self.filtered_data[expiry_date][strike_price][0]
                        put_info = self.filtered_data[expiry_date][strike_price][1]
                        if call_info is None or put_info is None:
                            continue

                        price_multiplier = call_info.mBasePrice if self.usd_price_mode else 1
                        # Quantity multiplier: 1/price to convert USD qty to coin, or 1 for raw
                        qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1
                        is_atm_strike = strike_price == self.atm_strikes.get(expiry_date)

                        # Iterate through visible columns only
                        for col_idx, col_config in visible_columns:
                            # Extract attributes from ColumnConfig for readability
                            col_name = col_config.name
                            field_type = col_config.field_type
                            source = col_config.source
                            field_name = col_config.field_name
                            apply_multiplier = col_config.apply_multiplier
                            color = col_config.color
                            # Handle button columns (trade toggle)
                            if field_type == "button":
                                if source in ("callTrade", "putTrade"):
                                    info_obj = call_info if source == "callTrade" else put_info
                                    self._render_trade_button(index, col_idx, col_name, source, color, info_obj, call_info, put_info, is_atm_strike)
                                    continue
                                # Skip simulation trade buttons if not in simulation mode
                                if not self.is_simulation:
                                    continue
                                item = self.table_widget.item(index, col_idx)
                                if item is None:
                                    item = QTableWidgetItem(col_name[0])
                                    self.table_widget.setItem(index, col_idx, item)
                                else:
                                    item.setText(col_name[0])
                                token = call_info.mToken if source == "call" else put_info.mToken
                                item.setData(Qt.ItemDataRole.UserRole, token)
                                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                                item.setBackground(CELL_SIM_BUTTON)
                                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
                                continue

                            # Handle mode dropdown
                            if field_type == "drop":
                                token = call_info.mToken if source == "call" else put_info.mToken
                                quoting_type = call_info.mQuotingType if source == "call" else put_info.mQuotingType
                                mode_text = ["B", "J", "D"][quoting_type - 1] if 1 <= quoting_type <= 3 else "B"

                                item = self.table_widget.item(index, col_idx)
                                if item is None:
                                    item = QTableWidgetItem(mode_text)
                                    self.table_widget.setItem(index, col_idx, item)
                                else:
                                    item.setText(mode_text)
                                item.setData(Qt.ItemDataRole.UserRole, token)
                                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                                if self._is_pending(token, 'mQuotingType'):
                                    item.setBackground(CELL_PENDING)
                                else:
                                    mode_colors = {"D": CELL_MODE_DIME, "J": CELL_MODE_JOIN}
                                    item.setBackground(mode_colors.get(mode_text, CELL_MODE_BASE))

                                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
                                continue

                            # Handle dime quantity input
                            if field_type == "fill":
                                token = call_info.mToken if source == "call" else put_info.mToken
                                value = call_info.mMinDimeQuantity if source == "call" else put_info.mMinDimeQuantity

                                item = self.table_widget.item(index, col_idx)
                                if item is None:
                                    item = QTableWidgetItem(f"{value:.1f}")
                                    self.table_widget.setItem(index, col_idx, item)
                                else:
                                    item.setText(f"{value:.1f}")
                                item.setData(Qt.ItemDataRole.UserRole, token)
                                item.setTextAlignment(Qt.AlignmentFlag.AlignRight)
                                item.setBackground(CELL_DIME_QTY)
                                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable)
                                continue
                            # Get cell value
                            value = self._get_cell_value(
                                col_name, field_type, field_name, source, apply_multiplier,
                                call_info, put_info, strike_price, price_multiplier, qty_multiplier
                            )

                            if value is None:
                                continue

                            # Determine cell color
                            cell_color = self._get_cell_color(col_name, source, color, call_info, put_info, value, is_atm_strike)

                            # Create and set the cell item (make non-editable for display-only columns)
                            col_decimals = col_config.decimals or 0
                            item = self.table_widget.item(index, col_idx)
                            if item is None:
                                item = self._create_cell_item(value, field_type, field_name, cell_color, is_atm_strike, col_name, decimals=col_decimals)
                                self.table_widget.setItem(index, col_idx, item)
                            else:
                                self.table_widget.update_styled_item(item, value, field_type, decimals=col_decimals)
                                if field_name == "mPositionSize" and value == 0:
                                    item.setText("")
                                    item.setForeground(QBrush())
                                elif col_name == "Divider":
                                    font = item.font()
                                    font.setBold(is_atm_strike)
                                    item.setFont(font)
                                    item.setForeground(QColor(0, 0, 0) if is_atm_strike else QBrush())

                            if cell_color is not None:
                                item.setBackground(cell_color)
                            else:
                                item.setBackground(QBrush())

                            # Make all regular data columns non-editable (only interactive columns are editable)
                            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

                        index += 1

                    # Add separator row after this expiry (except for the last expiry)
                    if expiry_idx < len(expiry_list) - 1:
                        self._create_separator_row(index)
                        index += 1

        finally:
            # Unblock signals after rendering is complete
            self.table_widget.blockSignals(False)

    def apply_column_preset(self, preset_key: str):
        """
        Apply a column visibility preset from COLUMN_PRESETS.

        :param preset_key: The hotkey name (e.g., 'F1', 'F2')
        """
        preset = COLUMN_PRESETS.get(preset_key)

        for col_idx in range(self.table_widget.columnCount()):
            col_name = self.table_widget.horizontalHeaderItem(col_idx).text()
            self.table_widget.setColumnHidden(col_idx, False if preset is None else col_name not in preset)

    # ─── State Persistence ────────────────────────────────────────────

    def _save_settings(self) -> dict:
        return {
            "delta_min": self.delta_min,
            "delta_max": self.delta_max,
            "usd_price_mode": self.usd_price_mode,
            "coin_quantity_mode": self.coin_quantity_mode,
            "hidden_columns": [i for i in range(self.table_widget.columnCount())
                               if self.table_widget.isColumnHidden(i)],
            "selected_expiries": sorted(self.selected_expiry_dates),
        }

    def _restore_settings(self, settings: dict):
        if "delta_min" in settings and "delta_max" in settings:
            self.delta_min = settings["delta_min"]
            self.delta_max = settings["delta_max"]
            self.delta_range_slider.set_range(self.delta_min, self.delta_max)
        if "usd_price_mode" in settings:
            self.usd_price_mode = settings["usd_price_mode"]
            self.price_mode_button.setText("USD" if self.usd_price_mode else "BTC")
            self.table_widget.set_price_mode(self.usd_price_mode)
        if "coin_quantity_mode" in settings:
            self.coin_quantity_mode = settings["coin_quantity_mode"]
            self.quantity_mode_button.setText("Coin" if self.coin_quantity_mode else "Raw")
        if "hidden_columns" in settings:
            for i in range(self.table_widget.columnCount()):
                self.table_widget.setColumnHidden(i, i in settings["hidden_columns"])
        if "selected_expiries" in settings:
            self._pending_expiry_selection = set(settings["selected_expiries"])
