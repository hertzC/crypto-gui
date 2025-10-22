from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem
from PyQt6.QtWidgets import QHBoxLayout, QRadioButton, QLabel, QButtonGroup
from PyQt6.QtCore import pyqtSignal
import time


class InstrumentsInfoWindow(QWidget):
    data = {}
    selected_expiry_date = 0
    last_updated = 0
    REFRESH_INTERVAL = 1.0 # seconds
    tab_change_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Instrument Info")
        self.setGeometry(100, 100, 900, 600)

        self.instrument_info_layout = QVBoxLayout(self)

        self.expiry_radio_layout = QHBoxLayout()
        self.expiry_radio_group = QButtonGroup(self)
        self.expiry_radio_buttons = []

        self.expiry_label = QLabel("Expiry Date:")
        self.expiry_radio_layout.addWidget(self.expiry_label)


        self.instrument_info_table_widget = QTableWidget()
        self.instrument_info_table_widget.setColumnCount(4)
        self.instrument_info_table_widget.setHorizontalHeaderLabels(
            [
                "Instrument",
                "Bid",
                "Ask",
                "Position"
            ]
        )
        self.instrument_info_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.instrument_info_layout.addLayout(self.expiry_radio_layout)
        self.instrument_info_layout.addWidget(self.instrument_info_table_widget)


    def update_instruments_params(self, instruments_params):
        self.data[instruments_params.mInstrumentIndex] = instruments_params
        self.repaint()
        pass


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
            self.repaint()

    def on_expiry_radio_changed(self):
        """
        Slot called when any of the expiry date radio buttons is selected.
        You can update the table filtering here.
        """
        checked_btn = self.expiry_radio_group.checkedButton()
        if checked_btn:
            selected_expiry = checked_btn.text()
            self.selected_expiry_date = selected_expiry
            self.repaint()
        self.tab_change_signal.emit(f"ui-tab-instrument_info-{self.selected_expiry_date}")

    def repaint(self):
        if time.time() - self.last_updated < self.REFRESH_INTERVAL:
            return
        self.last_updated = time.time()
        sorted_data = list(filter(lambda x: int(self.data[x].mExpiryDate) == int(self.selected_expiry_date), sorted(self.data.keys())))
        index = 0
        # print(f"Repainting instruments info table with {sorted_data} {self.selected_expiry_date}")

        if self.instrument_info_table_widget.rowCount() < len(sorted_data):
            self.instrument_info_table_widget.setRowCount(len(sorted_data))
        for instrument_index in sorted_data:
            self.instrument_info_table_widget.setItem(index, 0, QTableWidgetItem(f"{str(self.data[instrument_index].mSymbol.decode('utf-8'))}"))
            self.instrument_info_table_widget.setItem(index, 1, QTableWidgetItem(f"{self.data[instrument_index].mBidPrice:.4f}"))
            self.instrument_info_table_widget.setItem(index, 2, QTableWidgetItem(f"{self.data[instrument_index].mAskPrice:.4f}"))
            self.instrument_info_table_widget.setItem(index, 3, QTableWidgetItem(f"{self.data[instrument_index].mPositionSize:.4f}"))
            index += 1
        self.instrument_info_table_widget.repaint()