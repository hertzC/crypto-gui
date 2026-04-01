from PyQt6.QtWidgets import (QComboBox, QListWidget, QListWidgetItem,
                             QVBoxLayout, QWidget, QPushButton, QLabel)
from PyQt6.QtCore import Qt, QEvent, QObject, pyqtSignal


class MultiSelectComboBox(QComboBox):
    """Multi-select dropdown that actually works"""

    popupAboutToBeShown = pyqtSignal()

    def __init__(self, parent: QWidget | None = None, single_select_mode: bool = False):
        self.single_select_mode = single_select_mode
        super().__init__(parent)

        # Setup
        self.setEditable(True)
        self.lineEdit().setReadOnly(True)

        # Use QListWidget
        self.list_view = QListWidget()
        self.setView(self.list_view)
        self.setModel(self.list_view.model())

        # Track if we should keep popup open
        self.skip_next_hide = False

        # Install event filter on the view
        self.view().viewport().installEventFilter(self)
        self.lineEdit().installEventFilter(self)

    def addItem(self, text: str) -> None:
        """Add checkable item"""
        item = QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Unchecked)
        self.list_view.addItem(item)

    def addItems(self, texts: list[str]) -> None:
        """Add multiple items"""
        for text in texts:
            self.addItem(text)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        """Handle clicks on items"""
        if obj == self.view().viewport():
            if event.type() == QEvent.Type.MouseButtonRelease:
                index = self.view().indexAt(event.pos())
                if index.isValid():
                    item = self.list_view.item(index.row())

                    if self.single_select_mode:
                        for i in range(self.list_view.count()):
                            other_item = self.list_view.item(i)
                            if other_item != item:
                                other_item.setCheckState(Qt.CheckState.Unchecked)

                        # Always check the clicked item (cannot uncheck)
                        item.setCheckState(Qt.CheckState.Checked)
                    else:
                        if item.checkState() == Qt.CheckState.Checked:
                            item.setCheckState(Qt.CheckState.Unchecked)
                        else:
                            item.setCheckState(Qt.CheckState.Checked)

                    self.skip_next_hide = True
                    return True

        elif obj == self.lineEdit():
            if event.type() in (QEvent.Type.KeyPress, QEvent.Type.Wheel):
                return True

        return super().eventFilter(obj, event)

    def set_text(self, text: str) -> None:
        """Set default display text"""
        self.lineEdit().setText(text)

    def hidePopup(self) -> None:
        """Prevent hiding after item click, but allow normal closing"""
        if self.skip_next_hide:
            self.skip_next_hide = False
        else:
            super().hidePopup()

    def getCheckedItems(self) -> list[str]:
        """Get list of checked items"""
        return [
            self.list_view.item(i).text()
            for i in range(self.list_view.count())
            if self.list_view.item(i).checkState() == Qt.CheckState.Checked
        ]

    def get_all_items(self) -> list[str]:
        """Get list of all items"""
        return [
            self.list_view.item(i).text()
            for i in range(self.list_view.count())
        ]
