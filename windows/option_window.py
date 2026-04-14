"""Option trading window -- main class composing all mixins.

OptionTradingWindow inherits from three mixins (ManualOrderMixin,
OptionRenderMixin, OptionInteractionsMixin) and BaseTableWindow.
"""
import logging
from typing import Any
from PyQt6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QKeySequence, QShortcut, QColor
from widgets.dropdown_selector import MultiSelectComboBox
from widgets.range_slider import RangeSlider
from widgets.option_table_widget import OptionTableWidget
from widgets.base_table_window import BaseTableWindow
from config.option_window import (
    DEFAULT_COLUMN_PRESET, COLUMN_CONFIG, DEFAULT_DELTA_MIN,
    DEFAULT_DELTA_MAX, FIELD_TYPES, USD_MODE_PRICE_DECIMALS,
    COLUMN_PRESETS,
)
from widgets.pending_change_tracker import PendingChangeTracker
from config.gui_config_manager import get_window_position
from config.instrument_symbol_registry import get_registry as get_symbol_registry
from cpp_structs import InstrumentInfoExpiryUI
from windows.option_window_render import OptionRenderMixin
from windows.option_window_interactions import OptionInteractionsMixin
from windows.option_window_manual_order import ManualOrderMixin

_logger = logging.getLogger(__name__)


