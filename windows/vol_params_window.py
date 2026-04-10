"""
Vol Parameters Windows
Displays volatility parameters for all expiries.

Classes:
    - BaseVolParamsWindow: Read-only display of vol parameters (base class)
    - FairVolParamsWindow: Simple alias for BaseVolParamsWindow (read-only fair vol display)
"""

import logging
from typing import Any

from PyQt6.QtWidgets import QTableWidgetItem, QVBoxLayout
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from config.vol_params_config import FIELD_TYPES, COLUMN_CONFIG
from config.column_config import ColumnConfig
from config.gui_config_manager import get_window_position

_logger = logging.getLogger(__name__)


# =============================================================================
# Base Class - Read-only display
# =============================================================================

class BaseVolParamsWindow(BaseTableWindow):
    """Base class for vol parameters windows.

    Provides read-only display of volatility parameters for all expiries.
    Uses CopyableTableWidget with shared column config.

    Subclasses can override:
        - _setup_expiry_row(): To add editable widgets
        - _setup_ui(): To add status bars, shortcuts, etc.
    """

    def __init__(self, title: str = "Vol Parameters", parent=None, window_name: str = "fair_vol_params"):
        x_pos, y_pos, width, height = get_window_position(window_name)
        super().__init__(window_title_name=title, x_pos=x_pos, y_pos=y_pos, width=width, height=height)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.Window)

        self.expiry_dates: list[int] = []
        self.vol_params_data: dict[int, Any] = {}
        self.expiry_to_row: dict[int, int] = {}
        self._error_fit_data: dict[int, float] = {}
        self._fit_quality_data: dict[int, int] = {}
        self._fit_untradeable_data: dict[int, int] = {}  # UntradeableReason enum value

        self._setup_ui()
    
    # ─── BaseTableWindow abstract method implementations ─────────────

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(column_config=COLUMN_CONFIG, field_types=FIELD_TYPES, row_size=22)

    def get_cell_value(self, col_config: ColumnConfig, data_obj, **context) -> Any:
        return None  # Vol params updates cells directly, not via this method

    def get_cell_color(self, col_config: ColumnConfig, value, data_obj, **context) -> QColor | None:
        return col_config.color

    # ─── UI Setup ─────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        """Setup the main UI layout. Override in subclasses to add extra elements."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        self.table_widget = self.create_table_widget()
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
    
    def update_params(self, expiry: int, vol_params, *, error_fit: float | None = None,
                       fit_quality: int | None = None, fit_untradeable: int | None = None):
        """
        Update the parameters for a specific expiry.

        Args:
            expiry: Expiry date (integer)
            vol_params: VolParamsUI object with mVolRef, mSlope, etc.
            error_fit: Vol fitting error value (from VolFittingExpiryUI.mErrorFit)
            fit_quality: 0=GOOD, 1=ACCEPTABLE, 2=POOR, 3=BAD
            fit_untradeable: 0=TRADEABLE, 1=TTE, 2=LOW_STRIKES, 3=DTE, 4=ARB, 5=WARMUP, 6=BAD_FIT
        """
        # Store the params
        self.vol_params_data[expiry] = vol_params
        if error_fit is not None:
            self._error_fit_data[expiry] = error_fit
        if fit_quality is not None:
            self._fit_quality_data[expiry] = fit_quality
        if fit_untradeable is not None:
            self._fit_untradeable_data[expiry] = fit_untradeable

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
            elif col_name == "FitQ":
                item = self.table_widget.item(row_idx, col_idx)
                if item:
                    expiry = self.expiry_dates[row_idx - self._get_row_offset()]
                    quality = self._fit_quality_data.get(expiry)
                    untradeable = self._fit_untradeable_data.get(expiry, 0)
                    # UntradeableReason: 0=TRADEABLE, 1=TTE, 2=LOW_STRIKES,
                    # 3=DTE, 4=ARB, 5=WARMUP, 6=BAD_FIT
                    _UNTRADEABLE_LABELS = {
                        1: "TTE",
                        2: "LOW STK",
                        3: "DTE LOW",
                        4: "ARB",
                        5: "WARMUP",
                        6: "BAD FIT",
                    }
                    if untradeable > 0:
                        label = _UNTRADEABLE_LABELS.get(untradeable, "UNFIT")
                        item.setText(label)
                        item.setForeground(QColor(200, 60, 60))
                    elif quality == 0:
                        item.setText("GOOD")
                        item.setForeground(QColor(0, 180, 0))
                    elif quality == 1:
                        item.setText("OK")
                        item.setForeground(QColor(255, 165, 0))
                    elif quality == 2:
                        item.setText("POOR")
                        item.setForeground(QColor(255, 120, 0))
                    elif quality == 3:
                        item.setText("BAD")
                        item.setForeground(QColor(200, 60, 60))
                    else:
                        item.setText("--")
            elif field_name:
                try:
                    value = getattr(vol_params, field_name)
                    item = self.table_widget.item(row_idx, col_idx)
                    if item:
                        decimals = col_config.decimals or 0
                        item.setText(f"{value:.{decimals}f}")
                except (AttributeError, KeyError):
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
