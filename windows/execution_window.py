import logging
from typing import Any

from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject, QEvent
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QVBoxLayout,
    QLabel,
    QCheckBox,
    QPushButton,
    QMessageBox,
    QHeaderView,
    QAbstractItemView
)
from config.dead_mans_switch_config import (
    DEFAULT_TIMEOUT_SECONDS,
    MIN_TIMEOUT_SECONDS,
    MAX_TIMEOUT_SECONDS
)
from config.execution_window_config import (
    QUOTER_ON_COLOR,
    QUOTER_OFF_COLOR,
    CONTROL_FIELD_TYPES,
    CONTROL_COLUMN_CONFIG
)
from config.gui_config_manager import get_window_position
from widgets.base_table_window import BaseTableWindow
from widgets.copyable_table_widget import CopyableTableWidget

_logger = logging.getLogger("execution_window")
if not _logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

class ActivityEventFilter(QObject):
    activity_detected = pyqtSignal(str)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if not event.spontaneous():
            return False

        event_type = event.type()
        if event_type in {
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonDblClick,
            QEvent.Type.KeyPress,
            QEvent.Type.Wheel
        }:
            reason = "mouse"
            if event_type == QEvent.Type.KeyPress:
                reason = "keyboard"
            elif event_type == QEvent.Type.Wheel:
                reason = "mouse-wheel"
            self.activity_detected.emit(reason)
        return False

