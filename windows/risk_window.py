import logging
from typing import Any

from PyQt6.QtWidgets import QVBoxLayout, QTableWidgetItem
from PyQt6.QtCore import Qt
from cpp_structs import RiskUpdateUI
from PyQt6.QtGui import QFont, QColor, QBrush

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from widgets.render_throttler import RenderThrottler
from config.risk_window_config import (
    CALCULATED_FIELDS,
    RISK_COLUMN_CONFIG,
    FIELD_TYPES
)
from config.window_layout_config import get_window_position

_logger = logging.getLogger(__name__)

class RiskWindow(BaseTableWindow):
    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("risk")
        super().__init__(window_title_name="Risk", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        # Initialize instance-level data storage (avoid mutable class-level defaults)
        self.expiry_labels = {}
        self.expiries_added = []
        self.risk_data = {}  # {expiry: {field_name: value}}
        self.total_risk_data = {}  # {field_name: value}
        self._last_data_hash = None
        self._render_throttler = RenderThrottler(interval=1.0)

        self.risk_layout = QVBoxLayout(self)
        
        # Risk table (expiry vs risk fields matrix, with Total as last row)
        
        self.table_widget = self.create_table_widget()
        self.risk_layout.addWidget(self.table_widget)
        
        # Bold font for total row
        self.bold_font = QFont()
        self.bold_font.setBold(True)

    # === BaseTableWindow abstract method implementations ===
    
    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=RISK_COLUMN_CONFIG,
            field_types=FIELD_TYPES
        )
    
    def get_cell_value(self, col_config, data_obj, **context) -> Any:
        """Get the value for a risk field."""
        field_name = context.get('field_name')
        data_dict = context.get('data_dict', {})
        return data_dict.get(field_name)
    
    def get_cell_color(self, col_config, value, data_obj, **context) -> 'QColor | None':
        """Risk cells use default colors from field_type styling."""
        return None
    
    def create_cell_item(self, value, col_config, color: QColor | None, **context) -> QTableWidgetItem:
        """Create a styled table item for risk values."""
        field_type = context.get('field_type', 'float')
        is_bold = context.get('is_bold', False)
        
        decimals = getattr(col_config, 'decimals', 0) or 0
        item = self.table_widget.create_styled_item(value, field_type, decimals=decimals) if value is not None else QTableWidgetItem("-")
        
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        
        if is_bold:
            item.setFont(self.bold_font)
        
        if color is not None:
            item.setBackground(color)
        
        return item
    
    def get_table_widget(self) -> CopyableTableWidget:
        """Return the risk table widget."""
        return self.table_widget

    def add_expiry(self, expiry):
        _logger.info("Adding expiry: %s", expiry)
        if expiry not in self.expiries_added:
            self.expiries_added.append(expiry)
            self.risk_data[int(expiry)] = {}
            self._refresh_table()

    def _refresh_table(self):
        """Refresh the risk table display with current data (no data update, just redraw)."""
        with self.batch_table_updates():
            expiries = sorted(self.risk_data.keys())
            self.table_widget.setRowCount(len(expiries) + 1)  # +1 for Total row

            expiry_color = RISK_COLUMN_CONFIG[0].color

            for row, expiry in enumerate(expiries):
                self._populate_row(row, str(expiry), self.risk_data.get(expiry, {}), expiry_color, is_bold=False)

            self._populate_row(len(expiries), "Total", self.total_risk_data, expiry_color, is_bold=True)

    def _populate_row(self, row: int, expiry_label: str, data: dict, expiry_color, is_bold: bool):
        """Populate a single row in the risk table."""
        for col_idx, col_config in enumerate(RISK_COLUMN_CONFIG):
            field_type = col_config.field_type
            field_name = col_config.field_name
            color = col_config.color

            value = expiry_label if field_name is None else data.get(field_name)

            item = self.table_widget.item(row, col_idx)
            if value is None:
                if item is None:
                    item = QTableWidgetItem("-")
                    self.table_widget.setItem(row, col_idx, item)
                else:
                    item.setText("-")
                    item.setForeground(QBrush())
            else:
                if item is None:
                    item = self.table_widget.create_styled_item(value, field_type, decimals=col_config.decimals or 0)
                    self.table_widget.setItem(row, col_idx, item)
                else:
                    self.table_widget.update_styled_item(item, value, field_type, decimals=col_config.decimals or 0)

            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            if is_bold:
                item.setFont(self.bold_font)
            else:
                font = item.font()
                font.setBold(False)
                item.setFont(font)

            cell_color = expiry_color if field_name is None else color
            if cell_color is not None:
                item.setBackground(cell_color)
            else:
                item.setBackground(QBrush())

    def _extract_risk_fields(self, data_obj) -> dict:
        """Extract field values from a risk data object using RISK_COLUMN_CONFIG."""
        result = {}
        for col_config in RISK_COLUMN_CONFIG:
            field_name = col_config.field_name
            if field_name is None:
                continue
            if col_config.calculator is not None:
                result[field_name] = col_config.calculator(data_obj)
            elif col_config.name in CALCULATED_FIELDS:
                result[field_name] = CALCULATED_FIELDS[col_config.name](data_obj.mDelta, data_obj.mCashDelta, data_obj.mGamma)
            else:
                result[field_name] = getattr(data_obj, field_name)
        return result

    def update_risk(self, risk_update: RiskUpdateUI):
        """Update risk data from incoming update and refresh table."""
        if not self._render_throttler.should_render():
            return

        data_hash = hash(risk_update.pack())
        if data_hash == self._last_data_hash:
            return
        self._last_data_hash = data_hash

        for row in range(risk_update.mCount):
            expiry_risk = risk_update.mRiskInfo[row]
            expiry = int(expiry_risk.mExpiryDate)
            self.risk_data[expiry] = self._extract_risk_fields(expiry_risk)

        self.total_risk_data = self._extract_risk_fields(risk_update.mTotalRiskInfo)
        self._refresh_table()
