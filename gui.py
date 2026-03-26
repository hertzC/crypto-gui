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
from PyQt6.QtCore import QThread, pyqtSignal, QEvent
from PyQt6.QtGui import QAction
from windows.base_price_window import BasePriceWindow
from windows.option_window import OptionTradingWindow
from windows.vol_params_window import FairVolParamsWindow
from windows.fitted_vol_params_window import FittedVolParamsWindow
from windows.vol_plotting_window import VolPlottingWindow
from windows.parameter_window import ParameterWindow
from windows.risk_window import RiskWindow
from windows.trade_window import TradeWindow
from windows.log_window import LogWindow
from windows.execution_window import ExecutionWindow, ActivityEventFilter
from config.gui_state_manager import GUIStateManager
from config.visual_config_loader import reload as reload_visual_config
from network.tcp_client import TCPClient
from cpp_structs import UIHeader, UI_MSG_TYPE_METADATA_UPDATE, MetadataUI, BasePriceUI, RiskUpdateUI, ParamUpdateUI, UI_MSG_TYPE_BASE_PRICE_UPDATE, UI_MSG_TYPE_RISK_UPDATE, UI_MSG_TYPE_PARAM_UPDATE, UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE, InstrumentInfoExpiryUI, UI_MSG_TYPE_VOL_FITTING_UPDATE
from cpp_structs import VolFittingUI, TradeListUI, UI_MSG_TYPE_TRADE_UPDATE

