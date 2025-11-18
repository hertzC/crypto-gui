from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem
from PyQt6.QtWidgets import QHBoxLayout, QRadioButton, QLabel, QButtonGroup, QPushButton
from PyQt6.QtCore import pyqtSignal, QDateTime, Qt
from PyQt6.QtGui import QFont
import time

from PyQt6.QtGui import QKeySequence, QShortcut




class InstrumentsInfoWindow(QWidget):
    data = {}
    selected_expiry_date = 0
    last_updated = 0
    REFRESH_INTERVAL = 1.0 # seconds
    tab_change_signal = pyqtSignal(str)
    
    # Column configuration: (name, width, decimal_places, source, field_name, apply_multiplier)
    # source: 'call', 'put', or 'strike'
    # field_name: attribute name from InstrumentInfoUI struct
    # apply_multiplier: whether to apply USD/BTC multiplier
    COLUMN_CONFIG = [
        ("Gamma",       45, 5, "call",      "mGamma",           False),
        ("Theta",       45, 1, "call",      "mTheta",           False),
        ("C_Fitted_IV", 45, 4, "call",      "mIV",              False),
        ("C_FairIV",    45, 4, "call",      "mFairIV",          False),
        ("C_Bid",       50, 4, "call",      "mBidPrice",        True),
        ("C_TV",        50, 4, "call",      "mFairPrice",       True),
        ("C_Ask",       50, 4, "call",      "mAskPrice",        True),
        ("Vega",        45, 1, "call",      "mVega",            False),
        ("C_Delta",     45, 3, "call",      "mDelta",           False),
        ("C_Pos",       45, 2, "call",      "mPositionSize",    False),
        ("Strike",      60, 0, "strike",    None,               False),  # Special formatting (divide by 100)
        ("P_Pos",       45, 2, "put",       "mPositionSize",    False),
        ("P_Delta",     45, 3, "put",       "mDelta",           False),
        ("P_Bid",       50, 4, "put",       "mBidPrice",        True),
        ("P_TV",        50, 4, "put",       "mFairPrice",       True),
        ("P_Ask",       50, 4, "put",       "mAskPrice",        True),
        ("P_Fitted_IV", 45, 4, "put",       "mIV",              False),
        # Gamma, Theta, Vega are same for European options
        ("P_FairIV",    45, 4, "put",       "mFairIV",          False)
    ]
    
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
        self.expiry_radio_layout.addWidget(self.time_label)
        self.multiplier_button = QPushButton("USD" if self.multiplier else "BTC")
        self.multiplier_button.clicked.connect(self.on_multiplier_changed)
        self.expiry_radio_layout.addWidget(self.multiplier_button)
        self.expiry_label = QLabel("Expiry Date:")
        self.expiry_radio_layout.addWidget(self.expiry_label)


        self.instrument_info_table_widget = QTableWidget()
        self.instrument_info_table_widget.setFont(QFont("Arial", 8))
        self.instrument_info_table_widget.setColumnCount(len(self.COLUMN_CONFIG))
        self.instrument_info_table_widget.setHorizontalHeaderLabels([col[0] for col in self.COLUMN_CONFIG])
        self.instrument_info_table_widget.verticalHeader().setVisible(False)
        self.instrument_info_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        # Set column widths from configuration
        for i, col_config in enumerate(self.COLUMN_CONFIG):
            self.instrument_info_table_widget.setColumnWidth(i, col_config[1])
        self.instrument_info_table_widget.setRowHeight(0, 20)
        self.instrument_info_layout.addLayout(self.expiry_radio_layout)
        self.instrument_info_layout.addWidget(self.instrument_info_table_widget)

    def format_cell_value(self, value, decimal_places=None):
        if decimal_places is None:
            # Special formatting (like Strike which needs custom handling)
            return str(value)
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
            
            # Iterate through all columns using COLUMN_CONFIG
            for col_idx, (col_name, width, decimal_places, source, field_name, apply_multiplier) in enumerate(self.COLUMN_CONFIG):
                if source == "strike":
                    # Special formatting for strike price
                    strike_item = QTableWidgetItem(f"{strike_price/100}")
                    strike_item.setBackground(Qt.GlobalColor.yellow)
                    self.instrument_info_table_widget.setItem(index, col_idx, strike_item)
                else:
                    # Get the appropriate info object (call or put)
                    info_obj = call_info if source == "call" else put_info
                    
                    # Get the field value
                    value = getattr(info_obj, field_name)
                    
                    # Apply multiplier if needed
                    if apply_multiplier:
                        value *= multiplier
                        if not self.multiplier:
                            decimal_places = 1  
                    
                    # Format and set the item
                    self.instrument_info_table_widget.setItem(index, col_idx, QTableWidgetItem(self.format_cell_value(value, decimal_places)))
            
            index += 1
        self.instrument_info_table_widget.update()