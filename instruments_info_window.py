from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem
from PyQt6.QtWidgets import QHBoxLayout, QRadioButton, QLabel, QButtonGroup, QPushButton
from PyQt6.QtCore import pyqtSignal, QDateTime, Qt
import time

from PyQt6.QtGui import QKeySequence, QShortcut




class InstrumentsInfoWindow(QWidget):
    data = {}
    selected_expiry_date = 0
    last_updated = 0
    REFRESH_INTERVAL = 1.0 # seconds
    tab_change_signal = pyqtSignal(str)
    is_simulation = False
    HEADER_LIST = [
        "C_Delta",
        "C_Gamma",
        "C_Theta",
        "C_Vega",
        "C_IV",
        "C_FairIV",
        "C_Bid",
        "C_FairPrice",
        "C_Ask",
        "C_Position",
        "Strike",
        "P_Position",
        "P_Bid",
        "P_FairPrice",
        "P_Ask",
        "P_Delta",
        "P_Gamma",
        "P_Theta",
        "P_Vega",
        "P_IV",
        "P_FairIV",
        "Buy Call",
        "Sell Call",
        "Buy Put",
        "Sell Put",
    ]
    HEADER_LIST_ENUM_MAP = {name : i for i, name in enumerate(HEADER_LIST)}
    spot_price = 0
    multiplier = True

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

        self.instrument_info_table_widget.setColumnCount(len(self.HEADER_LIST))
        self.instrument_info_table_widget.setHorizontalHeaderLabels(self.HEADER_LIST)
        self.instrument_info_table_widget.verticalHeader().setVisible(False)
        self.instrument_info_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        # Set initial column widths so the table is contained in the window (900px assumed width minus scroll etc)
        for i in range(len(self.HEADER_LIST)):
            self.instrument_info_table_widget.setColumnWidth(i, int(self.geometry().width() / len(self.HEADER_LIST)))
        self.instrument_info_layout.addLayout(self.expiry_radio_layout)
        self.instrument_info_layout.addWidget(self.instrument_info_table_widget)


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
    
    def set_simulation(self):
        self.is_simulation = True
        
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
        self.tab_change_signal.emit(f"ui$tab$instrument_info${self.selected_expiry_date}")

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
            print(f"call_info.mToken: {call_info.mToken}")
            print(f"put_info.mToken: {put_info.mToken}")
            multiplier = 1 if self.multiplier else call_info.mSpotPrice
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Delta"], QTableWidgetItem(f"{call_info.mDelta:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Gamma"], QTableWidgetItem(f"{call_info.mGamma:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Theta"], QTableWidgetItem(f"{call_info.mTheta:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Vega"], QTableWidgetItem(f"{call_info.mVega:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_IV"], QTableWidgetItem(f"{call_info.mIV:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_FairIV"], QTableWidgetItem(f"{call_info.mFairIV:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Bid"], QTableWidgetItem(f"{call_info.mBidPrice*multiplier:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_FairPrice"], QTableWidgetItem(f"{call_info.mFairPrice*multiplier:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Ask"], QTableWidgetItem(f"{call_info.mAskPrice*multiplier:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["C_Position"], QTableWidgetItem(f"{call_info.mPositionSize:.4f}"))
            strike_item = QTableWidgetItem(f"{strike_price/100}")
            strike_item.setBackground(Qt.GlobalColor.yellow)
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["Strike"], strike_item)
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Position"], QTableWidgetItem(f"{put_info.mPositionSize:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Bid"], QTableWidgetItem(f"{put_info.mBidPrice*multiplier:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_FairPrice"], QTableWidgetItem(f"{put_info.mFairPrice*multiplier:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Ask"], QTableWidgetItem(f"{put_info.mAskPrice*multiplier:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Delta"], QTableWidgetItem(f"{put_info.mDelta:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Gamma"], QTableWidgetItem(f"{put_info.mGamma:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Theta"], QTableWidgetItem(f"{put_info.mTheta:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_Vega"], QTableWidgetItem(f"{put_info.mVega:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_IV"], QTableWidgetItem(f"{put_info.mIV:.4f}"))
            self.instrument_info_table_widget.setItem(index, self.HEADER_LIST_ENUM_MAP["P_FairIV"], QTableWidgetItem(f"{put_info.mFairIV:.4f}"))
            

            if not self.is_simulation:
                continue
            trade_put_btn = QPushButton("Buy Put")
            trade_put_btn.clicked.connect(lambda _checked=False, row=index, token=put_info.mToken: self.handle_trade_button_clicked(row, token, True))
            trade_put_col = self.HEADER_LIST_ENUM_MAP["Buy Put"]
            self.instrument_info_table_widget.setCellWidget(index, trade_put_col, trade_put_btn)

            trade_call_btn = QPushButton("Buy Call")
            trade_call_btn.clicked.connect(lambda _checked=False, row=index, token=call_info.mToken: self.handle_trade_button_clicked(row, token, True))
            trade_call_col = self.HEADER_LIST_ENUM_MAP["Buy Call"]
            self.instrument_info_table_widget.setCellWidget(index, trade_call_col, trade_call_btn)

            sell_put_btn = QPushButton("Sell Put")
            sell_put_btn.clicked.connect(lambda _checked=False, row=index, token=put_info.mToken: self.handle_trade_button_clicked(row, token, False))
            sell_put_col = self.HEADER_LIST_ENUM_MAP["Sell Put"]
            self.instrument_info_table_widget.setCellWidget(index, sell_put_col, sell_put_btn)

            sell_call_btn = QPushButton("Sell Call")
            sell_call_btn.clicked.connect(lambda _checked=False, row=index, token=call_info.mToken: self.handle_trade_button_clicked(row, token, False))
            sell_call_col = self.HEADER_LIST_ENUM_MAP["Sell Call"]
            self.instrument_info_table_widget.setCellWidget(index, sell_call_col, sell_call_btn)

            index += 1
        self.instrument_info_table_widget.update()