"""
CopyableTableWidget: QTableWidget subclass with copy/paste functionality and formatting
"""

from typing import Any

from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QDialog
from PyQt6.QtGui import QKeySequence, QShortcut, QFont, QBrush
from PyQt6.QtCore import Qt, QPoint

from widgets.field_types import ValueType, FontStyle, TextColor, DEFAULT_FIELD_TYPES
from widgets.column_visibility_dialog import ColumnVisibilityDialog
from widgets.table_clipboard import ClipboardMixin
from config.fonts import FONT_FAMILY, FONT_FAMILY_HEADER, FONT_SIZE_TABLE_DEFAULT, HEADER_SIZE_DEFAULT, HINTING


class CopyableTableWidget(ClipboardMixin, QTableWidget):
    """
    QTableWidget with built-in copy/paste functionality using Ctrl+C and Ctrl+V.
    Supports automatic column width, tooltip configuration, and cell value formatting.
    """
    
    def __init__(self, column_config: list, parent=None, row_size=20, font_type: str = FONT_FAMILY, font_size: int = FONT_SIZE_TABLE_DEFAULT, header_font_size: int = HEADER_SIZE_DEFAULT,
                 background_color: str = "#181825", field_types: dict|None = None, usd_price_decimals: int|None = None):
        """
        Args:
            columns: List of column names
            parent: Parent widget
            row_size: Default row height
            font_type: Font for the table
            background_color: Background color
            column_config: Optional column configuration list (name, field_type, ..., tooltip)
            field_types: Optional dict mapping field_type -> (value_type, style, text_color).
                         Merged with DEFAULT_FIELD_TYPES (window-specific types override defaults).
            usd_price_decimals: Optional decimal places for prices in USD mode.
        """
        super().__init__(parent)
        self._background_color = background_color
        # Support both ColumnConfig dataclass and legacy tuple format
        columns = [col.name if hasattr(col, 'name') else col[0] for col in column_config]
        
        # Price display mode: True = USD, False = BTC (uses field_type decimals)
        self.is_usd_mode = True
        self.usd_price_decimals = usd_price_decimals
        
        # Merge default field types with window-specific ones
        self.field_types = {**DEFAULT_FIELD_TYPES, **(field_types or {})}
        
        # Setup copy/paste shortcuts
        copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self)
        copy_shortcut.activated.connect(self.copy_selection)
        paste_shortcut = QShortcut(QKeySequence.StandardKey.Paste, self)
        paste_shortcut.activated.connect(self.paste_selection)
        
        # Column visibility dialog shortcut (Ctrl+H)
        column_visibility_shortcut = QShortcut(QKeySequence("Ctrl+H"), self)
        column_visibility_shortcut.activated.connect(self.show_column_visibility_dialog)

        # set the horizontal columns
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)
        self.horizontalHeader().setSectionsMovable(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        # Right-click context menu on the header for column visibility
        self.horizontalHeader().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.horizontalHeader().customContextMenuRequested.connect(self._on_header_context_menu)

        # set the vertical rows
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(row_size)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)

        # Use per-widget stylesheet for fonts — this overrides app-level stylesheet
        # (app.setStyleSheet causes Qt to ignore widget.setFont() calls)
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {background_color};
                font-family: "{font_type}";
                font-size: {font_size}pt;
            }}
            QHeaderView::section {{
                font-family: "{FONT_FAMILY_HEADER}";
                font-size: {header_font_size if header_font_size is not None else HEADER_SIZE_DEFAULT}pt;
            }}
        """)

        # Enable multi-cell selection (keyboard Shift+Arrow for range)
        self.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectItems)
        self.setAlternatingRowColors(True)

        # Reduce repaint overhead — only repaint changed cells, not the entire viewport
        self.viewport().setAutoFillBackground(False)
        self.setAutoScroll(False)

        # Stash the column config so subclasses can look up per-column
        # field_type / decimals when re-formatting cells (e.g. after a
        # batch edit). Stored as the original list — order matches column
        # index, so column_config[col_idx] is the descriptor for that col.
        self.column_config = column_config or []

        # Window key for persisting column overrides to gui_config.json.
        # Set by the host window after construction; if None, style edits
        # still apply live but are not persisted.
        self.window_key: str | None = None

        # Snapshot of default widths/decimals from COLUMN_CONFIG (used
        # when Reset to Default is clicked in the style popover).
        self._column_defaults: dict[int, tuple[int, int]] = {}
        for i, col in enumerate(self.column_config):
            if hasattr(col, 'width'):
                w = col.width or 70
                d = getattr(col, 'decimals', 0) or 0
                self._column_defaults[i] = (w, d)

        # Configure column widths and tooltips if configuration is provided
        if column_config:
            self._configure_columns(column_config)
    
    def get_field_type_info(self, field_type: str) -> tuple[ValueType, FontStyle, Any]:
        """Get (value_type, style, text_color) for a field type.

        Returns:
            Tuple of (value_type, style, text_color)
            text_color can be None, a TextColor enum, Qt.GlobalColor, or QColor
        """
        return self.field_types.get(field_type, (ValueType.FLOAT, FontStyle.NONE, None))

    def set_price_mode(self, is_usd: bool) -> None:
        """Set price display mode: True = USD (1 d.p.), False = BTC (field_type decimals)."""
        self.is_usd_mode = is_usd

    def format_cell_value(self, value: Any, field_type: str, decimals: int = 0, force_native_decimals: bool = False) -> str:
        """
        Format a cell value based on the field type configuration.

        Args:
            value: The value to format
            field_type: Key into field_types dict
            decimals: Decimal places for numeric formatting
            force_native_decimals: If True, ignore the USD-mode decimals
                override and use the caller-supplied ``decimals`` verbatim.
                Used for rows (e.g. futures) that do not participate in the
                USD/BTC price mode toggle.

        Returns:
            Formatted string representation of the value
        """
        value_type, style, text_color = self.get_field_type_info(field_type)

        # For price types in USD mode, use configured decimal places —
        # unless the caller has opted out (e.g. future rows, which are
        # always displayed in their native absolute USD price).
        if (not force_native_decimals
                and self.is_usd_mode
                and self.usd_price_decimals is not None
                and field_type in ('price', 'price_empty', 'bid_price', 'ask_price', 'adjustment')):
            decimals = self.usd_price_decimals

        # Check for empty zero
        if (style & FontStyle.EMPTY_ZERO) and value == 0:
            return ""

        if value_type == ValueType.STRING:
            return str(value)
        elif value_type == ValueType.PERCENTAGE:
            return f"{value * 100:.{decimals}f}%"
        elif value_type == ValueType.FLOAT_EMPTY:
            return f"{value:,.{decimals}f}" if value != 0 else ""
        else:
            if style & FontStyle.THOUSANDS:
                return f"{value:,.{decimals}f}"
            else:
                return f"{value:.{decimals}f}"

    def _apply_style(self, item: QTableWidgetItem, value: Any, field_type: str, reset: bool = False) -> None:
        """Apply font and foreground color styling to a table item."""
        value_type, style, text_color = self.get_field_type_info(field_type)

        font = item.font()
        font.setBold(bool(style & FontStyle.BOLD))
        font.setItalic(bool(style & FontStyle.ITALIC))
        item.setFont(font)

        if (style & FontStyle.RED_NEGATIVE) and isinstance(value, (int, float)) and value < 0:
            item.setForeground(Qt.GlobalColor.red)
        elif text_color is not None:
            if isinstance(text_color, TextColor):
                if text_color.value is not None:
                    item.setForeground(text_color.value)
                elif reset:
                    item.setForeground(QBrush())
            else:
                item.setForeground(text_color)
        elif reset:
            item.setForeground(QBrush())

    def create_styled_item(self, value: Any, field_type: str, decimals: int = 0, force_native_decimals: bool = False) -> QTableWidgetItem:
        """Create a QTableWidgetItem with proper formatting and styling based on field type."""
        item = QTableWidgetItem(self.format_cell_value(
            value, field_type, decimals=decimals, force_native_decimals=force_native_decimals))
        self._apply_style(item, value, field_type)
        return item

    def update_styled_item(self, item: QTableWidgetItem, value: Any, field_type: str, decimals: int = 0, force_native_decimals: bool = False) -> None:
        """Update an existing QTableWidgetItem with formatted text and styles."""
        item.setText(self.format_cell_value(
            value, field_type, decimals=decimals, force_native_decimals=force_native_decimals))
        self._apply_style(item, value, field_type, reset=True)
    
    def _configure_columns(self, column_config: list) -> None:
        """Set column widths and tooltips based on configuration."""
        for i, col_config in enumerate(column_config):
            # Support both ColumnConfig dataclass and legacy tuple format
            if hasattr(col_config, 'field_type'):
                field_type = col_config.field_type
                tooltip = col_config.tooltip if hasattr(col_config, 'tooltip') else ""
                # Prefer per-column width, fall back to field_type default
                col_width = getattr(col_config, 'width', None)
            else:
                field_type = col_config[1]
                tooltip = col_config[-1] if len(col_config) > 2 and isinstance(col_config[-1], str) else ""
                col_width = None

            if col_width is None:
                col_width = 70  # Default fallback
            self.setColumnWidth(i, col_width)

            # Allow edge columns to shrink below Qt's default minimum
            # section size (~20px). Header text is kept for save/restore.
            if field_type == "edge":
                self.horizontalHeader().setMinimumSectionSize(1)

            # Set tooltip for the header item
            if tooltip and not tooltip.startswith("m"):  # Skip if it looks like a field name
                header_item = self.horizontalHeaderItem(i)
                if header_item is None:
                    header_item = QTableWidgetItem(col_config[0] if not hasattr(col_config, 'name') else col_config.name)
                    self.setHorizontalHeaderItem(i, header_item)
                header_item.setToolTip(tooltip)
    
    def apply_fonts(self, font_family: str, font_size: int,
                    header_font_family: str, header_font_size: int) -> None:
        """Re-apply table and header fonts (for hot-reload)."""
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {self._background_color};
                font-family: "{font_family}";
                font-size: {font_size}pt;
            }}
            QHeaderView::section {{
                font-family: "{header_font_family}";
                font-size: {header_font_size}pt;
            }}
        """)

    def apply_column_widths(self, column_config: list) -> None:
        """Re-apply column widths from a (possibly updated) column config list."""
        for i, col_config in enumerate(column_config):
            if i >= self.columnCount():
                break
            col_width = getattr(col_config, 'width', None) if hasattr(col_config, 'width') else None
            if col_width is not None:
                self.setColumnWidth(i, col_width)

    def save_column_widths_by_name(self) -> dict[str, int]:
        """Return {column_name: width} for visible columns only.

        Hidden columns report width 0, which would persist and override
        the default width when the column is later made visible — causing
        it to appear as an invisible zero-width sliver that no amount of
        F1/F3/Ctrl+H can fix. Skip them entirely so the default from
        COLUMN_CONFIG is used when they're re-shown.
        """
        result = {}
        for i in range(self.columnCount()):
            if self.isColumnHidden(i):
                continue
            header = self.horizontalHeaderItem(i)
            if header:
                name = header.text()
                # For duplicate names (e.g. call/put), first occurrence wins
                if name not in result:
                    result[name] = self.columnWidth(i)
        return result

    def save_column_widths(self) -> dict:
        """Return {col_index: width} for all columns."""
        return {i: self.columnWidth(i) for i in range(self.columnCount())}

    def restore_column_widths(self, widths: dict):
        """Restore column widths from saved state."""
        for col_str, width in widths.items():
            col_idx = int(col_str)
            if 0 <= col_idx < self.columnCount():
                self.setColumnWidth(col_idx, width)

    def save_column_order(self) -> list[int]:
        """Return visual column order as list of logical indices."""
        header = self.horizontalHeader()
        return [header.logicalIndex(visual) for visual in range(header.count())]

    def restore_column_order(self, order: list[int]):
        """Restore column order from saved list of logical indices."""
        header = self.horizontalHeader()
        if len(order) != header.count():
            return
        for visual_target, logical_idx in enumerate(order):
            current_visual = header.visualIndex(logical_idx)
            if current_visual != visual_target:
                header.moveSection(current_visual, visual_target)

    def _on_header_context_menu(self, pos: QPoint) -> None:
        """Right-click on the column header → column visibility + style menu."""
        from PyQt6.QtWidgets import QMenu
        from PyQt6.QtGui import QAction
        menu = QMenu(self)

        # Which column was right-clicked? Used for "Edit Style..." entry.
        header = self.horizontalHeader()
        logical_col = header.logicalIndexAt(pos)

        if logical_col >= 0:
            style_action = QAction("Edit Style...", menu)
            style_action.triggered.connect(lambda: self._open_style_popover(logical_col, pos))
            menu.addAction(style_action)
            menu.addSeparator()

        # "Select Columns..." opens the full dialog
        select_action = QAction("Select Columns...", menu)
        select_action.triggered.connect(self.show_column_visibility_dialog)
        menu.addAction(select_action)

        # Let subclasses add preset entries (e.g. F1/F2/F3)
        self._add_preset_menu_items(menu)

        menu.exec(self.horizontalHeader().mapToGlobal(pos))

    def _open_style_popover(self, col_idx: int, pos: QPoint) -> None:
        """Open the column style popover anchored below the header cell."""
        from widgets.column_style_popover import ColumnStylePopover

        header_item = self.horizontalHeaderItem(col_idx)
        col_name = (header_item.text() if header_item and header_item.text()
                    else (self.column_config[col_idx].name
                          if col_idx < len(self.column_config) else f"Column {col_idx}"))
        current_width = self.columnWidth(col_idx)
        current_decimals = 0
        if col_idx < len(self.column_config):
            current_decimals = getattr(self.column_config[col_idx], "decimals", 0) or 0

        popover = ColumnStylePopover(col_idx, col_name, current_width, current_decimals, self)
        popover.style_changed.connect(self._on_column_style_changed)
        popover.reset_requested.connect(self._on_column_style_reset)

        # Anchor below the header cell
        header = self.horizontalHeader()
        global_pos = header.mapToGlobal(pos)
        popover.move(global_pos)
        popover.show()

    def _on_column_style_changed(self, col_idx: int, field: str, value: int) -> None:
        """Apply a style change from the popover and persist to gui_config.json."""
        if field == "width":
            self.setColumnWidth(col_idx, value)
        elif field == "decimals":
            if col_idx < len(self.column_config):
                from dataclasses import replace
                try:
                    self.column_config[col_idx] = replace(self.column_config[col_idx], decimals=value)
                except Exception:
                    pass  # legacy tuple config
            self._reformat_column_decimals(col_idx, value)
        self._persist_column_override(col_idx, field, value)

    def _on_column_style_reset(self, col_idx: int) -> None:
        """Reset a column's width and decimals to their COLUMN_CONFIG defaults."""
        if col_idx not in self._column_defaults:
            return
        default_width, default_decimals = self._column_defaults[col_idx]
        self.setColumnWidth(col_idx, default_width)
        if col_idx < len(self.column_config):
            from dataclasses import replace
            try:
                self.column_config[col_idx] = replace(self.column_config[col_idx], decimals=default_decimals)
            except Exception:
                pass
        self._reformat_column_decimals(col_idx, default_decimals)
        # Remove persisted overrides for this column
        if self.window_key is not None:
            from config.gui_config_manager import get_manager
            data = get_manager().data
            col_map = data.get("columns", {}).get(self.window_key, {})
            col_name = self._col_name_for_persist(col_idx)
            if col_name and col_name in col_map:
                col_map.pop(col_name, None)

    def _reformat_column_decimals(self, col_idx: int, decimals: int) -> None:
        """Re-render text in every cell of col_idx with the new decimal count.

        Only applies to numeric text cells — empty or non-numeric cells are
        skipped. Raw value is recovered by parsing the current text.
        """
        if col_idx >= len(self.column_config):
            return
        field_type = getattr(self.column_config[col_idx], "field_type", None)
        if field_type is None:
            return
        for row in range(self.rowCount()):
            item = self.item(row, col_idx)
            if not item:
                continue
            text = item.text()
            if not text or text in ("--", "ERR"):
                continue
            try:
                raw = float(text.replace(",", "").rstrip("%"))
            except (ValueError, AttributeError):
                continue
            item.setText(self.format_cell_value(raw, field_type, decimals=decimals))

    def _col_name_for_persist(self, col_idx: int) -> str | None:
        if col_idx < len(self.column_config):
            return getattr(self.column_config[col_idx], "name", None)
        header = self.horizontalHeaderItem(col_idx)
        return header.text() if header else None

    def _persist_column_override(self, col_idx: int, field: str, value: int) -> None:
        """Persist width/decimals override to gui_config.json under window_key."""
        if self.window_key is None:
            return
        col_name = self._col_name_for_persist(col_idx)
        if not col_name:
            return
        from config.gui_config_manager import get_manager
        mgr = get_manager()
        data = mgr.data
        if "columns" not in data:
            data["columns"] = {}
        cols = data["columns"].setdefault(self.window_key, {})
        entry = cols.setdefault(col_name, {})
        entry[field] = value
        mgr.save()

    def _add_preset_menu_items(self, menu) -> None:
        """Override in subclasses to add column preset actions to the
        header right-click menu. Default: no presets."""
        pass

    def show_column_visibility_dialog(self) -> None:
        """
        Show dialog to select which columns to display.
        Triggered by Ctrl+H hotkey.
        """
        # Build column data: (index, name, is_visible)
        column_data = []
        for col_idx in range(self.columnCount()):
            header_item = self.horizontalHeaderItem(col_idx)
            col_name = header_item.text() if header_item else f"Column {col_idx}"
            is_visible = not self.isColumnHidden(col_idx)
            column_data.append((col_idx, col_name, is_visible))
        
        # Show dialog
        dialog = ColumnVisibilityDialog(column_data, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Apply selected states
            for col_idx, is_visible in dialog.get_selected_states().items():
                self.setColumnHidden(col_idx, not is_visible)
