from PyQt6.QtWidgets import QWidget, QTableWidget, QVBoxLayout, QHeaderView, QTableWidgetItem, QLabel
from PyQt6.QtCore import QDateTime, Qt


class BasePriceWindow(QWidget):
    data = {}

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Base Price")
        self.setGeometry(100, 100, 900, 600)

        self.base_price_table_widget = QTableWidget()
        self.base_price_table_widget.setColumnCount(7)
        self.base_price_table_widget.setHorizontalHeaderLabels(
            [
                "Expiry Date",
                "Spot Price",
                "Forward Price",
                "Basis",
                "Discount Factor",
                "Interest Rate",
                "Time to Expiry"
            ]
        )
        self.base_price_layout = QVBoxLayout(self)
        self.time_label = QLabel("Time: 00:00:00")
        self.base_price_layout.addWidget(self.time_label)
        self.base_price_layout.addWidget(self.base_price_table_widget)

        self.base_price_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def update_base_price(self, timestamp, base_price):
        self.time_label.setText(QDateTime.fromSecsSinceEpoch(timestamp, Qt.TimeSpec.UTC).toString("yyyy/MM/dd HH:mm:ss"))
        self.data[base_price.mExpiryDate] = base_price
        if self.base_price_table_widget.rowCount() < len(self.data):
            self.base_price_table_widget.setRowCount(len(self.data))
        sorted_data = sorted(self.data.keys())
        index = 0
        for expiry_date in sorted_data:
            # print(f"Updating base price:{index} {expiry_date}, {self.data[expiry_date]}")
            self.base_price_table_widget.setItem(index, 0, QTableWidgetItem(str(expiry_date)))
            self.base_price_table_widget.setItem(index, 1, QTableWidgetItem(f"{self.data[expiry_date].mSpotPrice:.4f}"))
            self.base_price_table_widget.setItem(index, 2, QTableWidgetItem(f"{self.data[expiry_date].mForwardPrice:.4f}"))
            self.base_price_table_widget.setItem(index, 3, QTableWidgetItem(f"{self.data[expiry_date].mForwardPrice - self.data[expiry_date].mSpotPrice:.4f}"))
            self.base_price_table_widget.setItem(index, 4, QTableWidgetItem(f"{self.data[expiry_date].mDiscountFactor:.4f}"))
            self.base_price_table_widget.setItem(index, 5, QTableWidgetItem(f"{self.data[expiry_date].mInterestRate:.4f}"))
            self.base_price_table_widget.setItem(index, 6, QTableWidgetItem(f"{self.data[expiry_date].mTimeToExpiry:.4f}"))
            index += 1
        self.base_price_table_widget.update()