from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PyQt6.QtCore import pyqtSignal
from windows.vol_params_table import VolParamsTable
from cpp_structs import VolFittingUI, VolFittingExpiryUI

class VolFittingParamWindow(QWidget):
    vol_fitting_param_table = {}
    autofit_button = {}
    change_autofit_button_signal = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vol Fitting Param")
        self.setGeometry(100, 100, 900, 600)

        self.vol_fitting_param_layout = QVBoxLayout(self)
        # self.vol_fitting_param_table = VolParamsTable()
        # self.vol_fitting_param_layout.addWidget(self.vol_fitting_param_table)

    def on_autofit_button_clicked(self, button: QPushButton, expiry: str):
        self.change_autofit_button_signal.emit(f"vol-fit$autofit${expiry}${'true' if button.text() == 'ManualFitting' else 'false'}")

    def add_expiry(self, expiry: str):
        expiry_layout = QHBoxLayout()
        expiry_layout.addWidget(QLabel(expiry))
        self.autofit_button[expiry] = QPushButton("AutoFitting")
        self.autofit_button[expiry].clicked.connect(lambda _checked=False, expiry=expiry: self.on_autofit_button_clicked(self.autofit_button[expiry], expiry))
        expiry_layout.addWidget(self.autofit_button[expiry])
        self.vol_fitting_param_layout.addLayout(expiry_layout)
        self.vol_fitting_param_table[expiry] = VolParamsTable()
        self.vol_fitting_param_table[expiry].vol_param_changed_signal.connect(lambda message: self.change_autofit_button_signal.emit(message))
        self.vol_fitting_param_layout.addWidget(self.vol_fitting_param_table[expiry])

    def update_vol_fitting_param(self, vol_fitting_param_all: VolFittingUI):
        print(f"Updating vol fitting param for {vol_fitting_param_all.mCount} expiries")
        for index in range(int(vol_fitting_param_all.mCount)):
            vol_fitting_param_expiry = vol_fitting_param_all.mVolFittingExpiry[index]
            if str(vol_fitting_param_expiry.mExpiryDate) not in self.autofit_button:
                continue
            button = self.autofit_button[str(vol_fitting_param_expiry.mExpiryDate)]
            button.setText("AutoFitting" if vol_fitting_param_expiry.mIsVolFittingAuto == 1 else "ManualFitting")
            print(f"Updating vol fitting param for expiry: {vol_fitting_param_expiry.mExpiryDate}")
            if str(vol_fitting_param_expiry.mExpiryDate) == "20240229":
                print(f"Vol fitting param: {vol_fitting_param_expiry.mVolParamsFitted}")
                print(f"Vol fitting param: {vol_fitting_param_expiry.mVolParamsFair}")
            self.vol_fitting_param_table[str(vol_fitting_param_expiry.mExpiryDate)].update_params(str(vol_fitting_param_expiry.mExpiryDate), vol_fitting_param_expiry.mVolParamsFitted, vol_fitting_param_expiry.mVolParamsFair)