"""
BaseTableWindow: Abstract base class for windows with CopyableTableWidget.
Enforces a consistent pattern for cell value retrieval, coloring, and item creation.
"""

from abc import ABC, ABCMeta, abstractmethod
from contextlib import contextmanager
from typing import Any

from PyQt6.QtWidgets import QWidget, QTableWidgetItem, QPushButton, QStyle
from PyQt6.QtGui import QColor

from config.column_config import ColumnConfig
from widgets.copyable_table_widget import CopyableTableWidget


# Combine QWidget's metaclass with ABCMeta to avoid metaclass conflict
class QWidgetABCMeta(type(QWidget), ABCMeta):
    """Combined metaclass for QWidget and ABC."""
    pass


class BaseTableWindow(QWidget, ABC, metaclass=QWidgetABCMeta):
    """
    Abstract base class for windows that use CopyableTableWidget.
    
    Subclasses MUST implement:
        - create_table_widget(): Create and return the CopyableTableWidget instance
        - get_cell_value(): Get the value for a cell based on column config and data
        - get_cell_color(): Determine the cell color based on value and config
        - create_cell_item(): Create a QTableWidgetItem with proper formatting
    
    Subclasses SHOULD implement:
        - get_table_widget(): Return the table widget (for multi-table windows)
    """
    def __init__(self, window_title_name: str = '', x_pos: int = 100, y_pos: int = 100, width: int = 900, height: int = 600):
        super().__init__()
        self._base_title = window_title_name
        self.setWindowTitle(window_title_name)
        self.setGeometry(x_pos, y_pos, width, height)
    
    def moveEvent(self, event):
        """Update window title with position when window is moved."""
        super().moveEvent(event)
        self._update_title_with_geometry()
    
    def resizeEvent(self, event):
        """Update window title with size when window is resized."""
        super().resizeEvent(event)
        self._update_title_with_geometry()
    
    def _update_title_with_geometry(self):
        """Update window title to show current geometry."""
        geo = self.geometry()
        self.setWindowTitle(f"{self._base_title} [{geo.x()}, {geo.y()}, {geo.width()}x{geo.height()}]")
        
    @abstractmethod
    def create_table_widget(self) -> CopyableTableWidget:
        """
        Create and configure the CopyableTableWidget for this window.
        
        Returns:
            CopyableTableWidget instance configured with columns, field_types, etc.
        """
        pass
    
    @abstractmethod
    def get_cell_value(self, col_config: ColumnConfig, data_obj, **context) -> Any:
        """
        Get the value for a cell based on column configuration and data object.
        
        This method handles:
            - Regular field extraction from data objects
            - Calculated fields (e.g., Basis = Forward - Spot)
            - Special transformations (e.g., multipliers)
        
        Args:
            col_config: ColumnConfig from COLUMN_CONFIG
            data_obj: The data object containing field values
            **context: Additional context (e.g., multiplier, related objects)
        
        Returns:
            The raw or calculated value for the cell
        """
        pass
    
    @abstractmethod
    def get_cell_color(self, col_config: ColumnConfig, value, data_obj, **context) -> QColor | None:
        """
        Determine the background color for a cell.
        
        This method handles:
            - Static colors from column config
            - Conditional colors based on value or data state
        
        Args:
            col_config: ColumnConfig from COLUMN_CONFIG
            value: The cell value (already computed)
            data_obj: The data object for conditional logic
            **context: Additional context for color determination
        
        Returns:
            QColor for background, or None for default
        """
        pass
    
    def create_cell_item(self, value, col_config, color: QColor | None, **context) -> QTableWidgetItem:
        """
        Create a QTableWidgetItem with proper formatting and styling.

        Default implementation:
            - Uses table_widget.create_styled_item() for proper formatting
            - Applies background color if provided

        Override this method if you need:
            - Special handling (empty values, bold text, etc.)
            - Custom item flags or alignment
            - Context-specific styling

        Args:
            value: The cell value
            col_config: Column configuration (ColumnConfig dataclass or tuple for backwards compatibility)
            color: Background color or None
            **context: Additional context (e.g., is_bold, is_atm_strike)

        Returns:
            Configured QTableWidgetItem
        """
        # Support both ColumnConfig dataclass and legacy tuple format
        if hasattr(col_config, 'field_type'):
            field_type = col_config.field_type
            decimals = getattr(col_config, 'decimals', 0) or 0
        else:
            field_type = col_config[1]
            decimals = 0

        # Create styled item using the table widget's formatter
        table = self.get_table_widget()
        item = table.create_styled_item(value, field_type, decimals=decimals)

        # Apply background color if provided
        if color is not None:
            item.setBackground(color)

        return item
    
    def get_table_widget(self) -> CopyableTableWidget:
        """
        Get the primary table widget for this window.
        
        Override this method if your window has multiple tables or
        uses a different attribute name.
        
        Returns:
            The CopyableTableWidget instance
        """
        # Default implementation looks for common attribute names
        for attr in ['table_widget', 'table', 'data_table']:
            if hasattr(self, attr):
                return getattr(self, attr)
        raise NotImplementedError("Override get_table_widget() or use a standard attribute name")

    def create_column_visibility_button(self) -> QPushButton:
        """Create a small button that opens the column visibility dialog.

        Returns a QPushButton that subclasses can place in their toolbar
        layout. Typically right-aligned via addStretch() + addWidget().
        """
        btn = QPushButton()
        btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView))
        btn.setFixedWidth(24)
        btn.setToolTip("Select visible columns (Ctrl+H)")
        btn.clicked.connect(lambda: self.get_table_widget().show_column_visibility_dialog())
        return btn

    @contextmanager
    def batch_table_updates(self):
        """Context manager to batch table updates for performance."""
        table = self.get_table_widget()
        table.setUpdatesEnabled(False)
        try:
            yield
        finally:
            table.setUpdatesEnabled(True)

    # ─── State Persistence ────────────────────────────────────────────

    def save_state(self) -> dict:
        """Return serializable state dict. Override _save_settings for window-specific state."""
        geo = self.geometry()
        state = {
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()},
            "visible": self.isVisible(),
            "settings": self._save_settings(),
        }
        try:
            table = self.get_table_widget()
            state["column_widths"] = table.save_column_widths()
            state["column_order"] = table.save_column_order()
            state["column_visibility"] = {
                i: not table.isColumnHidden(i) for i in range(table.columnCount())
            }
        except (NotImplementedError, AttributeError):
            pass
        return state

    def restore_state(self, state: dict):
        """Restore from state dict. Override _restore_settings for window-specific state."""
        if "geometry" in state:
            g = state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])
        if "column_widths" in state:
            try:
                table = self.get_table_widget()
                table.restore_column_widths(state["column_widths"])
            except (NotImplementedError, AttributeError):
                pass
        if "column_order" in state:
            try:
                table = self.get_table_widget()
                table.restore_column_order(state["column_order"])
            except (NotImplementedError, AttributeError):
                pass
        if "column_visibility" in state:
            try:
                table = self.get_table_widget()
                for col_idx, is_visible in state["column_visibility"].items():
                    table.setColumnHidden(int(col_idx), not is_visible)
            except (NotImplementedError, AttributeError):
                pass
        if "settings" in state:
            self._restore_settings(state["settings"])

    def _save_settings(self) -> dict:
        """Override in subclasses to persist window-specific settings."""
        return {}

    def _restore_settings(self, settings: dict):
        """Override in subclasses to restore window-specific settings."""
        pass

