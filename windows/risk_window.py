from PyQt6.QtWidgets import QVBoxLayout, QLabel, QTableWidgetItem
from PyQt6.QtCore import Qt
from cpp_structs import RiskUpdateUI
from PyQt6.QtGui import QFont, QColor

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from config.risk_window_config import (
    CALCULATED_FIELDS,
    RISK_COLUMN_CONFIG,
    FIELD_TYPES
)
from config.window_layout_config import get_window_position

class RiskWindow(BaseTableWindow):
    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("risk")
        super().__init__(window_title_name="Risk", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        # Initialize instance-level data storage (avoid mutable class-level defaults)
        self.expiry_labels = {}
        self.expiries_added = []
        self.risk_data = {}  # {expiry: {field_name: value}}
        self.total_risk_data = {}  # {field_name: value}

        self.risk_layout = QVBoxLayout(self)
        
        # Risk table (expiry vs risk fields matrix, with Total as last row)
        table_widget_label = QLabel("Risk by Expiry:")
        self.risk_layout.addWidget(table_widget_label)
        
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
    
    def get_cell_value(self, col_config: tuple, data_obj, **context) -> any:
        """Get the value for a risk field."""
        field_name = context.get('field_name')
        data_dict = context.get('data_dict', {})
        return data_dict.get(field_name)
    
    def get_cell_color(self, col_config: tuple, value, data_obj, **context) -> QColor | None:
        """Risk cells use default colors from field_type styling."""
        return None
    
    def create_cell_item(self, value, col_config: tuple, color: QColor | None, **context) -> QTableWidgetItem:
        """Create a styled table item for risk values."""
        field_type = context.get('field_type', 'float')
        is_bold = context.get('is_bold', False)
        
        item = self.table_widget.create_styled_item(value, field_type) if value is not None else QTableWidgetItem("-")
        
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
        print(f"Adding expiry: {expiry}")
        if expiry not in self.expiries_added:
            self.expiries_added.append(expiry)
            self.risk_data[int(expiry)] = {}
            self._refresh_table()

    def _refresh_table(self):
        """Refresh the risk table display with current data (no data update, just redraw)."""
        expiries = sorted(self.risk_data.keys())
        self.table_widget.setRowCount(len(expiries) + 1)  # +1 for Total row

        expiry_color = RISK_COLUMN_CONFIG[0].color

        for row, expiry in enumerate(expiries):
            self._populate_row(row, str(expiry), self.risk_data.get(expiry, {}), expiry_color, is_bold=False)

        self._populate_row(len(expiries), "Total", self.total_risk_data, expiry_color, is_bold=True)

    def _populate_row(self, row: int, expiry_label: str, data: dict, expiry_color, is_bold: bool):
        """Populate a single row in the risk table."""
        for col_idx, col_config in enumerate(RISK_COLUMN_CONFIG):
            display_name = col_config.name
            field_type = col_config.field_type
            field_name = col_config.field_name
            color = col_config.color

            value = expiry_label if field_name is None else data.get(field_name)

            item = self.table_widget.create_styled_item(value, field_type) if value is not None else QTableWidgetItem("-")

            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            if is_bold:
                item.setFont(self.bold_font)

            cell_color = expiry_color if field_name is None else color
            if cell_color is not None:
                item.setBackground(cell_color)

            self.table_widget.setItem(row, col_idx, item)

    def update_risk(self, risk_update: RiskUpdateUI):
        """Update risk data from incoming update and refresh table."""
        num_expiries = risk_update.mCount
        total = risk_update.mTotalRiskInfo

        # Parse and cache expiry data
        for row in range(num_expiries):
            expiry_risk = risk_update.mRiskInfo[row]
            expiry = int(expiry_risk.mExpiryDate)

            if expiry not in self.risk_data:
                self.risk_data[expiry] = {}

            # Cache all field values using named access
            for col_config in RISK_COLUMN_CONFIG:
                field_name = col_config.field_name
                display_name = col_config.name

                if field_name is None:
                    continue
                elif col_config.calculator is not None:
                    # Use calculator function from ColumnConfig
                    value = col_config.calculator(expiry_risk)
                elif display_name in CALCULATED_FIELDS:
                    # Backwards compatibility with CALCULATED_FIELDS dict
                    value = CALCULATED_FIELDS[display_name](expiry_risk.mDelta, expiry_risk.mCashDelta, expiry_risk.mGamma)
                else:
                    value = getattr(expiry_risk, field_name)
                self.risk_data[expiry][field_name] = value

        # Cache total row data using named access
        for col_config in RISK_COLUMN_CONFIG:
            field_name = col_config.field_name
            display_name = col_config.name

            if field_name is None:
                continue
            elif col_config.calculator is not None:
                # Use calculator function from ColumnConfig
                value = col_config.calculator(total)
            elif display_name in CALCULATED_FIELDS:
                # Backwards compatibility with CALCULATED_FIELDS dict
                value = CALCULATED_FIELDS[display_name](total.mDelta, total.mCashDelta, total.mGamma)
            else:
                value = getattr(total, field_name)
            self.total_risk_data[field_name] = value

        # Refresh display
        self._refresh_table()
