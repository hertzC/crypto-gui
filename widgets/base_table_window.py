"""
BaseTableWindow: Abstract base class for windows with CopyableTableWidget.
Enforces a consistent pattern for cell value retrieval, coloring, and item creation.
"""

from abc import ABC, ABCMeta, abstractmethod
from PyQt6.QtWidgets import QWidget, QTableWidgetItem
from PyQt6.QtGui import QColor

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
    def get_cell_value(self, col_config: tuple, data_obj, **context) -> any:
        """
        Get the value for a cell based on column configuration and data object.
        
        This method handles:
            - Regular field extraction from data objects
            - Calculated fields (e.g., Basis = Forward - Spot)
            - Special transformations (e.g., multipliers)
        
        Args:
            col_config: Column configuration tuple from COLUMN_CONFIG
            data_obj: The data object containing field values
            **context: Additional context (e.g., multiplier, related objects)
        
        Returns:
            The raw or calculated value for the cell
        """
        pass
    
    @abstractmethod
    def get_cell_color(self, col_config: tuple, value, data_obj, **context) -> QColor | None:
        """
        Determine the background color for a cell.
        
        This method handles:
            - Static colors from column config
            - Conditional colors based on value or data state
        
        Args:
            col_config: Column configuration tuple from COLUMN_CONFIG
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
            # ColumnConfig dataclass
            field_type = col_config.field_type
        else:
            # Legacy tuple format (index 1 is field_type)
            field_type = col_config[1]

        # Create styled item using the table widget's formatter
        table = self.get_table_widget()
        item = table.create_styled_item(value, field_type)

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
    
    # def populate_row(self, row_idx: int, data_obj, column_config: list, **context):
    #     """
    #     Populate a table row using the standard pattern.
        
    #     This is a convenience method that uses get_cell_value, get_cell_color,
    #     and create_cell_item in sequence.
        
    #     Args:
    #         row_idx: Row index in the table
    #         data_obj: Data object for this row
    #         column_config: List of column configuration tuples
    #         **context: Additional context passed to all methods
    #     """
    #     table = self.get_table_widget()
        
    #     for col_idx, col_config in enumerate(column_config):
    #         # Get value
    #         value = self.get_cell_value(col_config, data_obj, **context)
    #         if value is None:
    #             continue
            
    #         # Get color
    #         color = self.get_cell_color(col_config, value, data_obj, **context)
            
    #         # Create and set item
    #         item = self.create_cell_item(value, col_config, color, **context)
    #         table.setItem(row_idx, col_idx, item)
