"""
Vol Parameters Table Widget
Displays fitted and fair volatility parameters in a compact table.
"""

from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QWidget, QHBoxLayout, QLineEdit, QPushButton
from PyQt6.QtCore import pyqtSignal


class VolParamsTable(QTableWidget):
    """A table widget displaying volatility parameters (Fitted and Fair rows)."""
    
    COLUMNS = [
        "Vol Ref", "Slope", "Put Curve", "Call Curve",
        "Down Cutoff", "Up Cutoff", "Down Smoothing", "Up Smoothing"
    ]
    ROWS = ["Fitted", "Fair", "Set"]
    
    vol_param_changed_signal = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_table()
    
    def _setup_table(self):
        """Initialize table structure and appearance."""
        self.setColumnCount(len(self.COLUMNS))
        self.setHorizontalHeaderLabels(self.COLUMNS)
        self.setRowCount(len(self.ROWS))
        self.setVerticalHeaderLabels(self.ROWS)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        # Set fixed height based on content
        self.setMinimumHeight(self.verticalHeader().length())
        self.setMaximumHeight(self.verticalHeader().length() + self.horizontalHeader().height())

        # Set row (row 2)
        for col in range(len(self.COLUMNS)):
            cell_widget = QWidget()
            layout = QHBoxLayout(cell_widget)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(2)
            cell_widget.setMaximumHeight(16777215)  # set max height (QWIDGET default max)
            cell_widget.setMinimumHeight(0)

            editline = QLineEdit("")
            editline.setFixedWidth(80)
            button = QPushButton("Enter")
            button.setFixedWidth(60)
            button.clicked.connect(lambda _checked=False, col=col, line_edit=editline: self.handle_vol_set_enter(col, line_edit))
            layout.addWidget(editline)
            layout.addWidget(button)
            cell_widget.setLayout(layout)
            self.setCellWidget(2, col, cell_widget)
    
    def update_params(self, expiry, fitted_params, fair_params):
        """
        Update the table with new volatility parameters.
        
        Args:
            fitted_params: Object with mVolRef, mSlope, mPutCurve, mCallCurve,
                          mDownCutoff, mUpCutoff, mDownSmoothing, mUpSmoothing
            fair_params: Same structure as fitted_params
        """
        self.expiry = int(expiry)
        # Fitted row (row 0)
        self._set_row(0, fitted_params)
        # Fair row (row 1)
        self._set_row(1, fair_params)
        
    
    def handle_vol_set_enter(self, col, line_edit):
        """Handle the enter button click for the vol set table"""
        value = line_edit.text()
        column = [
            "mVolRef",
            "mSlope",
            "mPutCurve",
            "mCallCurve",
            "mDownCutoff",
            "mUpCutoff",
            "mDownSmoothing",
            "mUpSmoothing",
        ]
        column_name = column[col]
        print(f"Setting vol {column_name} to {value}")
        self.vol_param_changed_signal.emit(f"vol-fit$set${self.expiry}${column_name}${value}")
        line_edit.clear()

    def _set_row(self, row: int, params):
        """Set all values for a single row."""
        values = [
            params.mVolRef,
            params.mSlope,
            params.mPutCurve,
            params.mCallCurve,
            params.mDownCutoff,
            params.mUpCutoff,
            params.mDownSmoothing,
            params.mUpSmoothing,
        ]
        for col, value in enumerate(values):
            self.setItem(row, col, QTableWidgetItem(f"{value:.4f}"))