class OptionTradingWindow(ManualOrderMixin, OptionRenderMixin,
                          OptionInteractionsMixin, BaseTableWindow):
    """Main option trading window combining rendering, interactions, and manual orders."""
    tab_change_signal = pyqtSignal(str)
    quoter_state_updated = pyqtSignal(bool)

    def __init__(self) -> None:
        x_pos, y_pos, width, height = get_window_position("option_trading")
        super().__init__(window_title_name="Option Windows", x_pos=x_pos, y_pos=y_pos, width=width, height=height)
        self.data: dict = {}
        self.filtered_data: dict = {}
        self.atm_strikes: dict = {}
        self.futures_info: dict = {}
        self.request_count: int = 0
        self.selected_expiry_dates: set = set()
        self._pending_expiry_selection: set | None = None
        self.last_render_updated: float = 0
        self.is_simulation: bool = False
        self.delta_min, self.delta_max = DEFAULT_DELTA_MIN, DEFAULT_DELTA_MAX
        self.usd_price_mode: bool = True
        self.coin_quantity_mode: bool = True
        self._pending = PendingChangeTracker(
            revert_callback=self._revert_pending_change,
            render_callback=lambda: self._render(force=True), parent=self)
        self._manual_order_senders: dict = {}
        self._prev_tradeable_state: dict = {}
        self._prev_global_trading_on: bool | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the toolbar (dropdowns, buttons, slider) and table widget."""
        self.instrument_info_layout = QVBoxLayout(self)
        self.expiry_layout = QHBoxLayout()
        from config.gui_config_manager import get_font
        dd_font = get_font("size_dropdown", 9)
        # Expiry dropdown
        self.expiry_dropdown = MultiSelectComboBox()
        self.expiry_dropdown.setFixedWidth(160)
        self.expiry_dropdown.setStyleSheet(f"font-size: {dd_font}pt;")
        self.expiry_dropdown.addItem("ALL")
        self.expiry_dropdown.list_view.item(0).setCheckState(Qt.CheckState.Checked)
        self.expiry_dropdown.list_view.itemChanged.connect(
            lambda item: self.on_expiry_dropdown_changed(item))
        self.expiry_layout.addWidget(self.expiry_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)
        # Type dropdown
        self._type_items = ("PERP", "FUT", "OPT")
        self._visible_instrument_types: set = set(self._type_items)
        self.type_dropdown = MultiSelectComboBox()
        self.type_dropdown.setFixedWidth(90)
        self.type_dropdown.setStyleSheet(f"font-size: {dd_font}pt;")
        for label in ["ALL"] + list(self._type_items):
            self.type_dropdown.addItem(label)
            self.type_dropdown.list_view.item(
                self.type_dropdown.list_view.count() - 1
            ).setCheckState(Qt.CheckState.Checked)
        self.type_dropdown.set_text("P+F+O")
        self.type_dropdown.list_view.itemChanged.connect(
            lambda item: self._on_type_dropdown_changed(item))
        self.expiry_layout.addWidget(self.type_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)
        # Price / Qty mode buttons
        self.expiry_layout.addWidget(QLabel("Price Mode:"), alignment=Qt.AlignmentFlag.AlignLeft)
        self.price_mode_button = QPushButton("USD" if self.usd_price_mode else "BTC")
        self.price_mode_button.setFixedWidth(60)
        self.price_mode_button.clicked.connect(self.on_multiplier_changed)
        self.expiry_layout.addWidget(self.price_mode_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.expiry_layout.addWidget(QLabel("Qty Mode:"), alignment=Qt.AlignmentFlag.AlignLeft)
        self.quantity_mode_button = QPushButton("Coin" if self.coin_quantity_mode else "Raw")
        self.quantity_mode_button.setFixedWidth(60)
        self.quantity_mode_button.clicked.connect(self.on_quantity_mode_changed)
        self.expiry_layout.addWidget(self.quantity_mode_button, alignment=Qt.AlignmentFlag.AlignLeft)
        # Delta slider
        self.delta_range_slider = RangeSlider(
            label_text="Call \u0394", min_range=0.0, max_range=1.0,
            initial_min=self.delta_min, initial_max=self.delta_max)
        self.delta_range_slider.range_changed.connect(self.on_delta_range_changed)
        self.expiry_layout.addWidget(self.delta_range_slider)
        self.instrument_info_layout.addLayout(self.expiry_layout)
        # Table
        self.table_widget = self.create_table_widget()
        self.table_widget.mode_toggled.connect(self.handle_mode_toggled)
        self.table_widget.dime_quantity_changed.connect(self.handle_dime_quantity_changed)
        self.table_widget.trade_toggled.connect(self.handle_trade_toggled)
        self.table_widget.trade_action.connect(self.handle_trade_action)
        self.table_widget.preset_requested.connect(self.apply_column_preset)
        self.table_widget.cellDoubleClicked.connect(self.handle_table_cell_double_clicked)
        self.table_widget.itemChanged.connect(self.handle_item_changed)
        self.instrument_info_layout.addWidget(self.table_widget)
        # Shortcuts
        QShortcut(QKeySequence("Ctrl+Space"), self).activated.connect(self.on_multiplier_changed)
        for key in COLUMN_PRESETS.keys():
            QShortcut(QKeySequence(key), self).activated.connect(lambda k=key: self.apply_column_preset(k))
        self.apply_column_preset(DEFAULT_COLUMN_PRESET)
        get_symbol_registry().symbol_map_ready.connect(
            self._on_symbol_map_ready, Qt.ConnectionType.QueuedConnection)

    def create_table_widget(self) -> OptionTableWidget:
        from config.fonts import FONT_SIZE_OPTION_GRID, HEADER_SIZE_OPTION_GRID
        return OptionTableWidget(
            column_config=COLUMN_CONFIG, field_types=FIELD_TYPES,
            font_size=FONT_SIZE_OPTION_GRID, header_font_size=HEADER_SIZE_OPTION_GRID,
            usd_price_decimals=USD_MODE_PRICE_DECIMALS)

    # ─── Server data ingestion ───────────────────────────────────────

    def update_instruments_info(self, instruments_info: InstrumentInfoExpiryUI) -> bool:
        """Parse server data and update filtered data. Returns True if processed."""
        expiry = instruments_info.mExpiryDate
        is_trading_on = instruments_info.mGlobalTradingOn == 1
        prev_trading = getattr(self, '_prev_global_trading_on', None)
        if prev_trading is not None and prev_trading != is_trading_on:
            _logger.warning("mGlobalTradingOn changed: %s -> %s (expiry=%s)",
                            prev_trading, is_trading_on, expiry)
        self._prev_global_trading_on = is_trading_on
        self.quoter_state_updated.emit(is_trading_on)
        # Perp (expiry=0) is not a dated instrument — always accept it so
        # it doesn't get hidden by the expiry dropdown filter. Options and
        # dated futures still respect the user's expiry selection.
        if expiry != 0 and expiry not in self.selected_expiry_dates:
            return False
        self.filtered_data[expiry] = {}
        self.futures_info.pop(expiry, None)
        deltas = []
        for i in range(instruments_info.mCount):
            info = instruments_info.mInstrumentInfo[i]
            if info.mIsOption == 0:
                self.futures_info[expiry] = info
                continue
            if info.mIsOption != 1:
                continue
            strike = int(100 * info.mStrikePrice)
            is_call = int(info.mIsCall)
            token = info.mToken
            self._pending.clear_timed_out(token)
            self.data.setdefault(expiry, {}).setdefault(strike, {0: None, 1: None})[1 - is_call] = info
            for fld in ('mQuotingType', 'mIsTradeable'):
                if self._pending.is_pending(token, fld):
                    if not self._pending.confirm(token, fld, getattr(info, fld)):
                        setattr(info, fld, self._pending.get_pending_value(token, fld))
            prev_t = self._prev_tradeable_state.get(token)
            curr_t = bool(info.mIsTradeable)
            if prev_t is not None and prev_t != curr_t:
                side = "Call" if is_call else "Put"
                _logger.warning("Q-flag %s->%s: expiry=%s strike=%.0f %s token=%s",
                                "T" if prev_t else "X", "T" if curr_t else "X",
                                expiry, info.mStrikePrice, side, token)
            self._prev_tradeable_state[token] = curr_t
            if is_call == 1:
                deltas.append((abs(info.mDelta - 0.50), strike))
                already_vis = strike in self.filtered_data.get(expiry, {})
                margin = 0.005 if already_vis else 0.0
                if (self.delta_min - margin) <= info.mDelta <= (self.delta_max + margin):
                    if strike not in self.filtered_data[expiry]:
                        self.filtered_data[expiry][strike] = self.data[expiry][strike]
        if deltas:
            deltas.sort()
            self.atm_strikes[expiry] = deltas[0][1]
        self._render()
        return True

    # ─── Dropdown / filter handlers ──────────────────────────────────

    def on_multiplier_changed(self) -> None:
        self.usd_price_mode = not self.usd_price_mode
        self.price_mode_button.setText("USD" if self.usd_price_mode else "BTC")
        self.table_widget.set_price_mode(self.usd_price_mode)
        self._render(force=True)

    def on_quantity_mode_changed(self) -> None:
        self.coin_quantity_mode = not self.coin_quantity_mode
        self.quantity_mode_button.setText("Coin" if self.coin_quantity_mode else "Raw")
        self._render(force=True)

    def set_simulation(self) -> None:
        self.is_simulation = True

    def add_expiry_dropdown(self, expiry_date: str) -> None:
        """Add an expiry to the dropdown; restore saved selection if available."""
        if expiry_date in self.expiry_dropdown.get_all_items():
            return
        self.expiry_dropdown.addItem(expiry_date)
        idx = self.expiry_dropdown.list_view.count() - 1
        item = self.expiry_dropdown.list_view.item(idx)
        if self._pending_expiry_selection is not None:
            if int(expiry_date) in self._pending_expiry_selection:
                self.expiry_dropdown.list_view.blockSignals(True)
                item.setCheckState(Qt.CheckState.Checked)
                self.expiry_dropdown.list_view.blockSignals(False)
                self.selected_expiry_dates.add(int(expiry_date))
                self._update_expiry_label()
        elif idx == 1:
            item.setCheckState(Qt.CheckState.Checked)
            self.selected_expiry_dates.add(int(expiry_date))

    _TYPE_ABBREV = {"PERP": "P", "FUT": "F", "OPT": "O"}

    def _on_type_dropdown_changed(self, changed_item: Any) -> None:
        """Slot called when an instrument-type checkbox changes."""
        all_item = self.type_dropdown.list_view.item(0)
        self.type_dropdown.list_view.blockSignals(True)
        if changed_item is all_item:
            st = all_item.checkState()
            for i in range(1, self.type_dropdown.list_view.count()):
                self.type_dropdown.list_view.item(i).setCheckState(st)
        else:
            ac = all(self.type_dropdown.list_view.item(i).checkState() == Qt.CheckState.Checked
                     for i in range(1, self.type_dropdown.list_view.count()))
            all_item.setCheckState(Qt.CheckState.Checked if ac else Qt.CheckState.Unchecked)
        self.type_dropdown.list_view.blockSignals(False)
        self._visible_instrument_types = set(self.type_dropdown.getCheckedItems()) - {"ALL"}
        abbrevs = [self._TYPE_ABBREV[t] for t in ("PERP", "FUT", "OPT")
                   if t in self._visible_instrument_types]
        self.type_dropdown.set_text("+".join(abbrevs) if abbrevs else "None")
        self._render(force=True)

    def on_expiry_dropdown_changed(self, changed_item: Any) -> None:
        """Slot called when an expiry checkbox changes."""
        all_item = self.expiry_dropdown.list_view.item(0)
        lv = self.expiry_dropdown.list_view
        lv.blockSignals(True)
        if changed_item is all_item:
            st = all_item.checkState()
            for i in range(1, lv.count()):
                lv.item(i).setCheckState(st)
        else:
            ac = all(lv.item(i).checkState() == Qt.CheckState.Checked for i in range(1, lv.count()))
            all_item.setCheckState(Qt.CheckState.Checked if ac else Qt.CheckState.Unchecked)
        lv.blockSignals(False)
        selected = [lv.item(i).text() for i in range(1, lv.count())
                    if lv.item(i).checkState() == Qt.CheckState.Checked]
        if selected:
            self.selected_expiry_dates = set(int(s) for s in selected)
            self._update_expiry_label()
            self._refilter_and_render()
            self.tab_change_signal.emit("ui$instrument_info$" + ",".join(selected))
        else:
            self.expiry_dropdown.set_text("Select Exp")
            self.selected_expiry_dates.clear()
            self._render(force=True)

    def _update_expiry_label(self) -> None:
        """Update the expiry dropdown display text."""
        lv = self.expiry_dropdown.list_view
        total = lv.count() - 1
        checked = [lv.item(i).text() for i in range(1, lv.count())
                   if lv.item(i).checkState() == Qt.CheckState.Checked]
        cnt = len(checked)
        if cnt == total and cnt > 1:
            self.expiry_dropdown.set_text("All Exp")
        elif cnt == 1:
            self.expiry_dropdown.set_text(checked[0])
        elif cnt > 1:
            self.expiry_dropdown.set_text(f"{cnt} Exp")
        else:
            self.expiry_dropdown.set_text("Select Exp")

    def on_delta_range_changed(self, min_val: float, max_val: float) -> None:
        self.delta_min, self.delta_max = min_val, max_val
        self._refilter_and_render()

    # ─── Filtering ───────────────────────────────────────────────────

    def _update_filtered_expiry(self, expiry_date: int) -> None:
        """Update filtered data and ATM strike for a single expiry."""
        expiry_key = int(expiry_date)
        if expiry_key not in self.data:
            return
        self.filtered_data[expiry_date] = {}
        deltas = []
        self.atm_strikes[expiry_date] = None
        for strike_price, strike_data in self.data[expiry_key].items():
            call_info = strike_data[0]
            if call_info and hasattr(call_info, 'mDelta'):
                d = call_info.mDelta
                deltas.append((abs(d - 0.50), strike_price))
                already_vis = strike_price in self.filtered_data.get(expiry_date, {})
                margin = 0.005 if already_vis else 0.0
                if (self.delta_min - margin) <= d <= (self.delta_max + margin):
                    self.filtered_data[expiry_date][strike_price] = strike_data
        if deltas:
            deltas.sort()
            self.atm_strikes[expiry_date] = deltas[0][1]

    def _refilter_and_render(self) -> None:
        self.filtered_data, self.atm_strikes = {}, {}
        for expiry_date in self.selected_expiry_dates:
            self._update_filtered_expiry(expiry_date)
        self._render(force=True)

    # ─── BaseTableWindow abstract implementations ────────────────────

    def get_cell_value(self, col_config: Any, data_obj: Any, **ctx: Any) -> Any:
        return None

    def get_cell_color(self, col_config: Any, value: Any, data_obj: Any, **ctx: Any) -> QColor | None:
        return self._get_cell_color(col_config.name, col_config.source, col_config.color,
                                    ctx.get('call_info'), ctx.get('put_info'), value,
                                    ctx.get('is_atm_strike', False))

    def create_cell_item(self, value: Any, col_config: Any, color: QColor | None, **ctx: Any) -> Any:
        return self._create_cell_item(value, col_config.field_type, col_config.field_name,
                                      color, ctx.get('is_atm_strike', False), col_config.name)

    def get_table_widget(self) -> OptionTableWidget:
        return self.table_widget

    def apply_column_preset(self, preset_key: str) -> None:
        """Apply a column visibility preset from COLUMN_PRESETS."""
        preset = COLUMN_PRESETS.get(preset_key)
        for ci in range(self.table_widget.columnCount()):
            name = COLUMN_CONFIG[ci].name if ci < len(COLUMN_CONFIG) else ""
            hide = False if preset is None else name not in preset
            self.table_widget.setColumnHidden(ci, hide)
            if not hide and self.table_widget.columnWidth(ci) < 2:
                w = COLUMN_CONFIG[ci].width or 40 if ci < len(COLUMN_CONFIG) else 40
                self.table_widget.setColumnWidth(ci, w)

    # ─── State Persistence ───────────────────────────────────────────

    def _save_settings(self) -> dict:
        hidden = [[i, c.source, c.name] for i, c in enumerate(COLUMN_CONFIG)
                  if i < self.table_widget.columnCount() and self.table_widget.isColumnHidden(i)]
        return {
            "delta_min": self.delta_min, "delta_max": self.delta_max,
            "usd_price_mode": self.usd_price_mode,
            "coin_quantity_mode": self.coin_quantity_mode,
            "hidden_columns_v2": hidden,
            "selected_expiries": sorted(self.selected_expiry_dates),
            "visible_instrument_types": sorted(self._visible_instrument_types),
        }

    def _restore_settings(self, settings: dict) -> None:
        if "delta_min" in settings and "delta_max" in settings:
            self.delta_min, self.delta_max = settings["delta_min"], settings["delta_max"]
            self.delta_range_slider.set_range(self.delta_min, self.delta_max)
        if "usd_price_mode" in settings:
            self.usd_price_mode = settings["usd_price_mode"]
            self.price_mode_button.setText("USD" if self.usd_price_mode else "BTC")
            self.table_widget.set_price_mode(self.usd_price_mode)
        if "coin_quantity_mode" in settings:
            self.coin_quantity_mode = settings["coin_quantity_mode"]
            self.quantity_mode_button.setText("Coin" if self.coin_quantity_mode else "Raw")
        if "hidden_columns_v2" in settings:
            hi = set()
            for idx, source, name in settings["hidden_columns_v2"]:
                if idx < len(COLUMN_CONFIG):
                    c = COLUMN_CONFIG[idx]
                    if c.name == name and c.source == source:
                        hi.add(idx)
            for i in range(self.table_widget.columnCount()):
                self.table_widget.setColumnHidden(i, i in hi)
        elif "hidden_columns" in settings:
            self.apply_column_preset(DEFAULT_COLUMN_PRESET)
        if "selected_expiries" in settings:
            self._pending_expiry_selection = set(settings["selected_expiries"])
        if "visible_instrument_types" in settings:
            saved = set(settings["visible_instrument_types"])
            self._visible_instrument_types = saved
            self.type_dropdown.list_view.blockSignals(True)
            self.type_dropdown.list_view.item(0).setCheckState(
                Qt.CheckState.Checked if saved == set(self._type_items) else Qt.CheckState.Unchecked)
            for i in range(1, self.type_dropdown.list_view.count()):
                it = self.type_dropdown.list_view.item(i)
                it.setCheckState(Qt.CheckState.Checked if it.text() in saved else Qt.CheckState.Unchecked)
            self.type_dropdown.list_view.blockSignals(False)
            ab = [self._TYPE_ABBREV[t] for t in ("PERP", "FUT", "OPT") if t in saved]
            self.type_dropdown.set_text("+".join(ab) if ab else "None")