class MultiWindowGUI(QMainWindow):
    send_tcp_data_signal = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        with open('network_config.json', 'r') as f:
            config = json.load(f)
        self.setWindowTitle("GUI")
        self.set_cpu_affinity(config['CPU_NUM'])
        TCP_SERVER_IP = config['TCP_SERVER_IP']
        TCP_SERVER_PORT = config['TCP_SERVER_PORT']
        self.tcp_client = TCPClient(TCP_SERVER_IP, TCP_SERVER_PORT)
        self.thread = QThread()
        self.tcp_client.moveToThread(self.thread)
        self.thread.started.connect(self.tcp_client.start_connection)
        self.thread.finished.connect(self.thread.deleteLater)
        self.tcp_client.tcp_data_received.connect(self.on_tcp_data_received)
        self.send_tcp_data_signal.connect(self.tcp_client.send)
        self.thread.start()

        # Instantiate all sub-windows
        self.base_price_window = BasePriceWindow()
        self.instruments_info_window = OptionTradingWindow()
        self.vol_fitting_window = VolPlottingWindow()
        self.parameter_window = ParameterWindow()
        self.risk_window = RiskWindow()
        self.trade_window = TradeWindow(header_name="Own Trades", window_name="own_trade")
        self.market_trade_window = TradeWindow(header_name="Market Trades", window_name="market_trade")
        self.log_window = LogWindow()
        self.execution_window = ExecutionWindow(
            log_window=self.log_window
        )

        self.activity_event_filter = ActivityEventFilter()
        QApplication.instance().installEventFilter(self.activity_event_filter)
        self.activity_event_filter.activity_detected.connect(self.execution_window.register_activity)
        self.execution_window.quoter_toggled.connect(self._on_quoter_toggled)
        self.execution_window.timeout_triggered.connect(self._on_dms_timeout)
        self.execution_window.cancel_quotes_requested.connect(self._cancel_pending_quotes)
        self.instruments_info_window.quoter_state_updated.connect(self.execution_window.update_quoter_state)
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

        # Per-message-type throttle timestamps
        self._msg_throttle = {}
        self._last_server_ts = 0

        self.state_manager = GUIStateManager()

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

        self._perf_label = QLabel("")
        self._perf_label.setStyleSheet(f"color: #666; font-size: {FONT_SIZE_STATUS_LABEL}pt;")
        status_layout.addWidget(self._perf_label)
        self._perf_render_times = []  # rolling window of (timestamp, render_ms)
        self._perf_parse_times = []
        self._perf_inst_counts = []  # rolling window of (timestamp, count)
        status_layout.addStretch()

        layout.addLayout(status_layout)
        layout.addStretch()
        self.setCentralWidget(central_widget)
        self.move(0, 0)
        self.resize(220, 100)
        self.show()

        # Wire status signals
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
            "Parameters": {
                "window": self.parameter_window,
                "menu_label": "Parameters",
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
            }
        }
        self._window_by_obj = {
            entry["window"]: name for name, entry in self._window_registry.items()
        }

    def _setup_view_menu(self):
        save_action = self.menuBar().addAction("Save Layout")
        save_action.triggered.connect(self._on_save_layout)
        reload_action = self.menuBar().addAction("Reload Visual Config")
        reload_action.triggered.connect(self._on_reload_visual_config)
        view_menu = self.menuBar().addMenu("View")
        for name, entry in self._window_registry.items():
            action = QAction(entry["menu_label"], self)
            action.setCheckable(True)
            action.setChecked(entry["show_on_start"])
            action.toggled.connect(lambda checked, window_name=name: self._on_window_action_toggled(window_name, checked))
            view_menu.addAction(action)
            entry["action"] = action

    def _install_window_event_filters(self):
        for entry in self._window_registry.values():
            entry["window"].installEventFilter(self)

    def _show_initial_windows(self):
        for name, entry in self._window_registry.items():
            if entry["show_on_start"]:
                self._show_window(name)

    def _on_window_action_toggled(self, window_name: str, is_checked: bool):
        if is_checked:
            self._show_window(window_name)
        else:
            self._handle_window_close_request(window_name, source="menu")

    def _show_window(self, window_name: str):
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]
        window.show()
        window.raise_()
        window.activateWindow()
        self._log_window_event(f"Window opened: {window_name}")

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
        for entry in self._window_registry.values():
            entry["window"].hide()
        event.accept()

    def _on_save_layout(self):
        self._save_all_window_states()
        self.state_manager.save()
        self._save_visual_config()
        self._log_window_event("Layout saved (gui_state.json + visual_config.json)")

    def _save_visual_config(self):
        """Write current window positions and column widths back to visual_config.json."""
        from config.visual_config_loader import _load, save
        from config.window_layout_config import LAYOUT_KEY_TO_REGISTRY_NAME

        data = _load()

        # ── Save window positions ──────────────────────────────────────
        if "window_layouts" not in data:
            data["window_layouts"] = {}

        # Save main window is not in layout config, skip it
        # Save all registered windows by their layout key
        for layout_key, registry_name in LAYOUT_KEY_TO_REGISTRY_NAME.items():
            entry = self._window_registry.get(registry_name)
            if entry:
                geo = entry["window"].geometry()
                data["window_layouts"][layout_key] = {
                    "x": geo.x(), "y": geo.y(),
                    "width": geo.width(), "height": geo.height(),
                }

        # ── Save column widths ─────────────────────────────────────────
        if "columns" not in data:
            data["columns"] = {}

        window_key_map = [
            (self.base_price_window, "base_price"),
            (self.instruments_info_window, "option_trading"),
            (self.risk_window, "risk"),
            (self.fitted_vol_window, "vol_params"),
            (self.execution_window, "execution"),
        ]

        for window, key in window_key_map:
            try:
                table = window.get_table_widget() if hasattr(window, 'get_table_widget') else window.table_widget
                widths = table.save_column_widths_by_name()
                # Merge widths into existing column settings (preserve decimals/tooltips)
                if key not in data["columns"]:
                    data["columns"][key] = {}
                for col_name, width in widths.items():
                    if col_name not in data["columns"][key]:
                        data["columns"][key][col_name] = {}
                    data["columns"][key][col_name]["width"] = width
            except Exception as e:
                print(f"Save visual config for {key}: {e}")

        # Parameter window has multiple tables
        try:
            for table, key in [
                (self.parameter_window.table_widget, "parameter_vol_retreat"),
                (self.parameter_window.width_table, "parameter_width"),
                (self.parameter_window.other_retreat_table, "parameter_other_retreat"),
            ]:
                widths = table.save_column_widths_by_name()
                if key not in data["columns"]:
                    data["columns"][key] = {}
                for col_name, width in widths.items():
                    if col_name not in data["columns"][key]:
                        data["columns"][key][col_name] = {}
                    data["columns"][key][col_name]["width"] = width
        except Exception as e:
            print(f"Save visual config for parameter tables: {e}")

        save(data)

    def _on_reload_visual_config(self):
        """Reload visual_config.json and re-apply column widths + fonts to all windows."""
        reload_visual_config()

        # Re-import column configs (they read from the loader cache at module level,
        # so we need to re-run apply_width_overrides for each window's config)
        from config.visual_config_loader import apply_width_overrides

        # Map of (window_obj, config_module_attr, window_key) for re-applying widths
        _window_configs = [
            (self.base_price_window, "config.base_price_config", "COLUMN_CONFIG", "base_price"),
            (self.instruments_info_window, "config.option_window", "COLUMN_CONFIG", "option_trading"),
            (self.risk_window, "config.risk_window_config", "RISK_COLUMN_CONFIG", "risk"),
            (self.fitted_vol_window, "config.vol_params_config", "COLUMN_CONFIG", "vol_params"),
            (self.fair_vol_window, "config.vol_params_config", "COLUMN_CONFIG", "vol_params"),
            (self.execution_window, "config.execution_window_config", "CONTROL_COLUMN_CONFIG", "execution"),
        ]

        import importlib
        for window, mod_name, attr_name, window_key in _window_configs:
            try:
                mod = importlib.import_module(mod_name)
                importlib.reload(mod)
                new_config = getattr(mod, attr_name)
                table = window.get_table_widget() if hasattr(window, 'get_table_widget') else window.table_widget
                table.apply_column_widths(new_config)
            except Exception as e:
                print(f"Reload visual config for {window_key}: {e}")

        # Re-apply fonts by reloading the fonts module
        import config.fonts
        importlib.reload(config.fonts)

        # Update app-level font
        from PyQt6.QtGui import QFont
        font = QFont(config.fonts.FONT_FAMILY, config.fonts.FONT_SIZE_TABLE_DEFAULT)
        font.setHintingPreference(config.fonts.HINTING)
        QApplication.instance().setFont(font)

        # Re-apply fonts to each table widget (they have their own font set)
        _font_map = {
            "option_trading": (config.fonts.FONT_SIZE_OPTION_GRID, config.fonts.HEADER_SIZE_OPTION_GRID),
            "base_price": (config.fonts.FONT_SIZE_TABLE_LARGE, config.fonts.HEADER_SIZE_DEFAULT),
        }
        _default_fonts = (config.fonts.FONT_SIZE_TABLE_DEFAULT, config.fonts.HEADER_SIZE_DEFAULT)

        for window, mod_name, attr_name, window_key in _window_configs:
            try:
                table = window.get_table_widget() if hasattr(window, 'get_table_widget') else window.table_widget
                tbl_size, hdr_size = _font_map.get(window_key, _default_fonts)
                table.apply_fonts(
                    config.fonts.FONT_FAMILY, tbl_size,
                    config.fonts.FONT_FAMILY_HEADER, hdr_size,
                )
            except Exception as e:
                print(f"Reload fonts for {window_key}: {e}")

        # Re-apply fonts to parameter window's multiple tables
        try:
            tbl_size = config.fonts.FONT_SIZE_TABLE_LARGE
            hdr_size = config.fonts.HEADER_SIZE_DEFAULT
            for table in [self.parameter_window.table_widget,
                          self.parameter_window.width_table,
                          self.parameter_window.other_retreat_table]:
                table.apply_fonts(
                    config.fonts.FONT_FAMILY, tbl_size,
                    config.fonts.FONT_FAMILY_HEADER, hdr_size,
                )
        except Exception as e:
            print(f"Reload fonts for parameter tables: {e}")

        self._log_window_event("Visual config reloaded from visual_config.json")

    def _restore_all_window_states(self):
        """Restore saved geometry for all registered windows and the main window."""
        for name, entry in self._window_registry.items():
            state = self.state_manager.get_window_state(name)
            if state and hasattr(entry["window"], "restore_state"):
                entry["window"].restore_state(state)
        main_state = self.state_manager.get_main_window_state()
        if main_state and "geometry" in main_state:
            g = main_state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])

    def _save_all_window_states(self):
        """Save geometry for all registered windows and the main window."""
        for name, entry in self._window_registry.items():
            if hasattr(entry["window"], "save_state"):
                self.state_manager.set_window_state(name, entry["window"].save_state())
        geo = self.geometry()
        self.state_manager.set_main_window_state({
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()}
        })

    def send_message_to_router(self, message):
        self.send_tcp_data_signal.emit(message)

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

    def _on_quoter_toggled(self, is_on: bool):
        self.send_message_to_router(f"global-trade${'true' if is_on else 'false'}")

    def _on_dms_timeout(self):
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
            print(f"Could not set CPU affinity: {e}")
            sys.exit(1)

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

    def on_tcp_data_received(self, data):
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)

            # Update server time display (throttled to 1/sec)
            if ui_header.timestamp and ui_header.timestamp != self._last_server_ts:
                self._last_server_ts = ui_header.timestamp
                dt = datetime.fromtimestamp(ui_header.timestamp, tz=timezone.utc)
                self._server_time_label.setText(f"\U0001f552 {dt.strftime('%Y-%m-%d %H:%M:%S')} UTC")

            # Always process metadata (rare, important)
            if ui_header.message_code == UI_MSG_TYPE_METADATA_UPDATE:
                metadata = MetadataUI()
                metadata.unpack(data[UIHeader.size:])
                self.update_metadata(metadata)
            elif ui_header.message_code == UI_MSG_TYPE_BASE_PRICE_UPDATE:
                if not self._should_process(UI_MSG_TYPE_BASE_PRICE_UPDATE):
                    return
                base_price = BasePriceUI()
                base_price.unpack(data[UIHeader.size:])
                self.base_price_window.update_base_price(base_price)
            elif ui_header.message_code == UI_MSG_TYPE_RISK_UPDATE:
                if not self._should_process(UI_MSG_TYPE_RISK_UPDATE):
                    return
                risk_update = RiskUpdateUI()
                risk_update.unpack(data[UIHeader.size:])
                self.risk_window.update_risk(risk_update)
            elif ui_header.message_code == UI_MSG_TYPE_PARAM_UPDATE:
                if not self._should_process(UI_MSG_TYPE_PARAM_UPDATE):
                    return
                param_update = ParamUpdateUI()
                param_update.unpack(data[UIHeader.size:])
                self.parameter_window.update_param_update(param_update)
            elif ui_header.message_code == UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE:
                # Cheap throttle check: read mExpiryDate (first 4 bytes) without full unpack
                payload = data[UIHeader.size:]
                expiry_date = struct.unpack_from('<I', payload, 0)[0]
                expiry_key = (UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE, expiry_date)
                if not self._should_process_no_commit(expiry_key):
                    return
                t0 = time.perf_counter()
                instrument_info = InstrumentInfoExpiryUI()
                instrument_info.unpack(payload)
                t1 = time.perf_counter()
                if not self.instruments_info_window.update_instruments_info(instrument_info):
                    return  # Expiry not selected — don't commit throttle so next msg is processed
                self._commit_throttle(expiry_key)
                t2 = time.perf_counter()
                parse_ms = (t1 - t0) * 1000
                render_ms = (t2 - t1) * 1000
                now = time.time()
                self._perf_parse_times.append((now, parse_ms))
                self._perf_render_times.append((now, render_ms))
                # Keep 2-second rolling window
                self._perf_parse_times = [(t, v) for t, v in self._perf_parse_times if now - t < 2.0]
                self._perf_render_times = [(t, v) for t, v in self._perf_render_times if now - t < 2.0]
                # Update perf label (throttled to ~1/sec by render throttler)
                fps = len(self._perf_render_times) / 2.0
                avg_render = sum(v for _, v in self._perf_render_times) / len(self._perf_render_times) if self._perf_render_times else 0
                avg_parse = sum(v for _, v in self._perf_parse_times) / len(self._perf_parse_times) if self._perf_parse_times else 0
                n_inst = int(instrument_info.mCount)
                self._perf_inst_counts.append((now, n_inst))
                self._perf_inst_counts = [(t, v) for t, v in self._perf_inst_counts if now - t < 2.0]
                counts = [v for _, v in self._perf_inst_counts]
                self._perf_label.setText(f"Parse:{avg_parse:.1f}ms Render:{avg_render:.1f}ms N:{min(counts)}-{max(counts)} FPS:{fps:.0f}")
            elif ui_header.message_code == UI_MSG_TYPE_TRADE_UPDATE:
                # Always process trades (important, not high frequency)
                trade_list = TradeListUI()
                payload = data[UIHeader.size:]
                trade_list.unpack(payload)
                # DEBUG: dump first trade's raw bytes to diagnose mIsBuySide
                if trade_list.mCount > 0:
                    import struct as _struct
                    _off = TradeListUI.mTrades.offset  # start of mTrades[0]
                    print(
                        f"TRADE DEBUG: payload_len={len(payload)}, mCount={trade_list.mCount}, mTrades_offset={_off}, "
                        f"raw_bytes[{_off+40}:{_off+66}]={payload[_off+40:_off+66].hex()}, "
                        f"mIsBuySide={trade_list.mTrades[0].mIsBuySide}, mPrice={trade_list.mTrades[0].mPrice:.4f}, "
                        f"mQty={trade_list.mTrades[0].mQuantity:.4f}, mPos={trade_list.mTrades[0].mCurrentPosition:.4f}"
                    )
                for index in range(int(trade_list.mCount)):
                    trade = trade_list.mTrades[index]
                    if trade.mIsOurOrder == 1:
                        self.trade_window.add_trade(trade)
                    else:
                        self.market_trade_window.add_trade(trade)
            elif ui_header.message_code == UI_MSG_TYPE_VOL_FITTING_UPDATE:
                if not self._should_process(UI_MSG_TYPE_VOL_FITTING_UPDATE):
                    return
                vol_fitting = VolFittingUI()
                vol_fitting.unpack(data[UIHeader.size:])
                self.vol_fitting_window.update_vol_fitting(vol_fitting)

                # Update vol params windows for all expiries
                for index in range(int(vol_fitting.mCount)):
                    vol_fitting_expiry = vol_fitting.mVolFittingExpiry[index]
                    expiry = vol_fitting_expiry.mExpiryDate
                    self.fitted_vol_window.update_params(expiry, vol_fitting_expiry.mVolParamsFitted)
                    self.fair_vol_window.update_params(expiry, vol_fitting_expiry.mVolParamsFair)
        except Exception as e:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()

    def update_metadata(self, metadata: MetadataUI):
        if metadata.mIsSimulation == 1:
            self.instruments_info_window.set_simulation()
        print(f"Updating metadata: {metadata.mNumExpiries}")
        self.parameter_window.update_param_list(metadata.mParamCount, metadata.mParamNameValue)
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
    gui = MultiWindowGUI()
    sys.exit(app.exec())