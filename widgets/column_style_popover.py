"""Non-modal popover for adjusting column width and decimal places.

Anchored to a column header, applies changes instantly, closes on
focus loss. Persists overrides to gui_config.json.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox, QPushButton,
)
from PyQt6.QtCore import Qt, pyqtSignal


class ColumnStylePopover(QWidget):
    """Small floating panel for per-column style adjustments.

    Emits style_changed(col_index, field, value) on every spinbox change
    so the host table can apply immediately. Emits reset_requested(col_index)
    when the user clicks Reset.
    """

    style_changed = pyqtSignal(int, str, int)   # col_index, "width"|"decimals", value
    reset_requested = pyqtSignal(int)            # col_index

    def __init__(self, col_index: int, col_name: str,
                 current_width: int, current_decimals: int,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup)
        self._col_index = col_index
        self.setFixedWidth(180)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)

        # Header
        title = QLabel(f"<b>{col_name}</b>")
        layout.addWidget(title)

        # Width
        w_row = QHBoxLayout()
        w_row.addWidget(QLabel("Width:"))
        self._width_spin = QSpinBox()
        self._width_spin.setRange(1, 500)
        self._width_spin.setValue(current_width)
        self._width_spin.valueChanged.connect(
            lambda v: self.style_changed.emit(self._col_index, "width", v)
        )
        w_row.addWidget(self._width_spin)
        layout.addLayout(w_row)

        # Decimals
        d_row = QHBoxLayout()
        d_row.addWidget(QLabel("Decimals:"))
        self._dec_spin = QSpinBox()
        self._dec_spin.setRange(0, 10)
        self._dec_spin.setValue(current_decimals)
        self._dec_spin.valueChanged.connect(
            lambda v: self.style_changed.emit(self._col_index, "decimals", v)
        )
        d_row.addWidget(self._dec_spin)
        layout.addLayout(d_row)

        # Reset
        reset_btn = QPushButton("Reset to Default")
        reset_btn.clicked.connect(
            lambda: self.reset_requested.emit(self._col_index)
        )
        layout.addWidget(reset_btn)
