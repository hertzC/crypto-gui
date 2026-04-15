"""Order confirmation dialog — Phase 1 fat-finger protection.

The dialog is intentionally designed to be slow to confirm:

* Cancel is the default button (Enter → Cancel, not Confirm).
* The Confirm button is disabled for ``arm_delay_ms`` milliseconds
  after the dialog opens. This prevents a double-click reflex from
  the option table from accidentally routing an order.
* The dialog shows MOCK (yellow) or PROD (red) mode explicitly so
  the trader always knows whether the order will reach the exchange.

Usage::

    from widgets.order_confirm_dialog import OrderConfirmDialog
    from PyQt6.QtWidgets import QDialog

    dlg = OrderConfirmDialog(
        symbol="BTC-26JAN24-40000-C",
        direction="BUY",
        qty=5.0,
        price=0.035,
        notional_label="~$7,250 USD",
        tif="GTC",
        mock_mode=False,
        arm_delay_ms=300,
        warning="Price is 2.4% from reference (warn threshold: 2.0%).",
        parent=self,
    )
    if dlg.exec() == QDialog.DialogCode.Accepted:
        send_order(...)
"""

from typing import Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class OrderConfirmDialog(QDialog):
    """Structured order-review dialog with an armed Confirm button.

    Args:
        symbol:         Instrument name string.
        direction:      ``"BUY"`` or ``"SELL"``.
        qty:            Absolute order quantity (>0).
        price:          Limit price (instrument's native units).
        notional_label: Pre-formatted notional string shown as-is, e.g.
                        ``"~$7,250 USD"`` or ``"0.175 BTC (raw)"``.
        tif:            Time-in-force, e.g. ``"GTC"``.
        mock_mode:      True → yellow MOCK badge; False → red PROD badge.
        arm_delay_ms:   Milliseconds before Confirm becomes clickable.
        warning:        Optional advisory text shown in amber below the grid.
        parent:         Parent widget.
    """

    def __init__(
        self,
        symbol: str,
        direction: str,
        qty: float,
        price: float,
        notional_label: str,
        tif: str,
        mock_mode: bool = False,
        arm_delay_ms: int = 300,
        warning: Optional[str] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Confirm Order")
        self.setModal(True)
        self.setMinimumWidth(360)
        self._build_ui(symbol, direction, qty, price, notional_label, tif, mock_mode, warning)
        self._confirm_btn.setEnabled(False)
        QTimer.singleShot(int(arm_delay_ms), self._arm_confirm)

    # ─── UI construction ─────────────────────────────────────────────

    def _build_ui(
        self,
        symbol: str,
        direction: str,
        qty: float,
        price: float,
        notional_label: str,
        tif: str,
        mock_mode: bool,
        warning: Optional[str],
    ) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 10, 12, 10)

        layout.addWidget(self._make_mode_badge(mock_mode))
        layout.addWidget(self._hline())

        dir_color = "#44bb44" if direction == "BUY" else "#cc4444"
        rows = [
            ("Symbol",    symbol),
            ("Direction", f'<span style="color:{dir_color};font-weight:bold;">{direction}</span>'),
            ("Qty",       f"{qty:g}"),
            ("Price",     f"{price:g}"),
            ("Notional",  notional_label),
            ("TIF",       tif),
        ]
        for label_text, value_html in rows:
            layout.addLayout(self._grid_row(label_text, value_html))

        if warning:
            warn_lbl = QLabel(warning)
            warn_lbl.setWordWrap(True)
            warn_lbl.setStyleSheet("color: #e8a000; font-style: italic;")
            layout.addWidget(warn_lbl)

        layout.addWidget(self._hline())
        layout.addLayout(self._button_row())

    def _make_mode_badge(self, mock_mode: bool) -> QLabel:
        if mock_mode:
            text = "\u26a0  MOCK \u2014 NOT routed to exchange"
            style = (
                "background:#5a4e00; color:#ffe066; font-weight:bold;"
                "padding:4px 8px; border-radius:4px;"
            )
        else:
            text = "\u26a1  PROD \u2014 LIVE TRADING"
            style = (
                "background:#6a0000; color:#ff9999; font-weight:bold;"
                "padding:4px 8px; border-radius:4px;"
            )
        badge = QLabel(text)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(style)
        return badge

    @staticmethod
    def _hline() -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        return sep

    @staticmethod
    def _grid_row(label: str, value_html: str) -> QHBoxLayout:
        row = QHBoxLayout()
        lbl = QLabel(f"<b>{label}:</b>")
        lbl.setMinimumWidth(80)
        val = QLabel(value_html)
        val.setTextFormat(Qt.TextFormat.RichText)
        row.addWidget(lbl)
        row.addWidget(val)
        row.addStretch()
        return row

    def _button_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setDefault(True)   # Enter key → Cancel
        cancel_btn.clicked.connect(self.reject)

        self._confirm_btn = QPushButton("Confirm")
        self._confirm_btn.setStyleSheet("color: #ff8080; font-weight: bold;")
        self._confirm_btn.clicked.connect(self.accept)

        row.addStretch()
        row.addWidget(cancel_btn)
        row.addWidget(self._confirm_btn)
        return row

    def _arm_confirm(self) -> None:
        self._confirm_btn.setEnabled(True)
