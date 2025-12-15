from PyQt6.QtWidgets import QVBoxLayout, QTableWidgetItem, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QKeySequence, QShortcut, QColor
import time
from widgets.dropdown_selector import MultiSelectComboBox
from widgets.range_slider import RangeSlider
from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from .vol_params_table import VolParamsTable
from config.instruments_info_config import DERIBIT_COIN_QUANTITY_MULTIPLIERS, FIELD_TYPES, COLUMN_CONFIG, DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX, USD_MODE_PRICE_DECIMALS, REFRESH_INTERVAL, CONDITIONAL_COLORS, CALCULATED_FIELDS, COLUMN_PRESETS
from cpp_structs import InstrumentInfoExpiryUI

# Light brown color for ATM strike rows (highest precedence)
ATM_ROW_COLOR = QColor(210, 180, 140)  # Tan/light brown


class InstrumentsInfoWindow(BaseTableWindow):
    data = {}
    selected_expiry_dates = set()
    last_updated = 0
    tab_change_signal = pyqtSignal(str)
    is_simulation = False
    # Delta filter range (min, max)
    delta_min, delta_max = DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX
    current_atm_strikes = []
    
    base_price = 0
    forward_price = 0
    usd_price_mode = True  # DEFAULT to USD mode for prices (normalized)
    coin_quantity_mode = True  # DEFAULT to not show coin quantity, otherwise raw quantity (some in USD terms, some has contract multiplier)

    # def handle_vol_param_changed(self, vol_param_change_message):
    #     self.tab_change_signal.emit(vol_param_change_message)

    def handle_trade_button_clicked(self, row, token, buy):
        # This is the method triggered by the Trade Put button
        print(f"Trade button clicked in row {row} for token {token} and buy {buy}")
        # Insert any logic you'd like to execute here
        self.tab_change_signal.emit(f"ui$trade${'buy' if buy else 'sell'}${token}")
    
    # def on_autofit_button_clicked(self):
    #     # self.autofit_button.setText("Autofit-ON" if self.autofit_button.text() == "Autofit-ON" else "Autofit-OFF")
    #     self.tab_change_signal.emit(f"vol-fit$autofit${self.selected_expiry_date}${'true' if self.autofit_button.text() == 'Autofit-OFF' else 'false'}")
    #     self.repaint(True)

    def handle_trade_status_button_clicked(self, put_instrument, call_instrument, button):
        print(f"Trade status button clicked for put instrument {put_instrument} and call instrument {call_instrument} and button {button.text()}")
        # Insert any logic you'd like to execute here
        if button.text() == "X":
            self.tab_change_signal.emit(f"trade-status${put_instrument}$true")
            self.tab_change_signal.emit(f"trade-status${call_instrument}$true")
            button.setText("T")
        else:    
            self.tab_change_signal.emit(f"trade-status${put_instrument}$false")
            self.tab_change_signal.emit(f"trade-status${call_instrument}$false")
            button.setText("X")

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Instrument Info")
        self.setGeometry(100, 100, 900, 600)

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_layout = QHBoxLayout()

        self.base_price_label = QLabel("BP: 0.0000")
        self.forward_price_label = QLabel("FP: 0.0000")
        
        self.base_price_label.setFixedWidth(90)
        self.forward_price_label.setFixedWidth(90)

        self.expiry_layout.addWidget(self.base_price_label)
        self.expiry_layout.addWidget(self.forward_price_label)
        self.expiry_dropdown = MultiSelectComboBox()
        self.expiry_dropdown.setFixedWidth(130)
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


        # Autofitting button
        # self.autofit_button = QPushButton("Autofit-OFF")
        # self.autofit_button.setFixedWidth(100)
        # self.autofit_button.clicked.connect(self.on_autofit_button_clicked)
        # self.expiry_layout.addWidget(self.autofit_button, alignment=Qt.AlignmentFlag.AlignLeft)

        # ATM center button
        self.atm_button = QPushButton("Center ATM")
        self.atm_button.setFixedWidth(100)
        self.atm_button.clicked.connect(self.center_atm_strikes)
        self.expiry_layout.addWidget(self.atm_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.instrument_info_layout.addLayout(self.expiry_layout)

        # self.vol_table_widget = VolParamsTable()
        # self.vol_table_widget.vol_param_changed_signal.connect(self.handle_vol_param_changed)
        # self.instrument_info_layout.addWidget(self.vol_table_widget)
    
        self.instrument_info_table_widget = self.create_table_widget()        
        self.instrument_info_layout.addWidget(self.instrument_info_table_widget)

        save_shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        save_shortcut.activated.connect(self.on_multiplier_changed)

        # Column preset hotkeys (F1, F2, F3, F4, etc.)
        for key in COLUMN_PRESETS.keys():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda k=key: self.apply_column_preset(k))

        self.strike_column_idx = [col[0] for col in COLUMN_CONFIG].index("Strike")

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            field_types=FIELD_TYPES,
            header_font_size=8,
            usd_price_decimals=USD_MODE_PRICE_DECIMALS
        )

    def update_instruments_info(self, instruments_info: InstrumentInfoExpiryUI):
        self.base_price = instruments_info.mInstrumentInfo[0].mBasePrice
        self.forward_price = instruments_info.mInstrumentInfo[0].mForwardPrice
        expiry = instruments_info.mExpiryDate
        for i in range(instruments_info.mCount):
            instrument_info = instruments_info.mInstrumentInfo[i]
            if instrument_info.mIsOption != 1:
                continue
            strike = int(100 * instrument_info.mStrikePrice)
            is_call = int(instrument_info.mIsCall)
            self.data.setdefault(expiry, {}).setdefault(strike, {0: None, 1: None})[1 - is_call] = instrument_info
        self.repaint()

    def on_multiplier_changed(self):
        self.usd_price_mode = not self.usd_price_mode
        self.price_mode_button.setText("USD" if self.usd_price_mode else "BTC")
        self.instrument_info_table_widget.set_price_mode(self.usd_price_mode)
        self.repaint()

    def on_quantity_mode_changed(self):
        self.coin_quantity_mode = not self.coin_quantity_mode
        self.quantity_mode_button.setText("Coin" if self.coin_quantity_mode else "Raw")
        self.repaint(True)

    def set_simulation(self):
        self.is_simulation = True

    def add_expiry_dropdown(self, expiry_date: str):
        """
        Updates the expiry dropdown with available expiry dates.
        """
        print(f"Adding expiry dropdown: {expiry_date}")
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
        print(f"Selected items: {selected_items}")
        if selected_items:
            # Store single selected expiry date
            self.selected_expiry_dates = set(int(item) for item in selected_items)
            # self.expiry_dropdown.set_text(", ".join(selected_items))
            self.repaint(True)
            print(f"Selected expiry dates: {selected_items}")
            self.tab_change_signal.emit(f"ui$instrument_info${",".join(str(item) for item in selected_items)}")

    def on_delta_range_changed(self, min_val, max_val):
        """Called when delta range changes"""
        self.delta_min = min_val
        self.delta_max = max_val
        self.repaint(True)

    def set_current_atm_strikes(self, data):
        # Find the two strikes whose call delta are closest to 0.50 (ATM)
        deltas = []
        for strike_price in sorted(data.keys()):
            call_info = data[strike_price][0]
            if call_info and hasattr(call_info, 'mDelta'):
                deltas.append((abs(call_info.mDelta - 0.50), strike_price))
        # Sort by closeness to 0.50 and pick up to two closest strikes
        deltas.sort()
        self.current_atm_strikes = [strike for _, strike in deltas[:1]]

    def _get_cell_value(self, col_name, field_type, field_name, source, apply_multiplier, call_info, put_info, strike_price, price_multiplier, qty_multiplier):
        """Get the value for a cell, handling calculated fields and regular fields."""
        # Check if this is a calculated field
        if col_name in CALCULATED_FIELDS:
            return CALCULATED_FIELDS[col_name](call_info, put_info, price_multiplier)
        
        # Handle strike column
        if source == "strike" and col_name == "Strike":
            return strike_price / 100
        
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
        elif col_name == "Strike":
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

    # === BaseTableWindow abstract method implementations ===
    
    def get_cell_value(self, col_config: tuple, data_obj, **context) -> any:
        """Implementation of BaseTableWindow.get_cell_value for instruments info."""
        col_name, field_type, source, field_name, apply_multiplier, *_ = col_config
        call_info = context.get('call_info')
        put_info = context.get('put_info')
        strike_price = context.get('strike_price')
        multiplier = context.get('multiplier', 1)
        
        return self._get_cell_value(
            col_name, field_name, source, apply_multiplier,
            call_info, put_info, strike_price, multiplier
        )
    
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

    def repaint(self, force=False):
        if time.time() - self.last_updated < REFRESH_INTERVAL and not force:
            return
        self.last_updated = time.time()
        if len(self.selected_expiry_dates) == 0:
            print(f"No data for expiry date: {self.selected_expiry_date} {sorted(self.data.keys())}")
            self.instrument_info_table_widget.setRowCount(0)
            self.instrument_info_table_widget.update()
            return
        data = {}
        # print(f"Repainting instruments info for expiry dates: {self.selected_expiry_dates}")
        for expiry_date in self.selected_expiry_dates:
            if int(expiry_date) not in self.data:
                continue
            expiry_data = self.data[int(expiry_date)]
            data[expiry_date] = {strike_price: strike_data for strike_price, strike_data in expiry_data.items()}
            for strike_price in sorted(expiry_data.keys()):
                strike_data = expiry_data[strike_price]
                call_info = strike_data[0]
                if call_info and hasattr(call_info, 'mDelta'):
                    call_delta = call_info.mDelta    
                    if not (self.delta_min <= call_delta <= self.delta_max):
                        data[expiry_date].pop(strike_price)

        # print(f"Data after delta filter: {data.keys()} ")
        # for expiry_date in data.keys():
        #     print(f"Expiry date: {expiry_date} {len(data[expiry_date])}")

        # Filter data based on delta range
        for expiry_date in data.keys():
            for strike_price in sorted(data[expiry_date].keys()):
                strike_data = data[expiry_date][strike_price]
                call_info = strike_data[0]
                
                # Filter by call delta range
                if call_info and hasattr(call_info, 'mDelta'):
                    call_delta = call_info.mDelta
                    if not (self.delta_min <= call_delta <= self.delta_max):
                        data[expiry_date].pop(strike_price)

        index = 0        
        self.base_price_label.setText(f"BP: {self.base_price:.1f}")
        self.forward_price_label.setText(f"FP: {self.forward_price:.1f}")

        if self.instrument_info_table_widget.rowCount() != sum(len(expiry_data) for expiry_data in data.values()):
            self.instrument_info_table_widget.setRowCount(sum(len(expiry_data) for expiry_data in data.values()))
        
        # self.set_current_atm_strikes(data)
        for expiry_date in data.keys():
            for strike_price in sorted(data[expiry_date].keys()):
                call_info = data[expiry_date][strike_price][0]
                put_info = data[expiry_date][strike_price][1]
                if call_info is None or put_info is None:
                    continue

                price_multiplier = self.base_price if self.usd_price_mode else 1
                # Quantity multiplier: 1/price to convert USD qty to coin, or 1 for raw
                qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1
                is_atm_strike = strike_price in self.current_atm_strikes
                
                # Iterate through all columns using COLUMN_CONFIG
                for col_idx, (col_name, field_type, source, field_name, apply_multiplier, color, *_) in enumerate(COLUMN_CONFIG):
                    # Handle button columns
                    if field_type == "button":
                        if source == "trade":
                            ## TODO check if only one instrument is tradeable
                            button_text = "T" if call_info.mIsTradeable and put_info.mIsTradeable else "X"
                            trade_button = QPushButton(button_text)
                            trade_button.clicked.connect(
                                lambda _checked=False, put_instrument=put_info.mToken, call_instrument=call_info.mToken, button=trade_button: 
                                self.handle_trade_status_button_clicked(put_instrument, call_instrument, button)
                            )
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
                        self.instrument_info_table_widget.setCellWidget(index, col_idx, trade_button)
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

        # first_strike = sorted(data.keys())[0]
        # fitted_vol_params = data[first_strike][0].mVolParamsFitted
        # fair_vol_params = data[first_strike][0].mVolParamsFair
        # self.vol_table_widget.update_params(self.selected_expiry_date, fitted_vol_params, fair_vol_params)
        # self.autofit_button.setText("Autofit-ON" if data[first_strike][0].mIsAutofit == 1 else "Autofit-OFF")

        self.instrument_info_table_widget.update()
    
    def center_atm_strikes(self):
        """
        Scroll the table to center the ATM strikes in the viewport.
        """                
        if int(self.selected_expiry_date) not in self.data or not self.current_atm_strikes:
            return
        
        # Search through table rows to find ATM strike
        atm_row_index = None
        for row in range(self.instrument_info_table_widget.rowCount()):
            item = self.instrument_info_table_widget.item(row, self.strike_column_idx)
            if item:
                # Strike is displayed as divided by 100, so multiply back
                try:
                    strike_value = int(float(item.text()) * 100)
                    if strike_value in self.current_atm_strikes:
                        atm_row_index = row
                        break
                except (ValueError, AttributeError):
                    continue
        
        if atm_row_index is not None:
            print(f"Scrolling to ATM row {atm_row_index}")
            # Scroll to position the ATM strike in the middle of the viewport
            self.instrument_info_table_widget.scrollToItem(
                self.instrument_info_table_widget.item(atm_row_index, self.strike_column_idx),
                CopyableTableWidget.ScrollHint.PositionAtCenter
            )

    def apply_column_preset(self, preset_key: str):
        """
        Apply a column visibility preset from COLUMN_PRESETS.
        
        :param preset_key: The hotkey name (e.g., 'F1', 'F2')
        """
        preset = COLUMN_PRESETS.get(preset_key)
        
        for col_idx in range(self.instrument_info_table_widget.columnCount()):
            col_name = self.instrument_info_table_widget.horizontalHeaderItem(col_idx).text()
            
            if preset is None:
                # None means show all columns
                self.instrument_info_table_widget.setColumnHidden(col_idx, False)
            else:
                # Show only columns in the preset set
                self.instrument_info_table_widget.setColumnHidden(col_idx, col_name not in preset)
