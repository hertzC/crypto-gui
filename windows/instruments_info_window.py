from PyQt6.QtWidgets import QVBoxLayout, QTableWidgetItem, QHBoxLayout, QLabel, QPushButton, QLineEdit
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QKeySequence, QShortcut, QColor
import time
from widgets.dropdown_selector import MultiSelectComboBox
from widgets.range_slider import RangeSlider
from widgets.copyable_table_widget import CopyableTableWidget
from widgets.validators import create_numeric_validator
from widgets.base_table_window import BaseTableWindow
from config.option_window import DEFAULT_COLUMN_PRESET, DERIBIT_COIN_QUANTITY_MULTIPLIERS, FIELD_TYPES, COLUMN_CONFIG, DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX, USD_MODE_PRICE_DECIMALS, REFRESH_INTERVAL, CONDITIONAL_COLORS, CALCULATED_FIELDS, COLUMN_PRESETS
from cpp_structs import InstrumentInfoExpiryUI

# Light brown color for ATM strike rows (highest precedence)
ATM_ROW_COLOR = QColor(210, 180, 140)  # Tan/light brown


class InstrumentsInfoWindow(BaseTableWindow):
    data = {}  # Raw data from server
    filtered_data = {}  # Cached filtered data (by delta range)
    atm_strikes = {}  # Cached ATM strikes per expiry
    selected_expiry_dates = set()
    last_render_updated = 0  # Track last render time separately
    tab_change_signal = pyqtSignal(str)
    is_simulation = False
    min_dime_quantity_map = {} # token -> min dime quantity
    # Delta filter range (min, max)
    delta_min, delta_max = DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX
    
    usd_price_mode = True  # DEFAULT to USD mode for prices (normalized)
    coin_quantity_mode = True  # DEFAULT to not show coin quantity, otherwise raw quantity (some in USD terms, some has contract multiplier)

    def handle_trade_button_clicked(self, row, token, buy):
        # This is the method triggered by the Trade Put button
        print(f"Trade button clicked in row {row} for token {token} and buy {buy}")
        # Insert any logic you'd like to execute here
        self.tab_change_signal.emit(f"ui$trade${'buy' if buy else 'sell'}${token}")
        
    def handle_trade_status_button_clicked(self, instrument, button):
        print(f"Trade status button clicked for instrument {instrument} and button {button.text()}")
        # Insert any logic you'd like to execute here
        if button.text() == "X":
            self.tab_change_signal.emit(f"trade-status${instrument}$true")
            button.setText("T")
            self._style_trade_status_button(button)
        else:
            self.tab_change_signal.emit(f"trade-status${instrument}$false")
            button.setText("X")
            self._style_trade_status_button(button)

    def __init__(self):
        super().__init__(window_title_name="Option Windows", x_pos=100, y_pos=100, width=1500, height=600)

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_layout = QHBoxLayout()
        self.expiry_dropdown = MultiSelectComboBox()
        self.expiry_dropdown.setFixedWidth(100)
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

        self.global_trade_button = QPushButton("Start Trade")
        self.global_trade_button.clicked.connect(self.on_global_trade_button_clicked)
        self.expiry_layout.addWidget(self.global_trade_button)

        self.instrument_info_layout.addLayout(self.expiry_layout)

        self.instrument_info_table_widget = self.create_table_widget()        
        self.instrument_info_layout.addWidget(self.instrument_info_table_widget)

        save_shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        save_shortcut.activated.connect(self.on_multiplier_changed)

        # Column preset hotkeys (F1, F2, F3, F4, etc.)
        for key in COLUMN_PRESETS.keys():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda k=key: self.apply_column_preset(k))
        self.apply_column_preset(DEFAULT_COLUMN_PRESET)

    def _style_trade_status_button(self, button: QPushButton):
        """Apply color styling based on trade status text: 'T' (green) vs 'X' (red)."""
        if button.text() == "T":
            button.setStyleSheet("background-color: #2e7d32; color: white; border: 1px solid #1b5e20; border-radius: 3px;")
        else:
            button.setStyleSheet("background-color: #c62828; color: white; border: 1px solid #8e0000; border-radius: 3px;")

    def _style_action_button(self, button: QPushButton, action_char: str):
        """Color buy/sell simulation buttons: 'B' (green) vs 'S' (red)."""
        if action_char == "B":
            button.setStyleSheet("background-color: #1b5e20; color: white; border: 1px solid #0d3d14; border-radius: 3px;")
        else:
            button.setStyleSheet("background-color: #b71c1c; color: white; border: 1px solid #7f0000; border-radius: 3px;")

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            field_types=FIELD_TYPES,
            header_font_size=8,
            usd_price_decimals=USD_MODE_PRICE_DECIMALS
        )

    def update_instruments_info(self, instruments_info: InstrumentInfoExpiryUI):
        """Parse server data and update filtered data in a single pass."""
        expiry = instruments_info.mExpiryDate

        if instruments_info.mGlobalTradingOn == 1 and self.global_trade_button.text() == "Start Trade":
            self.global_trade_button.setText("Stop Trade")
        elif instruments_info.mGlobalTradingOn == 0 and self.global_trade_button.text() == "Stop Trade":
            self.global_trade_button.setText("Start Trade")

        # Only process if this expiry is selected
        is_selected = expiry in self.selected_expiry_dates
        
        # Initialize filtered data for this expiry if selected
        if not is_selected:
            return
        
        self.filtered_data[expiry] = {}
        deltas = []
        
        # Single loop: parse server data AND filter simultaneously
        for i in range(instruments_info.mCount):
            instrument_info = instruments_info.mInstrumentInfo[i]
            if instrument_info.mIsOption != 1:
                continue
            
            strike = int(100 * instrument_info.mStrikePrice)
            is_call = int(instrument_info.mIsCall)
            
            # Store in raw data
            self.data.setdefault(expiry, {}).setdefault(strike, {0: None, 1: None})[1 - is_call] = instrument_info
            
            # update filtered data (only process call side for filtering)
            if is_call == 1:
                call_info = instrument_info
                call_delta = call_info.mDelta
                deltas.append((abs(call_delta - 0.50), strike))
                # Add to filtered data if within delta range
                if self.delta_min <= call_delta <= self.delta_max:
                    # Get or create strike entry in filtered data
                    if strike not in self.filtered_data[expiry]:
                        self.filtered_data[expiry][strike] = self.data[expiry][strike]
        
        # Find ATM strike for this expiry
        if deltas:
            deltas.sort()
            self.atm_strikes[expiry] = deltas[0][1]
        
        self._render()

    def on_multiplier_changed(self):
        self.usd_price_mode = not self.usd_price_mode
        self.price_mode_button.setText("USD" if self.usd_price_mode else "BTC")
        self.instrument_info_table_widget.set_price_mode(self.usd_price_mode)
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
        """
        if expiry_date not in self.expiry_dropdown.get_all_items():
            self.expiry_dropdown.addItem(expiry_date)
            # If this is the first item, select it automatically
            if self.expiry_dropdown.list_view.count() == 1:
                first_item = self.expiry_dropdown.list_view.item(0)
                first_item.setCheckState(Qt.CheckState.Checked)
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

    def on_global_trade_button_clicked(self):
        print("Global trade button clicked")
        # Insert any logic you'd like to execute here
        if self.global_trade_button.text() == "Start Trade":
            self.tab_change_signal.emit(f"global-trade$true")
        else:
            self.tab_change_signal.emit(f"global-trade$false")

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
        
        For ATM rows:
        - Conditional columns (Pos, BidP, AskP): highlight color if True, ATM_ROW_COLOR if False
        - Non-conditional columns: ATM_ROW_COLOR
        
        For non-ATM rows:
        - Conditional columns: highlight color if True, false_color if False
        - Non-conditional columns: base_color from config
        """
        # Check if there's a conditional color rule for this column
        if col_name in CONDITIONAL_COLORS:
            condition_func, true_color, false_color = CONDITIONAL_COLORS[col_name]
            info_obj = call_info if source == "call" else put_info
            
            # Skip coloring if value is 0 (for position-type columns)
            if value == 0:
                return ATM_ROW_COLOR if is_atm_strike else base_color
            
            if condition_func(info_obj, value):
                return true_color if true_color else base_color
            else:
                # For ATM rows, use ATM color instead of false_color
                if is_atm_strike:
                    return ATM_ROW_COLOR
                return false_color if false_color else base_color
        
        # Non-conditional columns: ATM rows get ATM_ROW_COLOR, others get base_color
        if is_atm_strike:
            return ATM_ROW_COLOR
        return base_color
    
    def _create_cell_item(self, value, field_type, field_name, color, is_atm_strike, col_name):
        """Create a QTableWidgetItem with proper formatting and styling."""
        # Handle empty values for position fields
        if field_name == "mPositionSize" and value == 0:
            item = QTableWidgetItem("")
        elif col_name == "divisor":
            item = QTableWidgetItem(str(value))
            if is_atm_strike:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
        else:
            # Use create_styled_item for proper formatting and font styles
            item = self.instrument_info_table_widget.create_styled_item(value, field_type)
        
        # Apply background color (all logic handled by _get_cell_color)
        if color is not None:
            item.setBackground(color)
        
        return item
    
    def _create_separator_row(self, row_idx):
        """Create a thin dark grey separator row between expiries."""
        # Set a very small row height for the separator
        self.instrument_info_table_widget.setRowHeight(row_idx, 3)
        
        # Fill all columns with dark grey color
        for col_idx in range(self.instrument_info_table_widget.columnCount()):
            item = QTableWidgetItem("")
            item.setBackground(QColor(60, 60, 60))  # Dark grey
            item.setFlags(Qt.ItemFlag.NoItemFlags)  # Make it non-selectable
            self.instrument_info_table_widget.setItem(row_idx, col_idx, item)

    # === BaseTableWindow abstract method implementations ===
    
    def get_cell_value(self, col_config: tuple, data_obj, **context) -> any:
        """Implementation of BaseTableWindow.get_cell_value for instruments info."""
        col_name, field_type, source, field_name, apply_multiplier, *_ = col_config
        call_info = context.get('call_info')
        put_info = context.get('put_info')
        strike_price = context.get('strike_price')
        multiplier = context.get('multiplier', 1)
        
        return self._get_cell_value(col_name, field_name, source, apply_multiplier,
            call_info, put_info, strike_price, multiplier)
    
    def get_cell_color(self, col_config: tuple, value, data_obj, **context) -> QColor | None:
        """Implementation of BaseTableWindow.get_cell_color for instruments info."""
        col_name, field_type, source, field_name, apply_multiplier, color, *_ = col_config
        call_info = context.get('call_info')
        put_info = context.get('put_info')
        is_atm_strike = context.get('is_atm_strike', False)
        
        return self._get_cell_color(col_name, source, color, call_info, put_info, value, is_atm_strike)
    
    def create_cell_item(self, value, col_config: tuple, color: QColor | None, **context) -> QTableWidgetItem:
        """Implementation of BaseTableWindow.create_cell_item for instruments info."""
        col_name, field_type, source, field_name, *_ = col_config
        is_atm_strike = context.get('is_atm_strike', False)
        
        return self._create_cell_item(value, field_type, field_name, color, is_atm_strike, col_name)
    
    def get_table_widget(self) -> CopyableTableWidget:
        """Return the instruments info table widget."""
        return self.instrument_info_table_widget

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
                # Only include strikes within delta range
                if self.delta_min <= call_delta <= self.delta_max:
                    self.filtered_data[expiry_date][strike_price] = strike_data
        
        # Find ATM strike for this expiry (closest to delta 0.50)
        if deltas:
            deltas.sort()
            self.atm_strikes[expiry_date] = deltas[0][1]
    
    def _refilter_and_render(self):
        """Re-filter all selected expiries and render. Called when filter/expiry changes."""
        # Clear and rebuild filtered data
        self.min_dime_quantity_map.clear()
        self.filtered_data = {}
        self.atm_strikes = {}
        
        for expiry_date in self.selected_expiry_dates:
            self._update_filtered_expiry(expiry_date)
        
        self._render(force=True)


    def on_quote_mode_dropdown_changed(self, token, quote_mode):
        print(f"Quote mode changed for token {token} to {quote_mode}")
        # Insert any logic you'd like to execute here
        self.tab_change_signal.emit(f"param$set-inst$quoting_type${token}${quote_mode}")

    def on_min_dime_qty_changed(self, token, min_dime_qty):
        print(f"Min dime quantity changed for token {token} to {min_dime_qty}")
        # Insert any logic you'd like to execute here
        self.tab_change_signal.emit(f"param$set-inst$min_dime_quantity${token}${min_dime_qty}")
        self.min_dime_quantity_map[token].setModified(False)
        self.min_dime_quantity_map[token].clearFocus()
        self.min_dime_quantity_map[token].setText("-")

    def handle_radio_button_clicked(self, token, button_group):
        checked_btn = button_group.checkedButton()
        # print(f"clicked: Checked button: {checked_btn.text()} for token {token}")
        if checked_btn:
            self.on_quote_mode_dropdown_changed(token, checked_btn.text())
    
    def _render(self, force=False):
        """Render the cached filtered data to the table. No filtering here."""
        if time.time() - self.last_render_updated < REFRESH_INTERVAL and not force:
            return
        self.last_render_updated = time.time()
        
        if len(self.selected_expiry_dates) == 0 or len(self.filtered_data) == 0:
            self.instrument_info_table_widget.setRowCount(0)
            self.instrument_info_table_widget.update()
            return

        index = 0        

        # Calculate total rows including separator rows between expiries
        num_expiries = len(self.filtered_data)
        num_separator_rows = max(0, num_expiries - 1)  # Separators between expiries (not after last)
        total_rows = sum(len(expiry_data) for expiry_data in self.filtered_data.values()) + num_separator_rows
        
        if self.instrument_info_table_widget.rowCount() != total_rows:
            self.min_dime_quantity_map.clear()
            self.instrument_info_table_widget.setRowCount(total_rows)
        
        expiry_list = sorted(self.filtered_data.keys())  # Sort expiries for consistent ordering
        for expiry_idx, expiry_date in enumerate(expiry_list):
            for strike_price in sorted(self.filtered_data[expiry_date].keys()):
                call_info = self.filtered_data[expiry_date][strike_price][0]
                put_info = self.filtered_data[expiry_date][strike_price][1]
                if call_info is None or put_info is None:
                    continue

                price_multiplier = call_info.mBasePrice if self.usd_price_mode else 1
                # Quantity multiplier: 1/price to convert USD qty to coin, or 1 for raw
                qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1
                is_atm_strike = strike_price == self.atm_strikes.get(expiry_date)
                
                # Iterate through all columns using COLUMN_CONFIG
                for col_idx, (col_name, field_type, source, field_name, apply_multiplier, color, *_) in enumerate(COLUMN_CONFIG):
                    # Handle button columns
                    if field_type == "button":
                        if source == "callTrade":
                            ## TODO check if only one instrument is tradeable
                            button_text = "T" if call_info.mIsTradeable else "X"
                            trade_button = QPushButton(button_text)
                            trade_button.clicked.connect(
                                lambda _checked=False, instrument=call_info.mToken, button=trade_button: 
                                self.handle_trade_status_button_clicked(instrument, button)
                            )
                            self._style_trade_status_button(trade_button)
                            self.instrument_info_table_widget.setCellWidget(index, col_idx, trade_button)
                            continue
                        if source == "putTrade":
                            ## TODO check if only one instrument is tradeable
                            button_text = "T" if put_info.mIsTradeable else "X"
                            trade_button = QPushButton(button_text)
                            trade_button.clicked.connect(
                                lambda _checked=False, instrument=put_info.mToken, button=trade_button: 
                                self.handle_trade_status_button_clicked(instrument, button)
                            )
                            self._style_trade_status_button(trade_button)
                            self.instrument_info_table_widget.setCellWidget(index, col_idx, trade_button)
                            continue
                        if not self.is_simulation:
                            continue
                        trade_button = QPushButton(col_name[0])
                        token = call_info.mToken if source == "call" else put_info.mToken
                        trade_button.clicked.connect(
                            lambda _checked=False, row=index, token=token, buy=col_name[0] == "B": 
                            self.handle_trade_button_clicked(row, token, buy)
                        )
                        self._style_action_button(trade_button, col_name[0])
                        self.instrument_info_table_widget.setCellWidget(index, col_idx, trade_button)
                        continue


                    if field_type == "drop":
                        from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QWidget, QRadioButton

                        radio_widget = QWidget()
                        radio_layout = QHBoxLayout()
                        radio_layout.setContentsMargins(0, 0, 0, 0)
                        radio_widget.setLayout(radio_layout)

                        button_group = QButtonGroup(radio_widget)
                        options = ["BASE", "JOIN", "DIME"]
                        for opt in options:
                            radio_btn = QRadioButton(opt)
                            button_group.addButton(radio_btn)
                            radio_layout.addWidget(radio_btn)
                        # Optionally set default checked
                        checkedButton = call_info.mQuotingType if source == "call" else put_info.mQuotingType
                        # print(f"Checked button: {checkedButton}")
                        button_group.buttons()[checkedButton-1].setChecked(True)
                        button_group.buttonClicked.connect(lambda _btn, token=call_info.mToken if source == "call" else put_info.mToken, button_group=button_group: self.handle_radio_button_clicked(token, button_group))

                        self.instrument_info_table_widget.setCellWidget(index, col_idx, radio_widget)
                        continue

                    if field_type == "fill":
                        # MinDimeQty: don't update if user is editing
                        token = call_info.mToken if source == "call" else put_info.mToken
                        new_val = str(call_info.mMinDimeQuantity if source == "call" else put_info.mMinDimeQuantity)
                        if token not in self.min_dime_quantity_map:
                            line_edit = QLineEdit(new_val)
                            line_edit.setValidator(create_numeric_validator(min_value=0.0, decimals=4))
                            line_edit.returnPressed.connect(lambda t=token: self.on_min_dime_qty_changed(t, self.min_dime_quantity_map[t].text()))
                            
                            self.min_dime_quantity_map[token] = line_edit
                            self.instrument_info_table_widget.setCellWidget(index, col_idx, line_edit)

                        else:
                            widget = self.min_dime_quantity_map[token]
                            
                            # Check: Not focused AND hasn't been modified by user typing
                            if not widget.hasFocus():
                                # Only update if the text actually changed to prevent cursor jumping
                                # print(f"widget.text(): {widget.text()}, new_val: {new_val}")
                                # if widget.text() != new_val:
                                widget.setText(new_val)
                                    # self.instrument_info_table_widget.setCellWidget(index, col_idx, widget)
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
                    
                    # Create and set the cell item
                    item = self._create_cell_item(value, field_type, field_name, cell_color, is_atm_strike, col_name)
                    self.instrument_info_table_widget.setItem(index, col_idx, item)
                
                index += 1
            
            # Add separator row after this expiry (except for the last expiry)
            if expiry_idx < len(expiry_list) - 1:
                self._create_separator_row(index)
                index += 1
                
        self.instrument_info_table_widget.update()

    def apply_column_preset(self, preset_key: str):
        """
        Apply a column visibility preset from COLUMN_PRESETS.
        
        :param preset_key: The hotkey name (e.g., 'F1', 'F2')
        """
        preset = COLUMN_PRESETS.get(preset_key)
        
        for col_idx in range(self.instrument_info_table_widget.columnCount()):
            col_name = self.instrument_info_table_widget.horizontalHeaderItem(col_idx).text()            
            self.instrument_info_table_widget.setColumnHidden(col_idx, False if preset is None else col_name not in preset)
