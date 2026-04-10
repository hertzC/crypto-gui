import struct
import sys
import json
import time
import traceback
import os
from datetime import datetime, timezone
import psutil
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QLabel,
    QMessageBox,
    QPushButton,
    QWidget,
    QVBoxLayout,
    QHBoxLayout
)
from PyQt6.QtCore import QThread, pyqtSignal, QEvent, Qt
from PyQt6.QtGui import QAction
from widgets.tab_group_window import TabGroupWindow
from windows.base_price_window import BasePriceWindow
from windows.option_window import OptionTradingWindow
from windows.vol_params_window import FairVolParamsWindow
from windows.fitted_vol_params_window import FittedVolParamsWindow
from windows.vol_plotting_window import VolPlottingWindow
from windows.parameter_window import ParameterWindow
from windows.width_parameter_window import WidthParameterWindow
from windows.risk_window import RiskWindow
from windows.trade_window import TradeWindow
from windows.log_window import LogWindow
from windows.execution_window import ExecutionWindow, ActivityEventFilter
from windows.executor_request_window import ExecutorRequestWindow
from windows.twap_executor_window import TwapExecutorWindow
from config.gui_config_manager import get_manager as get_config_manager
from network.tcp_client import TCPClient
from network.alert_sender import send_alert
from cpp_structs import (
    UIHeader,
    UI_MSG_TYPE_METADATA_UPDATE,
    MetadataUI,
    BasePriceUI,
    RiskUpdateUI,
    ParamUpdateUI,
    UI_MSG_TYPE_BASE_PRICE_UPDATE,
    UI_MSG_TYPE_RISK_UPDATE,
    UI_MSG_TYPE_PARAM_UPDATE,
    UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE,
    UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE,
    InstrumentInfoExpiryUI,
    InstrumentSymbolMapUI,
    UI_MSG_TYPE_VOL_FITTING_UPDATE,
    UI_MSG_TYPE_EXECUTOR_REQUEST_UPDATE,
    ExecutorRequestUI,
)
from cpp_structs import VolFittingUI, TradeListUI, UI_MSG_TYPE_TRADE_UPDATE
from config.instrument_symbol_registry import get_registry as get_symbol_registry
from widgets.perf_tracker import PerfTracker

