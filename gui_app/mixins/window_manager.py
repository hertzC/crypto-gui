"""Window management mixin for MultiWindowGUI.

Handles window registration, view menu, show/hide/bring-to-front,
tab grouping, and event filtering for child windows.
"""

from typing import Optional

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from widgets.perf_tracker import PerfTracker
from widgets.tab_group_window import TabGroupWindow


class WindowManagerMixin:
    """Mixin providing window lifecycle and tab-group management.

    Expects the host class to have:
        - self._window_registry: dict
        - self._window_by_obj: dict
        - self.execution_window, self.log_window
        - self.menuBar() (from QMainWindow)
    """

    # --- Main window UI ---

    def _setup_main_window(self) -> None:
        mock_mode: bool = getattr(self, "_mock_mode", False)
        suffix = " \u2014 MOCK" if mock_mode else " \u2014 PROD"
        self.setWindowTitle(f"GUI Control{suffix}")
        central = QWidget()
        main_lay = QVBoxLayout(central)
        main_lay.setContentsMargins(6, 4, 6, 4)
        main_lay.setSpacing(2)
        from config.fonts import FONT_SIZE_STATUS_TIME, FONT_SIZE_STATUS_LABEL
        sz, szb = FONT_SIZE_STATUS_LABEL, FONT_SIZE_STATUS_LABEL

        def _label(text: str, style: str) -> QLabel:
            lbl = QLabel(text)
            lbl.setStyleSheet(style)
            return lbl

        if mock_mode:
            mode_banner = _label(
                "\u26a0  MOCK \u2014 not routed to exchange",
                "background:#5a4e00; color:#ffe066; font-weight:bold;"
                "padding:2px 6px; border-radius:3px;",
            )
        else:
            mode_banner = _label(
                "\u26a1  PROD \u2014 live trading",
                "background:#6a0000; color:#ff9999; font-weight:bold;"
                "padding:2px 6px; border-radius:3px;",
            )
        main_lay.addWidget(mode_banner)

        self._server_time_label = _label(
            "\U0001f552 --:--:--", f"font-weight: bold; font-size: {FONT_SIZE_STATUS_TIME}pt;"
        )
        main_lay.addWidget(self._server_time_label)

        status_lay = QHBoxLayout()
        status_lay.setSpacing(8)
        self._tcp_status_label = _label("\u25cf Connecting", f"color: #888; font-size: {sz}pt;")
        self._quoter_status_label = _label("Q: OFF", f"color: #b04040; font-size: {szb}pt; font-weight: bold;")
        self._dms_status_label = _label("DMS: --", f"color: #888; font-size: {sz}pt;")
        for w in (self._tcp_status_label, self._quoter_status_label, self._dms_status_label):
            status_lay.addWidget(w)
        status_lay.addStretch()
        main_lay.addLayout(status_lay)

        self._perf_label = _label("", f"color: #666; font-size: {sz}pt;")
        main_lay.addWidget(self._perf_label)
        self._perf = PerfTracker()
        main_lay.addStretch()
        self.setCentralWidget(central)
        self.move(0, 0)
        self.resize(220, 100)
        self.show()

        if self.tcp_client:
            self.tcp_client.connection_status_changed.connect(self._on_tcp_status_changed)
        self.execution_window.quoter_toggled.connect(self._on_quoter_status_changed)
        self.execution_window.countdown_updated.connect(self._on_dms_updated)

    # --- View Menu ---

    def _setup_view_menu(self) -> None:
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

        view_menu = self.menuBar().addMenu("View")
        for name, entry in self._window_registry.items():
            action = QAction(entry["menu_label"], self)
            action.setCheckable(True)
            action.setChecked(entry["show_on_start"])
            action.triggered.connect(
                lambda checked, window_name=name: self._on_view_action_triggered(window_name)
            )
            view_menu.addAction(action)
            entry["action"] = action

    def _install_window_event_filters(self) -> None:
        for entry in self._window_registry.values():
            win = entry["window"]
            win.installEventFilter(self)
            win.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            win.customContextMenuRequested.connect(
                lambda pos, w=win: self._on_window_context_menu(w, pos)
            )

    def _show_initial_windows(self) -> None:
        shown_groups: set[int] = set()
        for name, entry in self._window_registry.items():
            if not entry["show_on_start"]:
                continue
            window = entry["window"]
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

    # --- Window Actions ---

    def _on_window_action_toggled(self, window_name: str, is_checked: bool) -> None:
        if is_checked:
            self._show_window(window_name)
        else:
            self._handle_window_close_request(window_name, source="menu")

    def _on_view_action_triggered(self, window_name: str) -> None:
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        action = entry.get("action")
        window = entry["window"]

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

    def _show_window(self, window_name: str) -> None:
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]
        window.show()
        window.raise_()
        window.activateWindow()
        self._log_window_event(f"Window opened: {window_name}")

    def _bring_window_to_front(self, window_name: str) -> None:
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]

        group = self._get_live_group(window)
        if group is not None:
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
                self._show_window(window_name)
                action = entry.get("action")
                if action:
                    action.blockSignals(True)
                    action.setChecked(True)
                    action.blockSignals(False)
                return
            window.setWindowState(
                (window.windowState() & ~Qt.WindowState.WindowMinimized)
                | Qt.WindowState.WindowActive
            )
            window.show()
            window.raise_()
            window.activateWindow()

    def _handle_window_close_request(self, window_name: str, source: str) -> None:
        entry = self._window_registry.get(window_name)
        if not entry:
            return
        window = entry["window"]
        if entry["safety_critical"]:
            self._disable_quoter_for_safety()
            self._log_window_event(
                f"Window closed: {window_name} - Quoter disabled for safety"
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

    def _disable_quoter_for_safety(self) -> None:
        if self.execution_window.quoter_checkbox.isChecked():
            self.execution_window.update_quoter_state(False)
            self._on_quoter_toggled(False)

    def _log_window_event(self, message: str) -> None:
        if self.log_window is not None:
            self.log_window.append_log(message)

    # --- Tab Group Management ---

    def _on_window_context_menu(self, window: QWidget, pos) -> None:
        from PyQt6.QtWidgets import QMenu
        source_name = self._window_by_obj.get(window)
        if not source_name:
            return

        menu = QMenu(window)
        group_menu = menu.addMenu("Group with...")

        for name, entry in self._window_registry.items():
            if name == source_name:
                continue
            target_win = entry["window"]
            if not target_win.isVisible():
                continue
            action = QAction(name, group_menu)
            action.triggered.connect(
                lambda _, s=source_name, t=name: self._group_windows(s, t)
            )
            group_menu.addAction(action)

        if group_menu.isEmpty():
            group_menu.setEnabled(False)

        menu.exec(window.mapToGlobal(pos))

    def _get_live_group(self, widget: QWidget) -> Optional[TabGroupWindow]:
        group = getattr(widget, "_tab_group", None)
        if group is None:
            return None
        try:
            group.isVisible()
            return group
        except RuntimeError:
            widget._tab_group = None
            return None

    def _group_windows(self, name_a: str, name_b: str) -> None:
        entry_a = self._window_registry.get(name_a)
        entry_b = self._window_registry.get(name_b)
        if not entry_a or not entry_b:
            return

        win_a = entry_a["window"]
        win_b = entry_b["window"]

        group_a = self._get_live_group(win_a)
        group_b = self._get_live_group(win_b)
        existing_group = group_a or group_b

        if existing_group:
            other_win = win_b if group_a else win_a
            other_name = name_b if group_a else name_a
            other_win.hide()
            existing_group.add_tab(other_win, other_name)
            other_win._tab_group = existing_group
            existing_group.raise_()
        else:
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
        widget._tab_group = None
        widget.installEventFilter(self)
        self._log_window_event(f"Detached: {name}")

    def _on_group_empty(self, group: TabGroupWindow) -> None:
        group.close()

    # --- Event Filter ---

    def eventFilter(self, obj: object, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Close and obj in self._window_by_obj:
            window_name = self._window_by_obj[obj]
            self._handle_window_close_request(window_name, source="user")
            event.ignore()
            return True
        return super().eventFilter(obj, event)
