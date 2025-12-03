from PyQt6.QtWidgets import QVBoxLayout, QLabel, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from config.risk_window_config import (
    RISK_FIELDS,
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
            self.update_risk_table()

    def update_risk_table(self):
        """Update the risk table with all expiry data, Total row at the end"""
        expiries = sorted(self.risk_data.keys())
        # +1 for Total row
        self.risk_table.setRowCount(len(expiries) + 1)
        
        # Expiry rows
        for row, expiry in enumerate(expiries):
            # Expiry column (first column)
            expiry_item = QTableWidgetItem(str(expiry))
            expiry_item.setFlags(expiry_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.risk_table.setItem(row, 0, expiry_item)
            
            # Risk field columns
            for col_idx, (display_name, field_name, field_type, tooltip) in enumerate(RISK_FIELDS):
                value = self.risk_data.get(expiry, {}).get(field_name, None)
                if value is not None:
                    value_item = self.risk_table.create_styled_item(value, field_type)
                else:
                    value_item = QTableWidgetItem("-")
                
                value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.risk_table.setItem(row, col_idx + 1, value_item)
        
        # Total row (last row, bold)
        total_row = len(expiries)
        
        # "Total" label in expiry column
        total_label_item = QTableWidgetItem("Total")
        total_label_item.setFlags(total_label_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        total_label_item.setFont(self.bold_font)
        self.risk_table.setItem(total_row, 0, total_label_item)
        
        # Total risk values
        for col_idx, (display_name, field_name, field_type, tooltip) in enumerate(RISK_FIELDS):
            value = self.total_risk_data.get(field_name, None)
            if value is not None:
                total_item = self.risk_table.create_styled_item(value, field_type)
            else:
                total_item = QTableWidgetItem("-")
            
            total_item.setFlags(total_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            total_item.setFont(self.bold_font)
            self.risk_table.setItem(total_row, col_idx + 1, total_item)

    def update_risk(self, risk_update):
        # Update total risk data
        total = risk_update.mTotalRiskInfo
        for display_name, field_name, field_type, tooltip in RISK_FIELDS:
            value = getattr(total, field_name)
            self.total_risk_data[field_name] = value

        # Update per-expiry risk data
        for iterExp in range(risk_update.mCount):
            expiry_risk = risk_update.mRiskInfo[iterExp]
            expiry = int(expiry_risk.mExpiryDate)
            
            if expiry not in self.risk_data:
                self.risk_data[expiry] = {}
            
            for display_name, field_name, field_type, tooltip in RISK_FIELDS:
                value = getattr(expiry_risk, field_name)
                self.risk_data[expiry][field_name] = value
        
        # Refresh the table
        self.update_risk_table()
