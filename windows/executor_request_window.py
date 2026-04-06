import datetime
from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from config.column_config import ColumnConfig
from config.gui_config_manager import apply_width_overrides, get_window_position
from cpp_structs import (
    ExecutorRequestUI,
    ORDER_STATUS_ORDER_CANCEL_CONFIRMED,
    ORDER_STATUS_ORDER_CANCEL_REJECTED,
    ORDER_STATUS_ORDER_CANCEL_SENT,
    ORDER_STATUS_ORDER_CONFIRMED,
    ORDER_STATUS_ORDER_FILLED,
    ORDER_STATUS_ORDER_REJECTED,
    ORDER_STATUS_ORDER_SENT,
)
from widgets.base_table_window import BaseTableWindow
from widgets.copyable_table_widget import CopyableTableWidget
from widgets.field_types import FontStyle, ValueType

EXECUTOR_REQUEST_FIELD_TYPES = {
    "time": (ValueType.STRING, FontStyle.NONE, None),
    "id": (ValueType.FLOAT, FontStyle.NONE, None),
    "token": (ValueType.FLOAT, FontStyle.NONE, None),
    "side": (ValueType.STRING, FontStyle.NONE, None),
    "qty": (ValueType.FLOAT, FontStyle.NONE, None),
    "status": (ValueType.STRING, FontStyle.BOLD, None),
    "action": (ValueType.STRING, FontStyle.NONE, None),
}

EXECUTOR_REQUEST_COLUMN_CONFIG = [
    ColumnConfig(name="Recv Time", field_type="time", width=100, decimals=0),
    ColumnConfig(name="Request ID", field_type="id", width=90, decimals=0),
    ColumnConfig(name="Token", field_type="token", width=130, decimals=0),
    ColumnConfig(name="Side", field_type="side", width=80, decimals=0),
    ColumnConfig(name="Open Qty", field_type="qty", width=90, decimals=2),
    ColumnConfig(name="Filled Qty", field_type="qty", width=90, decimals=2),
    ColumnConfig(name="Status", field_type="status", width=180, decimals=0),
    ColumnConfig(name="Action", field_type="action", width=120, decimals=0),
]
EXECUTOR_REQUEST_COLUMN_CONFIG = apply_width_overrides(
    EXECUTOR_REQUEST_COLUMN_CONFIG,
    "executor_request",
)

MAX_EXECUTOR_REQUEST_ROWS = 5000

_STATUS_TEXT = {
    ORDER_STATUS_ORDER_SENT: "Order Placed",
    ORDER_STATUS_ORDER_CONFIRMED: "Order Confirmed",
    ORDER_STATUS_ORDER_FILLED: "Order Filled",
    ORDER_STATUS_ORDER_CANCEL_SENT: "Cancel Sent",
    ORDER_STATUS_ORDER_CANCEL_CONFIRMED: "Cancel Confirmed",
    ORDER_STATUS_ORDER_REJECTED: "Order Rejected",
    ORDER_STATUS_ORDER_CANCEL_REJECTED: "Cancel Rejected",
}

_STATUS_COLOR = {
    ORDER_STATUS_ORDER_SENT: QColor(140, 180, 255),
    ORDER_STATUS_ORDER_CONFIRMED: QColor(110, 200, 255),
    ORDER_STATUS_ORDER_FILLED: QColor(100, 220, 120),
    ORDER_STATUS_ORDER_CANCEL_SENT: QColor(255, 185, 100),
    ORDER_STATUS_ORDER_CANCEL_CONFIRMED: QColor(190, 190, 190),
    ORDER_STATUS_ORDER_REJECTED: QColor(255, 110, 110),
    ORDER_STATUS_ORDER_CANCEL_REJECTED: QColor(255, 110, 110),
}


