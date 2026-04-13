"""Clipboard mixin for CopyableTableWidget.

Provides copy/paste of selected cells in tab-delimited format.
"""

from PyQt6.QtWidgets import QApplication, QPushButton


class ClipboardMixin:
    """Mixin providing copy_selection and paste_selection.

    Expects the host class to be a QTableWidget subclass with
    selectedRanges(), item(), cellWidget(), rowCount(), columnCount().
    """

    def copy_selection(self) -> None:
        """Copy selected cells to clipboard in tab-delimited format."""
        selection = self.selectedRanges()
        if not selection:
            return

        selected_range = selection[0]
        rows = range(selected_range.topRow(), selected_range.bottomRow() + 1)
        cols = range(selected_range.leftColumn(), selected_range.rightColumn() + 1)

        copied_data: list[str] = []
        for row in rows:
            row_data: list[str] = []
            for col in cols:
                item = self.item(row, col)
                if item:
                    row_data.append(item.text().replace(",", ""))
                else:
                    widget = self.cellWidget(row, col)
                    if widget and isinstance(widget, QPushButton):
                        row_data.append(widget.text())
                    else:
                        row_data.append("")
            copied_data.append("\t".join(row_data))

        QApplication.clipboard().setText("\n".join(copied_data))

    def paste_selection(self) -> None:
        """Paste clipboard data into selected cells (display only)."""
        clipboard_text = QApplication.clipboard().text()
        if not clipboard_text:
            return

        selection = self.selectedRanges()
        if not selection:
            return

        start_row = selection[0].topRow()
        start_col = selection[0].leftColumn()

        for row_idx, row_text in enumerate(clipboard_text.split("\n")):
            if not row_text:
                continue
            for col_idx, cell_text in enumerate(row_text.split("\t")):
                target_row = start_row + row_idx
                target_col = start_col + col_idx
                if target_row >= self.rowCount():
                    break
                if target_col >= self.columnCount():
                    continue
                item = self.item(target_row, target_col)
                if item:
                    item.setText(cell_text)
