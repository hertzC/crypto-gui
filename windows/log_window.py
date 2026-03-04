from datetime import datetime, timezone
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QVBoxLayout, QHeaderView, QAbstractItemView
from config.window_layout_config import get_window_position
from config.column_config import ColumnConfig
from widgets.base_table_window import BaseTableWindow
from widgets.copyable_table_widget import CopyableTableWidget
from widgets.field_types import ValueType, FontStyle

LOG_FIELD_TYPES = {
    "timestamp": (160, 0, ValueType.STRING, FontStyle.NONE, None),
    "log_message": (500, 0, ValueType.STRING, FontStyle.NONE, None)
}

LOG_COLUMN_CONFIG = [
    ColumnConfig(name="Timestamp", field_type="timestamp"),
    ColumnConfig(name="Content", field_type="log_message")
]

MAX_LOG_ROWS = 5000

class LogWindow(BaseTableWindow):
    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("log")
        super().__init__(window_title_name="Log Window", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        layout = QVBoxLayout(self)
        self.table_widget = self.create_table_widget()
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.setRowCount(0)
        self.table_widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_widget.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table_widget.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        layout.addWidget(self.table_widget)

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=LOG_COLUMN_CONFIG,
            font_size=8,
            header_font_size=8,
            field_types=LOG_FIELD_TYPES
        )

    def get_cell_value(self, col_config, data_obj, **context) -> any:
        return None

    def get_cell_color(self, col_config, value, data_obj, **context):
        return None

    def append_log(self, message: str):
        timestamp = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        row = self.table_widget.rowCount()
        self.table_widget.insertRow(row)

        timestamp_item = self.table_widget.create_styled_item(timestamp, "timestamp")
        timestamp_item.setFlags(timestamp_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        timestamp_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

        message_item = self.table_widget.create_styled_item(message, "log_message")
        message_item.setFlags(message_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

        self.table_widget.setItem(row, 0, timestamp_item)
        self.table_widget.setItem(row, 1, message_item)

        while self.table_widget.rowCount() > MAX_LOG_ROWS:
            self.table_widget.removeRow(0)

        self.table_widget.scrollToBottom()
