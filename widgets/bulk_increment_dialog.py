"""
BulkIncrementDialog - Dialog for setting increment values for multiple columns.

Allows users to configure step sizes for all spinbox columns at once.
"""

from PyQt6.QtWidgets import QDialog, QFormLayout, QDoubleSpinBox, QDialogButtonBox


class BulkIncrementDialog(QDialog):
    """Dialog to set increment values for all columns at once."""
    
    def __init__(self, columns, current_increments, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bulk Increment Settings")
        self.setModal(True)
        
        self.increment_spinboxes = {}
        layout = QFormLayout(self)
        
        for col_name in columns:
            spinbox = QDoubleSpinBox()
            spinbox.setDecimals(6)
            spinbox.setRange(0.000001, 10)
            spinbox.setValue(current_increments.get(col_name, 0.01))
            spinbox.setSingleStep(0.001)
            layout.addRow(f"{col_name}:", spinbox)
            self.increment_spinboxes[col_name] = spinbox
        
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)
        
    def get_increments(self):
        """Return the increment values from the dialog."""
        return {col_name: spinbox.value() for col_name, spinbox in self.increment_spinboxes.items()}