class ExecutionWindow(BaseTableWindow):
    quoter_toggled = pyqtSignal(bool)
    countdown_updated = pyqtSignal(str)
    timeout_triggered = pyqtSignal()
    dms_warning = pyqtSignal()
    cancel_quotes_requested = pyqtSignal()

    def __init__(self, default_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS, log_window=None):
        x_pos, y_pos, width, height = get_window_position("execution")
        super().__init__(window_title_name="Execution Control", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        self._log_window = log_window
        self._timeout_seconds = max(MIN_TIMEOUT_SECONDS, min(MAX_TIMEOUT_SECONDS, default_timeout_seconds))
        self._remaining_seconds = self._timeout_seconds
        self._is_paused = False
        self._safety_lock_active = False

        app = QGuiApplication.instance()
        if app:
            self._is_paused = app.applicationState() != Qt.ApplicationState.ApplicationActive
            app.applicationStateChanged.connect(self._on_app_state_changed)

        self._build_layout()
        self._configure_timer()
        self._update_status_labels()

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=CONTROL_COLUMN_CONFIG,
            field_types=CONTROL_FIELD_TYPES
        )

    def get_cell_value(self, col_config: tuple, data_obj, **context) -> Any:
        return None

    def get_cell_color(self, col_config: tuple, value: Any, data_obj: Any, **context: Any) -> None:
        return None

    def _build_layout(self) -> None:
        layout = QVBoxLayout(self)

        self.table_widget = self.create_table_widget()
        self.table_widget.setRowCount(1)
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_widget.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_widget.horizontalHeader().setStretchLastSection(False)

        self.quoter_checkbox = QCheckBox("OFF")
        self.quoter_checkbox.setChecked(False)
        self.quoter_checkbox.stateChanged.connect(self._on_quoter_checkbox_changed)
        self._update_quoter_color(False)
        self.table_widget.setCellWidget(0, 0, self.quoter_checkbox)

        self.dms_enabled_checkbox = QCheckBox("ON")
        self.dms_enabled_checkbox.setChecked(True)
        self.dms_enabled_checkbox.stateChanged.connect(self._on_dms_enabled_changed)
        self.table_widget.setCellWidget(0, 1, self.dms_enabled_checkbox)

        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.countdown_label = QLabel()
        self.countdown_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table_widget.setCellWidget(0, 2, self.status_label)
        self.table_widget.setCellWidget(0, 3, self.countdown_label)

        self.activity_button = QPushButton("Reset")
        self.activity_button.clicked.connect(self._on_manual_activity)
        # Strip the default Qt button padding so it fits inside the table
        # row gridline. setMaximumHeight alone is ignored because the
        # default style's minimumSizeHint enforces internal padding.
        self.activity_button.setStyleSheet(
            "QPushButton { padding: 0px 4px; margin: 0px; }"
        )
        from PyQt6.QtWidgets import QSizePolicy
        self.activity_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored
        )
        self.table_widget.setCellWidget(0, 4, self.activity_button)

        layout.addWidget(self.table_widget)

        self._sync_dms_with_quoter(self.quoter_checkbox.isChecked(), log=False)

    def _configure_timer(self) -> None:
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _on_tick(self):
        if not self._is_quoter_on():
            return
        if not self.dms_enabled_checkbox.isChecked():
            return
        if self._is_paused:
            return

        self._remaining_seconds -= 1
        if self._remaining_seconds <= 0:
            self._remaining_seconds = 0
            self._trigger_timeout()
            return
        if self._remaining_seconds == 30:
            self.dms_warning.emit()
        self._update_status_labels()

    def _trigger_timeout(self):
        if self._safety_lock_active:
            return

        self._safety_lock_active = True
        self._remaining_seconds = 0
        self._set_quoter_enabled(False)
        self.quoter_toggled.emit(False)
        self.timeout_triggered.emit()
        self.cancel_quotes_requested.emit()
        self._append_log("Inactivity detected: Quoter disabled for safety.")
        _logger.warning("Inactivity detected: Quoter disabled for safety.")

        QMessageBox.warning(
            self,
            "Safety Timeout",
            "Inactivity detected: Quoter disabled for safety. Re-enable manually."
        )
        self._update_status_labels()

    def register_activity(self, reason: str) -> None:
        if not self._is_quoter_on():
            return
        if not self.dms_enabled_checkbox.isChecked():
            return
        if self._is_paused:
            return

        self._remaining_seconds = self._timeout_seconds
        self._update_status_labels()

    def update_quoter_state(self, is_on: bool) -> None:
        was_on = self.quoter_checkbox.isChecked()
        self.quoter_checkbox.blockSignals(True)
        self.quoter_checkbox.setChecked(is_on)
        self._update_quoter_color(is_on)
        self.quoter_checkbox.blockSignals(False)
        self._sync_dms_with_quoter(is_on, log=False)
        if not self._safety_lock_active:
            self.quoter_checkbox.setEnabled(True)
        # Log state changes from server (mGlobalTradingOn)
        if was_on and not is_on:
            self._append_log("Quoter OFF (from server: mGlobalTradingOn=0)")
            _logger.warning("Quoter OFF from server (mGlobalTradingOn=0)")
        elif not was_on and is_on:
            self._append_log("Quoter ON (from server: mGlobalTradingOn=1)")
            _logger.info("Quoter ON from server (mGlobalTradingOn=1)")

    def _on_quoter_checkbox_changed(self, state):
        is_on = state == Qt.CheckState.Checked.value
        self._update_quoter_color(is_on)
        self._sync_dms_with_quoter(is_on)
        self.quoter_toggled.emit(is_on)
        self._append_log(f"Quoter {'enabled' if is_on else 'disabled'} by user click")
        _logger.info("Quoter toggled to %s by user click", "ON" if is_on else "OFF")

    def _on_dms_enabled_changed(self, state):
        enabled = state == Qt.CheckState.Checked.value
        self.dms_enabled_checkbox.setText("ON" if enabled else "OFF")
        if not enabled:
            self._remaining_seconds = self._timeout_seconds
            self._safety_lock_active = False
            self.quoter_checkbox.setEnabled(True)
            self._append_log("Dead man's switch disabled")
            _logger.info("Dead man's switch disabled")
        else:
            self._append_log("Dead man's switch enabled")
            _logger.info("Dead man's switch enabled")
        self._update_status_labels()

    def _on_manual_activity(self):
        self._safety_lock_active = False
        self.quoter_checkbox.setEnabled(True)
        self.register_activity("manual")

    def _update_status_labels(self):
        if not self._is_quoter_on():
            status_text = "Quoter off"
            countdown_text = "--"
        elif not self.dms_enabled_checkbox.isChecked():
            status_text = "Disabled"
            countdown_text = "--"
        elif self._is_paused:
            status_text = "Paused (app inactive)"
            countdown_text = "--"
        elif self._safety_lock_active:
            status_text = "Triggered"
            countdown_text = "0s"
        else:
            status_text = "Active"
            countdown_text = f"{self._remaining_seconds}s"
        self.status_label.setText(status_text)
        self.countdown_label.setText(countdown_text)
        self.countdown_updated.emit(countdown_text)

    def _append_log(self, message: str):
        if self._log_window is not None:
            self._log_window.append_log(message)

    def _is_quoter_on(self) -> bool:
        return self.quoter_checkbox.isChecked()

    def _sync_dms_with_quoter(self, is_on: bool, log: bool = True):
        self.dms_enabled_checkbox.setEnabled(is_on)
        if not is_on:
            self._remaining_seconds = self._timeout_seconds
            self._safety_lock_active = False
            if log:
                self._append_log("Dead man's switch paused (quoter off)")
                _logger.info("Dead man's switch paused (quoter off)")
        else:
            if log:
                self._append_log("Dead man's switch ready (quoter on)")
                _logger.info("Dead man's switch ready (quoter on)")
        self._update_status_labels()

    def _update_quoter_color(self, is_on: bool):
        color = QUOTER_ON_COLOR if is_on else QUOTER_OFF_COLOR
        self.quoter_checkbox.setText("ON" if is_on else "OFF")
        self.quoter_checkbox.setStyleSheet(f"QCheckBox {{ background-color: {color}; padding: 2px; }}")

    def _set_quoter_enabled(self, enabled: bool):
        self.quoter_checkbox.blockSignals(True)
        self.quoter_checkbox.setChecked(False)
        self._update_quoter_color(False)
        self.quoter_checkbox.blockSignals(False)
        self._sync_dms_with_quoter(False, log=False)
        self.quoter_checkbox.setEnabled(enabled)

    def _on_app_state_changed(self, state):
        should_pause = state != Qt.ApplicationState.ApplicationActive
        if should_pause != self._is_paused:
            self._is_paused = should_pause
            status = "paused" if should_pause else "resumed"
            self._append_log(f"Timer {status} (app inactive)")
            _logger.info("Timer %s due to app state change", status)
            self._update_status_labels()

    # ─── State Persistence ────────────────────────────────────────────

    def _save_settings(self) -> dict:
        return {"dms_enabled": self.dms_enabled_checkbox.isChecked()}

    def _restore_settings(self, settings: dict):
        if "dms_enabled" in settings:
            self.dms_enabled_checkbox.setChecked(settings["dms_enabled"])