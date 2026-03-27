"""
Vol Parameters Windows
Displays volatility parameters for all expiries.

Classes:
    - BaseVolParamsWindow: Read-only display of vol parameters (base class)
    - FairVolParamsWindow: Simple alias for BaseVolParamsWindow (read-only fair vol display)
"""

import logging

from PyQt6.QtWidgets import QWidget, QTableWidgetItem, QVBoxLayout
from PyQt6.QtCore import Qt

from widgets.copyable_table_widget import CopyableTableWidget
from config.vol_params_config import FIELD_TYPES, COLUMN_CONFIG
from config.gui_config_manager import get_window_position

_logger = logging.getLogger(__name__)


# =============================================================================
# Base Class - Read-only display
# =============================================================================

class BaseVolParamsWindow(QWidget):
    """Base class for vol parameters windows.
    
    Provides read-only display of volatility parameters for all expiries.
    Uses CopyableTableWidget with shared column config.
    
    Subclasses can override:
        - _setup_expiry_row(): To add editable widgets
        - _setup_ui(): To add status bars, shortcuts, etc.
    """
    
    def __init__(self, title="Vol Parameters", parent=None, window_name="fair_vol_params"):
        """
        Initialize the vol params window.

        Args:
            title: Window title
            parent: Parent widget
            window_name: Key for window layout config (default: "fair_vol_params")
        """
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window)
        self._base_title = title
        x_pos, y_pos, width, height = get_window_position(window_name)
        self.setGeometry(x_pos, y_pos, width, height)
        
        # Store expiry dates (will be populated dynamically)
        self.expiry_dates = []  # List of expiry dates as integers
        
        # Store vol params data per expiry
        self.vol_params_data = {}  # {expiry: VolParamsUI object}
        # NOTE: No throttling here — update_params() is called in a tight loop
        # for ALL expiries from a single VOL_FITTING_UPDATE message. Any per-call
        # throttle would skip all but the first expiry. Throttling happens at the
        # gui.py level via _should_process() instead.
        
        # Row index mapping: {expiry: row_index}
        self.expiry_to_row = {}
        
        # Setup UI
        self._setup_ui()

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
    
    def _setup_ui(self):
        """Setup the main UI layout. Override in subclasses to add extra elements."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        
        # Create table widget using CopyableTableWidget with config
        self.table_widget = CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            field_types=FIELD_TYPES,
            row_size=22
        )
        
        # Make table read-only by default
        self.table_widget.setEditTriggers(CopyableTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.table_widget)
    
    def _get_row_offset(self):
        """Get the row offset for expiry rows. Override if there's a header row (e.g., bulk row)."""
        return 0
    
    def _setup_expiry_row(self, row, expiry):
        """
        Setup a row for a specific expiry.
        
        Base implementation creates read-only text items.
        Override in subclasses for editable widgets.
        
        Args:
            row: Row index in the table
            expiry: Expiry date (integer)
        """
        # Setup each column as read-only text using named access
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            color = col_config.color

            # Special handling for Expiry column
            if col_name == "Expiry":
                item = QTableWidgetItem(str(expiry))
            else:
                item = QTableWidgetItem("")

            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if color:
                item.setBackground(color)
            self.table_widget.setItem(row, col_idx, item)
    
    def update_expiries(self, expiry_list):
        """
        Update the table with a new list of expiries.
        
        Args:
            expiry_list: List of expiry dates (integers)
        """
        expiry_list = sorted(expiry_list)
        
        if expiry_list == self.expiry_dates:
            return
        
        self.expiry_dates = expiry_list
        self.expiry_to_row.clear()
        
        row_offset = self._get_row_offset()
        
        # Set row count
        self.table_widget.setRowCount(row_offset + len(self.expiry_dates))
        
        # Setup expiry rows
        for idx, expiry in enumerate(self.expiry_dates):
            row = row_offset + idx
            self.expiry_to_row[expiry] = row
            self._setup_expiry_row(row, expiry)
    
    def update_params(self, expiry: int, vol_params, *, error_fit: float | None = None):
        """
        Update the parameters for a specific expiry.

        Args:
            expiry: Expiry date (integer)
            vol_params: VolParamsUI object with mVolRef, mSlope, etc.
            error_fit: Vol fitting error value (from VolFittingExpiryUI.mErrorFit)
        """
        # Store the params
        self.vol_params_data[expiry] = vol_params
        if error_fit is not None:
            if not hasattr(self, '_error_fit_data'):
                self._error_fit_data: dict[int, float] = {}
            self._error_fit_data[expiry] = error_fit

        # Add expiry if not present
        if expiry not in self.expiry_dates:
            self.update_expiries(list(self.vol_params_data.keys()))

        # Get row index for this expiry
        row_idx = self.expiry_to_row.get(expiry)
        if row_idx is None:
            return

        # Update the cell values for this expiry
        self._update_row_values(row_idx, vol_params)
    
    def _update_row_values(self, row_idx, vol_params):
        """
        Update cell values for a row.
        
        Base implementation updates text items.
        Override in subclasses for spinbox updates.
        
        Args:
            row_idx: Row index in the table
            vol_params: VolParamsUI object
        """
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            field_type = col_config.field_type
            field_name = col_config.field_name

            # Skip Expiry column - it's set during row setup
            if col_name == "Expiry":
                continue

            if col_name == "Err":
                item = self.table_widget.item(row_idx, col_idx)
                if item and hasattr(self, '_error_fit_data'):
                    expiry = self.expiry_dates[row_idx - self._get_row_offset()]
                    error_val = self._error_fit_data.get(expiry)
                    if error_val is not None:
                        decimals = col_config.decimals or 5
                        item.setText(f"{error_val:.{decimals}f}")
            elif field_name:
                try:
                    value = getattr(vol_params, field_name)
                    item = self.table_widget.item(row_idx, col_idx)
                    if item:
                        decimals = col_config.decimals or 0
                        item.setText(f"{value:.{decimals}f}")
                except (AttributeError, KeyError):
                    pass

    # ─── State Persistence ────────────────────────────────────────────

    def save_state(self) -> dict:
        geo = self.geometry()
        state = {
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()},
            "visible": self.isVisible(),
            "settings": self._save_settings(),
        }
        if hasattr(self, 'table_widget'):
            state["column_widths"] = self.table_widget.save_column_widths()
            state["column_order"] = self.table_widget.save_column_order()
        return state

    def restore_state(self, state: dict):
        if "geometry" in state:
            g = state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])
        if "column_widths" in state and hasattr(self, 'table_widget'):
            self.table_widget.restore_column_widths(state["column_widths"])
        if "column_order" in state and hasattr(self, 'table_widget'):
            self.table_widget.restore_column_order(state["column_order"])
        if "settings" in state:
            self._restore_settings(state["settings"])

    def _save_settings(self) -> dict:
        return {}

    def _restore_settings(self, settings: dict):
        pass


# =============================================================================
# Fair Vol Window - Read-only (simple subclass of base)
# =============================================================================

class FairVolParamsWindow(BaseVolParamsWindow):
    """Read-only window displaying fair volatility parameters.

    Shows the final vol parameters after vol retreat.
    No editing capabilities - just displays values.
    """

    def __init__(self, title="Fair Vol Parameters"):
        super().__init__(title=title, window_name="fair_vol_params")


# Backwards compatibility alias
VolParamsWindow = FairVolParamsWindow