class ExecutorRequestWindow(BaseTableWindow):
    """A window to display the latest executor request state per request id."""

    cancel_requested = pyqtSignal(str)
    next_request_id_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        x_pos, y_pos, width, height = get_window_position("executor_request")
        super().__init__(
            window_title_name="Executor Requests",
            x_pos=x_pos,
            y_pos=y_pos,
            width=width,
            height=height,
        )
        self.request_layout = QVBoxLayout(self)
        self.setLayout(self.request_layout)
        self._request_row_by_id: dict[int, int] = {}
        self._request_ids_in_order: list[int] = []

        self.label = QLabel("<b>Executor requests (latest state per request, newest at the top):</b>")
        self.request_layout.addWidget(self.label)

        self.table_widget = self.create_table_widget()
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_widget.setSortingEnabled(False)
        self.request_layout.addWidget(self.table_widget)

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=EXECUTOR_REQUEST_COLUMN_CONFIG,
            field_types=EXECUTOR_REQUEST_FIELD_TYPES,
        )

    def get_cell_value(self, col_config, data_obj, **context) -> Any:
        return None

    def get_cell_color(self, col_config, value, data_obj, **context):
        return None

    def get_next_request_id(self) -> int:
        if not self._request_row_by_id:
            return 0
        return max(self._request_row_by_id) + 1

    def add_request_update(self, request: ExecutorRequestUI) -> None:
        request_id = int(request.mId)
        side_text = "Buy" if int(request.mOrderSide) == 1 else "Sell"
        recv_time = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
        status_code = int(request.mOrderStatus)
        status_text = _STATUS_TEXT.get(status_code, f"Unknown ({status_code})")
        status_color = _STATUS_COLOR.get(status_code)
        decimals_by_name = {
            col.name: col.decimals or 0 for col in EXECUTOR_REQUEST_COLUMN_CONFIG
        }
        row_idx = self._request_row_by_id.get(request_id)
        if row_idx is None:
            self.table_widget.insertRow(0)
            self._request_ids_in_order.insert(0, request_id)
            self._request_row_by_id = {
                existing_request_id: existing_row + 1
                for existing_request_id, existing_row in self._request_row_by_id.items()
            }
            self._request_row_by_id[request_id] = 0
            row_idx = 0

        items = [
            self.table_widget.create_styled_item(
                recv_time,
                "time",
                decimals=decimals_by_name["Recv Time"],
            ),
            self.table_widget.create_styled_item(
                request_id,
                "id",
                decimals=decimals_by_name["Request ID"],
            ),
            self.table_widget.create_styled_item(
                int(request.mToken),
                "token",
                decimals=decimals_by_name["Token"],
            ),
            self.table_widget.create_styled_item(
                side_text,
                "side",
                decimals=decimals_by_name["Side"],
            ),
            self.table_widget.create_styled_item(
                float(request.mOpenQty),
                "qty",
                decimals=decimals_by_name["Open Qty"],
            ),
            self.table_widget.create_styled_item(
                float(request.mFilledQty),
                "qty",
                decimals=decimals_by_name["Filled Qty"],
            ),
            self.table_widget.create_styled_item(
                status_text,
                "status",
                decimals=decimals_by_name["Status"],
            ),
            self.table_widget.create_styled_item(
                "",
                "action",
                decimals=decimals_by_name["Action"],
            ),
        ]

        if status_color is not None:
            items[-2].setForeground(status_color)

        for col_idx, item in enumerate(items):
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table_widget.setItem(row_idx, col_idx, item)

        action_col_idx = len(items) - 1
        self.table_widget.removeCellWidget(row_idx, action_col_idx)
        if status_code == ORDER_STATUS_ORDER_CONFIRMED:
            cancel_button = QPushButton("Cancel")
            cancel_button.clicked.connect(
                lambda _checked=False, rid=request_id: self.cancel_requested.emit(
                    f"executor$cancel-order${rid}"
                )
            )
            self.table_widget.setCellWidget(row_idx, action_col_idx, cancel_button)

        while self.table_widget.rowCount() > MAX_EXECUTOR_REQUEST_ROWS:
            last_request_id = self._request_ids_in_order.pop()
            self._request_row_by_id.pop(last_request_id, None)
            self.table_widget.removeRow(self.table_widget.rowCount() - 1)

        self.next_request_id_changed.emit(self.get_next_request_id())
