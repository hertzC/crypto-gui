import datetime
import logging
from typing import Any

from PyQt6.QtWidgets import QVBoxLayout, QLabel, QAbstractItemView, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from cpp_structs import Trade

from config.column_config import ColumnConfig
from config.gui_config_manager import apply_width_overrides
from config.gui_config_manager import get_window_position
from widgets.base_table_window import BaseTableWindow
from widgets.copyable_table_widget import CopyableTableWidget
from widgets.field_types import ValueType, FontStyle

_logger = logging.getLogger(__name__)

TRADE_FIELD_TYPES = {
    "time": (ValueType.STRING, FontStyle.NONE, None),
    "instrument": (ValueType.STRING, FontStyle.NONE, None),
    "side": (ValueType.STRING, FontStyle.NONE, None),
    "qty": (ValueType.FLOAT, FontStyle.NONE, None),
    "price": (ValueType.FLOAT, FontStyle.NONE, None),
    "position": (ValueType.FLOAT, FontStyle.NONE, None)
}

TRADE_COLUMN_CONFIG = [
    ColumnConfig(name="Time", field_type="time", width=120, decimals=0),
    ColumnConfig(name="Instrument", field_type="instrument", width=200, decimals=0),
    ColumnConfig(name="Side", field_type="side", width=60, decimals=0),
    ColumnConfig(name="Qty", field_type="qty", width=80, decimals=1),
    ColumnConfig(name="Price", field_type="price", width=80, decimals=4),
    ColumnConfig(name="Current Position", field_type="position", width=100, decimals=0),
]
TRADE_COLUMN_CONFIG = apply_width_overrides(TRADE_COLUMN_CONFIG, "trade")

MAX_TRADE_ROWS = 10000

class TradeWindow(BaseTableWindow):
    """A window to display trades, newest at the top, scrollable."""

    def __init__(self, header_name, window_name="market_trade", parent=None):
        x_pos, y_pos, width, height = get_window_position(window_name)
        super().__init__(window_title_name=f"{header_name} Window", x_pos=x_pos, y_pos=y_pos, width=width, height=height)
        self._header_name = header_name
        self.trade_layout = QVBoxLayout(self)
        self.setLayout(self.trade_layout)

        self.label = QLabel(f"<b>Trades (newest at the top):</b>")
        self.trade_layout.addWidget(self.label)

        self.table_widget = self.create_table_widget()
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_widget.setSortingEnabled(False)

        self.trade_layout.addWidget(self.table_widget)

        # Trade storage (optional)
        self.trade_data = []

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=TRADE_COLUMN_CONFIG,
            field_types=TRADE_FIELD_TYPES
        )

    def get_cell_value(self, col_config, data_obj, **context) -> Any:
        return None

    def get_cell_color(self, col_config, value, data_obj, **context):
        return None

    def add_trade(self, trade: Trade):
        """
        Insert a new trade at the top.
        trade: TradeUI object, values aligned with self.columns.
        Format the trade time from epoch to readable string.
        """
        self.table_widget.insertRow(0)
        # Convert mTradeTime from epoch (handles seconds, milliseconds, microseconds, nanoseconds)
        try:
            timestamp = float(trade.mTradeTime)
            dt_object = datetime.datetime.fromtimestamp(timestamp / 1e9, tz=datetime.timezone.utc)
            dt_str = dt_object.strftime('%H:%M:%S.%f')[:-3]
        except (ValueError, OSError, OverflowError) as e:
            _logger.warning("Error converting timestamp %s: %s", trade.mTradeTime, e)
            dt_str = str(trade.mTradeTime)

        symbol_str = trade.mSymbol.decode('utf-8').rstrip('\x00') if isinstance(trade.mSymbol, bytes) else str(trade.mSymbol)
        side_text = "Buy" if trade.mIsBuySide else "Sell"

        # Use decimals from TRADE_COLUMN_CONFIG so visual_config.json overrides work
        _dec = {col.name: col.decimals or 0 for col in TRADE_COLUMN_CONFIG}
        time_item = self.table_widget.create_styled_item(dt_str, "time", decimals=_dec["Time"])
        instrument_item = self.table_widget.create_styled_item(symbol_str, "instrument", decimals=_dec["Instrument"])
        side_item = self.table_widget.create_styled_item(side_text, "side", decimals=_dec["Side"])
        side_item.setForeground(QColor(0, 180, 0) if trade.mIsBuySide else QColor(200, 60, 60))
        qty_item = self.table_widget.create_styled_item(float(trade.mQuantity), "qty", decimals=_dec["Qty"])
        price_item = self.table_widget.create_styled_item(float(trade.mPrice), "price", decimals=_dec["Price"])
        position_item = self.table_widget.create_styled_item(float(trade.mCurrentPosition), "position", decimals=_dec["Current Position"])

        for item in (time_item, instrument_item, side_item, qty_item, price_item, position_item):
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

        self.table_widget.setItem(0, 0, time_item)
        self.table_widget.setItem(0, 1, instrument_item)
        self.table_widget.setItem(0, 2, side_item)
        self.table_widget.setItem(0, 3, qty_item)
        self.table_widget.setItem(0, 4, price_item)
        self.table_widget.setItem(0, 5, position_item)

        while self.table_widget.rowCount() > MAX_TRADE_ROWS:
            self.table_widget.removeRow(self.table_widget.rowCount() - 1)
