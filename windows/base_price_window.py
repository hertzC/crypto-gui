from PyQt6.QtWidgets import QVBoxLayout, QHeaderView, QTableWidgetItem, QToolTip
from pyqtgraph import PlotWidget, DateAxisItem, ScatterPlotItem, AxisItem
from PyQt6.QtGui import QFont, QCursor, QColor
from datetime import datetime
from widgets.copyable_table_widget import CopyableTableWidget
from widgets.base_table_window import BaseTableWindow
from cpp_structs import BasePriceUI
from config.base_price_config import FIELD_TYPES, COLUMN_CONFIG


class BasePriceWindow(BaseTableWindow):
    data = {}

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Base Price")
        self.setGeometry(100, 100, 900, 600)

        self.base_price_layout = QVBoxLayout(self)
        self.base_price_table_widget = self.create_table_widget()
        self.base_price_layout.addWidget(self.base_price_table_widget)

        self.rate_plot = self.create_rate_plot()
        
        # Curves: annualized (blue) and actual (red) — lines only
        self.annualized_curve = self.rate_plot.plot([], [], pen={'color': 'b', 'width': 2}, name='Annualized Rate')
        self.actual_curve = self.rate_plot.plot([], [], pen={'color': 'r', 'width': 2}, name='Actual Rate')
        # Scatter overlays for hover tooltips
        self.annualized_scatter = ScatterPlotItem(size=8, pen={'color': 'b', 'width': 1}, brush='w')
        self.actual_scatter = ScatterPlotItem(size=8, pen={'color': 'r', 'width': 1}, brush='w')
        self.rate_plot.addItem(self.annualized_scatter)
        self.rate_plot.addItem(self.actual_scatter)
        # Data caches for hover
        self._x_timestamps = []
        self._annualized_rates = []
        self._actual_rates = []
        # Hover handler
        self.rate_plot.scene().sigMouseMoved.connect(self._on_rate_plot_mouse_moved)
        self.base_price_layout.addWidget(self.rate_plot)

        self.base_price_table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    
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
        rate_plot.setBackground('w')
        rate_plot.showGrid(x=True, y=True, alpha=0.3)
        # Axis labels and disable auto SI prefix scaling on axes
        rate_plot.setLabel('bottom', 'Expiry Date')
        rate_plot.setLabel('left', 'Rate (%)')
        plot_item = rate_plot.getPlotItem()
        plot_item.getAxis('bottom').enableAutoSIPrefix(False)
        plot_item.getAxis('left').enableAutoSIPrefix(False)
        rate_plot.addLegend(offset=(1000, 50))
        return rate_plot

    def create_table_widget(self) -> CopyableTableWidget:
        return CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            row_size=20,
            font_size=10,
            background_color="white",
            field_types=FIELD_TYPES,
        )

    # === BaseTableWindow abstract method implementations ===
    
    def get_cell_value(self, col_config: tuple, data_obj, **context) -> any:
        """Get the value for a cell based on column configuration."""
        col_name, field_type, field_name, *_ = col_config
        
        if field_name == "calculated":
            # Handle calculated fields
            if col_name == "Basis":
                return data_obj.mForwardPrice - data_obj.mSpotPrice
            elif col_name == "Actual Rate":
                return (data_obj.mForwardPrice - data_obj.mSpotPrice) / data_obj.mSpotPrice if data_obj.mSpotPrice != 0 else 0
            return 0
        
        # Regular field extraction
        return getattr(data_obj, field_name)
    
    def get_cell_color(self, col_config: tuple, value, data_obj, **context) -> QColor | None:
        """Get cell background color from column config."""
        # Color is at index 3 in base_price COLUMN_CONFIG
        if len(col_config) > 3:
            return col_config[3]
        return None
    
    def create_cell_item(self, value, col_config: tuple, color: QColor | None, **context) -> QTableWidgetItem:
        """Create a styled table item with formatting and color."""
        field_type = col_config[1]
        item = self.base_price_table_widget.create_styled_item(value, field_type)
        if color is not None:
            item.setBackground(color)
        return item
    
    def get_table_widget(self) -> CopyableTableWidget:
        """Return the base price table widget."""
        return self.base_price_table_widget

    def update_base_price(self, base_price: BasePriceUI):
        for expiry in range(base_price.mCount):
            self.data[base_price.mBasePriceExpiry[expiry].mExpiryDate] = base_price.mBasePriceExpiry[expiry]
        if self.base_price_table_widget.rowCount() < len(self.data):
            self.base_price_table_widget.setRowCount(len(self.data))
        sorted_data = sorted(self.data.keys())
        index = 0
        x_timestamps = []
        annualized_rate_list = []
        actual_rate_list = []
        for expiry_date in sorted_data:
            data_obj = self.data[expiry_date]
            
            # Iterate through all columns using COLUMN_CONFIG
            for col_idx, (col_name, field_type, field_name, cell_color, *_) in enumerate(COLUMN_CONFIG):
                if field_name == "calculated":
                    # Handle calculated fields (e.g., Basis)
                    if col_name == "Basis":
                        value = data_obj.mForwardPrice - data_obj.mSpotPrice
                    elif col_name == "Actual Rate":
                        value = (data_obj.mForwardPrice - data_obj.mSpotPrice) / data_obj.mSpotPrice if data_obj.mSpotPrice != 0 else 0
                    else:
                        value = 0  # Default for unknown calculated fields
                else:
                    # Get value from data object
                    value = getattr(data_obj, field_name)
                
                # Create styled item with proper formatting and font styles
                item = self.base_price_table_widget.create_styled_item(value, field_type)
                if cell_color is not None:
                    item.setBackground(cell_color)
                self.base_price_table_widget.setItem(index, col_idx, item)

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
        self.base_price_table_widget.update()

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
        ann_dec = FIELD_TYPES.get('annualized_rate', (0, 2, ''))[1]
        act_dec = FIELD_TYPES.get('actual_rate', (0, 2, ''))[1]
        if series == 'Annualized':
            val = self._annualized_rates[idx] if idx < len(self._annualized_rates) else None
            text = f"{date_str}\nAnnualized: {val*100:.{ann_dec}f}%" if val is not None else f"{date_str}\nAnnualized: N/A"
        else:
            val = self._actual_rates[idx] if idx < len(self._actual_rates) else None
            text = f"{date_str}\nActual: {val*100:.{act_dec}f}%" if val is not None else f"{date_str}\nActual: N/A"
        QToolTip.showText(QCursor.pos(), text)
