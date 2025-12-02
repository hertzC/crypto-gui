from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from widgets.copyable_table_widget import CopyableTableWidget
from config.risk_window_config import (
    RISK_FIELDS,
    RISK_COLUMN_CONFIG,
    get_field_type_info
)

class RiskWindow(QWidget):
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
        
        headers = [col_config[0] for col_config in RISK_COLUMN_CONFIG]
        self.risk_table = CopyableTableWidget(
            columns=headers,
            column_config=RISK_COLUMN_CONFIG,
            field_types_getter=get_field_type_info
        )
        self.risk_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.risk_layout.addWidget(self.risk_table)
        
        # Bold font for total row
        self.bold_font = QFont()
        self.bold_font.setBold(True)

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
                value = self.risk_data.get(expiry, {}).get(field_name, "-")
                if isinstance(value, (int, float)):
                    value_text = f"{value:0.5f}"
                else:
                    value_text = str(value)
                
                value_item = QTableWidgetItem(value_text)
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
            value = self.total_risk_data.get(field_name, "-")
            if isinstance(value, (int, float)):
                value_text = f"{value:0.5f}"
            else:
                value_text = str(value)
            
            total_item = QTableWidgetItem(value_text)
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
