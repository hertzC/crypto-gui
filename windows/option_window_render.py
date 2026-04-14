"""Rendering mixin for OptionTradingWindow.

Plain mixin (no QWidget base) providing cell, row, and full-table rendering.
Expects host to supply: table_widget, data, filtered_data, futures_info,
atm_strikes, selected_expiry_dates, usd_price_mode, coin_quantity_mode,
is_simulation, _pending, _visible_instrument_types, last_render_updated,
batch_table_updates().
"""
import time
from typing import Any
from PyQt6.QtWidgets import QTableWidgetItem
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush
from config.option_window import (
    DERIBIT_COIN_QUANTITY_MULTIPLIERS, COLUMN_CONFIG,
    REFRESH_INTERVAL, CONDITIONAL_COLORS, CALCULATED_FIELDS,
)
from config.palette import (
    CELL_ATM_ROW, CELL_PENDING, CELL_TRADE_ON, CELL_TRADE_OFF,
    CELL_MODE_DIME, CELL_MODE_JOIN, CELL_MODE_BASE, CELL_DIME_QTY,
    CELL_SEPARATOR, CELL_SIM_BUTTON,
)
from config.instrument_symbol_registry import get_registry as get_symbol_registry


class OptionRenderMixin:
    """Rendering methods for the option trading table."""

    def _get_or_create_item(self, index: int, col_idx: int, text: str) -> QTableWidgetItem:
        """Return existing item at (index, col_idx) with updated text, or create new one."""
        item = self.table_widget.item(index, col_idx)
        if item is None:
            item = QTableWidgetItem(text)
            self.table_widget.setItem(index, col_idx, item)
        else:
            item.setText(text)
        return item

    def _get_cell_value(self, col_name: str, field_type: str,
                        field_name: str | None, source: str,
                        apply_multiplier: bool, call_info: Any,
                        put_info: Any, strike_price: int,
                        price_multiplier: float,
                        qty_multiplier: float) -> Any:
        """Get the value for a cell, handling calculated fields and regular fields."""
        if col_name in CALCULATED_FIELDS:
            return CALCULATED_FIELDS[col_name](call_info, put_info, price_multiplier)
        if field_name is None:
            return "" if field_type == "edge" else None
        info_obj = call_info if source == "call" else put_info
        value = getattr(info_obj, field_name)
        if apply_multiplier:
            value = value * (qty_multiplier if field_type == "quantity" else price_multiplier)
        return value

    def _get_cell_color(self, col_name: str, source: str,
                        base_color: QColor | None, call_info: Any,
                        put_info: Any, value: Any,
                        is_atm_strike: bool) -> QColor | None:
        """Determine cell color based on conditional rules and ATM status."""
        if col_name in CONDITIONAL_COLORS:
            condition_func, true_color, false_color = CONDITIONAL_COLORS[col_name]
            info_obj = call_info if source == "call" else put_info
            if value == 0:
                return base_color
            return (true_color or base_color) if condition_func(info_obj, value) else (false_color or base_color)
        if is_atm_strike and col_name == "Divider":
            return CELL_ATM_ROW
        return base_color

    def _create_cell_item(self, value: Any, field_type: str,
                          field_name: str | None, color: QColor | None,
                          is_atm_strike: bool, col_name: str,
                          decimals: int = 0,
                          force_native_decimals: bool = False) -> QTableWidgetItem:
        """Create a QTableWidgetItem with proper formatting and styling."""
        if field_name == "mPositionSize" and value == 0:
            item = QTableWidgetItem("")
        elif col_name == "Divider":
            item = QTableWidgetItem(str(value))
            if is_atm_strike:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
                item.setForeground(QColor(0, 0, 0))
        else:
            item = self.table_widget.create_styled_item(
                value, field_type, decimals=decimals,
                force_native_decimals=force_native_decimals)
        if color is not None:
            item.setBackground(color)
        return item

    def _render_mode_cell(self, index: int, col_idx: int, source: str,
                          call_info: Any, put_info: Any) -> None:
        """Render a quoting mode (B/J/D) cell."""
        token = call_info.mToken if source == "call" else put_info.mToken
        quoting_type = call_info.mQuotingType if source == "call" else put_info.mQuotingType
        mode_text = ["B", "J", "D"][quoting_type - 1] if 1 <= quoting_type <= 3 else "B"
        item = self._get_or_create_item(index, col_idx, mode_text)
        item.setData(Qt.ItemDataRole.UserRole, token)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if self._pending.is_pending(token, 'mQuotingType'):
            item.setBackground(CELL_PENDING)
        else:
            mode_colors = {"D": CELL_MODE_DIME, "J": CELL_MODE_JOIN}
            item.setBackground(mode_colors.get(mode_text, CELL_MODE_BASE))
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _render_dime_cell(self, index: int, col_idx: int, source: str,
                          call_info: Any, put_info: Any) -> None:
        """Render a dime quantity input cell."""
        token = call_info.mToken if source == "call" else put_info.mToken
        value = call_info.mMinDimeQuantity if source == "call" else put_info.mMinDimeQuantity
        item = self._get_or_create_item(index, col_idx, f"{value:.1f}")
        item.setData(Qt.ItemDataRole.UserRole, token)
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight)
        item.setBackground(CELL_DIME_QTY)
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable)

    def _render_sim_button(self, index: int, col_idx: int, col_name: str,
                           source: str, call_info: Any, put_info: Any) -> None:
        """Render a simulation buy/sell button cell."""
        item = self._get_or_create_item(index, col_idx, col_name[0])
        token = call_info.mToken if source == "call" else put_info.mToken
        item.setData(Qt.ItemDataRole.UserRole, token)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item.setBackground(CELL_SIM_BUTTON)
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _render_trade_button(self, index: int, col_idx: int, col_name: str,
                             source: str, color: QColor | None,
                             info_obj: Any, call_info: Any, put_info: Any,
                             is_atm_strike: bool) -> None:
        """Render a callTrade/putTrade toggle button cell."""
        item = self._get_or_create_item(index, col_idx, "T" if info_obj.mIsTradeable else "X")
        item.setData(Qt.ItemDataRole.UserRole, info_obj.mToken)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if self._pending.is_pending(info_obj.mToken, 'mIsTradeable'):
            item.setBackground(CELL_PENDING)
        else:
            cell_color = self._get_cell_color(col_name, source, color, call_info, put_info, info_obj.mIsTradeable, is_atm_strike)
            if cell_color:
                item.setBackground(cell_color)
            elif info_obj.mIsTradeable:
                item.setBackground(CELL_TRADE_ON)
            else:
                item.setBackground(CELL_TRADE_OFF)
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _render_data_cell(self, index: int, col_idx: int, col_config: Any,
                          call_info: Any, put_info: Any, strike_price: int,
                          price_multiplier: float, qty_multiplier: float,
                          is_atm_strike: bool) -> None:
        """Render a regular data cell (price, greek, position, etc.)."""
        col_name, field_type = col_config.name, col_config.field_type
        field_name, source, color = col_config.field_name, col_config.source, col_config.color
        value = self._get_cell_value(
            col_name, field_type, field_name, source, col_config.apply_multiplier,
            call_info, put_info, strike_price, price_multiplier, qty_multiplier)
        if value is None:
            return
        cell_color = self._get_cell_color(col_name, source, color, call_info, put_info, value, is_atm_strike)
        col_decimals = col_config.decimals or 0
        item = self.table_widget.item(index, col_idx)
        if item is None:
            item = self._create_cell_item(value, field_type, field_name, cell_color, is_atm_strike, col_name, decimals=col_decimals)
            self.table_widget.setItem(index, col_idx, item)
        else:
            self.table_widget.update_styled_item(item, value, field_type, decimals=col_decimals)
            if field_name == "mPositionSize" and value == 0:
                item.setText("")
                item.setForeground(QBrush())
            elif col_name == "Divider":
                font = item.font()
                font.setBold(is_atm_strike)
                item.setFont(font)
                item.setForeground(QColor(0, 0, 0) if is_atm_strike else QBrush())
        item.setBackground(cell_color if cell_color is not None else QBrush())
        # Tooltips
        if field_name == "mPositionSize" and source in ("call", "put"):
            info_obj = call_info if source == "call" else put_info
            item.setData(Qt.ItemDataRole.UserRole, info_obj.mToken)
            item.setToolTip(get_symbol_registry().get_or_token(info_obj.mToken))
        elif field_type in ("bid_price", "ask_price") and source in ("call", "put"):
            info_obj = call_info if source == "call" else put_info
            item.setData(Qt.ItemDataRole.UserRole, info_obj.mToken)
            symbol = get_symbol_registry().get_or_token(info_obj.mToken)
            side = "BUY" if field_type == "bid_price" else "SELL"
            edge = "green = edge: TV < bid" if field_type == "bid_price" else "red = edge: TV > ask"
            item.setToolTip(f"{symbol}\n{edge}\nDouble-click to {side}")
        elif col_name == "Divider":
            reg = get_symbol_registry()
            item.setToolTip(f"Call: {reg.get(call_info.mToken) or 'token:' + str(call_info.mToken)}\n"
                            f"Put:  {reg.get(put_info.mToken) or 'token:' + str(put_info.mToken)}")
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _create_separator_row(self, row_idx: int, next_expiry: int | None = None) -> None:
        """Create a separator row between expiries."""
        self.table_widget.setRowHeight(row_idx, 16)
        for col_idx in range(self.table_widget.columnCount()):
            item = QTableWidgetItem("")
            item.setBackground(CELL_SEPARATOR)
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.table_widget.setItem(row_idx, col_idx, item)
        if next_expiry is not None:
            divider_col = next((i for i, c in enumerate(COLUMN_CONFIG) if c.name == "Divider"), 0)
            divider_item = self.table_widget.item(row_idx, divider_col)
            if divider_item is not None:
                divider_item.setText("PERP" if next_expiry == 0 else str(next_expiry))
                divider_item.setForeground(QColor(180, 180, 180))

    def _render_future_row(self, index: int, future_info: Any, visible_columns: list) -> None:
        """Render a futures instrument row."""
        for col_idx in range(self.table_widget.columnCount()):
            self.table_widget.takeItem(index, col_idx)
        call_info = put_info = future_info
        price_multiplier = 1
        # For futures/perps the raw bid/ask quantity is in USD notional.
        # In "Coin" qty mode we convert to coin-equivalent by dividing by
        # spot (qty_multiplier = 1/spot so value * multiplier = coin qty).
        # In "Raw" mode we leave it as raw USD.
        if self.coin_quantity_mode and future_info.mBasePrice > 0:
            qty_multiplier = 1.0 / future_info.mBasePrice
        else:
            qty_multiplier = 1
        for col_idx, cc in visible_columns:
            if cc.source in ("put", "putTrade"):
                continue
            if cc.source == "strike" and cc.name not in ("Base", "Forward", "Divider"):
                continue
            if cc.field_type in ("button", "drop", "fill"):
                continue
            value = ("PERP" if int(future_info.mExpiryDate) == 0 else "FUT") if cc.name == "Divider" else self._get_cell_value(
                cc.name, cc.field_type, cc.field_name, cc.source, cc.apply_multiplier,
                call_info, put_info, 0, price_multiplier, qty_multiplier)
            if value is None or (cc.field_name == "mStrikePrice" and value == 0):
                continue
            cell_color = self._get_cell_color(cc.name, cc.source, cc.color, call_info, put_info, value, False)
            col_decimals = cc.decimals or 0
            if cc.field_type in ('price', 'price_empty', 'bid_price', 'ask_price', 'adjustment'):
                col_decimals = 0
            item = self.table_widget.item(index, col_idx)
            if item is None:
                item = self._create_cell_item(value, cc.field_type, cc.field_name, cell_color, False, cc.name,
                                              decimals=col_decimals, force_native_decimals=True)
                self.table_widget.setItem(index, col_idx, item)
            else:
                self.table_widget.update_styled_item(item, value, cc.field_type, decimals=col_decimals,
                                                     force_native_decimals=True)
            item.setBackground(cell_color if cell_color is not None else QBrush())
            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
            if cc.field_name == "mPositionSize" and cc.source in ("call", "put"):
                item.setData(Qt.ItemDataRole.UserRole, future_info.mToken)
                item.setToolTip(get_symbol_registry().get_or_token(future_info.mToken))
            elif cc.field_type in ("bid_price", "ask_price"):
                item.setData(Qt.ItemDataRole.UserRole, future_info.mToken)
                sym = get_symbol_registry().get_or_token(future_info.mToken)
                item.setToolTip(f"{sym}\nDouble-click to {'BUY' if cc.field_type == 'bid_price' else 'SELL'}")
            elif cc.name == "Divider":
                sym = get_symbol_registry().get(future_info.mToken) or f"token:{future_info.mToken}"
                item.setToolTip(f"Future: {sym}")

    def _render_option_row(self, index: int, call_info: Any, put_info: Any,
                           strike_price: int, expiry_date: int,
                           visible_columns: list) -> None:
        """Render an option strike row (call + put columns)."""
        price_multiplier = call_info.mBasePrice if self.usd_price_mode else 1
        qty_multiplier = DERIBIT_COIN_QUANTITY_MULTIPLIERS if self.coin_quantity_mode else 1
        is_atm = strike_price == self.atm_strikes.get(expiry_date)
        for col_idx, cc in visible_columns:
            if cc.field_type == "button":
                if cc.source in ("callTrade", "putTrade"):
                    info_obj = call_info if cc.source == "callTrade" else put_info
                    self._render_trade_button(index, col_idx, cc.name, cc.source, cc.color,
                                              info_obj, call_info, put_info, is_atm)
                elif self.is_simulation:
                    self._render_sim_button(index, col_idx, cc.name, cc.source, call_info, put_info)
                continue
            if cc.field_type == "drop":
                self._render_mode_cell(index, col_idx, cc.source, call_info, put_info)
                continue
            if cc.field_type == "fill":
                self._render_dime_cell(index, col_idx, cc.source, call_info, put_info)
                continue
            self._render_data_cell(index, col_idx, cc, call_info, put_info,
                                   strike_price, price_multiplier, qty_multiplier, is_atm)

    def _on_symbol_map_ready(self) -> None:
        """UI-thread slot: triggered once when the symbol map first arrives."""
        self._render(force=True)

    def _render(self, force: bool = False) -> None:
        """Render the cached filtered data to the table."""
        if time.time() - self.last_render_updated < REFRESH_INTERVAL and not force:
            return
        self.last_render_updated = time.time()
        self.table_widget.blockSignals(True)
        try:
            with self.batch_table_updates():
                if not self.selected_expiry_dates or not self.filtered_data:
                    self.table_widget.setRowCount(0)
                    return
                show_perp = "PERP" in self._visible_instrument_types
                show_fut = "FUT" in self._visible_instrument_types
                show_opt = "OPT" in self._visible_instrument_types

                def _fut_visible(fi: Any) -> bool:
                    is_p = int(fi.mExpiryDate) == 0
                    return (is_p and show_perp) or (not is_p and show_fut)

                num_opt = sum(len(ed) for ed in self.filtered_data.values()) if show_opt else 0
                num_fut = sum(1 for e in self.filtered_data
                              if self.futures_info.get(e) is not None and _fut_visible(self.futures_info[e]))
                visible_expiries = []
                for e in sorted(self.filtered_data.keys()):
                    has_opts = show_opt and len(self.filtered_data[e]) > 0
                    fi = self.futures_info.get(e)
                    has_fut = fi is not None and _fut_visible(fi)
                    if has_opts or has_fut:
                        visible_expiries.append(e)
                num_sep = max(0, len(visible_expiries) - 1)
                total_rows = num_opt + num_fut + num_sep
                if self.table_widget.rowCount() != total_rows:
                    self.table_widget.setRowCount(total_rows)
                vis_cols = [(i, c) for i, c in enumerate(COLUMN_CONFIG)
                            if not self.table_widget.isColumnHidden(i)]
                index = 0
                rendered = 0
                for expiry_date in sorted(self.filtered_data.keys()):
                    expiry_has_rows = False
                    fi = self.futures_info.get(expiry_date)
                    if fi is not None and _fut_visible(fi):
                        self._render_future_row(index, fi, vis_cols)
                        index += 1
                        expiry_has_rows = True
                    if show_opt:
                        for sp in sorted(self.filtered_data[expiry_date].keys()):
                            ci = self.filtered_data[expiry_date][sp][0]
                            pi = self.filtered_data[expiry_date][sp][1]
                            if ci is None or pi is None:
                                continue
                            self._render_option_row(index, ci, pi, sp, expiry_date, vis_cols)
                            index += 1
                            expiry_has_rows = True
                    if expiry_has_rows:
                        rendered += 1
                        if rendered < len(visible_expiries):
                            cur_idx = visible_expiries.index(expiry_date)
                            nxt = visible_expiries[cur_idx + 1] if cur_idx + 1 < len(visible_expiries) else None
                            self._create_separator_row(index, next_expiry=nxt)
                            index += 1
        finally:
            self.table_widget.blockSignals(False)
