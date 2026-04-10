import logging
import time
from typing import Any

from PyQt6.QtWidgets import QVBoxLayout, QTableWidgetItem, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import pyqtSignal, Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut, QColor, QBrush, QCursor

from widgets.dropdown_selector import MultiSelectComboBox
from widgets.range_slider import RangeSlider
from widgets.option_table_widget import OptionTableWidget
from widgets.manual_order_sender import ManualOrderSender
from widgets.base_table_window import BaseTableWindow
from config.option_window import DEFAULT_COLUMN_PRESET, DERIBIT_COIN_QUANTITY_MULTIPLIERS, FIELD_TYPES, COLUMN_CONFIG, DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX, USD_MODE_PRICE_DECIMALS, REFRESH_INTERVAL, CONDITIONAL_COLORS, CALCULATED_FIELDS, COLUMN_PRESETS
from config.palette import (
    CELL_ATM_ROW, CELL_PENDING, CELL_TRADE_ON, CELL_TRADE_OFF,
    CELL_MODE_DIME, CELL_MODE_JOIN, CELL_MODE_BASE, CELL_DIME_QTY,
    CELL_SEPARATOR, CELL_SIM_BUTTON,
)
from widgets.pending_change_tracker import PendingChangeTracker
from config.gui_config_manager import get_window_position
from config.instrument_symbol_registry import get_registry as get_symbol_registry
from cpp_structs import InstrumentInfoExpiryUI

_logger = logging.getLogger(__name__)


