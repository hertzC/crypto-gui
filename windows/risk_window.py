from PyQt6.QtWidgets import QVBoxLayout, QLabel, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from config.risk_window_config import (
    RISK_COLUMN_CONFIG,
    FIELD_TYPES
)

class RiskWindow(BaseTableWindow):
    expiry_labels = {}
    expiries_added = []
    risk_data = {}  # {expiry: {field_name: value}}
    total_risk_data = {}  # {field_name: value}
    
    def __init__(self, geometry):
        super().__init__()
        self.setWindowTitle("Risk")
        self.setGeometry(geometry)

        self.risk_layout = QVBoxLayout(self)
        
        # Risk table (expiry vs risk fields matrix, with Total as last row)
        risk_table_label = QLabel("Risk by Expiry:")
        self.risk_layout.addWidget(risk_table_label)
        
        self.risk_table = self.create_table_widget()
        self.risk_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.risk_layout.addWidget(self.risk_table)
        
        # Bold font for total row
        self.bold_font = QFont()
        self.bold_font.setBold(True)

    # === BaseTableWindow abstract method implementations ===
    
    def create_table_widget(self) -> CopyableTableWidget:
        """Create and configure the risk table widget."""
        headers = [col_config[0] for col_config in RISK_COLUMN_CONFIG]
        return CopyableTableWidget(
            columns=headers,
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
        
        if value is not None:
            item = self.risk_table.create_styled_item(value, field_type)
        else:
            item = QTableWidgetItem("-")
        
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        
        if is_bold:
            item.setFont(self.bold_font)
        
        if color is not None:
            item.setBackground(color)
        
        return item
    
    def get_table_widget(self) -> CopyableTableWidget:
        """Return the risk table widget."""
        return self.risk_table

    def add_expiry(self, expiry):
        print(f"Adding expiry: {expiry}")
        if expiry not in self.expiries_added:
            self.expiries_added.append(expiry)
            self.risk_data[int(expiry)] = {}
            self._refresh_table()

    def _refresh_table(self):
        """Refresh the risk table display with current data (no data update, just redraw)."""
        expiries = sorted(self.risk_data.keys())
        self.risk_table.setRowCount(len(expiries) + 1)  # +1 for Total row
        
        expiry_color = RISK_COLUMN_CONFIG[0][3]
        
        for row, expiry in enumerate(expiries):
            self._populate_row(row, str(expiry), self.risk_data.get(expiry, {}), expiry_color, is_bold=False)
        
        self._populate_row(len(expiries), "Total", self.total_risk_data, expiry_color, is_bold=True)

    def _populate_row(self, row: int, expiry_label: str, data: dict, expiry_color, is_bold: bool):
        """Populate a single row in the risk table."""
        for col_idx, (display_name, field_type, field_name, color, tooltip) in enumerate(RISK_COLUMN_CONFIG):
            value = expiry_label if field_name is None else data.get(field_name)
            
            if value is not None:
                item = self.risk_table.create_styled_item(value, field_type)
            else:
                item = QTableWidgetItem("-")
            
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            
            if is_bold:
                item.setFont(self.bold_font)
            
            cell_color = expiry_color if field_name is None else color
            if cell_color is not None:
                item.setBackground(cell_color)
            
            self.risk_table.setItem(row, col_idx, item)

    def update_risk(self, risk_update):
        """Update risk data from incoming update and refresh table."""
        num_expiries = risk_update.mCount
        self.risk_table.setRowCount(num_expiries + 1)  # +1 for Total row
        
        expiry_color = RISK_COLUMN_CONFIG[0][3]
        total = risk_update.mTotalRiskInfo
        total_row = num_expiries
        
        # Single loop through columns - update all rows for each column
        for col_idx, (display_name, field_type, field_name, color, tooltip) in enumerate(RISK_COLUMN_CONFIG):
            cell_color = expiry_color if field_name is None else color
            
            # Process each expiry row
            for row in range(num_expiries):
                expiry_risk = risk_update.mRiskInfo[row]
                expiry = int(expiry_risk.mExpiryDate)
                
                if expiry not in self.risk_data:
                    self.risk_data[expiry] = {}
                
                if field_name is None:
                    value = str(expiry)
                else:
                    value = getattr(expiry_risk, field_name)
                    self.risk_data[expiry][field_name] = value
                
                item = self.risk_table.create_styled_item(value, field_type)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if cell_color is not None:
                    item.setBackground(cell_color)
                self.risk_table.setItem(row, col_idx, item)
            
            # Process Total row
            if field_name is None:
                total_value = "Total"
            else:
                total_value = getattr(total, field_name)
                self.total_risk_data[field_name] = total_value
            
            total_item = self.risk_table.create_styled_item(total_value, field_type)
            total_item.setFlags(total_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            total_item.setFont(self.bold_font)
            if cell_color is not None:
                total_item.setBackground(cell_color)
            self.risk_table.setItem(total_row, col_idx, total_item)
