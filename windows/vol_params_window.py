"""
Vol Parameters Windows
Displays volatility parameters for all expiries.

Classes:
    - BaseVolParamsWindow: Read-only display of vol parameters (base class)
    - FairVolParamsWindow: Simple alias for BaseVolParamsWindow (read-only fair vol display)
"""

import logging
from datetime import datetime, timezone
from typing import Any

from PyQt6.QtWidgets import QTableWidgetItem, QVBoxLayout, QWidget, QHBoxLayout, QCheckBox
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
        self._fit_status_data: dict[int, int] = {}
        self._last_fit_ns_data: dict[int, int] = {}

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
                       fit_status: int | None = None, last_fit_ns: int | None = None):
        """
        Update the parameters for a specific expiry.

        Args:
            expiry: Expiry date (integer)
            vol_params: VolParamsUI object with mVolRef, mSlope, etc.
            error_fit: Vol fitting error value (from VolFittingExpiryUI.mErrorFit)
            fit_status: FitStatus enum value (0=GOOD..8=WARMUP)
            last_fit_ns: Epoch nanoseconds of last completed fit
        """
        # Store the params
        self.vol_params_data[expiry] = vol_params
        if error_fit is not None:
            self._error_fit_data[expiry] = error_fit
        if fit_status is not None:
            self._fit_status_data[expiry] = fit_status
        if last_fit_ns is not None:
            self._last_fit_ns_data[expiry] = last_fit_ns

        # Add expiry if not present
        if expiry not in self.expiry_dates:
            self.update_expiries(list(self.vol_params_data.keys()))

        # Get row index for this expiry
        row_idx = self.expiry_to_row.get(expiry)
        if row_idx is None:
            return

        # Update the cell values for this expiry
        self._update_row_values(row_idx, vol_params)
    
    # FitStatus enum labels and colors (indexed by value)
    _FIT_STATUS_LABELS = ["GOOD", "OK", "POOR", "BAD FIT", "TTE", "LOW STK", "DTE LOW", "ARB", "WARMUP"]
    _FIT_STATUS_COLORS = [
        QColor(0, 180, 0),      # GOOD - green
        QColor(200, 200, 0),    # ACCEPTABLE - yellow
        QColor(220, 140, 0),    # POOR - orange
        QColor(220, 40, 40),    # BAD_FIT - red
        QColor(220, 40, 40),    # TTE_EXPIRED - red
        QColor(220, 40, 40),    # LOW_STRIKES - red
        QColor(220, 40, 40),    # DTE_TOO_LOW - red
        QColor(220, 40, 40),    # ARB_DETECTED - red
        QColor(200, 200, 0),    # WARMUP - yellow
    ]

    def _update_row_values(self, row_idx, vol_params):
        """
        Update cell values for a row.

        Base implementation updates text items.
        Override in subclasses for spinbox updates.

        Args:
            row_idx: Row index in the table
            vol_params: VolParamsUI object
        """
        expiry = self.expiry_dates[row_idx - self._get_row_offset()]

        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            field_name = col_config.field_name

            # Skip Expiry column - it's set during row setup
            if col_name == "Expiry":
                continue

            if col_name == "Err":
                item = self.table_widget.item(row_idx, col_idx)
                if item:
                    error_val = self._error_fit_data.get(expiry)
                    if error_val is not None:
                        decimals = col_config.decimals or 5
                        item.setText(f"{error_val:.{decimals}f}")
            elif col_name == "Fit":
                item = self.table_widget.item(row_idx, col_idx)
                if item:
                    status = self._fit_status_data.get(expiry, 0)
                    label = self._FIT_STATUS_LABELS[status] if status < len(self._FIT_STATUS_LABELS) else f"?{status}"
                    color = self._FIT_STATUS_COLORS[status] if status < len(self._FIT_STATUS_COLORS) else QColor(128, 128, 128)
                    item.setText(label)
                    item.setForeground(color)
            elif col_name == "Last Fit":
                item = self.table_widget.item(row_idx, col_idx)
                if item:
                    ns = self._last_fit_ns_data.get(expiry, 0)
                    if ns > 0:
                        try:
                            dt = datetime.fromtimestamp(ns / 1_000_000_000, tz=timezone.utc)
                            item.setText(dt.strftime("%H:%M:%S"))
                        except (OSError, OverflowError, ValueError):
                            item.setText("ERR")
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
    Mirrors the Manual checkbox state from FittedVolParamsWindow (read-only indicator).
    """

    def __init__(self, title="Fair Vol Parameters"):
        self._manual_checkboxes: dict[int, QCheckBox] = {}
        super().__init__(title=title, window_name="fair_vol_params")

    def _setup_expiry_row(self, row: int, expiry: int) -> None:
        """Create read-only row with a disabled Manual checkbox mirroring Fitted."""
        manual_col = next(i for i, c in enumerate(COLUMN_CONFIG) if c.name == "Manual")
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            if col_idx == manual_col:
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                checkbox = QCheckBox()
                checkbox.setChecked(False)
                checkbox.setEnabled(False)
                checkbox.setStyleSheet("QCheckBox::indicator { border: 1px solid #888; background: #2a2a3a; }"
                                       "QCheckBox::indicator:checked { background: #4CAF50; }")
                checkbox_layout.addWidget(checkbox)
                self.table_widget.setCellWidget(row, col_idx, checkbox_widget)
                self._manual_checkboxes[expiry] = checkbox
            else:
                col_name = col_config.name
                item = QTableWidgetItem(str(expiry) if col_name == "Expiry" else "")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col_config.color:
                    item.setBackground(col_config.color)
                self.table_widget.setItem(row, col_idx, item)

    def sync_manual_state(self, expiry: int, is_manual: bool) -> None:
        """Mirror the Manual checkbox state from FittedVolParamsWindow."""
        checkbox = self._manual_checkboxes.get(expiry)
        if checkbox is None:
            return
        checkbox.setChecked(is_manual)


# Backwards compatibility alias
VolParamsWindow = FairVolParamsWindow
