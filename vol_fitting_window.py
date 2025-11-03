import pyqtgraph as pg
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QButtonGroup, QRadioButton

class VolFittingWindow(QWidget):
    selected_expiry_date = 0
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

    def update_vol_fitting(self, timestamp, vol_fitting):
        print(f"Updating vol fitting for expiry date: {timestamp} {vol_fitting.mExpiryDate} {vol_fitting.mCount}")
        self.selected_expiry_date = vol_fitting.mExpiryDate
        self.vol_fitting_plot.plot(vol_fitting.mStrikes, vol_fitting.mIv, color='r')
        self.vol_fitting_plot.plot(vol_fitting.mStrikes, vol_fitting.mFairIv, color='b')
        self.vol_fitting_plot.update()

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
            self.update_vol_fitting()
        self.tab_change_signal.emit(f"ui-tab-vol_fitting-{self.selected_expiry_date}")