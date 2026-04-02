import math
import pyqtgraph as pg
from cpp_structs import VolFittingUI
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal, Qt
from widgets.dropdown_selector import MultiSelectComboBox
from config.gui_config_manager import get_window_position
from config.palette import (
    PLOT_BACKGROUND, PLOT_FOREGROUND, PLOT_GRID, PLOT_GRID_ALPHA,
    PLOT_TOOLTIP_FILL, PLOT_RETREAT_LABEL, PLOT_RETREAT_BAR,
    PLOT_LEGEND_BRUSH, PLOT_BID_ASK, PLOT_FITTED, PLOT_FAIR,
    THEME_OVERLAY, THEME_TEXT,
)

pg.setConfigOption('background', PLOT_BACKGROUND)
pg.setConfigOption('foreground', PLOT_FOREGROUND)


class VolPlottingWindow(QWidget):
    tab_change_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.selected_expiry_date: int = 0
        self._pending_expiry_selection: int | None = None
        self.setWindowTitle("Vol Fitting")
        x_pos, y_pos, width, height = get_window_position("vol_plotting")
        self.setGeometry(x_pos, y_pos, width, height)

        self.vol_fitting_layout = QVBoxLayout(self)
        self.expiry_layout = QHBoxLayout()
        
        self.error_label = QLabel("Error: 0.0000")
        self.error_label.setFixedWidth(160)
        self.error_label.setStyleSheet(
            f"background-color: {THEME_OVERLAY}; color: {THEME_TEXT}; "
            f"padding: 2px 6px; border-radius: 3px; font-weight: bold;"
        )
        self.expiry_layout.addWidget(self.error_label, alignment=Qt.AlignmentFlag.AlignLeft)

        self.expiry_dropdown = MultiSelectComboBox(None, True)
        self.expiry_dropdown.setFixedWidth(150)
        self.expiry_dropdown.list_view.itemChanged.connect(self.on_expiry_dropdown_changed)
        self.expiry_layout.addWidget(self.expiry_dropdown, alignment=Qt.AlignmentFlag.AlignLeft)

        self.vol_fitting_plot = self.create_vol_fitting_plot()
        self.vol_fitting_layout.addLayout(self.expiry_layout)
        self.vol_fitting_layout.addWidget(self.vol_fitting_plot)
        
        # Store data for tooltip
        self.plot_data = {}
        
        # Create tooltip text item inside the plot
        self.tooltip_text = pg.TextItem(text='', anchor=(0, 1), color=PLOT_FOREGROUND, fill=PLOT_TOOLTIP_FILL, border=PLOT_GRID)
        self.vol_fitting_plot.addItem(self.tooltip_text)
        self.tooltip_text.setVisible(False)

    def create_vol_fitting_plot(self) -> pg.PlotWidget:
        plot_widget = pg.PlotWidget()
        plot_widget.setBackground(PLOT_BACKGROUND)

        # Style all axes with theme foreground
        for axis_name in ('left', 'bottom'):
            ax = plot_widget.getAxis(axis_name)
            ax.setPen(PLOT_FOREGROUND)
            ax.setTextPen(PLOT_FOREGROUND)

        y_axis = plot_widget.getAxis('left')
        y_axis.enableAutoSIPrefix(False)
        y_axis.setLabel(text='Volatility')
        y_axis.setTickSpacing(major=0.05, minor=0.01)

        x_axis = plot_widget.getAxis('bottom')
        x_axis.setLabel(text="Strike (1'000)", units='k')
        x_axis.setTickSpacing(major=5000, minor=1000)
        plot_widget.showGrid(x=True, y=True, alpha=PLOT_GRID_ALPHA)
        plot_widget.addLegend(offset=(10, 10), brush=PLOT_LEGEND_BRUSH, horSpacing=1, verSpacing=1)
        
        # Create secondary y-axis for vol retreat
        self.retreat_viewbox = pg.ViewBox()
        plot_widget.scene().addItem(self.retreat_viewbox)
        
        # Create right axis for vol retreat
        self.retreat_axis = pg.AxisItem('right')
        self.retreat_axis.setLabel(text='Vol Retreat', color=PLOT_RETREAT_LABEL)
        self.retreat_axis.setPen(PLOT_RETREAT_LABEL)
        self.retreat_axis.setTextPen(PLOT_RETREAT_LABEL)
        self.retreat_axis.enableAutoSIPrefix(False)
        plot_widget.plotItem.layout.addItem(self.retreat_axis, 2, 3)
        self.retreat_axis.linkToView(self.retreat_viewbox)
        self.retreat_viewbox.setXLink(plot_widget.plotItem)
        
        # Update secondary viewbox when main plot is resized
        plot_widget.plotItem.vb.sigResized.connect(self._update_retreat_viewbox)
        
        # Connect mouse move event for tooltips
        plot_widget.scene().sigMouseMoved.connect(self.on_mouse_moved)
        
        return plot_widget
    
    def _update_retreat_viewbox(self) -> None:
        """Update the secondary viewbox geometry to match the main plot."""
        self.retreat_viewbox.setGeometry(self.vol_fitting_plot.plotItem.vb.sceneBoundingRect())

    def update_vol_fitting(self, vol_fitting_all: VolFittingUI) -> None:
        vol_fitting = None
        for vol_fitting_expiry in range(vol_fitting_all.mCount):
            if int(vol_fitting_all.mVolFittingExpiry[vol_fitting_expiry].mExpiryDate) == self.selected_expiry_date:
                vol_fitting = vol_fitting_all.mVolFittingExpiry[vol_fitting_expiry]
                break
        if vol_fitting is None:
            print(f"Vol fitting not found for expiry date: {self.selected_expiry_date} {vol_fitting_all.mCount}")
            return
        self.error_label.setText(f"Error: {vol_fitting.mErrorFit:0.5f}")
        if vol_fitting.mCount > 59:
            print(f"Vol fitting count is too high: {vol_fitting.mCount}")
            return
        if vol_fitting.mCount == 0:
            print(f"Vol fitting count is zero for expiry date: {self.selected_expiry_date}")
            return
        
        self.vol_fitting_plot.clear()  # Clear the existing plot
        self.retreat_viewbox.clear()  # Clear the secondary viewbox
        
        # Re-add tooltip after clear
        self.vol_fitting_plot.addItem(self.tooltip_text)
        
        new_x_min = min(vol_fitting.mStrikes[:vol_fitting.mCount])
        new_x_max = max(vol_fitting.mStrikes[:vol_fitting.mCount])
        lowest_vol = min(vol_fitting.mFittedIv[:vol_fitting.mCount])
        highest_vol = max(vol_fitting.mFittedIv[:vol_fitting.mCount])
        new_y_min = round(math.floor(lowest_vol / 0.05) * 0.05, 2)
        new_y_max = round(math.ceil(highest_vol / 0.05) * 0.05, 2)

        # Only update range if it changed (snapped to 5% grid prevents small jitter)
        if (new_x_min, new_x_max) != getattr(self, '_last_x_range', None):
            self.vol_fitting_plot.setXRange(new_x_min, new_x_max)
            self._last_x_range = (new_x_min, new_x_max)
        if (new_y_min, new_y_max) != getattr(self, '_last_y_range', None):
            self.vol_fitting_plot.setYRange(new_y_min, new_y_max)
            self._last_y_range = (new_y_min, new_y_max)
        
        self.vol_fitting_plot.setTitle(f"Expiry Date: {vol_fitting.mExpiryDate}", color=PLOT_FOREGROUND, size='12pt')
        # Store data for tooltip
        strikes = vol_fitting.mStrikes[:vol_fitting.mCount]
        
        # Calculate vol retreat (FairIV - FittedIV)
        vol_retreat = [vol_fitting.mFairIv[i] - vol_fitting.mFittedIv[i] for i in range(vol_fitting.mCount)]
        
        self.plot_data = {
            'strikes': list(strikes),
            'iv_bid': list(vol_fitting.mTargetIvBid[:vol_fitting.mCount]),
            'iv_ask': list(vol_fitting.mTargetIvAsk[:vol_fitting.mCount]),
            'fitted_iv': list(vol_fitting.mFittedIv[:vol_fitting.mCount]),
            'fair_iv': list(vol_fitting.mFairIv[:vol_fitting.mCount]),
            'vol_retreat': vol_retreat
        }
        
        # Draw vertical lines between bid and ask for each strike
        for i in range(vol_fitting.mCount):
            strike = strikes[i]
            bid_iv = vol_fitting.mTargetIvBid[i]
            ask_iv = vol_fitting.mTargetIvAsk[i]
            
            # Create a line from bid to ask
            line = pg.PlotCurveItem(
                x=[strike, strike],
                y=[bid_iv, ask_iv],
                pen=pg.mkPen(color=PLOT_BID_ASK, width=1, style=pg.QtCore.Qt.PenStyle.DashLine)
            )
            self.vol_fitting_plot.addItem(line)
        
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mTargetIvBid[:vol_fitting.mCount],
            pen=None,
            symbol='t1',  # triangle up
            symbolPen=PLOT_BID_ASK,
            symbolBrush=PLOT_BID_ASK,
            symbolSize=5,
            name='IV Bid'
        )
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mTargetIvAsk[:vol_fitting.mCount],
            pen=None,
            symbol='t',  # triangle down
            symbolPen=PLOT_BID_ASK,
            symbolBrush=PLOT_BID_ASK,
            symbolSize=5,
            name='IV Ask'
        )
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mFittedIv[:vol_fitting.mCount],
            pen=pg.mkPen(color=PLOT_FITTED, width=2),
            symbolPen=PLOT_FITTED,
            symbolBrush=PLOT_FITTED,
            symbolSize=5,
            name='Fitted IV'
        )
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mFairIv[:vol_fitting.mCount],
            pen=pg.mkPen(color=PLOT_FAIR, width=2),
            symbolPen=PLOT_FAIR,
            symbolBrush=PLOT_FAIR,
            symbolSize=5,
            name='Fair IV'
        )
        
        # Plot vol retreat on secondary y-axis (right side) as bar chart
        bar_width = (max(strikes) - min(strikes)) / (len(strikes) * 2) if len(strikes) > 1 else 100
        retreat_bars = pg.BarGraphItem(
            x=list(strikes),
            height=vol_retreat,
            width=bar_width,
            brush=PLOT_RETREAT_BAR,
            pen=pg.mkPen(color=PLOT_RETREAT_BAR, width=1),
            name='Vol Retreat'
        )
        self.retreat_viewbox.addItem(retreat_bars)
        
        # Set the range for vol retreat axis (only update if changed significantly)
        if vol_retreat:
            min_retreat = min(min(vol_retreat), 0)
            max_retreat = max(max(vol_retreat), 0)
            padding = (max_retreat - min_retreat) * 0.1 if max_retreat != min_retreat else 0.01
            new_r_range = (round(min_retreat - padding, 4), round(max_retreat + padding, 4))
            if new_r_range != getattr(self, '_last_retreat_range', None):
                self.retreat_viewbox.setYRange(*new_r_range)
                self._last_retreat_range = new_r_range
        
        # Update the viewbox geometry
        self._update_retreat_viewbox()

    def add_expiry_dropdown(self, expiry_date: str) -> None:
        if expiry_date not in self.expiry_dropdown.get_all_items():
            self.expiry_dropdown.addItem(expiry_date)
            idx = self.expiry_dropdown.list_view.count() - 1
            item = self.expiry_dropdown.list_view.item(idx)

            if self._pending_expiry_selection is not None:
                if int(expiry_date) == self._pending_expiry_selection:
                    item.setCheckState(Qt.CheckState.Checked)
                    self.selected_expiry_date = int(expiry_date)
                    self.expiry_dropdown.set_text(expiry_date)
            elif idx == 0:
                item.setCheckState(Qt.CheckState.Checked)
                self.selected_expiry_date = int(expiry_date)

    def on_expiry_dropdown_changed(self) -> None:
        """
        Slot called when the expiry dropdown selection changes.
        """
        selected_items = self.expiry_dropdown.getCheckedItems()
        if selected_items:
            # Store single selected expiry date
            self.selected_expiry_date = int(selected_items[0])
            self.expiry_dropdown.set_text(selected_items[0])
            self.vol_fitting_plot.clear()  # Clear the existing plot
            # self.tab_change_signal.emit(f"ui$tab$vol_fitting${self.selected_expiry_date}")

    def on_mouse_moved(self, pos: 'QPointF') -> None:
        """
        Handle mouse move events to show tooltips for data points.
        """
        if not self.plot_data or 'strikes' not in self.plot_data:
            self.tooltip_text.setVisible(False)
            return
        
        # Get mouse position in plot coordinates
        mouse_point = self.vol_fitting_plot.plotItem.vb.mapSceneToView(pos)
        x, y = mouse_point.x(), mouse_point.y()
        
        # Find the closest strike
        min_distance = float('inf')
        closest_idx = -1
        
        for idx, strike in enumerate(self.plot_data['strikes']):
            # Calculate distance (weighted more on x-axis since strikes are more important)
            x_range = max(self.plot_data['strikes']) - min(self.plot_data['strikes'])
            y_range = max(self.plot_data['fitted_iv']) - min(self.plot_data['fitted_iv'])
            
            if x_range > 0 and y_range > 0:
                # Normalize distances
                dx = (x - strike) / x_range
                dy_fitted = (y - self.plot_data['fitted_iv'][idx]) / y_range
                
                # Calculate distance with more weight on x
                distance = (dx * dx * 4) + (dy_fitted * dy_fitted)
                
                if distance < min_distance:
                    min_distance = distance
                    closest_idx = idx
        
        # Show tooltip if close enough (threshold - increased for easier triggering)
        if closest_idx >= 0 and min_distance < 0.05:
            strike = self.plot_data['strikes'][closest_idx]
            iv_bid = self.plot_data['iv_bid'][closest_idx] * 100
            iv_ask = self.plot_data['iv_ask'][closest_idx] * 100
            fitted_iv = self.plot_data['fitted_iv'][closest_idx] * 100
            fair_iv = self.plot_data['fair_iv'][closest_idx] * 100
            vol_retreat = self.plot_data.get('vol_retreat', [0] * len(self.plot_data['strikes']))[closest_idx] * 100
            
            tooltip_text = (
                          f"Strike:    {strike:.0f}\n"
                          f"TargetBid: {iv_bid:.2f}%\n"
                          f"TargetAsk: {iv_ask:.2f}%\n"
                          f"Fitted:    {fitted_iv:.2f}%\n"
                          f"Fair:      {fair_iv:.2f}%\n"
                          f"Retreat:   {vol_retreat:+.2f}%")
            
            # Position tooltip slightly offset from the data point
            y_offset = (max(self.plot_data['fitted_iv']) - min(self.plot_data['fitted_iv'])) * 0.05
            self.tooltip_text.setPos(strike, self.plot_data['fitted_iv'][closest_idx] + y_offset)
            self.tooltip_text.setText(tooltip_text)
            self.tooltip_text.setVisible(True)
        else:
            self.tooltip_text.setVisible(False)

    # ─── State Persistence ────────────────────────────────────────────

    def save_state(self) -> dict:
        geo = self.geometry()
        return {
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()},
            "visible": self.isVisible(),
            "settings": self._save_settings(),
        }

    def restore_state(self, state: dict):
        if "geometry" in state:
            g = state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])
        if "settings" in state:
            self._restore_settings(state["settings"])

    def _save_settings(self) -> dict:
        return {"selected_expiry": self.selected_expiry_date}

    def _restore_settings(self, settings: dict):
        if "selected_expiry" in settings and settings["selected_expiry"]:
            self._pending_expiry_selection = settings["selected_expiry"]