class MultiWindowGUI(QMainWindow):
    send_tcp_data_signal = pyqtSignal(str)
    def __init__(self, mock_mode: bool = False):
        super().__init__()
        self._mock_mode = mock_mode

        if not mock_mode:
            with open('network_config.json', 'r') as f:
                config = json.load(f)
            self.set_cpu_affinity(config['CPU_NUM'])
            self.tcp_client = TCPClient(config['TCP_SERVER_IP'], config['TCP_SERVER_PORT'])
            self.thread = QThread()
            self.tcp_client.moveToThread(self.thread)
            self.thread.started.connect(self.tcp_client.start_connection)
            self.thread.finished.connect(self.thread.deleteLater)
            self.tcp_client.tcp_data_received.connect(self.on_tcp_data_received)
            self.send_tcp_data_signal.connect(self.tcp_client.send)
            self.thread.start()
        else:
            self.tcp_client = None
            self.thread = None

        # Instantiate all sub-windows
        self.base_price_window = BasePriceWindow()
        self.instruments_info_window = OptionTradingWindow()
        self.vol_fitting_window = VolPlottingWindow()
        self.parameter_window = ParameterWindow()
        self.width_parameter_window = WidthParameterWindow()
        self.risk_window = RiskWindow()
        self.trade_window = TradeWindow(header_name="Own Trades", window_name="own_trade")
        self.market_trade_window = TradeWindow(header_name="Market Trades", window_name="market_trade")
        self.executor_request_window = ExecutorRequestWindow()
        self.twap_executor_window = TwapExecutorWindow()
        self.log_window = LogWindow()
        self.execution_window = ExecutionWindow(
            log_window=self.log_window
        )
        self._next_request_id = 0
        self._prev_fit_untradeable: dict[int, int] = {}  # expiry → last UntradeableReason

        self.activity_event_filter = ActivityEventFilter()
        QApplication.instance().installEventFilter(self.activity_event_filter)
        self.activity_event_filter.activity_detected.connect(self.execution_window.register_activity)
        self.execution_window.quoter_toggled.connect(self._on_quoter_toggled)
        self.execution_window.timeout_triggered.connect(self._on_dms_timeout)
        self.execution_window.dms_warning.connect(self._on_dms_warning)
        self.execution_window.cancel_quotes_requested.connect(self._cancel_pending_quotes)
        self.instruments_info_window.quoter_state_updated.connect(self.execution_window.update_quoter_state)
        self.instruments_info_window.quoter_state_updated.connect(self._on_server_quoter_state)
        self.executor_request_window.cancel_requested.connect(self.send_message_to_router)
        self.executor_request_window.next_request_id_changed.connect(self._sync_next_request_id)
        self.twap_executor_window.send_requested.connect(self.send_message_to_router)
        self.twap_executor_window.send_requested.connect(
            lambda _: self.execution_window.register_activity("twap-request")
        )
        self._sync_next_request_id(0)
        self.instruments_info_window.tab_change_signal.connect(
            lambda _: self.execution_window.register_activity("option-action")
        )
        # Create two separate vol params windows (Fitted and Fair)
        self.fitted_vol_window = FittedVolParamsWindow(title="Fitted Vol Parameters", param_type="fitted")
        self.fitted_vol_window.vol_param_changed_signal.connect(self.send_message_to_router)
        self.fitted_vol_window.vol_param_changed_signal.connect(
            lambda _: self.execution_window.register_activity("vol-fit-change")
        )
        
        self.fair_vol_window = FairVolParamsWindow(title="Fair Vol Parameters")

        self.instruments_info_window.tab_change_signal.connect(self.send_message_to_router)
        self.parameter_window.parameter_changed_signal.connect(self.send_message_to_router)
        self.parameter_window.parameter_changed_signal.connect(
            lambda _: self.execution_window.register_activity("parameter-change")
        )
        self.width_parameter_window.parameter_changed_signal.connect(self.send_message_to_router)
        self.width_parameter_window.parameter_changed_signal.connect(
            lambda _: self.execution_window.register_activity("parameter-change")
        )

        # Per-message-type throttle timestamps
        self._msg_throttle = {}
        self._last_server_ts = 0

        self.config_manager = get_config_manager()
        self._init_msg_handlers()

        self._setup_main_window()
        self._register_windows()
        self._restore_all_window_states()
        self._setup_view_menu()
        self._install_window_event_filters()
        self._show_initial_windows()

    def _setup_main_window(self):
        self.setWindowTitle("GUI Control")
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(2)
        from config.fonts import FONT_SIZE_STATUS_TIME, FONT_SIZE_STATUS_LABEL
        self._server_time_label = QLabel("\U0001f552 --:--:--")
        self._server_time_label.setStyleSheet(f"font-weight: bold; font-size: {FONT_SIZE_STATUS_TIME}pt;")
        layout.addWidget(self._server_time_label)

        # Status row: TCP | Quoter | DMS
        status_layout = QHBoxLayout()
        status_layout.setSpacing(8)
        self._tcp_status_label = QLabel("\u25cf Connecting")
        self._tcp_status_label.setStyleSheet(f"color: #888; font-size: {FONT_SIZE_STATUS_LABEL}pt;")
        status_layout.addWidget(self._tcp_status_label)

        self._quoter_status_label = QLabel("Q: OFF")
        self._quoter_status_label.setStyleSheet(f"color: #b04040; font-size: {FONT_SIZE_STATUS_LABEL}pt; font-weight: bold;")
        status_layout.addWidget(self._quoter_status_label)

        self._dms_status_label = QLabel("DMS: --")
        self._dms_status_label.setStyleSheet(f"color: #888; font-size: {FONT_SIZE_STATUS_LABEL}pt;")
        status_layout.addWidget(self._dms_status_label)

        status_layout.addStretch()
        layout.addLayout(status_layout)

        # Perf row (separate line)
        self._perf_label = QLabel("")
        self._perf_label.setStyleSheet(f"color: #666; font-size: {FONT_SIZE_STATUS_LABEL}pt;")
        layout.addWidget(self._perf_label)
        self._perf = PerfTracker()
        layout.addStretch()
        self.setCentralWidget(central_widget)
        self.move(0, 0)
        self.resize(220, 100)
        self.show()

        # Wire status signals
        if self.tcp_client:
            self.tcp_client.connection_status_changed.connect(self._on_tcp_status_changed)
        self.execution_window.quoter_toggled.connect(self._on_quoter_status_changed)
        self.execution_window.countdown_updated.connect(self._on_dms_updated)

    def _register_windows(self):
        self._window_registry = {
            "Execution Log": {
                "window": self.log_window,
                "menu_label": "Execution Log",
                "safety_critical": False,
                "show_on_start": True
            },
            "Execution Control": {
                "window": self.execution_window,
                "menu_label": "Execution Control (Safety)",
                "safety_critical": True,
                "show_on_start": True
            },
            "Base Price": {
                "window": self.base_price_window,
                "menu_label": "Base Price",
                "safety_critical": False,
                "show_on_start": True
            },
            "Option Trading": {
                "window": self.instruments_info_window,
                "menu_label": "Option Trading",
                "safety_critical": False,
                "show_on_start": True
            },
            "Vol Plotting": {
                "window": self.vol_fitting_window,
                "menu_label": "Vol Plotting",
                "safety_critical": False,
                "show_on_start": True
            },
            "Retreat Parameters": {
                "window": self.parameter_window,
                "menu_label": "Retreat Parameters",
                "safety_critical": False,
                "show_on_start": True
            },
            "Width Parameters": {
                "window": self.width_parameter_window,
                "menu_label": "Width Parameters",
                "safety_critical": False,
                "show_on_start": True
            },
            "Risk": {
                "window": self.risk_window,
                "menu_label": "Risk",
                "safety_critical": False,
                "show_on_start": True
            },
            "Fitted Vol Params": {
                "window": self.fitted_vol_window,
                "menu_label": "Fitted Vol Params",
                "safety_critical": False,
                "show_on_start": True
            },
            "Fair Vol Params": {
                "window": self.fair_vol_window,
                "menu_label": "Fair Vol Params",
                "safety_critical": False,
                "show_on_start": True
            },
            "Own Trades": {
                "window": self.trade_window,
                "menu_label": "Own Trades",
                "safety_critical": False,
                "show_on_start": True
            },
            "Market Trades": {
                "window": self.market_trade_window,
                "menu_label": "Market Trades",
                "safety_critical": False,
                "show_on_start": True
            },
            "Executor Requests": {
                "window": self.executor_request_window,
                "menu_label": "Executor Requests",
                "safety_critical": False,
                "show_on_start": True
            },
            "TWAP Executor": {
                "window": self.twap_executor_window,
                "menu_label": "TWAP Executor",
                "safety_critical": False,
                "show_on_start": False
            }
        }
        self._window_by_obj = {
            entry["window"]: name for name, entry in self._window_registry.items()
        }

    def _setup_view_menu(self):
        # Config menu
        config_menu = self.menuBar().addMenu("Config")
        save_action = QAction("Save Layout", self)
        save_action.triggered.connect(self._on_save_layout)
        config_menu.addAction(save_action)
        reload_action = QAction("Reload Config", self)
        reload_action.triggered.connect(self._on_reload_config)
        config_menu.addAction(reload_action)
        preview_action = QAction("View Defaults", self)
        preview_action.triggered.connect(self._on_view_defaults)
        config_menu.addAction(preview_action)

        # View menu — each entry is checkable. Triggering an *unchecked*
        # entry opens the window; triggering an *already-checked* entry
        # brings it to front (instead of closing it). To close a window,
        # use its own close button or Alt+F4. This matches the trader's
        # mental model: clicking a window in the menu means "I want to
        # see this window", not "toggle it".
        view_menu = self.menuBar().addMenu("View")
        for name, entry in self._window_registry.items():
            action = QAction(entry["menu_label"], self)
            action.setCheckable(True)
            action.setChecked(entry["show_on_start"])
            # Use triggered (fires on user click only) instead of toggled
            # (which also fires on programmatic setChecked) so we can
            # decide whether to close or surface based on prior state.
            action.triggered.connect(
                lambda checked, window_name=name: self._on_view_action_triggered(window_name)
            )
            view_menu.addAction(action)
            entry["action"] = action

    def _install_window_event_filters(self):
        for entry in self._window_registry.values():
            win = entry["window"]
            win.installEventFilter(self)
            win.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            win.customContextMenuRequested.connect(
                lambda pos, w=win: self._on_window_context_menu(w, pos)
            )

    def _show_initial_windows(self):
        shown_groups: set[int] = set()
        for name, entry in self._window_registry.items():
            if not entry["show_on_start"]:
                continue
            window = entry["window"]
            # If this window has been placed inside a tab group during
            # restore, show the group (once) instead of the individual tab
            # content. Calling show() on a non-current QTabWidget child
            # bypasses the tab system's clipping and causes both tabs'
            # contents to render in the same area until the user manually
            # clicks a tab — the layouts visibly mix at startup.
            group = self._get_live_group(window)
            if group is not None:
                gid = id(group)
                if gid not in shown_groups:
                    group.show()
                    group.raise_()
                    group.activateWindow()
                    shown_groups.add(gid)
                continue
            self._show_window(name)

    def _on_window_action_toggled(self, window_name: str, is_checked: bool):
        if is_checked:
            self._show_window(window_name)
        else:
            self._handle_window_close_request(window_name, source="menu")

    def _on_view_action_triggered(self, window_name: str) -> None:
        """Single-action handler for the View menu.

        - If the window was hidden (now newly checked) → show it.
        - If the window was already visible (user clicked an already-checked
          entry, which Qt then unchecks automatically) → bring it to front
          AND restore the checked state, so the menu stays accurate.
        """
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        action = entry.get("action")
        window = entry["window"]

        # Was the window visible before this click? If yes, this triggered
        # action just unchecked it — surface instead and restore the check.
        # Use the live group's visibility if the window is tab-grouped.
        group = self._get_live_group(window)
        was_visible = (group.isVisible() if group is not None else window.isVisible())

        if was_visible:
            self._bring_window_to_front(window_name)
            if action is not None:
                action.blockSignals(True)
                action.setChecked(True)
                action.blockSignals(False)
        else:
            self._show_window(window_name)
            if action is not None:
                action.blockSignals(True)
                action.setChecked(True)
                action.blockSignals(False)

    def _show_window(self, window_name: str):
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]
        window.show()
        window.raise_()
        window.activateWindow()
        self._log_window_event(f"Window opened: {window_name}")

    def _bring_window_to_front(self, window_name: str) -> None:
        """Surface a window that may be hidden behind others or buried in a tab.

        Handles three cases:
        1. Window is standalone and visible → raise + activate.
        2. Window is inside a TabGroupWindow → raise the group, select its tab.
        3. Window is hidden (closed) → show it (and re-check the view action).
        """
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]

        group = self._get_live_group(window)
        if group is not None:
            # Tab-grouped: focus the group, then switch to this tab.
            group.show()
            tab_widget = getattr(group, "_tab_widget", None)
            if tab_widget is not None:
                for i in range(tab_widget.count()):
                    if tab_widget.widget(i) is window:
                        tab_widget.setCurrentIndex(i)
                        break
            group.raise_()
            group.activateWindow()
        else:
            if not window.isVisible():
                # Closed — reopen and keep the View menu checkbox in sync.
                self._show_window(window_name)
                action = entry.get("action")
                if action:
                    action.blockSignals(True)
                    action.setChecked(True)
                    action.blockSignals(False)
                return
            # Minimized or behind another window.
            window.setWindowState(
                (window.windowState() & ~Qt.WindowState.WindowMinimized)
                | Qt.WindowState.WindowActive
            )
            window.show()
            window.raise_()
            window.activateWindow()

    def _handle_window_close_request(self, window_name: str, source: str):
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]
        if entry["safety_critical"]:
            self._disable_quoter_for_safety()
            self._log_window_event(
                f"Window closed: {window_name} — Quoter disabled for safety"
            )
            if source != "app":
                QMessageBox.warning(
                    self,
                    "Safety Action",
                    "Execution Control closed. Quoter disabled for safety."
                )
        else:
            self._log_window_event(f"Window closed: {window_name}")

        window.hide()
        action = entry.get("action")
        if action:
            action.blockSignals(True)
            action.setChecked(False)
            action.blockSignals(False)

    def _disable_quoter_for_safety(self):
        if self.execution_window.quoter_checkbox.isChecked():
            self.execution_window.update_quoter_state(False)
            self._on_quoter_toggled(False)

    def _log_window_event(self, message: str):
        if self.log_window is not None:
            self.log_window.append_log(message)

    # ─── Tab Group Management ─────────────────────────────────────

    def _on_window_context_menu(self, window: QWidget, pos) -> None:
        """Show 'Group with...' context menu on right-click."""
        from PyQt6.QtWidgets import QMenu
        source_name = self._window_by_obj.get(window)
        if not source_name:
            return

        menu = QMenu(window)
        group_menu = menu.addMenu("Group with...")

        # List other visible standalone windows (not already in the same group)
        for name, entry in self._window_registry.items():
            if name == source_name:
                continue
            target_win = entry["window"]
            if not target_win.isVisible():
                continue
            action = QAction(name, group_menu)
            action.triggered.connect(lambda _, s=source_name, t=name: self._group_windows(s, t))
            group_menu.addAction(action)

        if group_menu.isEmpty():
            group_menu.setEnabled(False)

        menu.exec(window.mapToGlobal(pos))

    def _get_live_group(self, widget: QWidget) -> TabGroupWindow | None:
        """Return the widget's tab group if it still exists, else clear the ref."""
        group = getattr(widget, '_tab_group', None)
        if group is None:
            return None
        try:
            group.isVisible()  # Test if C++ object is alive
            return group
        except RuntimeError:
            widget._tab_group = None
            return None

    def _group_windows(self, name_a: str, name_b: str) -> None:
        """Group two windows into a TabGroupWindow."""
        entry_a = self._window_registry.get(name_a)
        entry_b = self._window_registry.get(name_b)
        if not entry_a or not entry_b:
            return

        win_a = entry_a["window"]
        win_b = entry_b["window"]

        # Check if either is already in a live tab group
        group_a = self._get_live_group(win_a)
        group_b = self._get_live_group(win_b)
        existing_group = group_a or group_b

        if existing_group:
            # Add the other window to the existing group
            other_win = win_b if group_a else win_a
            other_name = name_b if group_a else name_a
            other_win.hide()
            existing_group.add_tab(other_win, other_name)
            other_win._tab_group = existing_group
            existing_group.raise_()
        else:
            # Create new group
            group = TabGroupWindow()
            geo_a = win_a.geometry()
            win_a.hide()
            win_b.hide()
            group.add_tab(win_a, name_a)
            group.add_tab(win_b, name_b)
            win_a._tab_group = group
            win_b._tab_group = group
            group.tab_detached.connect(self._on_tab_detached)
            group.group_empty.connect(self._on_group_empty)
            group.setGeometry(geo_a)
            group.show()
            self._log_window_event(f"Grouped: {name_a} + {name_b}")

    def _on_tab_detached(self, name: str, widget: QWidget) -> None:
        """Handle a tab being detached back to standalone."""
        widget._tab_group = None
        # Re-install event filter (lost during reparent)
        widget.installEventFilter(self)
        self._log_window_event(f"Detached: {name}")

    def _on_group_empty(self, group: TabGroupWindow) -> None:
        """Clean up when a tab group becomes empty."""
        group.close()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Close and obj in self._window_by_obj:
            window_name = self._window_by_obj[obj]
            self._handle_window_close_request(window_name, source="user")
            event.ignore()
            return True
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        self._disable_quoter_for_safety()
        self._log_window_event("Application closing — Quoter disabled")
        # Close all standalone windows and any tab groups
        for entry in self._window_registry.values():
            win = entry["window"]
            group = self._get_live_group(win)
            if group:
                group.close()
            win.hide()
        event.accept()

    def _on_save_layout(self):
        self._save_all_window_states()
        self._save_column_widths()
        self.config_manager.save()
        self._log_window_event("Layout saved (gui_config.json)")

    def _save_column_widths(self):
        """Write current column widths back to gui_config.json columns section."""
        data = self.config_manager.data
        if "columns" not in data:
            data["columns"] = {}

        window_key_map = [
            (self.base_price_window, "base_price"),
            (self.instruments_info_window, "option_trading"),
            (self.risk_window, "risk"),
            (self.fitted_vol_window, "vol_params"),
            (self.execution_window, "execution"),
            (self.trade_window, "trade"),
            (self.market_trade_window, "trade"),
        ]

        for window, key in window_key_map:
            try:
                table = window.get_table_widget() if hasattr(window, 'get_table_widget') else window.table_widget
                widths = table.save_column_widths_by_name()
                if key not in data["columns"]:
                    data["columns"][key] = {}
                for col_name, width in widths.items():
                    if col_name not in data["columns"][key]:
                        data["columns"][key][col_name] = {}
                    data["columns"][key][col_name]["width"] = width
            except Exception as e:
                print(f"Save column widths for {key}: {e}")

        try:
            for table, key in [
                (self.parameter_window.table_widget, "parameter_vol_retreat"),
                (self.parameter_window.other_retreat_table, "parameter_other_retreat"),
                (self.width_parameter_window.table_widget, "parameter_width"),
            ]:
                widths = table.save_column_widths_by_name()
                if key not in data["columns"]:
                    data["columns"][key] = {}
                for col_name, width in widths.items():
                    if col_name not in data["columns"][key]:
                        data["columns"][key][col_name] = {}
                    data["columns"][key][col_name]["width"] = width
        except Exception as e:
            print(f"Save column widths for parameter tables: {e}")

    # Window configs shared between reload column widths and reload fonts
    _WINDOW_CONFIGS = None  # Lazily initialized

    def _get_window_configs(self) -> list[tuple]:
        """Return (window, module_name, attr_name, window_key) tuples."""
        if self._WINDOW_CONFIGS is None:
            self._WINDOW_CONFIGS = [
                (self.base_price_window, "config.base_price_config", "COLUMN_CONFIG", "base_price"),
                (self.instruments_info_window, "config.option_window", "COLUMN_CONFIG", "option_trading"),
                (self.risk_window, "config.risk_window_config", "RISK_COLUMN_CONFIG", "risk"),
                (self.fitted_vol_window, "config.vol_params_config", "COLUMN_CONFIG", "vol_params"),
                (self.fair_vol_window, "config.vol_params_config", "COLUMN_CONFIG", "vol_params"),
                (self.execution_window, "config.execution_window_config", "CONTROL_COLUMN_CONFIG", "execution"),
            ]
        return self._WINDOW_CONFIGS

    def _on_reload_config(self) -> None:
        """Reload gui_config.json and re-apply everything."""
        self.config_manager.reload()
        self._reload_column_widths()
        self._reload_fonts()
        self._restore_all_window_states()
        self._log_window_event("Config reloaded from gui_config.json")

    def _reload_column_widths(self) -> None:
        """Re-apply column widths from Python defaults (base layer)."""
        import importlib
        for window, mod_name, attr_name, window_key in self._get_window_configs():
            try:
                mod = importlib.import_module(mod_name)
                importlib.reload(mod)
                new_config = getattr(mod, attr_name)
                table = window.get_table_widget() if hasattr(window, 'get_table_widget') else window.table_widget
                table.apply_column_widths(new_config)
            except Exception as e:
                print(f"Reload config for {window_key}: {e}")

    def _reload_fonts(self) -> None:
        """Re-apply fonts from config to all tables."""
        import importlib
        import config.fonts
        importlib.reload(config.fonts)

        from PyQt6.QtGui import QFont
        font = QFont(config.fonts.FONT_FAMILY, config.fonts.FONT_SIZE_TABLE_DEFAULT)
        font.setHintingPreference(config.fonts.HINTING)
        QApplication.instance().setFont(font)

        font_map = {
            "option_trading": (config.fonts.FONT_SIZE_OPTION_GRID, config.fonts.HEADER_SIZE_OPTION_GRID),
            "base_price": (config.fonts.FONT_SIZE_TABLE_LARGE, config.fonts.HEADER_SIZE_DEFAULT),
        }
        default_fonts = (config.fonts.FONT_SIZE_TABLE_DEFAULT, config.fonts.HEADER_SIZE_DEFAULT)

        for window, _, _, window_key in self._get_window_configs():
            try:
                table = window.get_table_widget() if hasattr(window, 'get_table_widget') else window.table_widget
                tbl_size, hdr_size = font_map.get(window_key, default_fonts)
                table.apply_fonts(config.fonts.FONT_FAMILY, tbl_size,
                                  config.fonts.FONT_FAMILY_HEADER, hdr_size)
            except Exception as e:
                print(f"Reload fonts for {window_key}: {e}")

        try:
            tbl_size = config.fonts.FONT_SIZE_TABLE_LARGE
            hdr_size = config.fonts.HEADER_SIZE_DEFAULT
            for table in [self.parameter_window.table_widget,
                          self.parameter_window.other_retreat_table,
                          self.width_parameter_window.table_widget]:
                table.apply_fonts(config.fonts.FONT_FAMILY, tbl_size,
                                  config.fonts.FONT_FAMILY_HEADER, hdr_size)
        except Exception as e:
            print(f"Reload fonts for parameter tables: {e}")

    def _on_view_defaults(self):
        """Preview team defaults without saving. Use Save Layout to keep, Reload Config to revert."""
        self.config_manager.preview_defaults()
        self._on_reload_config()
        self._log_window_event("Previewing defaults (not saved — use Save Layout to keep, Reload Config to revert)")

    def _restore_all_window_states(self):
        """Restore saved geometry and tab groups for all windows."""
        for name, entry in self._window_registry.items():
            state = self.config_manager.get_window_state(name)
            if state and hasattr(entry["window"], "restore_state"):
                entry["window"].restore_state(state)
        main_state = self.config_manager.get_main_window_state()
        if main_state and "geometry" in main_state:
            g = main_state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])

        # Restore tab groups
        if main_state and "tab_groups" in main_state:
            for group_state in main_state["tab_groups"]:
                tab_names = group_state.get("tabs", [])
                # Verify all windows exist
                valid_names = [n for n in tab_names if n in self._window_registry]
                if len(valid_names) < 2:
                    continue
                # Group the first two, then add the rest
                self._group_windows(valid_names[0], valid_names[1])
                if len(valid_names) > 2:
                    # Find the group that was just created
                    group = self._get_live_group(self._window_registry[valid_names[0]]["window"])
                    if group:
                        for extra_name in valid_names[2:]:
                            win = self._window_registry[extra_name]["window"]
                            win.hide()
                            group.add_tab(win, extra_name)
                            win._tab_group = group
                # Restore group geometry
                if "geometry" in group_state:
                    group = self._get_live_group(self._window_registry[valid_names[0]]["window"])
                    if group:
                        g = group_state["geometry"]
                        group.setGeometry(g["x"], g["y"], g["width"], g["height"])
                # Restore active tab
                if "active_tab" in group_state:
                    group = self._get_live_group(self._window_registry[valid_names[0]]["window"])
                    if group:
                        group._tab_widget.setCurrentIndex(group_state["active_tab"])

    def _save_all_window_states(self):
        """Save geometry and tab groups for all windows."""
        for name, entry in self._window_registry.items():
            if hasattr(entry["window"], "save_state"):
                self.config_manager.set_window_state(name, entry["window"].save_state())

        # Collect tab group states
        tab_groups = []
        seen_groups: set[int] = set()
        for name, entry in self._window_registry.items():
            group = self._get_live_group(entry["window"])
            if group and id(group) not in seen_groups:
                seen_groups.add(id(group))
                tab_groups.append(group.save_group_state())

        geo = self.geometry()
        self.config_manager.set_main_window_state({
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()},
            "tab_groups": tab_groups,
        })

    def send_message_to_router(self, message):
        self._reserve_request_id_from_message(message)
        self.send_tcp_data_signal.emit(message)

    def _sync_next_request_id(self, next_request_id: int) -> None:
        self._next_request_id = max(self._next_request_id, int(next_request_id))
        self.instruments_info_window.set_request_count(self._next_request_id)
        self.twap_executor_window.set_request_id(self._next_request_id)

    def _reserve_request_id_from_message(self, message: str) -> None:
        if not isinstance(message, str):
            return

        parts = message.split("$")
        if len(parts) < 2 or parts[0] != "executor":
            return

        action = parts[1]
        request_id = None
        if action in {"new-order", "take-position"} and len(parts) >= 6:
            request_id = parts[-1]
        elif action == "twap-executor" and len(parts) >= 4:
            request_id = parts[3]

        if request_id is None:
            return

        try:
            self._sync_next_request_id(int(request_id) + 1)
        except ValueError:
            return

    def _on_tcp_status_changed(self, connected: bool):
        from config.fonts import FONT_SIZE_STATUS_LABEL
        if connected:
            self._tcp_status_label.setText("\u25cf Connected")
            self._tcp_status_label.setStyleSheet(f"color: #40b040; font-size: {FONT_SIZE_STATUS_LABEL}pt;")
        else:
            self._tcp_status_label.setText("\u25cf Disconnected")
            self._tcp_status_label.setStyleSheet(f"color: #b04040; font-size: {FONT_SIZE_STATUS_LABEL}pt;")

    def _on_quoter_status_changed(self, is_on: bool):
        from config.fonts import FONT_SIZE_STATUS_LABEL
        if is_on:
            self._quoter_status_label.setText("Q: ON")
            self._quoter_status_label.setStyleSheet(f"color: #40b040; font-size: {FONT_SIZE_STATUS_LABEL}pt; font-weight: bold;")
        else:
            self._quoter_status_label.setText("Q: OFF")
            self._quoter_status_label.setStyleSheet(f"color: #b04040; font-size: {FONT_SIZE_STATUS_LABEL}pt; font-weight: bold;")

    def _on_dms_updated(self, countdown_text: str):
        self._dms_status_label.setText(f"DMS: {countdown_text}")

    def _on_server_quoter_state(self, is_on: bool):
        """Handle quoter state changes from server (mGlobalTradingOn)."""
        prev = getattr(self, '_prev_server_quoter_on', None)
        self._prev_server_quoter_on = is_on
        if prev is not None and prev != is_on:
            send_alert("quoter_on" if is_on else "quoter_off")

    def _on_quoter_toggled(self, is_on: bool):
        send_alert("quoter_on" if is_on else "quoter_off")
        self.send_message_to_router(f"global-trade${'true' if is_on else 'false'}")

    def _on_dms_warning(self):
        send_alert("dms_warning")

    def _on_dms_timeout(self):
        send_alert("dms_timeout")
        print("Dead man's switch timeout triggered.")

    def _cancel_pending_quotes(self):
        print("Cancel pending quotes/orders (stub).")
        # TODO: Integrate with trading API to cancel orders/quotes safely.

    def set_cpu_affinity(self, cpu_num):
        cpus_to_use = [cpu_num]
        pid = os.getpid()
        p = psutil.Process(pid)
        try:
            p.cpu_affinity(cpus_to_use)
            print(f"Process {pid} affinity set to CPUs: {p.cpu_affinity()}")
        except Exception as e:
            print(f"Warning: Could not set CPU affinity: {e}")

    def _should_process(self, msg_type, interval=1.0):
        """Throttle processing per message type. Returns True if enough time has passed."""
        now = time.time()
        last = self._msg_throttle.get(msg_type, 0)
        if now - last < interval:
            return False
        self._msg_throttle[msg_type] = now
        return True

    def _should_process_no_commit(self, msg_type, interval=1.0):
        """Check throttle without committing. Call _commit_throttle() after successful processing."""
        now = time.time()
        last = self._msg_throttle.get(msg_type, 0)
        return now - last >= interval

    def _commit_throttle(self, msg_type):
        """Commit the throttle timestamp after successful processing."""
        self._msg_throttle[msg_type] = time.time()

    # ─── TCP message dispatch ─────────────────────────────────────────

    def on_tcp_data_received(self, data: bytes) -> None:
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)

            # Update server time display
            if ui_header.timestamp and ui_header.timestamp != self._last_server_ts:
                self._last_server_ts = ui_header.timestamp
                dt = datetime.fromtimestamp(ui_header.timestamp, tz=timezone.utc)
                self._server_time_label.setText(f"\U0001f552 {dt.strftime('%Y-%m-%d %H:%M:%S')} UTC")

            payload = data[UIHeader.size:]
            handler = self._msg_handlers.get(ui_header.message_code)
            if handler:
                handler(payload)
        except Exception:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()

    def _init_msg_handlers(self) -> None:
        """Build message-code → handler lookup table."""
        self._msg_handlers = {
            UI_MSG_TYPE_METADATA_UPDATE: self._handle_metadata,
            UI_MSG_TYPE_BASE_PRICE_UPDATE: self._handle_base_price,
            UI_MSG_TYPE_RISK_UPDATE: self._handle_risk_update,
            UI_MSG_TYPE_PARAM_UPDATE: self._handle_param_update,
            UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE: self._handle_instrument_info,
            UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE: self._handle_instrument_symbol_map,
            UI_MSG_TYPE_TRADE_UPDATE: self._handle_trade_update,
            UI_MSG_TYPE_VOL_FITTING_UPDATE: self._handle_vol_fitting,
            UI_MSG_TYPE_EXECUTOR_REQUEST_UPDATE: self._handle_executor_request,
        }

    def _handle_metadata(self, payload: bytes) -> None:
        metadata = MetadataUI()
        metadata.unpack(payload)
        self.update_metadata(metadata)

    def _handle_base_price(self, payload: bytes) -> None:
        if not self._should_process(UI_MSG_TYPE_BASE_PRICE_UPDATE):
            return
        base_price = BasePriceUI()
        base_price.unpack(payload)
        self.base_price_window.update_base_price(base_price)

    def _handle_risk_update(self, payload: bytes) -> None:
        if not self._should_process(UI_MSG_TYPE_RISK_UPDATE):
            return
        risk_update = RiskUpdateUI()
        risk_update.unpack(payload)
        self.risk_window.update_risk(risk_update)

    def _handle_param_update(self, payload: bytes) -> None:
        # No throttle here: param updates are user-initiated and low
        # frequency, and a batch parameter edit (e.g. setting one value
        # across N expiries) emits N PARAM_UPDATE acks back-to-back.
        # Throttling at 1s would silently drop all but the first echo,
        # leaving the displayed table out of sync with the server.
        param_update = ParamUpdateUI()
        param_update.unpack(payload)
        self.parameter_window.update_param_update(param_update)
        # Route to width window as well
        param_name = param_update.mParamName.split(b'\x00', 1)[0].decode('utf-8')
        param_value = param_update.mValue.split(b'\x00', 1)[0].decode('utf-8')
        self.width_parameter_window.update_param(param_name, param_value)

    def _handle_instrument_info(self, payload: bytes) -> None:
        expiry_date = struct.unpack_from('<I', payload, 0)[0]
        expiry_key = (UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE, expiry_date)
        if not self._should_process_no_commit(expiry_key):
            return
        t0 = time.perf_counter()
        instrument_info = InstrumentInfoExpiryUI()
        instrument_info.unpack(payload)
        t1 = time.perf_counter()
        if not self.instruments_info_window.update_instruments_info(instrument_info):
            return  # Expiry not selected — don't commit throttle
        self._commit_throttle(expiry_key)
        t2 = time.perf_counter()
        self._perf.record(
            parse_ms=(t1 - t0) * 1000,
            render_ms=(t2 - t1) * 1000,
            inst_count=int(instrument_info.mCount),
        )
        self._perf_label.setText(self._perf.summary())

    def _handle_trade_update(self, payload: bytes) -> None:
        trade_list = TradeListUI()
        trade_list.unpack(payload)
        for index in range(int(trade_list.mCount)):
            trade = trade_list.mTrades[index]
            if trade.mIsOurOrder == 1:
                self.trade_window.add_trade(trade)
            else:
                self.market_trade_window.add_trade(trade)

    # Untradeable reason code → human-readable label for log messages
    _UNTRADEABLE_REASONS = {
        0: "TRADEABLE", 1: "TTE expired", 2: "low strikes",
        3: "DTE too low", 4: "arb detected", 5: "warmup", 6: "bad fit",
    }

    def _handle_vol_fitting(self, payload: bytes) -> None:
        if not self._should_process(UI_MSG_TYPE_VOL_FITTING_UPDATE):
            return
        vol_fitting = VolFittingUI()
        vol_fitting.unpack(payload)
        self.vol_fitting_window.update_vol_fitting(vol_fitting)
        for index in range(int(vol_fitting.mCount)):
            vol_fitting_expiry = vol_fitting.mVolFittingExpiry[index]
            expiry = vol_fitting_expiry.mExpiryDate
            error_fit = float(vol_fitting_expiry.mErrorFit)
            fit_quality = int(vol_fitting_expiry.mFitQuality)
            fit_untradeable = int(vol_fitting_expiry.mFitUntradeable)

            # Log on transition: tradeable <-> untradeable or reason change
            prev = self._prev_fit_untradeable.get(expiry)
            if prev != fit_untradeable:
                if fit_untradeable > 0:
                    reason = self._UNTRADEABLE_REASONS.get(fit_untradeable, f"unknown({fit_untradeable})")
                    self._log_window_event(f"Expiry {expiry}: quoting OFF — {reason}")
                elif prev is not None and prev > 0:
                    self._log_window_event(f"Expiry {expiry}: quoting ON — fit recovered")
                self._prev_fit_untradeable[expiry] = fit_untradeable

            self.fitted_vol_window.update_params(expiry, vol_fitting_expiry.mVolParamsFitted, error_fit=error_fit, fit_quality=fit_quality, fit_untradeable=fit_untradeable)
            self.fair_vol_window.update_params(expiry, vol_fitting_expiry.mVolParamsFair, error_fit=error_fit, fit_quality=fit_quality, fit_untradeable=fit_untradeable)

    def _handle_executor_request(self, payload: bytes) -> None:
        executor_request = ExecutorRequestUI()
        executor_request.unpack(payload)
        self.executor_request_window.add_request_update(executor_request)

    def _handle_instrument_symbol_map(self, payload: bytes) -> None:
        symbol_map = InstrumentSymbolMapUI()
        symbol_map.unpack(payload)
        # Publish to the global registry (used by option window tooltips
        # and the manual order sender) AND to the TWAP executor window's
        # local cache. Both consumers need the same map.
        get_symbol_registry().update(symbol_map)
        self.twap_executor_window.update_symbol_map(symbol_map)

    def update_metadata(self, metadata: MetadataUI):
        if metadata.mIsSimulation == 1:
            self.instruments_info_window.set_simulation()
        print(f"Updating metadata: {metadata.mNumExpiries}")
        self.parameter_window.update_param_list(metadata.mParamCount, metadata.mParamNameValue)
        # Route width params from metadata to width window
        for i in range(metadata.mParamCount):
            entry = metadata.mParamNameValue[i].mData.split(b'\x00', 1)[0].decode('utf-8')
            parts = entry.split('$', 1)
            if len(parts) == 2:
                self.width_parameter_window.update_param(parts[0], parts[1], full_rebuild=True)
        self.width_parameter_window.rebuild()
        for expiry in range(metadata.mNumExpiries):
            self.instruments_info_window.add_expiry_dropdown(str(metadata.mExpiries[expiry]))
            self.vol_fitting_window.add_expiry_dropdown(str(metadata.mExpiries[expiry]))
            self.risk_window.add_expiry(str(metadata.mExpiries[expiry]))
            self.vol_fitting_window.update()
            self.risk_window.update()

        # Notify server of all selected expiries (after all dropdowns populated)
        selected = self.instruments_info_window.selected_expiry_dates
        if selected:
            self.instruments_info_window.tab_change_signal.emit(
                f"ui$instrument_info${','.join(str(e) for e in selected)}"
            )

if __name__ == "__main__":
    from PyQt6.QtGui import QFont
    from PyQt6.QtCore import Qt
    from config.theme import DARK_THEME
    from config.fonts import FONT_FAMILY, FONT_SIZE_TABLE_DEFAULT, HINTING

    mock_mode = "--mock" in sys.argv

    # Reduce animation/effects overhead for VNC
    os.environ.setdefault("QT_QPA_PLATFORMTHEME", "")
    app = QApplication(sys.argv)
    app.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, False)
    app.setEffectEnabled(Qt.UIEffect.UI_AnimateMenu, False)
    app.setEffectEnabled(Qt.UIEffect.UI_AnimateTooltip, False)
    app.setEffectEnabled(Qt.UIEffect.UI_FadeTooltip, False)

    font = QFont(FONT_FAMILY, FONT_SIZE_TABLE_DEFAULT)
    font.setHintingPreference(HINTING)
    app.setFont(font)
    app.setStyleSheet(DARK_THEME)
    gui = MultiWindowGUI(mock_mode=mock_mode)

    if mock_mode:
        from mock_data_provider import MockDataProvider
        mock = MockDataProvider(gui)
        print("Running in MOCK mode — no server connection")

    sys.exit(app.exec())