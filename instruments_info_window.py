from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem, QHBoxLayout, QRadioButton, QLabel, QButtonGroup, QPushButton
from PyQt6.QtCore import pyqtSignal, QDateTime, Qt
from PyQt6.QtGui import QFont, QColor, QKeySequence, QShortcut
import time
from dropdown_selector import MultiSelectComboBox
from range_slider import RangeSlider

CALL_SUBSCRIPT_UNICODE = "\u1D9C"
PUT_SUBSCRIPT_UNICODE = "\u209A"


class InstrumentsInfoWindow(QWidget):
    data = {}
    selected_expiry_date = 0
    last_updated = 0
    REFRESH_INTERVAL = 1.0 # seconds
    tab_change_signal = pyqtSignal(str)
    is_simulation = False
    # Delta filter range (min, max)
    delta_min = 0.0
    delta_max = 1.0
    
    # Field type definitions for consistent formatting
    FIELD_TYPES = {  # width, decimal_places, value_type
        "gamma":        (46, 4, 'float'),  # Gamma values
        "delta":        (45, 2, 'float'),  # Delta values
        "vega":         (45, 2, 'float'),  # Vega values
        "theta":        (45, 1, 'float'),  # Theta values
        "volatility":   (45, 1, 'percentage'),  # IV, Fair IV values
        "price":        (50, 4, 'float'),  # Bid, Ask, Fair Price
        "position":     (35, 1, 'float'),  # Position size
        "strike":       (60, 0, 'string'),  # Strike price (special formatting)
        "button":       (50, 0, 'string'),  # Trade buttons
    }
    
    # Column configuration: (name, field_type, source, field_name, apply_multiplier, color, tooltip)
    # field_type: 'greek', 'volatility', 'price', 'position', or 'strike'
    # source: 'call', 'put', or 'strike'
    # field_name: attribute name from InstrumentInfoUI struct
    # apply_multiplier: whether to apply USD/BTC multiplier
    # color: background color for the column
    # tooltip: description shown on hover
    COLUMN_CONFIG = [
        (f"Buy{CALL_SUBSCRIPT_UNICODE}",      "button",     "call",   None,            None,  None, "Buy call option"),
        (f"Sell{CALL_SUBSCRIPT_UNICODE}",     "button",     "call",   None,            None,  None, "Sell call option"),
        (f"Gamma{CALL_SUBSCRIPT_UNICODE}",    "gamma",      "call",   "mGamma",        False, None, "Call Gamma: rate of change of delta"),
        (f"Theta{CALL_SUBSCRIPT_UNICODE}",    "theta",      "call",   "mTheta",        False, None, "Call Theta: time decay per day"),
        (f"TbidIV{CALL_SUBSCRIPT_UNICODE}",   "volatility", "call",   "mTargetIvBid",  False, None, "Call target implied volatility at bid price"),
        (f"BidP{CALL_SUBSCRIPT_UNICODE}",     "price",      "call",   "mBidPrice",     True,  None, "Call bid price (green if TV < bid)"),
        (f"TVBid{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairBidPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair bid price)"),
        (f"TV{CALL_SUBSCRIPT_UNICODE}",       "price",      "call",   "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair price)"),
        (f"TVAsk{CALL_SUBSCRIPT_UNICODE}",    "price",      "call",   "mFairAskPrice", True,  Qt.GlobalColor.lightGray, "Call theoretical value (fair ask price)"),
        (f"AskP{CALL_SUBSCRIPT_UNICODE}",     "price",      "call",   "mAskPrice",     True,  None, "Call ask price (red if TV > ask)"),
        (f"TAskIV{CALL_SUBSCRIPT_UNICODE}",   "volatility", "call",   "mTargetIvAsk",  False, None, "Call target implied volatility at ask price"),
        (f"Vega{CALL_SUBSCRIPT_UNICODE}",     "vega",      "call",    "mVega",         False, QColor(173, 216, 230), "Call Vega: sensitivity to volatility"),
        (f"Delta{CALL_SUBSCRIPT_UNICODE}",    "delta",      "call",   "mDelta",        False, QColor(173, 216, 230), "Call Delta: price sensitivity to underlying"),
        (f"Pos{CALL_SUBSCRIPT_UNICODE}",      "position",   "call",   "mPositionSize", False, None, "Call position (green=long, red=short)"),
        ("Strike",                            "strike",     "strike", None,            False, Qt.GlobalColor.yellow, "Strike price (ATM strikes highlighted)"),
        (f"Fit_IV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFittedIv",     False, None, "Put fitted implied volatility"),
        (f"FairIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFairIv",       False, None, "Put fair implied volatility"),
        (f"Pos{PUT_SUBSCRIPT_UNICODE}",       "position",   "put",    "mPositionSize", False, None, "Put position (green=long, red=short)"),
        (f"Delta{PUT_SUBSCRIPT_UNICODE}",     "delta",      "put",    "mDelta",        False, None, "Put Delta: price sensitivity to underlying"),
        (f"Vega{PUT_SUBSCRIPT_UNICODE}",      "vega",       "put",    "mVega",         False, QColor(173, 216, 230), "Put Vega: sensitivity to volatility"),
        (f"TbidIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mTargetIvBid",  False, None, "Put target implied volatility at bid price"),
        (f"BidP{PUT_SUBSCRIPT_UNICODE}",      "price",      "put",    "mBidPrice",     True,  None, "Put bid price (green if TV < bid)"),
        (f"TVBid{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairBidPrice", True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair bid price)"),
        (f"TV{PUT_SUBSCRIPT_UNICODE}",        "price",      "put",    "mFairPrice",    True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair price)"),
        (f"TVAsk{PUT_SUBSCRIPT_UNICODE}",     "price",      "put",    "mFairAskPrice", True,  Qt.GlobalColor.lightGray, "Put theoretical value (fair ask price)"),
        (f"AskP{PUT_SUBSCRIPT_UNICODE}",      "price",      "put",    "mAskPrice",     True,  None, "Put ask price (red if TV > ask)"),
        (f"TAskIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mTargetIvAsk",  False, None, "Put target implied volatility at ask price"),
        (f"Theta{PUT_SUBSCRIPT_UNICODE}",     "theta",      "put",   "mTheta",         False, None, "Put Theta: time decay per day"),
        (f"Buy{PUT_SUBSCRIPT_UNICODE}",       "button",     "put",    None,            None,  None, "Buy put option"),
        (f"Sell{PUT_SUBSCRIPT_UNICODE}",      "button",     "put",    None,            None,  None, "Sell put option"),
    ]
    
    base_price = 0
    forward_price = 0
    multiplier = True
    
    # Generate derived attributes with width and decimal places from field types
    @classmethod
    def _get_width_decimals_type(cls, field_type):
        return cls.FIELD_TYPES[field_type]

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
        self.time_label = QLabel("Time: 00:00:00")
        self.base_price_label = QLabel("BP: 0.0000")
        self.forward_price_label = QLabel("FP: 0.0000")
        self.time_label.setFixedWidth(150)
        self.base_price_label.setFixedWidth(110)
        self.forward_price_label.setFixedWidth(110)
        self.expiry_layout.addWidget(self.time_label)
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

    def create_table_widget(self) -> QTableWidget:
        widget = QTableWidget()
        widget.setFont(QFont("Arial", 8))
        widget.setStyleSheet("background-color: white;") 

        # set the horizontal columns
        widget.setColumnCount(len(self.COLUMN_CONFIG))
        widget.setHorizontalHeaderLabels([col[0] for col in self.COLUMN_CONFIG])
        
        # Set column widths and tooltips from field type configuration
        for i, col_config in enumerate(self.COLUMN_CONFIG):
            field_type = col_config[1]
            tooltip = col_config[6] if len(col_config) > 6 else ""
            width, _, _ = self._get_width_decimals_type(field_type)
            widget.setColumnWidth(i, width)
            
            # Set tooltip for the header item
            if tooltip:
                header_item = widget.horizontalHeaderItem(i)
                if header_item is None:
                    header_item = QTableWidgetItem(col_config[0])
                    widget.setHorizontalHeaderItem(i, header_item)
                header_item.setToolTip(tooltip)

        # set the vertical rows
        widget.verticalHeader().setVisible(False)
        widget.verticalHeader().setDefaultSectionSize(20)

        widget.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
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
        elif field_type == "volatility":
            # Display volatility as percentage
            return f"{value * 100:.{decimal_places}f}%"
        elif field_type == "price":
            if value == 0:
                return ""  # Empty string for no prices
            return f"{value:.{decimal_places}f}" if self.multiplier else f"{value:.1f}"
        else:
            return f"{value:.{decimal_places}f}"

    def update_instruments_info(self, timestamp, instruments_info):
        self.time_label.setText(QDateTime.fromSecsSinceEpoch(timestamp, Qt.TimeSpec.UTC).toString("yyyy/MM/dd HH:mm:ss"))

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

    def repaint(self, force=False):
        if time.time() - self.last_updated < self.REFRESH_INTERVAL and not force:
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
        
        # Find the two nearest strikes to ATM (call delta = 0.50)
        atm_strikes = []
        min_delta_diff = float('inf')
        
        for strike_price in sorted(data.keys()):
            call_info = data[strike_price][0]
            if call_info and hasattr(call_info, 'mDelta'):
                delta_diff = abs(call_info.mDelta - 0.50)
                if delta_diff < min_delta_diff or len(atm_strikes) < 2:
                    if len(atm_strikes) < 2:
                        atm_strikes.append(strike_price)
                        atm_strikes.sort()
                        min_delta_diff = max(abs(data[s][0].mDelta - 0.50) for s in atm_strikes)
                    elif delta_diff < min_delta_diff:
                        # Replace the one with larger delta difference
                        diffs = [(s, abs(data[s][0].mDelta - 0.50)) for s in atm_strikes]
                        max_diff_strike = max(diffs, key=lambda x: x[1])[0]
                        atm_strikes.remove(max_diff_strike)
                        atm_strikes.append(strike_price)
                        atm_strikes.sort()
                        min_delta_diff = max(abs(data[s][0].mDelta - 0.50) for s in atm_strikes)
            
        for strike_price in sorted(data.keys()):
            call_info = data[strike_price][0]
            put_info = data[strike_price][1]
            if call_info is None:
                print(f"No call info for strike price: {strike_price}")
                continue
            if put_info is None:
                print(f"No put info for strike price: {strike_price}")
                continue

            print(f"call_info.mToken: {call_info.mToken}")
            print(f"put_info.mToken: {put_info.mToken}")
            multiplier = 1 if self.multiplier else self.base_price
            
            # Check if this strike is one of the ATM strikes
            is_atm_strike = strike_price in atm_strikes
            
            # Iterate through all columns using COLUMN_CONFIG
            for col_idx, (col_name, field_type, source, field_name, apply_multiplier, color, *_) in enumerate(self.COLUMN_CONFIG):
                if source == "strike":
                    # Special formatting for strike price
                    strike_item = QTableWidgetItem(f"{strike_price/100}")
                    # Highlight ATM strikes in light gray, otherwise use configured color
                    if is_atm_strike:
                        strike_item.setBackground(Qt.GlobalColor.lightGray)
                    elif color is not None:
                        strike_item.setBackground(color)
                    self.instrument_info_table_widget.setItem(index, col_idx, strike_item)
                elif field_type == "button":
                    if not self.is_simulation:
                        continue  # Skip buttons in non-simulation mode
                    trade_button = QPushButton(col_name)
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
                            if value > 0:
                                item.setBackground(Qt.GlobalColor.green)
                            else:
                                item.setBackground(Qt.GlobalColor.red)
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
                        if source == "call" and call_info.mFairPrice > call_info.mAskPrice:
                            cell_color = Qt.GlobalColor.red
                        elif source == "put" and put_info.mFairPrice > put_info.mAskPrice:
                            cell_color = Qt.GlobalColor.red
                    
                    # Apply color if not already set by position coloring
                    if cell_color is not None and field_name != "mPositionSize":
                        item.setBackground(cell_color)
                    self.instrument_info_table_widget.setItem(index, col_idx, item)
            
            index += 1
        self.instrument_info_table_widget.update()
        
        # Store ATM strikes for centering functionality
        self.current_atm_strikes = atm_strikes
    
    def center_atm_strikes(self):
        """
        Scroll the table to center the ATM strikes in the viewport.
        """
        if not hasattr(self, 'current_atm_strikes') or not self.current_atm_strikes:
            return
        
        if int(self.selected_expiry_date) not in self.data:
            return
        
        data = self.data[int(self.selected_expiry_date)]
        sorted_strikes = sorted(data.keys())
        
        # Find the row index of the first ATM strike
        atm_row_index = None
        for idx, strike_price in enumerate(sorted_strikes):
            if strike_price in self.current_atm_strikes:
                atm_row_index = idx
                break
        
        if atm_row_index is not None:
            # Scroll to position the ATM strike in the middle of the viewport
            self.instrument_info_table_widget.scrollToItem(
                self.instrument_info_table_widget.item(atm_row_index, 0),
                QTableWidget.ScrollHint.PositionAtCenter
            )