from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHeaderView, QTableWidgetItem
from PyQt6.QtGui import QFont
from copyable_table_widget import CopyableTableWidget
from base_price_config import FIELD_TYPES, COLUMN_CONFIG


class BasePriceWindow(QWidget):
    data = {}

    @staticmethod
    def _get_width_decimals_type(field_type):
        return FIELD_TYPES[field_type]
    
    def format_cell_value(self, value, field_type):
        """
        Format a cell value based on the field type configuration.
        Returns a formatted string.
        """
        _, decimal_places, value_type = self._get_width_decimals_type(field_type)
        if value_type == "string":
            return str(value)
        elif value_type == "percentage":
            # Display volatility as percentage
            return f"{value * 100:.{decimal_places}f}%"
        else:
            return f"{value:.{decimal_places}f}"

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Base Price")
        self.setGeometry(100, 100, 900, 600)

        self.base_price_table_widget = self.create_table_widget()
        self.base_price_layout = QVBoxLayout(self)
        self.base_price_layout.addWidget(self.base_price_table_widget)

        self.base_price_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    
    def create_table_widget(self) -> CopyableTableWidget:
        widget = CopyableTableWidget(
            columns=[col[0] for col in COLUMN_CONFIG],
            row_size=20,
            font_type=QFont("Arial", 8),
            background_color="white",
            column_config=COLUMN_CONFIG,
            field_types_getter=self._get_width_decimals_type
        )
        return widget

    def update_base_price(self, timestamp, base_price):
        self.data[base_price.mExpiryDate] = base_price
        if self.base_price_table_widget.rowCount() < len(self.data):
            self.base_price_table_widget.setRowCount(len(self.data))
        sorted_data = sorted(self.data.keys())
        index = 0
        for expiry_date in sorted_data:
            data_obj = self.data[expiry_date]
            
            # Iterate through all columns using COLUMN_CONFIG
            for col_idx, (col_name, field_type, field_name, *_) in enumerate(COLUMN_CONFIG):
                if field_name == "calculated":
                    # Handle calculated fields (e.g., Basis)
                    if col_name == "Basis":
                        value = data_obj.mForwardPrice - data_obj.mSpotPrice
                    elif col_name == "Actual Rate":
                        value = (data_obj.mForwardPrice - data_obj.mSpotPrice) / data_obj.mSpotPrice if data_obj.mSpotPrice != 0 else 0
                    else:
                        value = 0  # Default for unknown calculated fields
                else:
                    # Get value from data object
                    value = getattr(data_obj, field_name)
                
                # Format and set the item
                item = QTableWidgetItem(self.format_cell_value(value, field_type))
                self.base_price_table_widget.setItem(index, col_idx, item)
            
            index += 1
        self.base_price_table_widget.update()