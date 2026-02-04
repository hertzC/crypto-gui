from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QLabel
from PyQt6.QtCore import Qt
from cpp_structs import Trade
import datetime
class TradeWindow(QWidget):
    """A window to display trades, newest at the top, scrollable."""

    def __init__(self, header_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{header_name} Window")
        self.resize(800, 400)
        self.layout = QVBoxLayout(self)
        self.setLayout(self.layout)

        self.label = QLabel(f"<b>Trades (newest at the top):</b>")
        self.layout.addWidget(self.label)

        self.columns = ["Time", "Instrument", "Side", "Qty", "Price", "Current Position"]

        self.table = QTableWidget(0, len(self.columns))
        self.table.setHorizontalHeaderLabels(self.columns)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        # Allow user resizing of columns instead of fixed stretching
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        # Set initial width of columns (reasonable values for content types)
        initial_widths = [120, 200, 40, 80, 80, 80]  # Corresponding to columns: Time, Instrument, Side, Qty, Price, Current Position
        for col, width in enumerate(initial_widths):
            self.table.setColumnWidth(col, width)

        self.table.setSortingEnabled(False)  # we insert at the top
        self.layout.addWidget(self.table)

        # Trade storage (optional)
        self.trade_data = []

    def add_trade(self, trade:Trade):
        """
        Insert a new trade at the top.
        trade: TradeUI object, values aligned with self.columns.
        Format the trade time from epoch to readable string.
        """
        
        self.table.insertRow(0)
        # Convert mTradeTime from epoch (handles seconds, milliseconds, microseconds, nanoseconds)
        try:
            timestamp = float(trade.mTradeTime)
            dt_object = datetime.datetime.fromtimestamp(timestamp / 1e9, tz=datetime.timezone.utc)
            dt_str = dt_object.strftime('%H:%M:%S.%f')[:-3]  # Up to milliseconds (remove last 3 digits of microseconds)
        except (ValueError, OSError, OverflowError) as e:
            # Log the error for debugging
            print(f"Error converting timestamp {trade.mTradeTime}: {e}")
            dt_str = str(trade.mTradeTime)
        self.table.setItem(0, 0, QTableWidgetItem(dt_str))
        # If the symbol is bytes, decode to string before display
        symbol_str = trade.mSymbol.decode('utf-8').rstrip('\x00') if isinstance(trade.mSymbol, bytes) else str(trade.mSymbol)
        self.table.setItem(0, 1, QTableWidgetItem(symbol_str))
        self.table.setItem(0, 2, QTableWidgetItem("Buy" if trade.mIsBuySide else "Sell"))
        self.table.setItem(0, 3, QTableWidgetItem(str(trade.mQuantity)))
        self.table.setItem(0, 4, QTableWidgetItem(str(trade.mPrice)))
        self.table.setItem(0, 5, QTableWidgetItem(str(trade.mCurrentPosition)))
