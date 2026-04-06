from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ManualOrderSender(QWidget):
    """Small popup used to send a manual order for one token."""

    send_requested = pyqtSignal(int, float, float, str)
    closed = pyqtSignal(int)

    def __init__(self, token_id: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.token_id = int(token_id)
        self.setWindowTitle(f"Manual Order {self.token_id}")
        self.setMinimumWidth(260)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.size_spinbox = QDoubleSpinBox()
        self.size_spinbox.setDecimals(4)
        self.size_spinbox.setRange(-1_000_000_000.0, 1_000_000_000.0)
        self.size_spinbox.setValue(1.0)
        self.size_spinbox.setSingleStep(1.0)
        form.addRow("Size", self.size_spinbox)

        self.price_spinbox = QDoubleSpinBox()
        self.price_spinbox.setDecimals(8)
        self.price_spinbox.setRange(0.0, 1_000_000_000.0)
        self.price_spinbox.setSingleStep(1.0)
        form.addRow("Price", self.price_spinbox)

        self.tif_combo = QComboBox()
        self.tif_combo.addItems(["GTC", "IOC"])
        form.addRow("TIF", self.tif_combo)

        layout.addLayout(form)

        button_row = QHBoxLayout()
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self._emit_send_requested)
        button_row.addWidget(self.send_button)

        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.close)
        button_row.addWidget(self.close_button)

        layout.addLayout(button_row)

    def _emit_send_requested(self) -> None:
        self.send_requested.emit(
            self.token_id,
            float(self.size_spinbox.value()),
            float(self.price_spinbox.value()),
            self.tif_combo.currentText(),
        )

    def closeEvent(self, event) -> None:
        self.closed.emit(self.token_id)
        super().closeEvent(event)
