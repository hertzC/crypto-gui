from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem
from PyQt6.QtWidgets import QHBoxLayout, QRadioButton, QLabel, QButtonGroup, QPushButton
from PyQt6.QtCore import pyqtSignal, QDateTime, Qt
from PyQt6.QtGui import QFont
import time

from PyQt6.QtGui import QKeySequence, QShortcut

CALL_SUBSCRIPT_UNICODE = "\u1D9C"
PUT_SUBSCRIPT_UNICODE = "\u209A"


class InstrumentsInfoWindow(QWidget):
    data = {}
    selected_expiry_date = 0
    last_updated = 0
    REFRESH_INTERVAL = 1.0 # seconds
    tab_change_signal = pyqtSignal(str)
    
    # Field type definitions for consistent formatting
    FIELD_TYPES = {
        "greek":        (45, 4, 'float'),  # Greek values (Delta, Gamma, Theta, Vega)
        "volatility":   (45, 4, 'percentage'),  # IV, Fair IV values
        "price":        (50, 4, 'float'),  # Bid, Ask, Fair Price
        "position":     (45, 1, 'float'),  # Position size
        "strike":       (60, 0, 'string'),  # Strike price (special formatting)
    }
    
    # Column configuration: (name, field_type, source, field_name, apply_multiplier)
    # field_type: 'greek', 'volatility', 'price', 'position', or 'strike'
    # source: 'call', 'put', or 'strike'
    # field_name: attribute name from InstrumentInfoUI struct
    # apply_multiplier: whether to apply USD/BTC multiplier
    COLUMN_CONFIG = [
        (f"Gamma{CALL_SUBSCRIPT_UNICODE}",    "greek",      "call",   "mGamma",        False, None),
        (f"Theta{CALL_SUBSCRIPT_UNICODE}",    "greek",      "call",   "mTheta",        False, None),
        (f"Fit_IV{CALL_SUBSCRIPT_UNICODE}",   "volatility", "call",   "mIV",           False, None),
        (f"FairIV{CALL_SUBSCRIPT_UNICODE}",   "volatility", "call",   "mFairIV",       False, None),
        (f"BidP{CALL_SUBSCRIPT_UNICODE}",     "price",      "call",   "mBidPrice",     True,  None),
        (f"TV{CALL_SUBSCRIPT_UNICODE}",       "price",      "call",   "mFairPrice",    True,  Qt.GlobalColor.lightGray),
        (f"AskP{CALL_SUBSCRIPT_UNICODE}",     "price",      "call",   "mAskPrice",     True,  None),
        (f"Vega{CALL_SUBSCRIPT_UNICODE}",     "greek",      "call",   "mVega",         False, None),
        (f"Delta{CALL_SUBSCRIPT_UNICODE}",    "greek",      "call",   "mDelta",        False, None),
        (f"Pos{CALL_SUBSCRIPT_UNICODE}",      "position",   "call",   "mPositionSize", False, None),
        ("Strike",                            "strike",     "strike", None,            False, Qt.GlobalColor.yellow),  # Special formatting (divide by 100)
        (f"Pos{PUT_SUBSCRIPT_UNICODE}",       "position",   "put",    "mPositionSize", False, None),
        (f"Delta{PUT_SUBSCRIPT_UNICODE}",     "greek",      "put",    "mDelta",        False, None),
        (f"BidP{PUT_SUBSCRIPT_UNICODE}",      "price",      "put",    "mBidPrice",     True,  None),
        (f"TV{PUT_SUBSCRIPT_UNICODE}",        "price",      "put",    "mFairPrice",    True,  Qt.GlobalColor.lightGray),
        (f"AskP{PUT_SUBSCRIPT_UNICODE}",      "price",      "put",    "mAskPrice",     True,  None),
        (f"Fit_IV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mIV",           False, None),
        (f"FairIV{PUT_SUBSCRIPT_UNICODE}",    "volatility", "put",    "mFairIV",       False, None)
    ]
    
    # Generate derived attributes with width and decimal places from field types
    @classmethod
    def _get_width_decimals_type(cls, field_type):
        return cls.FIELD_TYPES.get(field_type, (50, 2))
    
    spot_price = 0
    multiplier = True

    def __init__(self, geometry):
        super().__init__()
        self.setWindowTitle("Instrument Info")
        self.setGeometry(geometry)

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_radio_layout = QHBoxLayout()
        self.expiry_radio_group = QButtonGroup(self)
        self.expiry_radio_buttons = []
        self.time_label = QLabel("Time: 00:00:00")
        self.time_label.setFixedWidth(120)
        self.expiry_radio_layout.addWidget(self.time_label)
        self.multiplier_button = QPushButton("USD" if self.multiplier else "BTC")
        self.multiplier_button.setFixedWidth(80)
        self.multiplier_button.clicked.connect(self.on_multiplier_changed)
        self.expiry_radio_layout.addWidget(self.multiplier_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.expiry_label = QLabel("Expiry Date:")
        self.expiry_radio_layout.addWidget(self.expiry_label, alignment=Qt.AlignmentFlag.AlignLeft)

        self.instrument_info_table_widget = self.create_table_widget()        
        self.instrument_info_layout.addLayout(self.expiry_radio_layout)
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
        
        # Set column widths from field type configuration
        for i, col_config in enumerate(self.COLUMN_CONFIG):
            field_type = col_config[1]
            width, _, _ = self._get_width_decimals_type(field_type)
            widget.setColumnWidth(i, width)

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
        else:
            return f"{value:.{decimal_places}f}"

    def update_instruments_info(self, timestamp, instruments_info):
        self.time_label.setText(QDateTime.fromSecsSinceEpoch(timestamp, Qt.TimeSpec.UTC).toString("HH:mm:ss"))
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
        
    def add_expiry_radio_button(self, expiry_date):
        """
        Adds a radio button for the given expiry date if it doesn't already exist.
        """
        # Check if already exists
        for btn in self.expiry_radio_buttons:
            if btn == str(expiry_date):
                return  # Already exists, do not add again
        radio_btn = QRadioButton(str(expiry_date))
        self.expiry_radio_buttons.append(str(expiry_date))
        self.expiry_radio_group.addButton(radio_btn)
        self.expiry_radio_layout.addWidget(radio_btn)
        radio_btn.toggled.connect(self.on_expiry_radio_changed)
        # Optionally select if first
        if len(self.expiry_radio_buttons) == 1:
            radio_btn.setChecked(True)
            self.selected_expiry_date = radio_btn.text()
            # self.instrument_info_layout.repaint()

    def on_expiry_radio_changed(self):
        """
        Slot called when any of the expiry date radio buttons is selected.
        You can update the table filtering here.
        """
        checked_btn = self.expiry_radio_group.checkedButton()
        if checked_btn:
            selected_expiry = checked_btn.text()
            self.selected_expiry_date = selected_expiry
            self.repaint(True)
        self.tab_change_signal.emit(f"ui-tab-instrument_info-{self.selected_expiry_date}")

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
        index = 0
        # print(f"Repainting instruments info table with {sorted_data} {self.selected_expiry_date}")

        if self.instrument_info_table_widget.rowCount() != len(data):
            self.instrument_info_table_widget.setRowCount(len(data))
        for strike_price in sorted(data.keys()):
            call_info = data[strike_price][0]
            put_info = data[strike_price][1]
            if call_info is None:
                print(f"No call info for strike price: {strike_price}")
                continue
            if put_info is None:
                print(f"No put info for strike price: {strike_price}")
                continue
            
            multiplier = 1 if self.multiplier else call_info.mSpotPrice
            
            # Get theoretical values for comparison
            call_tv = call_info.mFairPrice * multiplier
            call_bid = call_info.mBidPrice * multiplier
            call_ask = call_info.mAskPrice * multiplier
            put_tv = put_info.mFairPrice * multiplier
            put_bid = put_info.mBidPrice * multiplier
            put_ask = put_info.mAskPrice * multiplier
            
            # Iterate through all columns using COLUMN_CONFIG
            for col_idx, (col_name, field_type, source, field_name, apply_multiplier, color) in enumerate(self.COLUMN_CONFIG):
                if source == "strike":
                    # Special formatting for strike price
                    strike_item = QTableWidgetItem(f"{strike_price/100}")
                    if color is not None:
                        strike_item.setBackground(color)
                    self.instrument_info_table_widget.setItem(index, col_idx, strike_item)
                else:
                    # Get the appropriate info object (call or put)
                    info_obj = call_info if source == "call" else put_info
                    value = getattr(info_obj, field_name)
                    
                    # Apply multiplier if needed
                    if apply_multiplier:
                        value *= multiplier

                    item = QTableWidgetItem(self.format_cell_value(value, field_type))
                    
                    # Determine cell color based on bid/ask vs TV comparison
                    cell_color = color
                    if field_name == "mBidPrice":
                        # Highlight bid if TV < bid (we can sell above fair value)
                        if source == "call" and call_tv < call_bid:
                            cell_color = Qt.GlobalColor.green
                        elif source == "put" and put_tv < put_bid:
                            cell_color = Qt.GlobalColor.green
                    elif field_name == "mAskPrice":
                        # Highlight ask if TV > ask (we can buy below fair value)
                        if source == "call" and call_tv > call_ask:
                            cell_color = Qt.GlobalColor.red
                        elif source == "put" and put_tv > put_ask:
                            cell_color = Qt.GlobalColor.red
                    
                    if cell_color is not None:
                        item.setBackground(cell_color)
                    self.instrument_info_table_widget.setItem(index, col_idx, item)
            
            index += 1
        self.instrument_info_table_widget.update()