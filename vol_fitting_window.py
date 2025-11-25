import pyqtgraph as pg
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QButtonGroup, QRadioButton, QPushButton
from PyQt6.QtCore import pyqtSignal

class VolFittingWindow(QWidget):
    selected_expiry_date = 0
    tab_change_signal = pyqtSignal(str)
    # left_limit = 100000
    # right_limit = 0
    # top_limit = 0
    # bottom_limit = 100000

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
        # Set up legend for 3 colors: Red (IV), Green (Fitted IV), Blue (Fair IV)
        self.legend = self.vol_fitting_plot.addLegend(offset=(10,10))

    def update_vol_fitting(self, timestamp, vol_fitting):
        # print(f"Updating vol fitting for expiry date: {timestamp} {vol_fitting.mExpiryDate} {vol_fitting.mCount}")
        if vol_fitting.mCount > 59:
            print(f"Vol fitting count is too high: {vol_fitting.mCount}")
            return
        self.selected_expiry_date = vol_fitting.mExpiryDate
        # Add left and right x-axis limits to the plot based on the strikes data
        # self.left_limit = min(self.left_limit, min(vol_fitting.mStrikes[:vol_fitting.mCount]))
        # self.right_limit = max(self.right_limit, max(vol_fitting.mStrikes[:vol_fitting.mCount]))
        # self.top_limit = max(self.top_limit, max(vol_fitting.mIv[:vol_fitting.mCount]),max(vol_fitting.mFairIv[:vol_fitting.mCount]))
        # self.bottom_limit = min(self.bottom_limit, min(vol_fitting.mIv[:vol_fitting.mCount]),min(vol_fitting.mFairIv[:vol_fitting.mCount]))
        self.vol_fitting_plot.clear()  # Clear the existing plot
        # print(f"Plotting vol fitting for expiry date: {vol_fitting.mExpiryDate} {vol_fitting.mCount} {vol_fitting.mStrikes[:vol_fitting.mCount]} {vol_fitting.mIv[:vol_fitting.mCount]} {vol_fitting.mFairIv[:vol_fitting.mCount]}")
        # self.vol_fitting_plot.setXRange(self.left_limit, self.right_limit, padding=0.05)
        # self.vol_fitting_plot.setYRange(self.bottom_limit, self.top_limit, padding=0.05)

        strikes = vol_fitting.mStrikes[:vol_fitting.mCount]
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mTargetIvBid[:vol_fitting.mCount],
            pen=None,
            symbol='t1',  # triangle up
            symbolPen='r',
            symbolBrush='r',
            symbolSize=4,
            name='IV Bid'
        )
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mTargetIvAsk[:vol_fitting.mCount],
            pen=None,
            symbol='t',  # triangle down
            symbolPen='b',
            symbolBrush='b',
            symbolSize=4,
            name='IV Ask'
        )
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mFittedIv[:vol_fitting.mCount],
            pen='g',
            name='Fitted IV'
        )
        self.vol_fitting_plot.plot(
            strikes,
            vol_fitting.mFairIv[:vol_fitting.mCount],
            pen='b',
            name='Fair IV'
        )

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
