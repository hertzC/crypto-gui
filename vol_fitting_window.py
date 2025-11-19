import pyqtgraph as pg
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QButtonGroup, QRadioButton, QPushButton
from PyQt6.QtCore import pyqtSignal

class VolFittingWindow(QWidget):
    selected_expiry_date = 0
    tab_change_signal = pyqtSignal(str)
    left_limit = 100000
    right_limit = 0
    top_limit = 0
    bottom_limit = 100000

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vol Fitting")
        self.setGeometry(100, 100, 900, 600)

        self.vol_fitting_layout = QVBoxLayout(self)
        self.expiry_radio_layout = QHBoxLayout()
        self.expiry_radio_group = QButtonGroup(self)
        self.expiry_radio_buttons = []
        self.vol_fitting_plot = pg.PlotWidget()
        self.vol_fitting_layout.addLayout(self.expiry_radio_layout)
        self.vol_fitting_layout.addWidget(self.vol_fitting_plot)

        # Add zoom in, zoom out, and autoscale buttons
        zoom_layout = QHBoxLayout()
        self.zoom_in_btn = QPushButton("Zoom In")
        self.zoom_out_btn = QPushButton("Zoom Out")
        self.autoscale_btn = QPushButton("Autoscale")
        zoom_layout.addWidget(self.zoom_in_btn)
        zoom_layout.addWidget(self.zoom_out_btn)
        zoom_layout.addWidget(self.autoscale_btn)
        self.vol_fitting_layout.addLayout(zoom_layout)

        # Connect buttons to actions

        self.zoom_in_btn.clicked.connect(lambda: self.vol_fitting_plot.getViewBox().scaleBy((0.8, 0.8)))
        self.zoom_out_btn.clicked.connect(lambda: self.vol_fitting_plot.getViewBox().scaleBy((1.25, 1.25)))
        self.autoscale_btn.clicked.connect(lambda: self.vol_fitting_plot.enableAutoRange())

    def update_vol_fitting(self, timestamp, vol_fitting):
        # print(f"Updating vol fitting for expiry date: {timestamp} {vol_fitting.mExpiryDate} {vol_fitting.mCount}")
        if vol_fitting.mCount > 59:
            print(f"Vol fitting count is too high: {vol_fitting.mCount}")
            return
        self.selected_expiry_date = vol_fitting.mExpiryDate
        # Add left and right x-axis limits to the plot based on the strikes data
        self.left_limit = min(self.left_limit, min(vol_fitting.mStrikes[:vol_fitting.mCount]))
        self.right_limit = max(self.right_limit, max(vol_fitting.mStrikes[:vol_fitting.mCount]))
        self.top_limit = max(self.top_limit, max(vol_fitting.mIv[:vol_fitting.mCount]),max(vol_fitting.mFairIv[:vol_fitting.mCount]))
        self.bottom_limit = min(self.bottom_limit, min(vol_fitting.mIv[:vol_fitting.mCount]),min(vol_fitting.mFairIv[:vol_fitting.mCount]))
        self.vol_fitting_plot.clear()  # Clear the existing plot
        # print(f"Plotting vol fitting for expiry date: {vol_fitting.mExpiryDate} {vol_fitting.mCount} {vol_fitting.mStrikes[:vol_fitting.mCount]} {vol_fitting.mIv[:vol_fitting.mCount]} {vol_fitting.mFairIv[:vol_fitting.mCount]}")
        self.vol_fitting_plot.setXRange(self.left_limit, self.right_limit, padding=0.05)
        self.vol_fitting_plot.setYRange(self.bottom_limit, self.top_limit, padding=0.05)


        
        # cutup_line = pg.InfiniteLine(pos=vol_fitting.mCutOffUp, angle=90, pen=pg.mkPen('g', width=2))
        # cutup_line.setOpacity(0.5)
        # cutdown_line = pg.InfiniteLine(pos=vol_fitting.mCutOffDown, angle=90, pen=pg.mkPen('g', width=2))
        # cutdown_line.setOpacity(0.5)
        # print(f"Cut off up: {vol_fitting.mCutOffUp} cut off down: {vol_fitting.mCutOffDown}")
        # self.vol_fitting_plot.addItem(cutup_line)
        # self.vol_fitting_plot.addItem(cutdown_line)

        
        self.vol_fitting_plot.plot(vol_fitting.mStrikes[:vol_fitting.mCount], vol_fitting.mIv[:vol_fitting.mCount], pen='r')
        self.vol_fitting_plot.plot(vol_fitting.mStrikes[:vol_fitting.mCount], vol_fitting.mFairIv[:vol_fitting.mCount], pen='b')

    def add_expiry_radio_button(self, expiry_date):
        for btn in self.expiry_radio_buttons:
            if btn == str(expiry_date):
                return
        radio_btn = QRadioButton(str(expiry_date))
        self.expiry_radio_buttons.append(str(expiry_date))
        self.expiry_radio_group.addButton(radio_btn)
        self.expiry_radio_layout.addWidget(radio_btn)
        radio_btn.toggled.connect(self.on_expiry_radio_changed)
        if len(self.expiry_radio_buttons) == 1:
            radio_btn.setChecked(True)
            self.selected_expiry_date = radio_btn.text()

    def on_expiry_radio_changed(self):
        checked_btn = self.expiry_radio_group.checkedButton()
        if checked_btn:
            selected_expiry = checked_btn.text()
            self.selected_expiry_date = selected_expiry
            # self.update_vol_fitting()
        self.tab_change_signal.emit(f"ui$tab$vol_fitting${self.selected_expiry_date}")
