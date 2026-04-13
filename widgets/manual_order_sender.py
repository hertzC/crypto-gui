from PyQt6.QtCore import pyqtSignal, QTimer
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

from config.gui_config_manager import get_manager as get_config_manager
from config.instrument_symbol_registry import get_registry as get_symbol_registry


# Persisted size is shared across all manual order sender popups —
# one canonical "Manual Order" window size, not per-token.
_SIZE_CONFIG_KEY = "manual_order_sender"


class ManualOrderSender(QWidget):
    """Small popup used to send a manual order for one token."""

    send_requested = pyqtSignal(int, float, float, str)
    closed = pyqtSignal(int)

    def __init__(self, token_id: int, parent: QWidget | None = None,
                 initial_size: float = 1.0, initial_price: float = 0.0):
        super().__init__(parent)
        self.token_id = int(token_id)
        self._symbol = get_symbol_registry().get(self.token_id)
        self._initial_size = initial_size
        self._initial_price = initial_price
        self.setWindowTitle("Manual Order")
        self.setMinimumWidth(200)
        self._build_ui()
        self._restore_size()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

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
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(3)

        self.size_spinbox = QDoubleSpinBox()
        self.size_spinbox.setDecimals(4)
        self.size_spinbox.setRange(-1_000_000_000.0, 1_000_000_000.0)
        self.size_spinbox.setValue(self._initial_size)
        self.size_spinbox.setSingleStep(1.0)
        size_tooltip = "Order size: positive for BUY, negative for SELL"
        self.size_spinbox.setToolTip(size_tooltip)
        size_label = QLabel("Size")
        size_label.setToolTip(size_tooltip)
        form.addRow(size_label, self.size_spinbox)

        self.price_spinbox = QDoubleSpinBox()
        self.price_spinbox.setDecimals(8)
        self.price_spinbox.setRange(0.0, 1_000_000_000.0)
        self.price_spinbox.setValue(self._initial_price)
        self.price_spinbox.setSingleStep(1.0)
        price_tooltip = "Limit price in coin terms (not USD) for options"
        self.price_spinbox.setToolTip(price_tooltip)
        price_label = QLabel("Price")
        price_label.setToolTip(price_tooltip)
        form.addRow(price_label, self.price_spinbox)

        self.tif_combo = QComboBox()
        self.tif_combo.addItems(["GTC", "IOC"])
        form.addRow("TIF", self.tif_combo)

        layout.addLayout(form)

        # ESC to close
        from PyQt6.QtGui import QKeySequence, QShortcut
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.close)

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
        # Close after sending — deferred to next event loop tick because
        # this method runs inside the Send button's clicked signal chain.
        QTimer.singleShot(0, self.close)

    # ─── Size persistence ────────────────────────────────────────────

    def _restore_size(self) -> None:
        """Restore the last size from config, falling back to a compact default."""
        state = get_config_manager().get_window_state(_SIZE_CONFIG_KEY) or {}
        geom = state.get("geometry") or {}
        width = int(geom.get("width") or 220)
        height = int(geom.get("height") or 150)
        self.resize(width, height)

    def _save_size(self) -> None:
        mgr = get_config_manager()
        state = mgr.get_window_state(_SIZE_CONFIG_KEY) or {}
        state["geometry"] = {
            "x": self.x(),
            "y": self.y(),
            "width": self.width(),
            "height": self.height(),
        }
        mgr.set_window_state(_SIZE_CONFIG_KEY, state)

    def closeEvent(self, event) -> None:
        self._save_size()
        self.closed.emit(self.token_id)
        super().closeEvent(event)
