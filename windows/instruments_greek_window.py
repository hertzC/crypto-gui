from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem

class InstrumentsGreekWindow(QWidget):
    # data = {}
    # selected_expiry_date = 0
    # last_updated = 0
    # REFRESH_INTERVAL = 1.0 # seconds
    # tab_change_signal = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Instruments Greek")
        self.setGeometry(100, 100, 900, 600)

        self.instruments_greek_table_widget = QTableWidget()
        self.instruments_greek_table_widget.setColumnCount(17)
        self.instruments_greek_table_widget.setHorizontalHeaderLabels(
            [
                "Vega",
                "Theta",
                "Gamma",
                "Delta",
                "IV",
                "Bid",
                "Ask",
                "Strike",
                "Bid",
                "Ask",
                "IV",
                "Fair IV",
                "Delta",
                "Gamma",
                "Theta",
                "Vega"
            ]
        )
        self.instruments_greek_layout = QVBoxLayout(self)
        self.instruments_greek_layout.addWidget(self.instruments_greek_table_widget)
        self.instruments_greek_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def update_instruments_greek(self, instruments_greek):
        print(f"Updating instruments greek: {instruments_greek}")
        pass
        # self.instruments_greek_table_widget.setItem(0, 0, QTableWidgetItem(f"{instruments_greek.mVega:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 1, QTableWidgetItem(f"{instruments_greek.mTheta:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 2, QTableWidgetItem(f"{instruments_greek.mGamma:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 3, QTableWidgetItem(f"{instruments_greek.mDelta:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 4, QTableWidgetItem(f"{instruments_greek.mIV:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 5, QTableWidgetItem(f"{instruments_greek.mBid:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 6, QTableWidgetItem(f"{instruments_greek.mAsk:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 7, QTableWidgetItem(f"{instruments_greek.mStrike:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 8, QTableWidgetItem(f"{instruments_greek.mBid:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 9, QTableWidgetItem(f"{instruments_greek.mAsk:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 10, QTableWidgetItem(f"{instruments_greek.mIV:.4f}"))
        # self.instruments_greek_table_widget.setItem(0, 11, QTableWidgetItem(f"{instruments_greek.mFairIV:.4f}"))
