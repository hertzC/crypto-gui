"""
TabGroupWindow: a free-floating tabbed container for grouping windows.

Usage:
    group = TabGroupWindow()
    group.add_tab(widget, "Tab Name")  # reparents widget into a tab
    group.show()

    # Later, to detach:
    widget = group.remove_tab(index)   # reparents back, returns widget
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTabWidget, QTabBar, QMenu
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction


class TabGroupWindow(QWidget):
    """Free-floating window that holds multiple widgets as tabs."""

    # Emitted when a tab is detached: (window_name, widget)
    tab_detached = pyqtSignal(str, QWidget)
    # Emitted when the group becomes empty (all tabs removed)
    group_empty = pyqtSignal(object)  # self

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle("Tab Group")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._tab_widget = QTabWidget()
        self._tab_widget.setTabsClosable(False)
        self._tab_widget.setMovable(True)
        self._tab_widget.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tab_widget.tabBar().customContextMenuRequested.connect(self._on_tab_context_menu)
        self._tab_widget.currentChanged.connect(self._on_current_changed)
        layout.addWidget(self._tab_widget)

        # Map tab index -> (window_name, original_geometry)
        self._tab_info: dict[int, dict] = {}

    def add_tab(self, widget: QWidget, name: str) -> None:
        """Add a widget as a tab. Reparents it into this group."""
        # Store original geometry so we can restore on detach
        geo = widget.geometry()
        widget.setParent(None)

        idx = self._tab_widget.addTab(widget, name)
        self._tab_info[idx] = {
            "name": name,
            "geometry": (geo.x(), geo.y(), geo.width(), geo.height()),
        }
        self._tab_widget.setCurrentIndex(idx)
        self._update_title()

        # Size the group window to fit if it's the first tab
        if self._tab_widget.count() == 1:
            self.setGeometry(geo)

    def remove_tab(self, index: int) -> tuple[str, QWidget] | None:
        """Remove a tab and return (name, widget). Reparents widget back to standalone."""
        if index < 0 or index >= self._tab_widget.count():
            return None

        widget = self._tab_widget.widget(index)
        info = self._tab_info.pop(index, {})
        name = info.get("name", "")
        orig_geo = info.get("geometry")

        self._tab_widget.removeTab(index)

        # Reindex remaining tab info
        new_info = {}
        for old_idx, old_info in sorted(self._tab_info.items()):
            new_idx = old_idx if old_idx < index else old_idx - 1
            new_info[new_idx] = old_info
        self._tab_info = new_info

        # Reparent back to standalone window and show immediately
        widget.setParent(None)
        widget.setWindowFlags(Qt.WindowType.Window)
        if orig_geo:
            widget.setGeometry(*orig_geo)
        widget.show()
        widget.raise_()

        self._update_title()
        self.tab_detached.emit(name, widget)

        if self._tab_widget.count() == 1:
            # Only one tab left — dissolve the group, detach the last one too
            self.remove_tab(0)
        elif self._tab_widget.count() == 0:
            self.group_empty.emit(self)
            self.close()

        return name, widget

    def tab_count(self) -> int:
        return self._tab_widget.count()

    def get_tab_names(self) -> list[str]:
        return [self._tab_widget.tabText(i) for i in range(self._tab_widget.count())]

    def _update_title(self) -> None:
        geo = self.geometry()
        geo_str = f"[{geo.x()}, {geo.y()}, {geo.width()}x{geo.height()}]"
        count = self._tab_widget.count()
        if count == 0:
            self.setWindowTitle("Tab Group")
        elif count == 1:
            self.setWindowTitle(f"{self._tab_widget.tabText(0)} {geo_str}")
        else:
            current = self._tab_widget.tabText(self._tab_widget.currentIndex())
            self.setWindowTitle(f"{current} (+{count - 1}) {geo_str}")

    def _on_current_changed(self, index: int) -> None:
        self._update_title()

    def moveEvent(self, event) -> None:
        super().moveEvent(event)
        self._update_title()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_title()

    def _on_tab_context_menu(self, pos) -> None:
        """Right-click on tab bar → option to detach."""
        index = self._tab_widget.tabBar().tabAt(pos)
        if index < 0:
            return

        menu = QMenu(self)
        detach_action = QAction(f"Detach '{self._tab_widget.tabText(index)}'", self)
        detach_action.triggered.connect(lambda: self.remove_tab(index))
        menu.addAction(detach_action)
        menu.exec(self._tab_widget.tabBar().mapToGlobal(pos))

    # ─── State persistence ────────────────────────────────────────

    def save_group_state(self) -> dict:
        geo = self.geometry()
        return {
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()},
            "tabs": [self._tab_widget.tabText(i) for i in range(self._tab_widget.count())],
            "active_tab": self._tab_widget.currentIndex(),
        }
