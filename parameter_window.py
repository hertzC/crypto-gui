from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout
from PyQt6.QtCore import pyqtSignal

class ParameterWindow(QWidget):
    params_layout = {}
    parameter_changed_signal = pyqtSignal(str)
    def __init__(self, geometry):
        super().__init__()
        self.setWindowTitle("Parameters")
        self.setGeometry(geometry)

        from PyQt6.QtWidgets import QScrollArea, QWidget

        self.parameter_layout = QVBoxLayout(self)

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
        self.repaint_all(params)

    def update_param_update(self, param_update):
        param_name = param_update.mParamName.split(b'\x00', 1)[0].decode('utf-8')
        param_value = param_update.mValue.split(b'\x00', 1)[0].decode('utf-8')
        self.params_layout[param_name]['value'].setText(str(param_value))

    def handle_parameter_update(self, param_name, edit):
        new_value = edit.text()
        message = f"param$set${param_name}${new_value}"
        self.parameter_changed_signal.emit(message)

    def repaint_all(self, params):
        SPACING = 8
        LABEL_WIDTH = 280
        EDIT_WIDTH = 180
        BUTTON_WIDTH = 80
        ROW_HEIGHT = 36
        for param_name, param_value in params.items():
            # To refer to the same QHBoxLayout later, store it in a dictionary:
            if param_name not in self.params_layout:
                # Store both the layout and its widgets for future access
                label = QLabel(f"{param_name}:")
                label.setFixedWidth(LABEL_WIDTH)
                value = QLineEdit(str(param_value))
                value.setFixedWidth(EDIT_WIDTH)
                value.setReadOnly(True)
                edit = QLineEdit("-")
                edit.setFixedWidth(EDIT_WIDTH)
                button = QPushButton("Update")
                button.setFixedWidth(BUTTON_WIDTH)
                layout = QHBoxLayout()
                layout.addWidget(label)
                layout.addWidget(value)
                layout.addWidget(edit)
                layout.addWidget(button)
                self.params_layout[param_name] = {
                    'layout': layout,
                    'label': label,
                    'value': value,
                    'edit': edit,
                    'button': button,
                }
                self.param_list_layout.addLayout(layout)
            param_layout = self.params_layout[param_name]['layout']
            self.params_layout[param_name]['label'].setText(f"{param_name}:")
            self.params_layout[param_name]['value'].setText(str(param_value))
            self.params_layout[param_name]['edit'].setText("-")
            self.params_layout[param_name]['button'].clicked.connect(lambda _checked=False, param=param_name, edit=self.params_layout[param_name]['edit']: self.handle_parameter_update(param, edit))
            