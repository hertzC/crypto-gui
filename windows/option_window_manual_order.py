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
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor

from config.exchange_info import get_spec, InstrumentSpec
from config.option_window import COLUMN_CONFIG
from widgets.manual_order_sender import ManualOrderSender
from widgets.pricing.ref_price import OptionWindowRefPriceProvider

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

        ref_provider = OptionWindowRefPriceProvider(self)
        is_option = self._token_is_option(token_id)
        # Futures/perp qty is in USD — default to $10,000 rather than 1 USD.
        if not is_option and abs(initial_size) <= 1.0:
            initial_size = 10_000.0 if initial_size >= 0 else -10_000.0
        sender_widget = ManualOrderSender(
            token_id=token_id, parent=self,
            initial_size=initial_size, initial_price=initial_price,
            mock_mode=getattr(self, "_mock_mode", False),
            ref_price_provider=ref_provider,
            spot_usd=self._get_spot_usd(),
            is_option=is_option,
            instrument_spec=self._get_instrument_spec(token_id, is_option),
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

    def _token_is_option(self, token_id: int) -> bool:
        """Return True if token_id maps to an option, False for futures/perp.

        Reads ``mIsOption`` directly from the cached ``InstrumentInfoUI``
        struct. Defaults to True (option) when the token cannot be found,
        so that the qty unit assumption is conservative (BTC, not USD).
        """
        futures_info = getattr(self, "futures_info", {})
        for fi in futures_info.values():
            if fi is not None and int(getattr(fi, "mToken", -1)) == token_id:
                return False  # found in futures_info → future or perp
        # Search the options data dict for the token.
        data = getattr(self, "data", {})
        for strikes in data.values():
            if not isinstance(strikes, dict):
                continue
            for sides in strikes.values():
                if not isinstance(sides, dict):
                    continue
                for info in sides.values():
                    if info is not None and int(getattr(info, "mToken", -1)) == token_id:
                        return bool(getattr(info, "mIsOption", 1))
        return True  # default: assume option

    def _coin_from_token(self, token_id: int) -> str:
        """Extract the base coin from the symbol (e.g. 'BTC-...' → 'BTC').

        Falls back to 'BTC' when the symbol is unavailable, since that is
        the only coin currently traded.
        """
        from config.instrument_symbol_registry import get_registry
        symbol = get_registry().get(token_id)
        if symbol and "-" in symbol:
            return symbol.split("-")[0].upper()
        return "BTC"

    def _get_instrument_spec(self, token_id: int, is_option: bool) -> Optional[InstrumentSpec]:
        """Look up the exchange InstrumentSpec for this token.

        Instrument type is determined by:
          - ``is_option=True``  → ``"option"``
          - expiry == 0         → ``"perp"``
          - expiry != 0         → ``"future"``
        """
        coin = self._coin_from_token(token_id)
        if is_option:
            inst_type = "option"
        else:
            # Distinguish perp (expiry=0) from dated future.
            futures_info = getattr(self, "futures_info", {})
            inst_type = "future"
            for fi in futures_info.values():
                if fi is not None and int(getattr(fi, "mToken", -1)) == token_id:
                    expiry = int(getattr(fi, "mExpiryDate", 1))
                    inst_type = "perp" if expiry == 0 else "future"
                    break
        return get_spec("deribit", coin, inst_type)

    def _get_spot_usd(self) -> Optional[float]:
        """Best-effort spot price from the perp futures_info (expiry=0).

        Returns the bid-ask mid of the perpetual future, or its fair price,
        or None if no futures info is available. Used to convert coin-unit
        option prices to USD notional in the fat-finger checks.
        """
        futures_info = getattr(self, "futures_info", {})
        info = futures_info.get(0)  # perp has expiry=0
        if info is None:
            # Fall back to any available futures instrument.
            for v in futures_info.values():
                if v is not None:
                    info = v
                    break
        if info is None:
            return None
        bid = getattr(info, "mBidPrice", None)
        ask = getattr(info, "mAskPrice", None)
        if bid and ask and float(bid) > 0 and float(ask) > 0:
            return float(0.5 * (float(bid) + float(ask)))
        fair = getattr(info, "mFairPrice", None)
        if fair and float(fair) > 0:
            return float(fair)
        return None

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
