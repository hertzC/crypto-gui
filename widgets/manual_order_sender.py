from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.instrument_symbol_registry import get_registry as get_symbol_registry


class ManualOrderSender(QWidget):
    """Small popup used to send a manual order for one token."""

    send_requested = pyqtSignal(int, float, float, str)
    closed = pyqtSignal(int)

    def __init__(self, token_id: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.token_id = int(token_id)
        self._symbol = get_symbol_registry().get(self.token_id)
        self.setWindowTitle("Manual Order")
        self.setMinimumWidth(280)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Instrument header — shows symbol if known, token as fallback.
        header_text = self._symbol if self._symbol is not None else f"⚠ Unknown token {self.token_id}"
        header_label = QLabel(header_text)
        font = header_label.font()
        font.setBold(True)
        header_label.setFont(font)
        if self._symbol is None:
            header_label.setStyleSheet("color: #cc3333;")
        layout.addWidget(header_label)

        form = QFormLayout()

        self.size_spinbox = QDoubleSpinBox()
        self.size_spinbox.setDecimals(4)
        self.size_spinbox.setRange(-1_000_000_000.0, 1_000_000_000.0)
        self.size_spinbox.setValue(1.0)
        self.size_spinbox.setSingleStep(1.0)
        self.size_spinbox.setToolTip("Order size: positive for BUY, negative for SELL")
        form.addRow("Size", self.size_spinbox)

        self.price_spinbox = QDoubleSpinBox()
        self.price_spinbox.setDecimals(8)
        self.price_spinbox.setRange(0.0, 1_000_000_000.0)
        self.price_spinbox.setSingleStep(1.0)
        self.price_spinbox.setToolTip("Limit price in coin terms (not USD)")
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
        # Hard-block submission for unknown tokens — trading against an
        # unlabeled instrument is a silent footgun. The user must confirm
        # explicitly before we send to the executor.
        registry = get_symbol_registry()
        symbol = registry.get(self.token_id)
        if symbol is None:
            reply = QMessageBox.warning(
                self,
                "Unknown instrument",
                f"No symbol is known for token {self.token_id}.\n\n"
                "The instrument symbol map has not been received, or this token "
                "is not in the map. Submitting an order without a verified "
                "symbol is strongly discouraged.\n\n"
                "Send anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        self.send_requested.emit(
            self.token_id,
            float(self.size_spinbox.value()),
            float(self.price_spinbox.value()),
            self.tif_combo.currentText(),
        )

    def closeEvent(self, event) -> None:
        self.closed.emit(self.token_id)
        super().closeEvent(event)
