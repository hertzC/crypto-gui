from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QCheckBox, QDialogButtonBox, QScrollArea, QWidget, QPushButton

class ColumnVisibilityDialog(QDialog):
    def __init__(self, column_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Visible Columns")
        self.setFixedSize(250, 300)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        # Select All / Deselect All buttons
        button_layout = QHBoxLayout()
        select_all_btn = QPushButton("Select All")
        select_all_btn.clicked.connect(self.select_all)
        deselect_all_btn = QPushButton("Deselect All")
        deselect_all_btn.clicked.connect(self.deselect_all)
        button_layout.addWidget(select_all_btn)
        button_layout.addWidget(deselect_all_btn)
        main_layout.addLayout(button_layout)
        
        # Create scroll area for checkboxes
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(5, 5, 5, 5)
        scroll_layout.setSpacing(2)
        
        self.checkboxes = {} # To store index: QCheckBox mapping

        # Create checkboxes for each column
        for index, name, is_visible in column_data:
            checkbox = QCheckBox(name)
            checkbox.setChecked(is_visible)
            scroll_layout.addWidget(checkbox)
            self.checkboxes[index] = checkbox
        
        scroll_layout.addStretch()
        scroll_area.setWidget(scroll_widget)
        main_layout.addWidget(scroll_area)

        # Add OK and Cancel buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)

    def select_all(self):
        """Check all column checkboxes."""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(True)

    def deselect_all(self):
        """Uncheck all column checkboxes."""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(False)

    def get_selected_states(self):
        """
        Returns the final visibility states after the user clicks OK.
        """
        states = {}
        for index, checkbox in self.checkboxes.items():
            states[index] = checkbox.isChecked() # True if visible, False if hidden
        return states