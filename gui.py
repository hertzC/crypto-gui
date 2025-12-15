import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QHBoxLayout,
    QTabWidget,
    QScrollArea
)
from PyQt6.QtCore import QDateTime, Qt, QThread, pyqtSlot, pyqtSignal
from windows.base_price_window import BasePriceWindow
from windows.instruments_info import InstrumentsInfoWindow
from windows.vol_fitting_window import VolFittingWindow
from windows.parameter_window import ParameterWindow
from windows.vol_fitting_param import VolFittingParamWindow
from windows.risk_window import RiskWindow
from network.tcp_client import TCPClient
import json
from cpp_structs import UIHeader, UI_MSG_TYPE_METADATA_UPDATE, MetadataUI, BasePriceUI, RiskUpdateUI, ParamUpdateUI, UI_MSG_TYPE_BASE_PRICE_UPDATE, UI_MSG_TYPE_RISK_UPDATE, UI_MSG_TYPE_PARAM_UPDATE, UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE, InstrumentInfoExpiryUI, VolFittingExpiryUI, UI_MSG_TYPE_VOL_FITTING_UPDATE
from cpp_structs import VolFittingUI
import traceback



class MultiWindowGUI(QMainWindow):
    send_tcp_data_signal = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        with open('network_config.json', 'r') as f:
            config = json.load(f)
        self.setWindowTitle("GUI")
        TCP_SERVER_IP = config['TCP_SERVER_IP']
        TCP_SERVER_PORT = config['TCP_SERVER_PORT']
        self.tcp_client = TCPClient(TCP_SERVER_IP, TCP_SERVER_PORT)
        self.thread = QThread()
        self.tcp_client.moveToThread(self.thread)
        self.thread.started.connect(self.tcp_client.start_connection)
        self.thread.finished.connect(self.thread.deleteLater)
        self.tcp_client.tcp_data_received.connect(self.on_tcp_data_received)
        self.send_tcp_data_signal.connect(self.tcp_client.send)
        self.thread.start()

        # Instantiate all sub-windows
        self.base_price_window = BasePriceWindow()
        self.instruments_info_window = InstrumentsInfoWindow()
        self.vol_fitting_window = VolFittingWindow()
        self.parameter_window = ParameterWindow()
        self.risk_window = RiskWindow()
        self.vol_fitting_param_window = VolFittingParamWindow()

        self.instruments_info_window.tab_change_signal.connect(self.send_message_to_router)
        self.vol_fitting_param_window.change_autofit_button_signal.connect(self.send_message_to_router)
        self.parameter_window.parameter_changed_signal.connect(self.send_message_to_router)


        # Show all windows
        # self.base_price_window.show()
        self.instruments_info_window.show()
        # self.vol_fitting_window.show()
        self.vol_fitting_param_window.show()
        # self.parameter_window.show()
        # self.risk_window.show()


    def send_message_to_router(self, message):
        self.send_tcp_data_signal.emit(message)

    def on_tcp_data_received(self, data):
        # print(f"Received TCP data: {len(data)}")
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)
            # print(f"Parsing header: {ui_header.message_code} {len(data)} {UI_MSG_TYPE_METADATA_UPDATE}")

            if ui_header.message_code == UI_MSG_TYPE_METADATA_UPDATE:
                metadata = MetadataUI()
                metadata.unpack(data[UIHeader.size:])
                self.update_metadata(metadata)
            elif ui_header.message_code == UI_MSG_TYPE_BASE_PRICE_UPDATE:
                # self.send_tcp_data_signal.emit("ui$start")
                base_price = BasePriceUI()
                base_price.unpack(data[UIHeader.size:])
                self.base_price_window.update_base_price(base_price)
            elif ui_header.message_code == UI_MSG_TYPE_RISK_UPDATE:
                risk_update = RiskUpdateUI()
                risk_update.unpack(data[UIHeader.size:])
                self.risk_window.update_risk(risk_update)
            elif ui_header.message_code == UI_MSG_TYPE_PARAM_UPDATE:
                param_update = ParamUpdateUI()
                param_update.unpack(data[UIHeader.size:])
                self.parameter_window.update_param_update(param_update)
            elif ui_header.message_code == UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE:
                instrument_info = InstrumentInfoExpiryUI()
                instrument_info.unpack(data[UIHeader.size:])
                self.instruments_info_window.update_instruments_info(instrument_info)
            elif ui_header.message_code == UI_MSG_TYPE_VOL_FITTING_UPDATE:
                vol_fitting = VolFittingUI()
                vol_fitting.unpack(data[UIHeader.size:])
                self.vol_fitting_window.update_vol_fitting(vol_fitting)
                self.vol_fitting_param_window.update_vol_fitting_param(vol_fitting)
        except Exception as e:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()

    def update_metadata(self, metadata: MetadataUI):
        if metadata.mIsSimulation == 1:
            self.instruments_info_window.set_simulation()
        print(f"Updating metadata: {metadata.mNumExpiries}")
        self.parameter_window.update_param_list(metadata.mParamCount, metadata.mParamNameValue)
        for expiry in range(metadata.mNumExpiries):
            self.instruments_info_window.add_expiry_dropdown(str(metadata.mExpiries[expiry]))
            self.vol_fitting_window.add_expiry_dropdown(str(metadata.mExpiries[expiry]))
            self.risk_window.add_expiry(str(metadata.mExpiries[expiry]))
            self.vol_fitting_param_window.add_expiry(str(metadata.mExpiries[expiry]))
            self.vol_fitting_window.update()
            self.risk_window.update()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    gui = MultiWindowGUI()
    sys.exit(app.exec())
