"""
DualSpinBoxWidget - A container widget with value and increment spinboxes.

Provides a stacked layout that can switch between:
- Value spinbox: For editing the actual parameter value
- Increment spinbox: For adjusting the step size (increment)
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QDoubleSpinBox, QStackedWidget
from config.palette import SPINBOX_INCREMENT_BORDER, SPINBOX_INCREMENT_FOCUS
from config.fonts import FONT_SIZE_SPINBOX


class DualSpinBoxWidget(QWidget):
    """A container widget that holds both a value spinbox and an increment spinbox.
    
    Uses a stacked layout to switch between them without widget deletion issues.
    """
    
    def __init__(self, decimals=4, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        
        # Value spinbox (index 0)
        self.value_spinbox = QDoubleSpinBox()
        self.value_spinbox.setDecimals(decimals)
        self.value_spinbox.setStyleSheet(f"font-size: {FONT_SIZE_SPINBOX}pt;")
        self.stack.addWidget(self.value_spinbox)
        
        # Increment spinbox (index 1)
        self.increment_spinbox = QDoubleSpinBox()
        self.increment_spinbox.setDecimals(6)
        self.increment_spinbox.setRange(0.000001, 10)
        self.increment_spinbox.setSingleStep(0.001)
        self.increment_spinbox.setStyleSheet(f"""
            QDoubleSpinBox {{
                border: 2px solid {SPINBOX_INCREMENT_BORDER};
                border-radius: 3px;
                padding: 1px;
                font-size: {FONT_SIZE_SPINBOX}pt;
            }}
            QDoubleSpinBox:focus {{
                border: 2px solid {SPINBOX_INCREMENT_FOCUS};
            }}
        """)
        self.stack.addWidget(self.increment_spinbox)
        
        # Start with value spinbox visible
        self.stack.setCurrentIndex(0)
    
    def show_value_mode(self):
        """Show the value spinbox."""
        self.stack.setCurrentIndex(0)
    
    def show_increment_mode(self):
        """Show the increment spinbox."""
        self.stack.setCurrentIndex(1)
    
    def set_increment(self, value):
        """Set the increment value for both the value spinbox step and increment spinbox display."""
        self.value_spinbox.setSingleStep(value)
        self.increment_spinbox.blockSignals(True)
        self.increment_spinbox.setValue(value)
        self.increment_spinbox.blockSignals(False)
    
    def get_increment(self):
        """Get the current increment value."""
        return self.increment_spinbox.value()
