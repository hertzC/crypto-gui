import logging
from datetime import datetime
from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QSplitter, QHeaderView, QTableWidgetItem, QToolTip, QWidget, QHBoxLayout, QCheckBox
import pyqtgraph as pg
from pyqtgraph import PlotWidget, DateAxisItem, ScatterPlotItem, AxisItem
from PyQt6.QtGui import QFont, QCursor, QColor, QBrush

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from widgets.render_throttler import RenderThrottler
from cpp_structs import BasePriceUI
from config.base_price_config import FIELD_TYPES, COLUMN_CONFIG
from config.gui_config_manager import get_window_position
from config.palette import (
    PLOT_BACKGROUND, PLOT_FOREGROUND, PLOT_GRID_ALPHA, PLOT_LEGEND_BRUSH,
    PLOT_ANNUALIZED, PLOT_ACTUAL,
)

_logger = logging.getLogger(__name__)


class BasePriceWindow(BaseTableWindow):
    base_price_changed_signal = pyqtSignal(str)

    def __init__(self):
        x_pos, y_pos, width, height = get_window_position("base_price")
        super().__init__(window_title_name="Base Price", x_pos=x_pos, y_pos=y_pos, width=width, height=height)

        # Initialize instance-level data storage (avoid mutable class-level defaults)
        self.data = {}
        self.df_fit_checkboxes: dict[int, QCheckBox] = {}
        self._df_fit_pending: dict[int, bool] = {}  # expiry → intended state, cleared on backend confirmation
        self._df_fit_bootstrapped: set[int] = set()  # expiries we've already sent autofit$true to on startup
        self._expiry_row: dict[int, int] = {}  # expiry → table row index
        self._carry_updating: bool = False  # suppress itemChanged during programmatic carry updates
        self._enable_col = next(i for i, c in enumerate(COLUMN_CONFIG) if c.name == "Enable")
        self._carry_col = next(i for i, c in enumerate(COLUMN_CONFIG) if c.name == "Carry")
        self._render_throttler = RenderThrottler(interval=1.0)

        self.base_price_layout = QVBoxLayout(self)
        self.base_price_layout.setContentsMargins(0, 0, 0, 0)

        # Splitter: table (top) | plot (bottom) — draggable divider
        self._splitter = QSplitter(Qt.Orientation.Vertical)
        self.table_widget = self.create_table_widget()
        self.table_widget.itemChanged.connect(self._on_carry_item_changed)
        self._splitter.addWidget(self.table_widget)

        self.rate_plot = self.create_rate_plot()

        # Curves: annualized (blue) and actual (red) — lines only
        self.annualized_curve = self.rate_plot.plot([], [], pen={'color': PLOT_ANNUALIZED, 'width': 2}, name='Annualized Rate')
        self.actual_curve = self.rate_plot.plot([], [], pen={'color': PLOT_ACTUAL, 'width': 2}, name='Actual Rate')
        # Scatter overlays for hover tooltips
        self.annualized_scatter = ScatterPlotItem(size=8, pen={'color': PLOT_ANNUALIZED, 'width': 1}, brush=PLOT_ANNUALIZED)
        self.actual_scatter = ScatterPlotItem(size=8, pen={'color': PLOT_ACTUAL, 'width': 1}, brush=PLOT_ACTUAL)
        self.rate_plot.addItem(self.annualized_scatter)
        self.rate_plot.addItem(self.actual_scatter)
        # Data caches for hover
        self._x_timestamps = []
        self._annualized_rates = []
        self._actual_rates = []
        # Hover handler
        self.rate_plot.scene().sigMouseMoved.connect(self._on_rate_plot_mouse_moved)
        self._splitter.addWidget(self.rate_plot)

        self.base_price_layout.addWidget(self._splitter)
    
    def create_rate_plot(self) -> PlotWidget:
        # Plot showing term structure of interest rates (Actual vs Annualized) across expiries
        class PercentAxis(AxisItem):
            def __init__(self, orientation='left'):
                super().__init__(orientation=orientation)

            def tickStrings(self, values, scale, spacing):
                # Format ticks as percentages without scaling data
                return [f"{v * 100:.2f}%" for v in values]
            
        rate_plot = PlotWidget(axisItems={
            'bottom': DateAxisItem(orientation='bottom'),
            'left': PercentAxis(orientation='left')
        })
        rate_plot.setBackground(PLOT_BACKGROUND)
        for axis in ['bottom', 'left']:
            rate_plot.getPlotItem().getAxis(axis).setPen(PLOT_FOREGROUND)
            rate_plot.getPlotItem().getAxis(axis).setTextPen(PLOT_FOREGROUND)
        rate_plot.showGrid(x=True, y=True, alpha=PLOT_GRID_ALPHA)
        # Axis labels and disable auto SI prefix scaling on axes
        rate_plot.setLabel('bottom', 'Expiry Date')
        rate_plot.setLabel('left', 'Rate (%)')
        plot_item = rate_plot.getPlotItem()
        plot_item.getAxis('bottom').enableAutoSIPrefix(False)
        plot_item.getAxis('left').enableAutoSIPrefix(False)
        rate_plot.addLegend(offset=(10, 10), brush=PLOT_LEGEND_BRUSH)
        rate_plot.disableAutoRange()
        self._plot_x_range = None  # (min, max) of current X range
        self._plot_y_range = None  # (min, max) of current Y range
        return rate_plot

    def _update_plot_range(self, x_vals: list, y_vals: list) -> None:
        """Update plot range only when data range changes significantly (>10%)."""
        if not x_vals or not y_vals:
            return
        x_min, x_max = min(x_vals), max(x_vals)
        y_min, y_max = min(y_vals), max(y_vals)
        # Add 5% padding
        y_span = y_max - y_min if y_max != y_min else abs(y_max) * 0.1 or 0.01
        y_min -= y_span * 0.05
        y_max += y_span * 0.05

        def _needs_update(old_range, new_min, new_max) -> bool:
            if old_range is None:
                return True
            old_min, old_max = old_range
            old_span = old_max - old_min if old_max != old_min else 1
            return (abs(new_min - old_min) / old_span > 0.1 or
                    abs(new_max - old_max) / old_span > 0.1)

        if _needs_update(self._plot_x_range, x_min, x_max):
            self.rate_plot.setXRange(x_min, x_max, padding=0.05)
            self._plot_x_range = (x_min, x_max)
        if _needs_update(self._plot_y_range, y_min, y_max):
            self.rate_plot.setYRange(y_min, y_max, padding=0)
            self._plot_y_range = (y_min, y_max)

    def create_table_widget(self) -> CopyableTableWidget:
        from config.fonts import FONT_SIZE_TABLE_LARGE
        return CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            row_size=20,
            font_size=FONT_SIZE_TABLE_LARGE,
            background_color=PLOT_BACKGROUND,
            field_types=FIELD_TYPES,
        )

    # === BaseTableWindow abstract method implementations ===

    def get_cell_value(self, col_config, data_obj, **context) -> Any:
        """Get the value for a cell based on column configuration."""
        # ColumnConfig now has named attributes instead of tuple indices
        if col_config.field_name == "calculated":
            # Use calculator function if provided, otherwise fall back to manual calculation
            if hasattr(col_config, 'calculator') and col_config.calculator:
                return col_config.calculator(data_obj)
            # Fallback for backwards compatibility (shouldn't be needed with new config)
            if col_config.name == "Basis":
                return data_obj.mForwardPrice - data_obj.mSpotPrice
            elif col_config.name == "Raw R":
                return (data_obj.mForwardPrice - data_obj.mSpotPrice) / data_obj.mSpotPrice if data_obj.mSpotPrice != 0 else 0
            return 0

        # Regular field extraction
        return getattr(data_obj, col_config.field_name)

    def get_cell_color(self, col_config, value, data_obj, **context) -> QColor | None:
        """Get cell background color from column config."""
        # ColumnConfig has color as a named attribute
        return col_config.color

    # Note: Using default create_cell_item() from BaseTableWindow

    def get_table_widget(self) -> CopyableTableWidget:
        """Return the base price table widget."""
        return self.table_widget

    def _save_settings(self) -> dict:
        return {"splitter_sizes": self._splitter.sizes()}

    def _restore_settings(self, settings: dict):
        if "splitter_sizes" in settings:
            self._splitter.setSizes(settings["splitter_sizes"])

    def update_base_price(self, base_price: BasePriceUI):
        if not self._render_throttler.should_render():
            return
        with self.batch_table_updates():
            for expiry in range(base_price.mCount):
                self.data[base_price.mBasePriceExpiry[expiry].mExpiryDate] = base_price.mBasePriceExpiry[expiry]
            if self.table_widget.rowCount() < len(self.data):
                self.table_widget.setRowCount(len(self.data))
            sorted_data = sorted(self.data.keys())
            index = 0
            x_timestamps = []
            annualized_rate_list = []
            actual_rate_list = []
            for expiry_date in sorted_data:
                data_obj = self.data[expiry_date]

                # Track row index for toggle/sync lookups
                self._expiry_row[expiry_date] = index

                # Set up checkbox widget once per new expiry
                if expiry_date not in self.df_fit_checkboxes:
                    self._setup_expiry_row(index, expiry_date)

                # Iterate through all columns using COLUMN_CONFIG
                for col_idx, col_config in enumerate(COLUMN_CONFIG):
                    # Enable checkbox managed by _setup_expiry_row — skip
                    if col_config.name == "Enable":
                        continue
                    if col_config.name == "Carry":
                        # Only update from backend when autofit is ON (don't clobber user edits)
                        checkbox = self.df_fit_checkboxes.get(expiry_date)
                        autofit_on = checkbox.isChecked() if checkbox is not None else True
                        if autofit_on:
                            basis = data_obj.mForwardPrice - data_obj.mSpotPrice
                            item = self.table_widget.item(index, col_idx)
                            if item is None:
                                item = QTableWidgetItem()
                                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                                item.setData(Qt.ItemDataRole.UserRole, expiry_date)
                                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                                self.table_widget.setItem(index, col_idx, item)
                            self._carry_updating = True
                            item.setText(f"{basis:.2f}")
                            self._carry_updating = False
                        continue

                    # Get value using the abstraction method
                    value = self.get_cell_value(col_config, data_obj)
                    if value is None:
                        continue

                    # Get color using the abstraction method
                    cell_color = self.get_cell_color(col_config, value, data_obj)

                    item = self.table_widget.item(index, col_idx)
                    if item is None:
                        item = self.table_widget.create_styled_item(value, col_config.field_type, decimals=col_config.decimals or 0)
                        self.table_widget.setItem(index, col_idx, item)
                    else:
                        self.table_widget.update_styled_item(item, value, col_config.field_type, decimals=col_config.decimals or 0)

                    if cell_color is not None:
                        item.setBackground(cell_color)
                    else:
                        item.setBackground(QBrush())

                # Collect data for plotting term structure: x as expiry datetime
                try:
                    dt = datetime.strptime(str(expiry_date), "%Y%m%d")
                    ts = dt.timestamp()
                except Exception:
                    ts = float(expiry_date)
                x_timestamps.append(ts)
                annualized_rate_list.append(data_obj.mInterestRate)
                actual_rate = (data_obj.mForwardPrice - data_obj.mSpotPrice) / data_obj.mSpotPrice if data_obj.mSpotPrice != 0 else 0
                actual_rate_list.append(actual_rate)
                index += 1

            # Update plot curves and scatter overlays
            self.annualized_curve.setData(x_timestamps, annualized_rate_list)
            self.actual_curve.setData(x_timestamps, actual_rate_list)
            n = len(x_timestamps)
            ann_data = [("Annualized", i) for i in range(n)]
            act_data = [("Actual", i) for i in range(n)]
            self.annualized_scatter.setData(x=x_timestamps, y=annualized_rate_list, data=ann_data)
            self.actual_scatter.setData(x=x_timestamps, y=actual_rate_list, data=act_data)
            # Cache for hover
            self._x_timestamps = x_timestamps
            self._annualized_rates = annualized_rate_list
            self._actual_rates = actual_rate_list
            # Update plot range with hysteresis to prevent flickering
            all_y = annualized_rate_list + actual_rate_list
            self._update_plot_range(x_timestamps, all_y)

    def _setup_expiry_row(self, row: int, expiry: int) -> None:
        """Create the Enable checkbox for a new expiry row (Carry is a plain item)."""
        existing = self.table_widget.cellWidget(row, self._enable_col)
        if existing is not None:
            old_expiry = existing.property("expiry")
            if old_expiry is not None:
                self.df_fit_checkboxes.pop(old_expiry, None)

        checkbox_widget = QWidget()
        checkbox_widget.setProperty("expiry", expiry)
        checkbox_layout = QHBoxLayout(checkbox_widget)
        checkbox_layout.setContentsMargins(0, 0, 0, 0)
        checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        checkbox = QCheckBox()
        checkbox.setChecked(False)  # backend sets real state via update_df_fit_status
        checkbox.setStyleSheet("QCheckBox::indicator { border: 1px solid #888; background: #2a2a3a; }"
                               "QCheckBox::indicator:checked { background: #4CAF50; }")
        checkbox.stateChanged.connect(lambda state, e=expiry: self._toggle_df_fitting(e, state))
        checkbox_layout.addWidget(checkbox)

        self.table_widget.setCellWidget(row, self._enable_col, checkbox_widget)
        self.df_fit_checkboxes[expiry] = checkbox

    def _toggle_df_fitting(self, expiry: int, state: int) -> None:
        """Send df-fit autofit command when the Enable checkbox is toggled."""
        is_checked = state == Qt.CheckState.Checked.value
        self._df_fit_pending[expiry] = is_checked
        self._set_carry_editable(expiry, editable=not is_checked)
        if is_checked:
            self.base_price_changed_signal.emit(f"df-fit$clear-carry${expiry}")
        self.base_price_changed_signal.emit(f"df-fit$autofit${expiry}${'true' if is_checked else 'false'}")

    def _set_carry_editable(self, expiry: int, editable: bool) -> None:
        """Set the Carry cell editable or read-only for the given expiry."""
        row = self._expiry_row.get(expiry)
        if row is None:
            return
        item = self.table_widget.item(row, self._carry_col)
        if item is None:
            return
        if editable:
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        else:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

    def _on_carry_item_changed(self, item: QTableWidgetItem) -> None:
        """Handle user edits to the Carry cell: convert USD basis → annualised rate and send."""
        if self._carry_updating or item.column() != self._carry_col:
            return
        expiry = item.data(Qt.ItemDataRole.UserRole)
        if expiry is None:
            return
        checkbox = self.df_fit_checkboxes.get(expiry)
        if checkbox is None or checkbox.isChecked():
            return  # autofit ON — not a user edit
        try:
            basis_usd = float(item.text())
        except ValueError:
            return
        data_obj = self.data.get(expiry)
        if data_obj is None or data_obj.mSpotPrice == 0 or data_obj.mTimeToExpiry == 0:
            return
        rate = basis_usd / (data_obj.mSpotPrice * data_obj.mTimeToExpiry)
        self.base_price_changed_signal.emit(f"df-fit$set-carry${expiry}${rate}")

    def update_df_fit_status(self, expiry: int, fit_status: int) -> None:
        """Sync DF Fit checkbox from backend DfStatus (5 = DISABLED → unchecked; else → checked)."""
        checkbox = self.df_fit_checkboxes.get(expiry)
        if checkbox is None:
            # No base price row yet — send enable once so the backend publishes data and rows appear.
            if expiry not in self._df_fit_bootstrapped:
                self._df_fit_bootstrapped.add(expiry)
                self.base_price_changed_signal.emit(f"df-fit$autofit${expiry}$true")
            return
        backend_checked = fit_status != 5
        pending = self._df_fit_pending.get(expiry)
        if pending is not None:
            if backend_checked == pending:
                del self._df_fit_pending[expiry]
            else:
                return
        try:
            checkbox.blockSignals(True)
            checkbox.setChecked(backend_checked)
            checkbox.blockSignals(False)
            self._set_carry_editable(expiry, editable=not backend_checked)
        except RuntimeError:
            self.df_fit_checkboxes.pop(expiry, None)

    def _on_rate_plot_mouse_moved(self, pos):
        # Show tooltip when hovering near a scatter point
        plot_item = self.rate_plot.getPlotItem()
        vb = plot_item.vb
        scene_pos = pos

        nearest = None  # (dist2, series, idx)
        def check_scatter(scatter, series_name):
            nonlocal nearest
            for p in scatter.points():
                # Map the point's data position (view coords) to scene coords
                try:
                    center_view = p.pos()  # data coordinates (x, y)
                    center_scene = vb.mapViewToScene(center_view)
                except Exception:
                    continue
                dx = center_scene.x() - scene_pos.x()
                dy = center_scene.y() - scene_pos.y()
                d2 = dx*dx + dy*dy
                data = p.data()
                idx = data[1] if isinstance(data, (tuple, list)) and len(data) == 2 else None
                if idx is None:
                    continue
                if nearest is None or d2 < nearest[0]:
                    nearest = (d2, series_name, idx)

        check_scatter(self.annualized_scatter, "Annualized")
        check_scatter(self.actual_scatter, "Actual")

        # If no nearby point, hide tooltip
        if nearest is None or nearest[0] > 12*12:
            QToolTip.hideText()
            return

        _, series, idx = nearest
        if not (0 <= idx < len(self._x_timestamps)):
            QToolTip.hideText()
            return
        ts = self._x_timestamps[idx]
        try:
            dt = datetime.fromtimestamp(ts)
            date_str = dt.strftime('%Y-%m-%d')
        except Exception:
            date_str = str(ts)
        # Decimals from COLUMN_CONFIG (both are percentage with 2dp)
        ann_dec = next((c.decimals for c in COLUMN_CONFIG if c.field_type == 'annualized_rate' and c.decimals is not None), 2)
        act_dec = next((c.decimals for c in COLUMN_CONFIG if c.field_type == 'actual_rate' and c.decimals is not None), 2)
        if series == 'Annualized':
            val = self._annualized_rates[idx] if idx < len(self._annualized_rates) else None
            text = f"{date_str}\nAnnualized: {val*100:.{ann_dec}f}%" if val is not None else f"{date_str}\nAnnualized: N/A"
        else:
            val = self._actual_rates[idx] if idx < len(self._actual_rates) else None
            text = f"{date_str}\nActual: {val*100:.{act_dec}f}%" if val is not None else f"{date_str}\nActual: N/A"
        QToolTip.showText(QCursor.pos(), text)
