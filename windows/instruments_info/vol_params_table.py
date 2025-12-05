"""
Vol Parameters Table Widget
Displays fitted and fair volatility parameters in a compact table.
"""

from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView


class VolParamsTable(QTableWidget):
    """A table widget displaying volatility parameters (Fitted and Fair rows)."""
    
    COLUMNS = [
        "Vol Ref", "Slope", "Put Curve", "Call Curve",
        "Down Cutoff", "Up Cutoff", "Down Smoothing", "Up Smoothing"
    ]
    ROWS = ["Fitted", "Fair"]
    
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
    
    def update_params(self, fitted_params, fair_params):
        """
        Update the table with new volatility parameters.
        
        Args:
            fitted_params: Object with mVolRef, mSlope, mPutCurve, mCallCurve,
                          mDownCutoff, mUpCutoff, mDownSmoothing, mUpSmoothing
            fair_params: Same structure as fitted_params
        """
        # Fitted row (row 0)
        self._set_row(0, fitted_params)
        # Fair row (row 1)
        self._set_row(1, fair_params)
    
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
