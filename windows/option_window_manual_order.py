"""Manual order sender mixin for OptionTradingWindow.

ManualOrderMixin manages the lifecycle of ManualOrderSender popup widgets
and handles double-click-to-order on BidP/AskP cells. It is a plain mixin
class (no QWidget base) and expects the host to supply:

    self.table_widget           — OptionTableWidget instance
    self._manual_order_senders  — dict[int, ManualOrderSender]
    self.request_count          — int
    self.tab_change_signal      — pyqtSignal(str)
"""

import logging

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor

from widgets.manual_order_sender import ManualOrderSender
from config.option_window import COLUMN_CONFIG

_logger = logging.getLogger(__name__)


class ManualOrderMixin:
    """Manages manual order sender popups for the option trading window."""

    def handle_table_cell_double_clicked(self, row: int, col: int) -> None:
        """Open the manual order sender on double-click of BidP or AskP.

        Double-click BidP -> pre-fill +ve size (buy) at the bid price.
        Double-click AskP -> pre-fill -ve size (sell) at the ask price.
        """
        if col >= len(COLUMN_CONFIG):
            return
        col_config = COLUMN_CONFIG[col]
        if col_config.field_type not in ("bid_price", "ask_price"):
            return

        item = self.table_widget.item(row, col)
        if not item:
            return

        token = item.data(Qt.ItemDataRole.UserRole)
        if token is None:
            return

        try:
            price = float(item.text().replace(",", ""))
        except (ValueError, AttributeError):
            price = 0.0

        initial_size = 1.0 if col_config.field_type == "bid_price" else -1.0
        self._show_manual_order_sender(int(token), initial_size=initial_size, initial_price=price)

    def _show_manual_order_sender(self, token_id: int,
                                  initial_size: float = 1.0,
                                  initial_price: float = 0.0) -> None:
        """Show or create a ManualOrderSender popup for the given token."""
        existing_widget = self._manual_order_senders.get(token_id)
        if existing_widget is not None:
            existing_widget.size_spinbox.setValue(initial_size)
            existing_widget.price_spinbox.setValue(initial_price)
            existing_widget.show()
            existing_widget.raise_()
            existing_widget.activateWindow()
            return

        sender_widget = ManualOrderSender(
            token_id=token_id, parent=self,
            initial_size=initial_size, initial_price=initial_price,
        )
        sender_widget.setWindowFlag(Qt.WindowType.Window, True)
        sender_widget.move(QCursor.pos())
        sender_widget.send_requested.connect(self.handle_manual_order_send)
        sender_widget.closed.connect(self._remove_manual_order_sender)
        self._manual_order_senders[token_id] = sender_widget
        sender_widget.show()

    def _remove_manual_order_sender(self, token_id: int) -> None:
        """Remove a closed ManualOrderSender from the tracking dict."""
        self._manual_order_senders.pop(int(token_id), None)

    def handle_manual_order_send(self, token_id: int, size: float,
                                 price: float, tif: str) -> None:
        """Send the manual order request through the existing UI signal."""
        _logger.info(
            "Manual order requested: token=%s size=%s price=%s tif=%s",
            token_id, size, price, tif,
        )
        action = "new-order" if tif.lower() == "gtc" else "take-position"
        self.tab_change_signal.emit(
            f"executor${action}${token_id}${size}${price}${self.request_count}"
        )
