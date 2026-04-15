"""Main GUI application class.

Assembles sub-windows and wires application-level signals.
"""

import json
import os

import psutil
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QApplication, QMainWindow

from config.gui_config_manager import get_manager as get_config_manager
from gui_app.mixins.message_handlers import MessageHandlerMixin
from gui_app.mixins.state_persistence import StatePersistenceMixin
from gui_app.mixins.window_manager import WindowManagerMixin
from network.alert_sender import send_alert
from network.tcp_client import TCPClient
from windows.base_price_window import BasePriceWindow
from windows.execution_window import ActivityEventFilter, ExecutionWindow
from windows.executor_request_window import ExecutorRequestWindow
from windows.fitted_vol_params_window import FittedVolParamsWindow
from windows.log_window import LogWindow
from windows.option_window import OptionTradingWindow
from windows.parameter_window import ParameterWindow
from windows.risk_window import RiskWindow
from windows.trade_window import TradeWindow
from windows.twap_executor_window import TwapExecutorWindow
from windows.vol_params_window import FairVolParamsWindow
from windows.vol_plotting_window import VolPlottingWindow
from windows.width_parameter_window import WidthParameterWindow


class MultiWindowGUI(
    MessageHandlerMixin,
    WindowManagerMixin,
    StatePersistenceMixin,
    QMainWindow,
):
    send_tcp_data_signal = pyqtSignal(str)

    def __init__(self, mock_mode: bool = False) -> None:
        super().__init__()
        self._mock_mode = mock_mode

        if not mock_mode:
            with open("network_config.json", "r") as f:
                config = json.load(f)
            self._set_cpu_affinity(config["CPU_NUM"])
            from config.risk_limits import get_limits
            self.tcp_client = TCPClient(
                config["TCP_SERVER_IP"],
                config["TCP_SERVER_PORT"],
                reconnect_backoff_ms=get_limits().reconnect_backoff_ms,
            )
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

        self._create_sub_windows()
        self.instruments_info_window._mock_mode = mock_mode
        self._assign_table_window_keys()
        self._wire_signals()

        self._msg_throttle: dict = {}
        self._last_server_ts: int = 0

        self.config_manager = get_config_manager()
        self._init_msg_handlers()

        self._setup_main_window()
        self._register_windows()
        self._restore_all_window_states()
        self._setup_view_menu()
        self._install_window_event_filters()
        self._show_initial_windows()

    def _create_sub_windows(self) -> None:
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
        self.execution_window = ExecutionWindow(log_window=self.log_window)
        self.fitted_vol_window = FittedVolParamsWindow(
            title="Fitted Vol Parameters", param_type="fitted"
        )
        self.fair_vol_window = FairVolParamsWindow(title="Fair Vol Parameters")
        self._next_request_id: int = 0

    def _wire_signals(self) -> None:
        self.activity_event_filter = ActivityEventFilter()
        QApplication.instance().installEventFilter(self.activity_event_filter)
        self.activity_event_filter.activity_detected.connect(
            self.execution_window.register_activity
        )
        self.execution_window.quoter_toggled.connect(self._on_quoter_toggled)
        self.execution_window.timeout_triggered.connect(self._on_dms_timeout)
        self.execution_window.dms_warning.connect(self._on_dms_warning)
        self.execution_window.cancel_quotes_requested.connect(self._cancel_pending_quotes)
        self.instruments_info_window.quoter_state_updated.connect(
            self.execution_window.update_quoter_state
        )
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
        self.fitted_vol_window.vol_param_changed_signal.connect(self.send_message_to_router)
        self.fitted_vol_window.vol_param_changed_signal.connect(
            lambda _: self.execution_window.register_activity("vol-fit-change")
        )
        self.instruments_info_window.tab_change_signal.connect(self.send_message_to_router)
        self.parameter_window.parameter_changed_signal.connect(self.send_message_to_router)
        self.parameter_window.parameter_changed_signal.connect(
            lambda _: self.execution_window.register_activity("parameter-change")
        )
        self.width_parameter_window.parameter_changed_signal.connect(self.send_message_to_router)
        self.width_parameter_window.parameter_changed_signal.connect(
            lambda _: self.execution_window.register_activity("parameter-change")
        )

    def _register_windows(self) -> None:
        entries = [
            ("Execution Log", self.log_window, "Execution Log", False, True),
            ("Execution Control", self.execution_window, "Execution Control (Safety)", True, True),
            ("Base Price", self.base_price_window, "Base Price", False, True),
            ("Option Trading", self.instruments_info_window, "Option Trading", False, True),
            ("Vol Plotting", self.vol_fitting_window, "Vol Plotting", False, True),
            ("Retreat Parameters", self.parameter_window, "Retreat Parameters", False, True),
            ("Width Parameters", self.width_parameter_window, "Width Parameters", False, True),
            ("Risk", self.risk_window, "Risk", False, True),
            ("Fitted Vol Params", self.fitted_vol_window, "Fitted Vol Params", False, True),
            ("Fair Vol Params", self.fair_vol_window, "Fair Vol Params", False, True),
            ("Own Trades", self.trade_window, "Own Trades", False, True),
            ("Market Trades", self.market_trade_window, "Market Trades", False, True),
            ("Executor Requests", self.executor_request_window, "Executor Requests", False, True),
            ("TWAP Executor", self.twap_executor_window, "TWAP Executor", False, False),
        ]
        self._window_registry = {
            name: {
                "window": win,
                "menu_label": label,
                "safety_critical": safe,
                "show_on_start": show,
            }
            for name, win, label, safe, show in entries
        }
        self._window_by_obj = {
            entry["window"]: name for name, entry in self._window_registry.items()
        }

    def closeEvent(self, event: QCloseEvent) -> None:
        self._disable_quoter_for_safety()
        self._log_window_event("Application closing - Quoter disabled")

        # Send the disable message synchronously before tearing down the socket.
        # emit() via send_tcp_data_signal is async (queued across thread boundary)
        # and QTcpSocket.write() only buffers — neither guarantees delivery before
        # process exit. BlockingQueuedConnection runs send_blocking() on the worker
        # thread and waits here until the bytes are flushed or timeout.
        if self.tcp_client is not None and self.thread is not None:
            from PyQt6.QtCore import QMetaObject, Qt, Q_ARG
            QMetaObject.invokeMethod(
                self.tcp_client,
                "send_blocking",
                Qt.ConnectionType.BlockingQueuedConnection,
                Q_ARG(str, "global-trade$false"),
            )
            self.thread.quit()
            self.thread.wait(3000)

        for entry in self._window_registry.values():
            win = entry["window"]
            group = self._get_live_group(win)
            if group:
                group.close()
            win.hide()
        event.accept()

    def send_message_to_router(self, message: str) -> None:
        self._reserve_request_id_from_message(message)
        self.send_tcp_data_signal.emit(message)

    def _on_tcp_status_changed(self, connected: bool) -> None:
        from config.fonts import FONT_SIZE_STATUS_LABEL

        color = "#40b040" if connected else "#b04040"
        text = "\u25cf Connected" if connected else "\u25cf Disconnected"
        self._tcp_status_label.setText(text)
        self._tcp_status_label.setStyleSheet(f"color: {color}; font-size: {FONT_SIZE_STATUS_LABEL}pt;")

        if not connected:
            # Phase 2.0: pull quotes immediately on any TCP disconnect.
            # NOTE: the disable message cannot be sent while the socket is down —
            # it will be silently dropped. The server-side DMS is the backstop for
            # the server. We update local GUI state here so the checkbox reflects
            # reality, and on reconnect we re-sync the quoter state to the server.
            self._disable_quoter_for_safety()
            self._log_window_event("TCP disconnected — quoter disabled for safety")
        else:
            # Re-sync quoter state to server on reconnect: whatever the GUI shows
            # (always OFF after a disconnect) is pushed to the server so it cannot
            # be out of step with local state.
            is_on = self.execution_window.quoter_checkbox.isChecked()
            self.send_message_to_router(f"global-trade${'true' if is_on else 'false'}")
            self._log_window_event(
                f"TCP reconnected — quoter state synced to server ({'ON' if is_on else 'OFF'})"
            )

    def _on_quoter_status_changed(self, is_on: bool) -> None:
        from config.fonts import FONT_SIZE_STATUS_LABEL

        color = "#40b040" if is_on else "#b04040"
        text = "Q: ON" if is_on else "Q: OFF"
        self._quoter_status_label.setText(text)
        self._quoter_status_label.setStyleSheet(
            f"color: {color}; font-size: {FONT_SIZE_STATUS_LABEL}pt; font-weight: bold;"
        )

    def _on_dms_updated(self, countdown_text: str) -> None:
        self._dms_status_label.setText(f"DMS: {countdown_text}")

    def _on_server_quoter_state(self, is_on: bool) -> None:
        prev = getattr(self, "_prev_server_quoter_on", None)
        self._prev_server_quoter_on = is_on
        if prev is not None and prev != is_on:
            send_alert("quoter_on" if is_on else "quoter_off")

    def _on_quoter_toggled(self, is_on: bool) -> None:
        send_alert("quoter_on" if is_on else "quoter_off")
        self.send_message_to_router(f"global-trade${'true' if is_on else 'false'}")

    def _on_dms_warning(self) -> None:
        send_alert("dms_warning")

    def _on_dms_timeout(self) -> None:
        send_alert("dms_timeout")

    def _cancel_pending_quotes(self) -> None:
        pass

    def _set_cpu_affinity(self, cpu_num: int) -> None:
        process = psutil.Process(os.getpid())
        try:
            process.cpu_affinity([cpu_num])
        except Exception as e:
            print(f"Warning: Could not set CPU affinity: {e}")
