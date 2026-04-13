"""Interaction-handling mixin for OptionTradingWindow.

OptionInteractionsMixin handles user interactions with the option trading
table: mode toggles, trade toggles, dime quantity edits, and trade button
clicks. It is a plain mixin class (no QWidget base) and expects the host
to supply:

    self.table_widget       — OptionTableWidget instance
    self.data               — dict[expiry, dict[strike, {0: call, 1: put}]]
    self.filtered_data      — same shape, delta-filtered subset
    self._pending           — PendingChangeTracker
    self.tab_change_signal  — pyqtSignal(str)
    self.request_count      — int
    self._render(force=True) — trigger a table re-render
"""

import logging
from typing import Any

from PyQt6.QtCore import Qt

from config.option_window import COLUMN_CONFIG

_logger = logging.getLogger(__name__)


class OptionInteractionsMixin:
    """Handles user interactions with the option trading grid."""

    def _revert_pending_change(self, token: int, field: str,
                               original_value: Any) -> None:
        """Called by PendingChangeTracker on timeout to revert a field."""
        self._update_instrument_field(token, field, original_value)

    def set_request_count(self, request_count: int) -> None:
        self.request_count = int(request_count)

    def handle_mode_toggled(self, token: int | str,
                            new_mode: int) -> None:
        """Handle mode toggle from table interaction."""
        token = int(token) if isinstance(token, str) else token
        _logger.info("Mode toggled for token %s to mode %s", token, new_mode)

        original_mode = self._get_quoting_type_for_token(token)
        self._pending.set_pending(token, 'mQuotingType', original_mode, new_mode)

        mode_map = {1: "BASE", 2: "JOIN", 3: "DIME"}
        mode_string = mode_map.get(new_mode, "BASE")
        signal_message = f"param$set-inst$quoting_type${token}${mode_string}"
        self.tab_change_signal.emit(signal_message)

        self._update_quoting_type_in_data(token, new_mode, is_pending=True)
        self._render(force=True)

    def handle_dime_quantity_changed(self, token: int | str,
                                     new_quantity: float) -> None:
        """Handle dime quantity change from table interaction."""
        _logger.info("Dime quantity changed for token %s to %s", token, new_quantity)
        signal_message = f"param$set-inst$min_dime_quantity${token}${new_quantity}"
        self.tab_change_signal.emit(signal_message)

    def handle_trade_toggled(self, token: int | str,
                             is_tradeable: bool) -> None:
        """Handle trade status toggle from table interaction."""
        token = int(token) if isinstance(token, str) else token
        _logger.info("Trade status toggled for token %s to %s", token, is_tradeable)

        original_tradeable = self._get_tradeable_for_token(token)
        self._pending.set_pending(token, 'mIsTradeable', original_tradeable, is_tradeable)
        signal_message = f"trade-status${token}${str(is_tradeable).lower()}"
        self.tab_change_signal.emit(signal_message)

        self._update_tradeable_status_in_data(token, is_tradeable, is_pending=True)
        self._render(force=True)

    def handle_trade_action(self, token: int | str,
                            is_buy: bool) -> None:
        """Handle buy/sell button clicks from table interaction."""
        token = int(token) if isinstance(token, str) else token
        action = 'buy' if is_buy else 'sell'
        signal_message = f"ui$trade${action}${token}"
        self.tab_change_signal.emit(signal_message)

    def handle_item_changed(self, item: Any) -> None:
        """Handle direct edits to table items (e.g., DimeQ column)."""
        if not item:
            return

        col = item.column()
        header_item = self.table_widget.horizontalHeaderItem(col)
        if not header_item:
            return

        col_name = header_item.text()
        if "DimeQ" in col_name:
            token = item.data(Qt.ItemDataRole.UserRole)
            if token:
                try:
                    new_value = float(item.text())
                    self.handle_dime_quantity_changed(token, new_value)
                except ValueError:
                    item.setText("0.0")

    def handle_trade_button_clicked(self, row: int, token: int | str,
                                    buy: bool) -> None:
        """Handle trade button click in a specific row."""
        _logger.info("Trade button clicked in row %d for token %s and buy %s", row, token, buy)
        self.tab_change_signal.emit(f"ui$trade${'buy' if buy else 'sell'}${token}")

    # ─── Data lookup helpers ─────────────────────────────────────────

    def _find_option_by_token(self, token: int | str, field: str,
                              default: Any = None) -> Any:
        """Find an option by token and return the specified field value."""
        token_int = int(token) if isinstance(token, str) else token
        for expiry_data in self.data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    return getattr(call_info, field)
                if put_info and put_info.mToken == token_int:
                    return getattr(put_info, field)
        return default

    def _get_quoting_type_for_token(self, token: int | str) -> int:
        """Get the current quoting type for a token."""
        return self._find_option_by_token(token, 'mQuotingType', default=1)

    def _get_tradeable_for_token(self, token: int | str) -> bool:
        """Get the current tradeable status for a token."""
        return self._find_option_by_token(token, 'mIsTradeable', default=False)

    # ─── Data update helpers ─────────────────────────────────────────

    def _update_instrument_field(self, token: int | str, field_name: str,
                                 value: Any) -> None:
        """Update a field on the instrument matching token in both data and filtered_data."""
        token_int = int(token) if isinstance(token, str) else token
        found = False
        for expiry_data in self.data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    setattr(call_info, field_name, value)
                    found = True
                    _logger.debug("Updated call %s for %s to %s", field_name, token_int, value)
                if put_info and put_info.mToken == token_int:
                    setattr(put_info, field_name, value)
                    found = True
                    _logger.debug("Updated put %s for %s to %s", field_name, token_int, value)

        for expiry_data in self.filtered_data.values():
            for strike_data in expiry_data.values():
                call_info, put_info = strike_data[0], strike_data[1]
                if call_info and call_info.mToken == token_int:
                    setattr(call_info, field_name, value)
                if put_info and put_info.mToken == token_int:
                    setattr(put_info, field_name, value)

        if not found:
            _logger.warning("Token %s not found in data for %s update!", token_int, field_name)

    def _update_tradeable_status_in_data(self, token: int | str,
                                         is_tradeable: bool,
                                         is_pending: bool = False) -> None:
        self._update_instrument_field(token, 'mIsTradeable', is_tradeable)

    def _update_quoting_type_in_data(self, token: int | str,
                                     new_mode: int,
                                     is_pending: bool = False) -> None:
        self._update_instrument_field(token, 'mQuotingType', new_mode)
