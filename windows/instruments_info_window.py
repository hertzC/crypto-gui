from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTableWidgetItem, QHBoxLayout, QLabel, QButtonGroup, QPushButton
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QKeySequence, QShortcut
import time
from widgets.dropdown_selector import MultiSelectComboBox
from widgets.range_slider import RangeSlider
from widgets.copyable_table_widget import CopyableTableWidget
from config.instruments_info_config import (
    FIELD_TYPES,
    COLUMN_CONFIG,
    DEFAULT_DELTA_MIN,
    DEFAULT_DELTA_MAX,
    REFRESH_INTERVAL
)


class InstrumentsInfoWindow(QWidget):
    data = {}
    selected_expiry_date = 0
    last_updated = 0
    tab_change_signal = pyqtSignal(str)
    is_simulation = False
    # Delta filter range (min, max)
    delta_min = DEFAULT_DELTA_MIN
    delta_max = DEFAULT_DELTA_MAX
    current_atm_strikes = []
    
    base_price = 0
    forward_price = 0
    multiplier = True
    
    # Generate derived attributes with width and decimal places from field types
    @staticmethod
    def _get_width_decimals_type(field_type):
        return FIELD_TYPES[field_type]

    def handle_trade_button_clicked(self, row, token, buy):
        # This is the method triggered by the Trade Put button
        print(f"Trade button clicked in row {row} for token {token} and buy {buy}")
        # Insert any logic you'd like to execute here
        self.tab_change_signal.emit(f"ui$trade${'buy' if buy else 'sell'}${token}")


    def __init__(self, geometry):
        super().__init__()
        self.setWindowTitle("Instrument Info")
        self.setGeometry(geometry)

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_layout = QHBoxLayout()
        self.expiry_radio_group = QButtonGroup(self)
        self.expiry_radio_buttons = []
        self.base_price_label = QLabel("BP: 0.0000")
        self.forward_price_label = QLabel("FP: 0.0000")
        
        self.base_price_label.setFixedWidth(110)
        self.forward_price_label.setFixedWidth(110)

        self.expiry_layout.addWidget(self.base_price_label)
        self.expiry_layout.addWidget(self.forward_price_label)
        self.expiry_dropdown = MultiSelectComboBox()
        self.expiry_dropdown.setFixedWidth(130)
        # Connect to handle selection changes
        self.expiry_dropdown.list_view.itemChanged.connect(self.on_expiry_dropdown_changed)
        self.expiry_layout.addWidget(self.expiry_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)

        self.multiplier_button = QPushButton("USD" if self.multiplier else "BTC")
        self.multiplier_button.setFixedWidth(80)
        self.multiplier_button.clicked.connect(self.on_multiplier_changed)
        self.expiry_layout.addWidget(self.multiplier_button, alignment=Qt.AlignmentFlag.AlignLeft)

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

        # ATM center button
        self.atm_button = QPushButton("Center ATM")
        self.atm_button.setFixedWidth(100)
        self.atm_button.clicked.connect(self.center_atm_strikes)
        self.expiry_layout.addWidget(self.atm_button, alignment=Qt.AlignmentFlag.AlignLeft)

        self.instrument_info_table_widget = self.create_table_widget()        
        self.instrument_info_layout.addLayout(self.expiry_layout)
        self.instrument_info_layout.addWidget(self.instrument_info_table_widget)

        save_shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        save_shortcut.activated.connect(self.on_multiplier_changed)

        self.strike_column_idx = [col[0] for col in COLUMN_CONFIG].index("Strike")

    def create_table_widget(self) -> CopyableTableWidget:
        widget = CopyableTableWidget(
            columns=[col[0] for col in COLUMN_CONFIG],
            column_config=COLUMN_CONFIG,
            field_types_getter=self._get_width_decimals_type
        )
        return widget

    def format_cell_value(self, value, field_type):
        """
        Format a cell value based on the field type configuration.
        Returns a formatted string.
        """
        _, decimal_places, value_type = self._get_width_decimals_type(field_type)
        if value_type == "string":
            # Special formatting (like Strike which needs custom handling)
            return str(round(value, decimal_places))
        elif value_type == "percentage":
            # Display volatility as percentage
            return f"{value * 100:.{decimal_places}f}%"
        elif field_type == "price":
            if value == 0:
                return ""  # Empty string for no prices
            return f"{value:.{decimal_places}f}" if self.multiplier else f"{value:.1f}"
        else:
            return f"{value:.{decimal_places}f}"

    def update_instruments_info(self, timestamp, instruments_info):
        self.base_price = instruments_info.mBasePrice
        self.forward_price = instruments_info.mForwardPrice
        if instruments_info.mIsOption == 1:
            expiry = instruments_info.mExpiryDate
            strike = int(100 * instruments_info.mStrikePrice)
            is_call = int(instruments_info.mIsCall)

            if expiry not in self.data:
                self.data[expiry] = {}
            if strike not in self.data[expiry]:
                self.data[expiry][strike] = {0: None, 1: None}
            self.data[expiry][strike][1-is_call] = instruments_info
            self.repaint()

    def on_multiplier_changed(self):
        self.multiplier = not self.multiplier
        self.multiplier_button.setText("USD" if self.multiplier else "BTC")
        self.repaint()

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
                self.selected_expiry_date = int(expiry_date)
            # self.expiry_dropdown.set_default_text()

    def on_expiry_dropdown_changed(self):
        """
        Slot called when the expiry dropdown selection changes.
        """
        selected_items = self.expiry_dropdown.getCheckedItems()
        if selected_items:
            # Store single selected expiry date
            self.selected_expiry_date = int(selected_items[0])
            self.expiry_dropdown.set_text(selected_items[0])
            self.repaint(True)
            self.tab_change_signal.emit(f"ui$tab$instrument_info${selected_items[0]}")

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
        self.current_atm_strikes = [strike for _, strike in deltas[:2]]

    def repaint(self, force=False):
        if time.time() - self.last_updated < REFRESH_INTERVAL and not force:
            return
        self.last_updated = time.time()
        if int(self.selected_expiry_date) not in self.data:
            print(f"No data for expiry date: {self.selected_expiry_date} {sorted(self.data.keys())}")
            self.instrument_info_table_widget.setRowCount(0)
            self.instrument_info_table_widget.update()
            return
        data = self.data[int(self.selected_expiry_date)]

        # Filter data based on delta range
        for strike_price in sorted(data.keys()):
            strike_data = data[strike_price]
            call_info = strike_data[0]
            
            # Filter by call delta range
            if call_info and hasattr(call_info, 'mDelta'):
                call_delta = call_info.mDelta
                if not (self.delta_min <= call_delta <= self.delta_max):
                    data.pop(strike_price)

        index = 0        
        self.base_price_label.setText(f"BP: {self.base_price:.4f}")
        self.forward_price_label.setText(f"FP: {self.forward_price:.4f}")
        # print(f"Repainting instruments info table with {sorted_data} {self.selected_expiry_date}")

        if self.instrument_info_table_widget.rowCount() != len(data):
            self.instrument_info_table_widget.setRowCount(len(data))
        
        self.set_current_atm_strikes(data)

        for strike_price in sorted(data.keys()):
            call_info = data[strike_price][0]
            put_info = data[strike_price][1]
            if call_info is None:
                print(f"No call info for strike price: {strike_price}")
                continue
            if put_info is None:
                print(f"No put info for strike price: {strike_price}")
                continue

            # print(f"call_info.mToken: {call_info.mToken}")
            # print(f"put_info.mToken: {put_info.mToken}")
            multiplier = 1 if self.multiplier else self.base_price
            
            # Check if this strike is one of the ATM strikes
            is_atm_strike = strike_price in self.current_atm_strikes
            
            # Iterate through all columns using COLUMN_CONFIG
            for col_idx, (col_name, field_type, source, field_name, apply_multiplier, color, *_) in enumerate(COLUMN_CONFIG):
                if source == "strike":
                    # Special formatting for strike price
                    strike_item = QTableWidgetItem(f"{strike_price/100}")
                    # Highlight ATM strikes in light gray, otherwise use configured color
                    strike_item.setBackground(Qt.GlobalColor.lightGray if is_atm_strike else color if color is not None else strike_item.background())
                    self.instrument_info_table_widget.setItem(index, col_idx, strike_item)
                elif field_type == "button":
                    if not self.is_simulation:
                        continue  # Skip buttons in non-simulation mode
                    trade_button = QPushButton(col_name[0])
                    token = call_info.mToken if source == "call" else put_info.mToken
                    trade_button.clicked.connect(lambda _checked=False, row=index, token=token, buy=col_name[0] == "B": self.handle_trade_button_clicked(row, token, buy))
                    self.instrument_info_table_widget.setCellWidget(index, col_idx, trade_button)
                else:
                    # Get the appropriate info object (call or put)
                    info_obj = call_info if source == "call" else put_info
                    value = getattr(info_obj, field_name)
                    
                    # Apply multiplier if needed
                    if apply_multiplier:
                        value *= multiplier

                    # Special handling for position fields - show empty for zero, color for long/short
                    if field_name == "mPositionSize":
                        if value == 0:
                            item = QTableWidgetItem("")
                        else:
                            item = QTableWidgetItem(self.format_cell_value(value, field_type))
                            # Green for long (positive), red for short (negative)
                            item.setBackground(Qt.GlobalColor.green if value > 0 else Qt.GlobalColor.red)
                    else:
                        item = QTableWidgetItem(self.format_cell_value(value, field_type))
                    
                    # Determine cell color based on bid/ask vs TV comparison
                    cell_color = color
                    if field_name == "mBidPrice":
                        # Highlight bid if TV < bid (we can sell above fair value)
                        if source == "call" and call_info.mFairPrice < call_info.mBidPrice:
                            cell_color = Qt.GlobalColor.green
                        elif source == "put" and put_info.mFairPrice < put_info.mBidPrice:
                            cell_color = Qt.GlobalColor.green
                    elif field_name == "mAskPrice":
                        # Highlight ask if TV > ask (we can buy below fair value)
                        if source == "call" and call_info.mFairPrice > call_info.mAskPrice and call_info.mAskPrice != 0:
                            cell_color = Qt.GlobalColor.red
                        elif source == "put" and put_info.mFairPrice > put_info.mAskPrice and put_info.mAskPrice != 0:
                            cell_color = Qt.GlobalColor.red
                    
                    # Apply color if not already set by position coloring
                    if cell_color is not None and field_name != "mPositionSize":
                        item.setBackground(cell_color)
                    self.instrument_info_table_widget.setItem(index, col_idx, item)
            
            index += 1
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