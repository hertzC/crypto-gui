from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QSlider, QLineEdit
from PyQt6.QtCore import Qt, pyqtSignal


class RangeSlider(QWidget):
    """A widget with min/max sliders and text inputs for filtering by range"""
    
    # Signal emitted when range changes: (min_value, max_value)
    range_changed = pyqtSignal(float, float)
    
    def __init__(self, label_text="Range", min_range=0.0, max_range=1.0, 
                 initial_min=0.0, initial_max=1.0, parent=None):
        super().__init__(parent)
        
        self.min_range = min_range
        self.max_range = max_range
        self.current_min = initial_min
        self.current_max = initial_max
        
        self._setup_ui(label_text)
        
    def _setup_ui(self, label_text):
        """Setup the UI components"""
        layout = QHBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Min value controls
        min_label = QLabel(f"{label_text} Min:")
        layout.addWidget(min_label)
        
        self.min_input = QLineEdit(f"{self.current_min:.2f}")
        self.min_input.setFixedWidth(40)
        self.min_input.editingFinished.connect(self._on_min_input_changed)
        layout.addWidget(self.min_input)
        
        self.min_slider = QSlider(Qt.Orientation.Horizontal)
        self.min_slider.setMinimum(int(self.min_range * 100))
        self.min_slider.setMaximum(int(self.max_range * 100))
        self.min_slider.setValue(int(self.current_min * 100))
        self.min_slider.setFixedWidth(60)
        self.min_slider.valueChanged.connect(self._on_min_slider_changed)
        layout.addWidget(self.min_slider)
        
        # Max value controls
        max_label = QLabel("Max:")
        layout.addWidget(max_label)
        
        self.max_input = QLineEdit(f"{self.current_max:.2f}")
        self.max_input.setFixedWidth(40)
        self.max_input.editingFinished.connect(self._on_max_input_changed)
        layout.addWidget(self.max_input)
        
        self.max_slider = QSlider(Qt.Orientation.Horizontal)
        self.max_slider.setMinimum(int(self.min_range * 100))
        self.max_slider.setMaximum(int(self.max_range * 100))
        self.max_slider.setValue(int(self.current_max * 100))
        self.max_slider.setFixedWidth(60)
        self.max_slider.valueChanged.connect(self._on_max_slider_changed)
        layout.addWidget(self.max_slider)
        
        layout.addStretch()
    
    def _on_min_slider_changed(self, value):
        """Called when min slider changes"""
        self.current_min = value / 100.0
        self.min_input.setText(f"{self.current_min:.2f}")
        
        # Ensure min doesn't exceed max
        if self.current_min > self.current_max:
            self.current_max = self.current_min
            self.max_slider.blockSignals(True)
            self.max_slider.setValue(value)
            self.max_slider.blockSignals(False)
            self.max_input.setText(f"{self.current_max:.2f}")
        
        self.range_changed.emit(self.current_min, self.current_max)
    
    def _on_max_slider_changed(self, value):
        """Called when max slider changes"""
        self.current_max = value / 100.0
        self.max_input.setText(f"{self.current_max:.2f}")
        
        # Ensure max doesn't go below min
        if self.current_max < self.current_min:
            self.current_min = self.current_max
            self.min_slider.blockSignals(True)
            self.min_slider.setValue(value)
            self.min_slider.blockSignals(False)
            self.min_input.setText(f"{self.current_min:.2f}")
        
        self.range_changed.emit(self.current_min, self.current_max)
    
    def _on_min_input_changed(self):
        """Called when min text input changes"""
        try:
            value = float(self.min_input.text())
            value = max(self.min_range, min(self.max_range, value))  # Clamp to range
            self.current_min = value
            self.min_input.setText(f"{self.current_min:.2f}")
            self.min_slider.blockSignals(True)
            self.min_slider.setValue(int(value * 100))
            self.min_slider.blockSignals(False)
            
            # Ensure min doesn't exceed max
            if self.current_min > self.current_max:
                self.current_max = self.current_min
                self.max_slider.blockSignals(True)
                self.max_slider.setValue(int(self.current_max * 100))
                self.max_slider.blockSignals(False)
                self.max_input.setText(f"{self.current_max:.2f}")
            
            self.range_changed.emit(self.current_min, self.current_max)
        except ValueError:
            self.min_input.setText(f"{self.current_min:.2f}")
    
    def _on_max_input_changed(self):
        """Called when max text input changes"""
        try:
            value = float(self.max_input.text())
            value = max(self.min_range, min(self.max_range, value))  # Clamp to range
            self.current_max = value
            self.max_input.setText(f"{self.current_max:.2f}")
            self.max_slider.blockSignals(True)
            self.max_slider.setValue(int(value * 100))
            self.max_slider.blockSignals(False)
            
            # Ensure max doesn't go below min
            if self.current_max < self.current_min:
                self.current_min = self.current_max
                self.min_slider.blockSignals(True)
                self.min_slider.setValue(int(self.current_min * 100))
                self.min_slider.blockSignals(False)
                self.min_input.setText(f"{self.current_min:.2f}")
            
            self.range_changed.emit(self.current_min, self.current_max)
        except ValueError:
            self.max_input.setText(f"{self.current_max:.2f}")
    
    def get_range(self):
        """Get current min and max values"""
        return self.current_min, self.current_max
    
    def set_range(self, min_val, max_val):
        """Set the current min and max values"""
        self.current_min = max(self.min_range, min(self.max_range, min_val))
        self.current_max = max(self.min_range, min(self.max_range, max_val))
        
        # Update UI
        self.min_slider.blockSignals(True)
        self.max_slider.blockSignals(True)
        
        self.min_slider.setValue(int(self.current_min * 100))
        self.max_slider.setValue(int(self.current_max * 100))
        self.min_input.setText(f"{self.current_min:.2f}")
        self.max_input.setText(f"{self.current_max:.2f}")
        
        self.min_slider.blockSignals(False)
        self.max_slider.blockSignals(False)
