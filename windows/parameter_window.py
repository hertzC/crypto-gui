from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout
from PyQt6.QtWidgets import QTableWidgetItem, QHeaderView
from PyQt6.QtCore import pyqtSignal, Qt

from widgets.copyable_table_widget import CopyableTableWidget
from config.parameter_window_config import (
    VOL_RETREAT_COLUMNS,
    OTHER_RETREAT_PARAMS,
    VOL_RETREAT_COLUMN_CONFIG,
    FIELD_TYPES,
    get_field_type_info
)

class ParameterWindow(QWidget):
    params_layout = {}
    parameter_changed_signal = pyqtSignal(str)
    
    def __init__(self, geometry):
        super().__init__()
        self.setWindowTitle("Parameters")
        self.setGeometry(geometry)

        from PyQt6.QtWidgets import QScrollArea, QWidget

        self.parameter_layout = QVBoxLayout(self)
        
        # Vol Retreat Multiplier Table (per expiry)
        vol_retreat_label = QLabel("Vol Retreat Multipliers (per Expiry):")
        self.parameter_layout.addWidget(vol_retreat_label)
        
        # Create column headers from config
        headers = [col_config[0] for col_config in VOL_RETREAT_COLUMN_CONFIG]
        self.vol_retreat_table = CopyableTableWidget(
            columns=headers,
            font_size=10,
            column_config=VOL_RETREAT_COLUMN_CONFIG,
            field_types_getter=get_field_type_info
        )
        # Hide vertical header since we have an Expiry column
        self.vol_retreat_table.verticalHeader().setVisible(False)
        self.vol_retreat_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.vol_retreat_table.setMaximumHeight(300)
        self.parameter_layout.addWidget(self.vol_retreat_table)
        
        # Update button for vol retreat table
        self.vol_retreat_update_btn = QPushButton("Update Vol Retreats")
        self.vol_retreat_update_btn.clicked.connect(self.handle_vol_retreat_update)
        self.parameter_layout.addWidget(self.vol_retreat_update_btn)
        
        # Other Retreat Multipliers (roll, delta)
        other_retreat_label = QLabel("Other Retreat Multipliers:")
        self.parameter_layout.addWidget(other_retreat_label)
        
        self.other_retreat_layout = QHBoxLayout()
        self.other_retreat_widgets = {}
        for param in OTHER_RETREAT_PARAMS:
            label = QLabel(f"{param}:")
            value = QLineEdit("")
            value.setFixedWidth(80)
            value.setReadOnly(True)
            edit = QLineEdit("-")
            edit.setFixedWidth(80)
            button = QPushButton("Update")
            button.setFixedWidth(60)
            button.clicked.connect(lambda _checked=False, p=param: self.handle_other_retreat_update(p))
            
            self.other_retreat_layout.addWidget(label)
            self.other_retreat_layout.addWidget(value)
            self.other_retreat_layout.addWidget(edit)
            self.other_retreat_layout.addWidget(button)
            
            self.other_retreat_widgets[param] = {'value': value, 'edit': edit}
        
        self.other_retreat_layout.addStretch()
        self.parameter_layout.addLayout(self.other_retreat_layout)
        
        # Separator
        separator = QLabel("─" * 50)
        self.parameter_layout.addWidget(separator)
        
        # Other Parameters (scrollable)
        other_params_label = QLabel("Other Parameters:")
        self.parameter_layout.addWidget(other_params_label)

        # Create a QWidget to contain the param_list_layout, which will be scrollable
        self.param_list_container = QWidget()
        self.param_list_layout = QVBoxLayout(self.param_list_container)
        self.param_list_layout.setContentsMargins(0, 0, 0, 0)
        self.param_list_layout.setSpacing(3)

        # Create the QScrollArea and set the param_list_container as its widget
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(self.param_list_container)

        # Add the scroll area to the main parameter layout
        self.parameter_layout.addWidget(self.scroll_area)
        
        # Store expiry list for vol retreat table
        self.expiry_list = []
        self.vol_retreat_data = {}  # {expiry: {col: value}}
    
    def parse_vol_retreat_param(self, param_name):
        """Parse vol retreat param name to extract expiry and column type
        Expected format: {col}_retreat_multiplier_{expiry}
        e.g., call_curve_retreat_multiplier_20240301, vol_retreat_multiplier_20240301
        Returns (expiry, col_type) or (None, None)
        """
        import re
        # Check if it contains 'retreat_multiplier' pattern
        if 'retreat_multiplier' not in param_name.lower():
            return None, None
        
        param_lower = param_name.lower()
        for col in VOL_RETREAT_COLUMNS:
            # Match pattern: {col}_retreat_multiplier_{expiry}
            if param_lower.startswith(col.lower() + '_retreat_multiplier_'):
                # Extract expiry date (8 digits)
                match = re.search(r'(\d{8})', param_name)
                if match:
                    return match.group(1), col
        return None, None
    
    def parse_other_retreat_param(self, param_name):
        """Parse other retreat param name to extract type (roll/delta)
        Expected format: {param}_retreat_multiplier
        e.g., roll_retreat_multiplier, delta_retreat_multiplier
        """
        param_lower = param_name.lower()
        for param in OTHER_RETREAT_PARAMS:
            # Match pattern: {param}_retreat_multiplier (without expiry date)
            if param_lower == f"{param}_retreat_multiplier":
                return param
        return None

    def update_vol_retreat_table(self):
        """Update the vol retreat multiplier table"""
        expiries = sorted(self.vol_retreat_data.keys())
        self.vol_retreat_table.setRowCount(len(expiries))
        
        for row, expiry in enumerate(expiries):
            # Expiry column (first column, index 0)
            expiry_item = QTableWidgetItem(str(expiry))
            expiry_item.setFlags(expiry_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.vol_retreat_table.setItem(row, 0, expiry_item)
            
            for col_idx, col in enumerate(VOL_RETREAT_COLUMNS):
                value = self.vol_retreat_data.get(expiry, {}).get(col, "")
                
                # Value cell (read-only) - offset by 1 for expiry column
                value_item = QTableWidgetItem(str(value))
                value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.vol_retreat_table.setItem(row, 1 + col_idx * 2, value_item)
                
                # Edit cell (editable) - offset by 1 for expiry column
                edit_item = QTableWidgetItem("-")
                self.vol_retreat_table.setItem(row, 1 + col_idx * 2 + 1, edit_item)
    
    def update_vol_retreat_cell(self, expiry, col, value):
        """Update only a specific value cell in the vol retreat table"""
        expiries = sorted(self.vol_retreat_data.keys())
        if expiry not in expiries:
            return
        row = expiries.index(expiry)
        if col not in VOL_RETREAT_COLUMNS:
            return
        col_idx = VOL_RETREAT_COLUMNS.index(col)
        
        # Update only the value cell (1 + col_idx * 2), not the edit cell
        # Offset by 1 for the Expiry column at index 0
        value_item = self.vol_retreat_table.item(row, 1 + col_idx * 2)
        if value_item:
            value_item.setText(str(value))
        else:
            # Create new item if it doesn't exist
            value_item = QTableWidgetItem(str(value))
            value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.vol_retreat_table.setItem(row, 1 + col_idx * 2, value_item)
    
    def handle_vol_retreat_update(self):
        """Handle update button click for vol retreat table"""
        expiries = sorted(self.vol_retreat_data.keys())
        for row, expiry in enumerate(expiries):
            for col_idx, col in enumerate(VOL_RETREAT_COLUMNS):
                # Offset by 1 for the Expiry column, +1 for edit column
                edit_item = self.vol_retreat_table.item(row, 1 + col_idx * 2 + 1)
                if edit_item and edit_item.text() != "-" and edit_item.text().strip():
                    new_value = edit_item.text()
                    # Construct param name: {col}_retreat_multiplier_{expiry}
                    param_name = f"{col}_retreat_multiplier_{expiry}"
                    message = f"param$set${param_name}${new_value}"
                    self.parameter_changed_signal.emit(message)
                    edit_item.setText("-")
    
    def handle_other_retreat_update(self, param_type):
        """Handle update button click for roll/delta retreat"""
        widgets = self.other_retreat_widgets.get(param_type)
        if widgets:
            edit_text = widgets['edit'].text()
            if edit_text != "-" and edit_text.strip():
                # Construct param name: {param_type}_retreat_multiplier
                param_name = f"{param_type}_retreat_multiplier"
                message = f"param$set${param_name}${edit_text}"
                self.parameter_changed_signal.emit(message)
                widgets['edit'].setText("-")

    def update_param_list(self, param_list):
        print(f"Updating param list: {param_list.mCount}")
        params = {}
        for i in range(param_list.mCount):
            entry = param_list.mParamNameValue[i].mData.split(b'\x00', 1)[0].decode('utf-8')
            print(f"Entry: {entry}")
            split_entry = entry.split('$', 1)
            if len(split_entry) == 2:
                param_name, param_value = split_entry
                print(f"Split entry: {param_name}, {param_value}")
                params[param_name] = param_value
        self.repaint_all(params, full_rebuild=True)

    def update_param_update(self, param_update):
        param_name = param_update.mParamName.split(b'\x00', 1)[0].decode('utf-8')
        param_value = param_update.mValue.split(b'\x00', 1)[0].decode('utf-8')
        
        print(f"update_param_update: param_name={param_name}, param_value={param_value}")
        
        # Use repaint_all with a single param dict for consistent handling
        self.repaint_all({param_name: param_value}, full_rebuild=False)

    def handle_parameter_update(self, param_name, edit):
        new_value = edit.text()
        message = f"param$set${param_name}${new_value}"
        self.parameter_changed_signal.emit(message)

    def repaint_all(self, params, full_rebuild=False):
        for param_name, param_value in params.items():
            print(f"repaint_all: param_name={param_name}, param_value={param_value}")
            # Check if it's a vol retreat param (per expiry)
            expiry, col = self.parse_vol_retreat_param(param_name)
            print(f"  parsed vol retreat: expiry={expiry}, col={col}")
            if expiry and col:
                if expiry not in self.vol_retreat_data:
                    self.vol_retreat_data[expiry] = {}
                self.vol_retreat_data[expiry][col] = param_value
                # If not a full rebuild, update just the cell
                if not full_rebuild:
                    self.update_vol_retreat_cell(expiry, col, param_value)
                continue
            
            # Check if it's other retreat param (roll/delta)
            retreat_type = self.parse_other_retreat_param(param_name)
            if retreat_type and retreat_type in self.other_retreat_widgets:
                self.other_retreat_widgets[retreat_type]['value'].setText(str(param_value))
                continue
            
        # Update the vol retreat table after processing all params
        self.update_vol_retreat_table()
            