class OptionTradingWindow(BaseTableWindow):
    tab_change_signal = pyqtSignal(str)
    quoter_state_updated = pyqtSignal(bool)

    def _revert_pending_change(self, token: int, field: str, original_value: Any) -> None:
        """Called by PendingChangeTracker on timeout to revert a field."""
        self._update_instrument_field(token, field, original_value)

    def set_request_count(self, request_count: int) -> None:
        self.request_count = int(request_count)

    def handle_mode_toggled(self, token, new_mode):
        """Handle mode toggle from table interaction."""
        # Convert token to int to ensure consistency with server data
        token = int(token) if isinstance(token, str) else token
        _logger.info("Mode toggled for token %s to mode %s", token, new_mode)

        # Get original value before updating
        original_mode = self._get_quoting_type_for_token(token)

        # Set pending state and emit signal to server
        self._pending.set_pending(token, 'mQuotingType', original_mode, new_mode)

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
        self._pending.set_pending(token, 'mIsTradeable', original_tradeable, is_tradeable)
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

    def handle_table_cell_double_clicked(self, row: int, col: int) -> None:
        """Open the manual order sender on double-click of BidP or AskP.

        Double-click BidP → pre-fill +ve size (buy) at the bid price.
        Double-click AskP → pre-fill -ve size (sell) at the ask price.
        """
        if col >= len(COLUMN_CONFIG):
            return
        col_config = COLUMN_CONFIG[col]
        if col_config.field_type not in ("bid_price", "ask_price"):
            return

        item = self.table_widget.item(row, col)
        if not item:
            return

        token = item.data(Qt.ItemDataRole.UserRole)
        if token is None:
            return

        try:
            price = float(item.text().replace(",", ""))
        except (ValueError, AttributeError):
            price = 0.0

        initial_size = 1.0 if col_config.field_type == "bid_price" else -1.0
        self._show_manual_order_sender(int(token), initial_size=initial_size, initial_price=price)

    def _show_manual_order_sender(self, token_id: int,
                                  initial_size: float = 1.0,
                                  initial_price: float = 0.0) -> None:
        existing_widget = self._manual_order_senders.get(token_id)
        if existing_widget is not None:
            existing_widget.size_spinbox.setValue(initial_size)
            existing_widget.price_spinbox.setValue(initial_price)
            existing_widget.show()
            existing_widget.raise_()
            existing_widget.activateWindow()
            return

        sender_widget = ManualOrderSender(
            token_id=token_id, parent=self,
            initial_size=initial_size, initial_price=initial_price,
        )
        sender_widget.setWindowFlag(Qt.WindowType.Window, True)
        sender_widget.move(QCursor.pos())
        sender_widget.send_requested.connect(self.handle_manual_order_send)
        sender_widget.closed.connect(self._remove_manual_order_sender)
        self._manual_order_senders[token_id] = sender_widget
        sender_widget.show()

    def _remove_manual_order_sender(self, token_id: int) -> None:
        self._manual_order_senders.pop(int(token_id), None)

    def handle_manual_order_send(self, token_id: int, size: float, price: float, tif: str) -> None:
        """Send the manual order request through the existing UI signal."""
        _logger.info(
            "Manual order requested: token=%s size=%s price=%s tif=%s",
            token_id,
            size,
            price,
            tif,
        )
        action = "new-order" if tif.lower() == "gtc" else "take-position"
        self.tab_change_signal.emit(
            f"executor${action}${token_id}${size}${price}${self.request_count}"
        )
        sender = self._manual_order_senders.get(token_id)
        if sender is not None:
            QTimer.singleShot(0, sender.close)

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

    def _update_instrument_field(self, token: int | str, field_name: str, value: Any) -> None:
        """Update a field on the instrument matching token in both data and filtered_data."""
        token_int = int(token) if isinstance(token, str) else token
        found = False
        for expiry_data in self.data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    setattr(call_info, field_name, value)
                    found = True
                    _logger.debug("Updated call %s for %s to %s", field_name, token_int, value)
                if put_info and put_info.mToken == token_int:
                    setattr(put_info, field_name, value)
                    found = True
                    _logger.debug("Updated put %s for %s to %s", field_name, token_int, value)

        for expiry_data in self.filtered_data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    setattr(call_info, field_name, value)
                if put_info and put_info.mToken == token_int:
                    setattr(put_info, field_name, value)

        if not found:
            _logger.warning("Token %s not found in data for %s update!", token_int, field_name)

    def _update_tradeable_status_in_data(self, token: int | str, is_tradeable: bool, is_pending: bool = False) -> None:
        self._update_instrument_field(token, 'mIsTradeable', is_tradeable)

    def _update_quoting_type_in_data(self, token: int | str, new_mode: int, is_pending: bool = False) -> None:
        self._update_instrument_field(token, 'mQuotingType', new_mode)
        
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
        self.request_count = 0
        self.selected_expiry_dates = set()
        self._pending_expiry_selection = None  # Set by _restore_settings, consumed by add_expiry_dropdown
        self.last_render_updated = 0  # Track last render time separately
        self.is_simulation = False
        # Delta filter range (min, max)
        self.delta_min, self.delta_max = DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX
        self.usd_price_mode = True  # DEFAULT to USD mode for prices (normalized)
        self.coin_quantity_mode = True  # DEFAULT to not show coin quantity, otherwise raw quantity
        # Pending changes tracking
        self._pending = PendingChangeTracker(
            revert_callback=self._revert_pending_change,
            render_callback=lambda: self._render(force=True),
            parent=self,
        )
        self._manual_order_senders = {}
        # Track previous tradeable state per token for change logging
        self._prev_tradeable_state = {}
        self._prev_global_trading_on = None

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_layout = QHBoxLayout()
        from config.gui_config_manager import get_font
        dropdown_font_size = get_font("size_dropdown", 9)
        self.expiry_dropdown = MultiSelectComboBox()
        self.expiry_dropdown.setFixedWidth(160)
        self.expiry_dropdown.setStyleSheet(f"font-size: {dropdown_font_size}pt;")
        # Seed with an "ALL" toggle — individual expiry items are added
        # dynamically as the server advertises them in add_expiry_dropdown.
        self.expiry_dropdown.addItem("ALL")
        self.expiry_dropdown.list_view.item(0).setCheckState(Qt.CheckState.Checked)
        # Connect to handle selection changes
        self.expiry_dropdown.list_view.itemChanged.connect(
            lambda item: self.on_expiry_dropdown_changed(item)
        )
        self.expiry_layout.addWidget(self.expiry_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)

        # Instrument-type filter: ALL / PERP / FUT / OPT.
        # "ALL" is a convenience toggle — checking it checks all three;
        # unchecking it unchecks all three.
        self._type_items = ("PERP", "FUT", "OPT")
        self._visible_instrument_types = set(self._type_items)
        self.type_dropdown = MultiSelectComboBox()
        self.type_dropdown.setFixedWidth(90)
        self.type_dropdown.setStyleSheet(f"font-size: {dropdown_font_size}pt;")
        for label in ["ALL"] + list(self._type_items):
            self.type_dropdown.addItem(label)
            idx = self.type_dropdown.list_view.count() - 1
            item = self.type_dropdown.list_view.item(idx)
            item.setCheckState(Qt.CheckState.Checked)
        self.type_dropdown.set_text("P+F+O")
        self.type_dropdown.list_view.itemChanged.connect(
            lambda item: self._on_type_dropdown_changed(item)
        )
        self.expiry_layout.addWidget(self.type_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)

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
        self.table_widget.preset_requested.connect(self.apply_column_preset)
        self.table_widget.cellDoubleClicked.connect(self.handle_table_cell_double_clicked)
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

        # When the instrument symbol map arrives (once per session), force a
        # re-render so tooltips pick up the newly available symbols.
        # NOTE: symbol_map_ready is emitted on the message-parser thread, so
        # this MUST use QueuedConnection to marshal the render onto the Qt UI
        # thread. A DirectConnection touches QTableWidget off-thread — which
        # historically destabilized shutdown badly enough to take the C++
        # peer down with it.
        get_symbol_registry().symbol_map_ready.connect(
            self._on_symbol_map_ready,
            Qt.ConnectionType.QueuedConnection,
        )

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
            self._pending.clear_timed_out(token)

            # Store in raw data first
            self.data.setdefault(expiry, {}).setdefault(strike, {0: None, 1: None})[1 - is_call] = instrument_info

            # Handle pending changes - check if server confirmed our changes
            # Check for pending quoting type change
            if self._pending.is_pending(token, 'mQuotingType'):
                confirmed = self._pending.confirm(token, 'mQuotingType', instrument_info.mQuotingType)
                if not confirmed:
                    # Server data is stale, restore our pending value
                    pending_value = self._pending.get_pending_value(token, 'mQuotingType')
                    instrument_info.mQuotingType = pending_value

            # Check for pending tradeable status change
            if self._pending.is_pending(token, 'mIsTradeable'):
                confirmed = self._pending.confirm(token, 'mIsTradeable', instrument_info.mIsTradeable)
                if not confirmed:
                    pending_value = self._pending.get_pending_value(token, 'mIsTradeable')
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
        all_items = self.expiry_dropdown.get_all_items()
        if expiry_date not in all_items:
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
                    self._update_expiry_label()
            elif idx == 1:
                # No saved selection — auto-select first real expiry item
                # (idx=1 because idx=0 is the "ALL" toggle).
                item.setCheckState(Qt.CheckState.Checked)
                self.selected_expiry_dates.add(int(expiry_date))

    _TYPE_ABBREV = {"PERP": "P", "FUT": "F", "OPT": "O"}

    def _on_type_dropdown_changed(self, changed_item) -> None:
        """Slot called when an instrument-type checkbox changes."""
        all_item = self.type_dropdown.list_view.item(0)
        is_all = (changed_item is all_item)

        self.type_dropdown.list_view.blockSignals(True)
        if is_all:
            # ALL was toggled — propagate its state to every individual item.
            new_state = all_item.checkState()
            for i in range(1, self.type_dropdown.list_view.count()):
                self.type_dropdown.list_view.item(i).setCheckState(new_state)
        else:
            # An individual item changed. Sync ALL: checked only if every
            # individual is checked, unchecked otherwise.
            all_checked = all(
                self.type_dropdown.list_view.item(i).checkState() == Qt.CheckState.Checked
                for i in range(1, self.type_dropdown.list_view.count())
            )
            all_item.setCheckState(
                Qt.CheckState.Checked if all_checked else Qt.CheckState.Unchecked
            )
        self.type_dropdown.list_view.blockSignals(False)

        # Compute the visible set (exclude "ALL").
        self._visible_instrument_types = set(self.type_dropdown.getCheckedItems()) - {"ALL"}

        # Label: P+F+O, P+F, P+O, F+O, P, F, O, or None.
        abbrevs = [self._TYPE_ABBREV[t] for t in ("PERP", "FUT", "OPT")
                   if t in self._visible_instrument_types]
        self.type_dropdown.set_text("+".join(abbrevs) if abbrevs else "None")

        self._render(force=True)

    def on_expiry_dropdown_changed(self, changed_item):
        """Slot called when an expiry checkbox changes."""
        all_item = self.expiry_dropdown.list_view.item(0)
        is_all = (changed_item is all_item)

        self.expiry_dropdown.list_view.blockSignals(True)
        if is_all:
            # ALL toggled — propagate to every individual expiry item.
            new_state = all_item.checkState()
            for i in range(1, self.expiry_dropdown.list_view.count()):
                self.expiry_dropdown.list_view.item(i).setCheckState(new_state)
        else:
            # Individual item changed. Sync ALL.
            all_checked = all(
                self.expiry_dropdown.list_view.item(i).checkState() == Qt.CheckState.Checked
                for i in range(1, self.expiry_dropdown.list_view.count())
            )
            all_item.setCheckState(
                Qt.CheckState.Checked if all_checked else Qt.CheckState.Unchecked
            )
        self.expiry_dropdown.list_view.blockSignals(False)

        # Collect real selected expiries (skip "ALL").
        selected_items = [
            self.expiry_dropdown.list_view.item(i).text()
            for i in range(1, self.expiry_dropdown.list_view.count())
            if self.expiry_dropdown.list_view.item(i).checkState() == Qt.CheckState.Checked
        ]

        if selected_items:
            self.selected_expiry_dates = set(int(item) for item in selected_items)
            self._update_expiry_label()
            self._refilter_and_render()
            self.tab_change_signal.emit(
                "ui$instrument_info$" + ",".join(str(item) for item in selected_items)
            )
        else:
            self.expiry_dropdown.set_text("Select Exp")
            self.selected_expiry_dates.clear()
            self._render(force=True)

    def _update_expiry_label(self) -> None:
        """Update the expiry dropdown display text based on current selection."""
        real_items = [
            self.expiry_dropdown.list_view.item(i).text()
            for i in range(1, self.expiry_dropdown.list_view.count())
        ]
        real_checked = [
            self.expiry_dropdown.list_view.item(i).text()
            for i in range(1, self.expiry_dropdown.list_view.count())
            if self.expiry_dropdown.list_view.item(i).checkState() == Qt.CheckState.Checked
        ]
        count = len(real_checked)
        if count == len(real_items) and count > 1:
            self.expiry_dropdown.set_text("All Exp")
        elif count == 1:
            self.expiry_dropdown.set_text(real_checked[0])
        elif count > 1:
            self.expiry_dropdown.set_text(f"{count} Exp")
        else:
            self.expiry_dropdown.set_text("Select Exp")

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
    
    def _create_cell_item(self, value, field_type, field_name, color, is_atm_strike, col_name, decimals=0, force_native_decimals=False):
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
            item = self.table_widget.create_styled_item(
                value, field_type, decimals=decimals,
                force_native_decimals=force_native_decimals)
        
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

        if self._pending.is_pending(info_obj.mToken, 'mIsTradeable'):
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

    def _create_separator_row(self, row_idx, next_expiry: int | None = None):
        """Create a separator row between expiries, showing the next expiry."""
        self.table_widget.setRowHeight(row_idx, 16)
        for col_idx in range(self.table_widget.columnCount()):
            item = QTableWidgetItem("")
            item.setBackground(CELL_SEPARATOR)
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.table_widget.setItem(row_idx, col_idx, item)
        if next_expiry is not None:
            # Show expiry label in the Divider column (or column 0 as fallback).
            divider_col = 0
            for i, col_config in enumerate(COLUMN_CONFIG):
                if col_config.name == "Divider":
                    divider_col = i
                    break
            divider_item = self.table_widget.item(row_idx, divider_col)
            if divider_item is not None:
                label = "PERP" if next_expiry == 0 else str(next_expiry)
                divider_item.setText(label)
                divider_item.setForeground(QColor(180, 180, 180))

    # === BaseTableWindow abstract method implementations ===

    def get_cell_value(self, col_config, data_obj, **context) -> Any:
        """Not used — option_window uses _get_cell_value directly in _render."""
        return None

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


    # ─── Per-cell render helpers ─────────────────────────────────────

    def _render_mode_cell(self, index: int, col_idx: int, source: str,
                          call_info, put_info) -> None:
        """Render a quoting mode (B/J/D) cell."""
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

        if self._pending.is_pending(token, 'mQuotingType'):
            item.setBackground(CELL_PENDING)
        else:
            mode_colors = {"D": CELL_MODE_DIME, "J": CELL_MODE_JOIN}
            item.setBackground(mode_colors.get(mode_text, CELL_MODE_BASE))
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _render_dime_cell(self, index: int, col_idx: int, source: str,
                          call_info, put_info) -> None:
        """Render a dime quantity input cell."""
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

    def _render_sim_button(self, index: int, col_idx: int, col_name: str,
                           source: str, call_info, put_info) -> None:
        """Render a simulation buy/sell button cell."""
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

    def _render_data_cell(self, index: int, col_idx: int, col_config,
                          call_info, put_info, strike_price: int,
                          price_multiplier: float, qty_multiplier: float,
                          is_atm_strike: bool) -> None:
        """Render a regular data cell (price, greek, position, etc.)."""
        col_name = col_config.name
        field_type = col_config.field_type
        field_name = col_config.field_name
        source = col_config.source
        color = col_config.color

        value = self._get_cell_value(
            col_name, field_type, field_name, source, col_config.apply_multiplier,
            call_info, put_info, strike_price, price_multiplier, qty_multiplier
        )
        if value is None:
            return

        cell_color = self._get_cell_color(col_name, source, color, call_info, put_info, value, is_atm_strike)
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

        if field_name == "mPositionSize" and source in ("call", "put"):
            info_obj = call_info if source == "call" else put_info
            item.setData(Qt.ItemDataRole.UserRole, info_obj.mToken)
            symbol = get_symbol_registry().get_or_token(info_obj.mToken)
            item.setToolTip(symbol)
        elif field_type in ("bid_price", "ask_price") and source in ("call", "put"):
            info_obj = call_info if source == "call" else put_info
            item.setData(Qt.ItemDataRole.UserRole, info_obj.mToken)
            symbol = get_symbol_registry().get_or_token(info_obj.mToken)
            side = "BUY" if field_type == "bid_price" else "SELL"
            edge_hint = "green = edge: TV < bid" if field_type == "bid_price" else "red = edge: TV > ask"
            item.setToolTip(f"{symbol}\n{edge_hint}\nDouble-click to {side}")
        elif col_name == "Divider":
            registry = get_symbol_registry()
            call_sym = registry.get(call_info.mToken) or f"token:{call_info.mToken}"
            put_sym = registry.get(put_info.mToken) or f"token:{put_info.mToken}"
            item.setToolTip(f"Call: {call_sym}\nPut:  {put_sym}")

        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    # ─── Per-row render helpers ───────────────────────────────────────

    def _render_future_row(self, index: int, future_info, visible_columns: list) -> None:
        """Render a futures instrument row."""
        for col_idx in range(self.table_widget.columnCount()):
            self.table_widget.takeItem(index, col_idx)

        call_info = put_info = future_info
        # Futures always display in USD — the Price Mode (USD/BTC) toggle is
        # ignored on future rows since a coin-denominated future price is not
        # meaningful to traders. Future bid/ask are already absolute USD
        # prices (not coin ratios), so the price multiplier must be 1 —
        # multiplying by spot would double-scale and inflate the display.
        price_multiplier = 1
        qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1

        for col_idx, col_config in visible_columns:
            if col_config.source in ("put", "putTrade"):
                continue
            if col_config.source == "strike" and col_config.name not in ("Base", "Forward", "Divider"):
                continue
            if col_config.field_type in ("button", "drop", "fill"):
                continue

            if col_config.name == "Divider":
                value = "PERP" if int(future_info.mExpiryDate) == 0 else "FUT"
            else:
                value = self._get_cell_value(
                    col_config.name, col_config.field_type, col_config.field_name,
                    col_config.source, col_config.apply_multiplier,
                    call_info, put_info, 0, price_multiplier, qty_multiplier
                )
            if value is None or (col_config.field_name == "mStrikePrice" and value == 0):
                continue

            cell_color = self._get_cell_color(col_config.name, col_config.source, col_config.color,
                                               call_info, put_info, value, False)
            # Futures always render price-type columns with 0 decimals (USD
            # style) regardless of the Price Mode toggle — a coin-denominated
            # future price isn't meaningful, and fractional USD isn't either.
            col_decimals = col_config.decimals or 0
            if col_config.field_type in ('price', 'price_empty', 'bid_price', 'ask_price', 'adjustment'):
                col_decimals = 0
            item = self.table_widget.item(index, col_idx)
            if item is None:
                item = self._create_cell_item(value, col_config.field_type, col_config.field_name,
                                              cell_color, False, col_config.name, decimals=col_decimals,
                                              force_native_decimals=True)
                self.table_widget.setItem(index, col_idx, item)
            else:
                self.table_widget.update_styled_item(item, value, col_config.field_type,
                                                     decimals=col_decimals,
                                                     force_native_decimals=True)

            if cell_color is not None:
                item.setBackground(cell_color)
            else:
                item.setBackground(QBrush())
            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
            if col_config.field_name == "mPositionSize" and col_config.source in ("call", "put"):
                item.setData(Qt.ItemDataRole.UserRole, future_info.mToken)
                symbol = get_symbol_registry().get_or_token(future_info.mToken)
                item.setToolTip(symbol)
            elif col_config.field_type in ("bid_price", "ask_price"):
                item.setData(Qt.ItemDataRole.UserRole, future_info.mToken)
                symbol = get_symbol_registry().get_or_token(future_info.mToken)
                side = "BUY" if col_config.field_type == "bid_price" else "SELL"
                item.setToolTip(f"{symbol}\nDouble-click to {side}")
            elif col_config.name == "Divider":
                symbol = get_symbol_registry().get(future_info.mToken) or f"token:{future_info.mToken}"
                item.setToolTip(f"Future: {symbol}")

    def _render_option_row(self, index: int, call_info, put_info, strike_price: int,
                           expiry_date: int, visible_columns: list) -> None:
        """Render an option strike row (call + put columns)."""
        price_multiplier = call_info.mBasePrice if self.usd_price_mode else 1
        qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1
        is_atm_strike = strike_price == self.atm_strikes.get(expiry_date)

        for col_idx, col_config in visible_columns:
            col_name = col_config.name
            field_type = col_config.field_type
            source = col_config.source

            if field_type == "button":
                if source in ("callTrade", "putTrade"):
                    info_obj = call_info if source == "callTrade" else put_info
                    self._render_trade_button(index, col_idx, col_name, source, col_config.color,
                                              info_obj, call_info, put_info, is_atm_strike)
                elif self.is_simulation:
                    self._render_sim_button(index, col_idx, col_name, source, call_info, put_info)
                continue

            if field_type == "drop":
                self._render_mode_cell(index, col_idx, source, call_info, put_info)
                continue

            if field_type == "fill":
                self._render_dime_cell(index, col_idx, source, call_info, put_info)
                continue

            self._render_data_cell(index, col_idx, col_config, call_info, put_info,
                                   strike_price, price_multiplier, qty_multiplier, is_atm_strike)

    # ─── Main render ──────────────────────────────────────────────────

    def _on_symbol_map_ready(self) -> None:
        """UI-thread slot: triggered once when the symbol map first arrives."""
        self._render(force=True)

    def _render(self, force: bool = False) -> None:
        """Render the cached filtered data to the table."""
        if time.time() - self.last_render_updated < REFRESH_INTERVAL and not force:
            return
        self.last_render_updated = time.time()

        self.table_widget.blockSignals(True)
        try:
            with self.batch_table_updates():
                if not self.selected_expiry_dates or not self.filtered_data:
                    self.table_widget.setRowCount(0)
                    return

                # Instrument-type visibility flags.
                show_perp = "PERP" in self._visible_instrument_types
                show_fut = "FUT" in self._visible_instrument_types
                show_opt = "OPT" in self._visible_instrument_types

                # Pre-compute row count respecting the type filter.
                num_option_rows = sum(len(ed) for ed in self.filtered_data.values()) if show_opt else 0
                num_future_rows = 0
                for e in self.filtered_data:
                    fi = self.futures_info.get(e)
                    if fi is not None:
                        is_perp = (int(fi.mExpiryDate) == 0)
                        if (is_perp and show_perp) or (not is_perp and show_fut):
                            num_future_rows += 1

                # Only count expiry separators for expiries that actually
                # contribute at least one visible row.
                visible_expiry_count = 0
                for e in self.filtered_data:
                    has_opts = show_opt and len(self.filtered_data[e]) > 0
                    fi = self.futures_info.get(e)
                    has_fut = False
                    if fi is not None:
                        is_perp = (int(fi.mExpiryDate) == 0)
                        has_fut = (is_perp and show_perp) or (not is_perp and show_fut)
                    if has_opts or has_fut:
                        visible_expiry_count += 1
                num_separator_rows = max(0, visible_expiry_count - 1)
                total_rows = num_option_rows + num_future_rows + num_separator_rows

                if self.table_widget.rowCount() != total_rows:
                    self.table_widget.setRowCount(total_rows)

                visible_columns = [(i, c) for i, c in enumerate(COLUMN_CONFIG)
                                   if not self.table_widget.isColumnHidden(i)]

                index = 0
                rendered_expiry_count = 0
                expiry_list = sorted(self.filtered_data.keys())

                # Pre-compute which expiries will actually render rows so
                # we can label each separator with the *next* expiry.
                visible_expiries = []
                for e in expiry_list:
                    has_opts = show_opt and len(self.filtered_data[e]) > 0
                    fi = self.futures_info.get(e)
                    has_fut = False
                    if fi is not None:
                        is_p = (int(fi.mExpiryDate) == 0)
                        has_fut = (is_p and show_perp) or (not is_p and show_fut)
                    if has_opts or has_fut:
                        visible_expiries.append(e)

                for ve_idx, expiry_date in enumerate(expiry_list):
                    expiry_has_rows = False

                    future_info = self.futures_info.get(expiry_date)
                    if future_info is not None:
                        is_perp = (int(future_info.mExpiryDate) == 0)
                        if (is_perp and show_perp) or (not is_perp and show_fut):
                            self._render_future_row(index, future_info, visible_columns)
                            index += 1
                            expiry_has_rows = True

                    if show_opt:
                        for strike_price in sorted(self.filtered_data[expiry_date].keys()):
                            call_info = self.filtered_data[expiry_date][strike_price][0]
                            put_info = self.filtered_data[expiry_date][strike_price][1]
                            if call_info is None or put_info is None:
                                continue
                            self._render_option_row(index, call_info, put_info, strike_price,
                                                    expiry_date, visible_columns)
                            index += 1
                            expiry_has_rows = True

                    if expiry_has_rows:
                        rendered_expiry_count += 1
                        if rendered_expiry_count < visible_expiry_count:
                            # Find next visible expiry for the separator label.
                            cur_ve_idx = visible_expiries.index(expiry_date)
                            next_exp = visible_expiries[cur_ve_idx + 1] if cur_ve_idx + 1 < len(visible_expiries) else None
                            self._create_separator_row(index, next_expiry=next_exp)
                            index += 1
        finally:
            self.table_widget.blockSignals(False)

    def apply_column_preset(self, preset_key: str):
        """
        Apply a column visibility preset from COLUMN_PRESETS.

        :param preset_key: The hotkey name (e.g., 'F1', 'F2')
        """
        preset = COLUMN_PRESETS.get(preset_key)
        for col_idx in range(self.table_widget.columnCount()):
            col_name = self.table_widget.horizontalHeaderItem(col_idx).text()
            should_hide = False if preset is None else col_name not in preset
            self.table_widget.setColumnHidden(col_idx, should_hide)
            if not should_hide and self.table_widget.columnWidth(col_idx) < 2:
                # Column is visible but has zero/tiny width — force a
                # minimum so the user can actually see it. Qt internally
                # collapses hidden columns to 0px and does not restore
                # the width when they are unhidden.
                default_width = 40
                if col_idx < len(COLUMN_CONFIG) and COLUMN_CONFIG[col_idx].width:
                    default_width = COLUMN_CONFIG[col_idx].width
                self.table_widget.setColumnWidth(col_idx, default_width)

    # ─── State Persistence ────────────────────────────────────────────

    def _save_settings(self) -> dict:
        # Save hidden columns as (index, source, name) triples so the
        # state is stable across column additions/removals. The source
        # field disambiguates call vs put columns that share the same
        # header name (both subscripts are "").
        hidden_columns_v2 = []
        for i, col in enumerate(COLUMN_CONFIG):
            if i < self.table_widget.columnCount() and self.table_widget.isColumnHidden(i):
                hidden_columns_v2.append([i, col.source, col.name])
        return {
            "delta_min": self.delta_min,
            "delta_max": self.delta_max,
            "usd_price_mode": self.usd_price_mode,
            "coin_quantity_mode": self.coin_quantity_mode,
            "hidden_columns_v2": hidden_columns_v2,
            "selected_expiries": sorted(self.selected_expiry_dates),
            "visible_instrument_types": sorted(self._visible_instrument_types),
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
        if "hidden_columns_v2" in settings:
            # Restore by (index, source, name) triple — only hide if all
            # three still match the current COLUMN_CONFIG. Stale entries
            # from added/removed/reordered columns are silently dropped.
            hidden_indices = set()
            for idx, source, name in settings["hidden_columns_v2"]:
                if idx < len(COLUMN_CONFIG):
                    col = COLUMN_CONFIG[idx]
                    if col.name == name and col.source == source:
                        hidden_indices.add(idx)
            for i in range(self.table_widget.columnCount()):
                self.table_widget.setColumnHidden(i, i in hidden_indices)
        elif "hidden_columns" in settings:
            # Legacy index-only format — apply default preset instead of
            # trusting stale indices that may hide the wrong columns.
            self.apply_column_preset(DEFAULT_COLUMN_PRESET)
        if "selected_expiries" in settings:
            self._pending_expiry_selection = set(settings["selected_expiries"])
        if "visible_instrument_types" in settings:
            saved_types = set(settings["visible_instrument_types"])
            self._visible_instrument_types = saved_types
            # Sync the dropdown checkboxes with the restored state.
            self.type_dropdown.list_view.blockSignals(True)
            all_checked = saved_types == set(self._type_items)
            self.type_dropdown.list_view.item(0).setCheckState(
                Qt.CheckState.Checked if all_checked else Qt.CheckState.Unchecked
            )
            for i in range(1, self.type_dropdown.list_view.count()):
                item = self.type_dropdown.list_view.item(i)
                checked = item.text() in saved_types
                item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
            self.type_dropdown.list_view.blockSignals(False)
            abbrevs = [self._TYPE_ABBREV[t] for t in ("PERP", "FUT", "OPT")
                       if t in saved_types]
            self.type_dropdown.set_text("+".join(abbrevs) if abbrevs else "None")
