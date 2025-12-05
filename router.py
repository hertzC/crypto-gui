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
from PyQt6.QtCore import QDateTime, Qt, QThread, pyqtSlot
from udp_worker import UDPWorker
from udp_sender import UDPSender
from parser import Parser
from windows.base_price_window import BasePriceWindow
from windows.instruments_info import InstrumentsInfoWindow
from windows.vol_fitting_window import VolFittingWindow
from windows.parameter_window import ParameterWindow
from windows.risk_window import RiskWindow
# --- Configuration ---
UDP_IP = "127.0.0.1"  # Listen on localhost
UDP_PORT = 25006      # Port to listen on
UDP_SEND_IP = "127.0.0.1"
UDP_SEND_PORT = 35006

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BTCUSD Deribit Options Chain")
        self.resize(1400, 900)  # Add this line
        # self.showFullScreen()

        # --- Member Variables ---
        self.thread = None
        self.worker = None

        # --- UI Setup ---
        # Use a scroll area as the central widget to allow content to scroll
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setCentralWidget(scroll_area)
        
        self.central_widget = QWidget()
        scroll_area.setWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.parser = Parser()
        self.udp_sender = UDPSender(UDP_SEND_IP, UDP_SEND_PORT)

        # Status and Control Bar
        control_layout = QHBoxLayout()
        self.status_label = QLabel("Status: Not Listening")
        self.updated_time_label = QLabel("Last Updated: 00:00:00")
        self.request_metadata_button = QPushButton("Request Metadata")
        self.request_metadata_button.clicked.connect(self.request_metadata)
        

        self.tabs = QTabWidget()
        self.base_price_window = BasePriceWindow()
        self.tab_instrument_info = InstrumentsInfoWindow(self.geometry())

        self.tabs.addTab(self.base_price_window, "Base Price")
        self.tabs.addTab(self.tab_instrument_info, "Instrument Info")

        self.tabs.currentChanged.connect(self.handle_tab_switched)
        self.tab_instrument_info.tab_change_signal.connect(self.handle_expiry_radio_changed)

        self.vol_fitting_window = VolFittingWindow()
        self.vol_fitting_window.tab_change_signal.connect(self.handle_expiry_radio_changed)
        self.tabs.addTab(self.vol_fitting_window, "Vol Fitting")
        self.parameter_window = ParameterWindow(self.geometry())
        self.tabs.addTab(self.parameter_window, "Parameters")
        self.parameter_window.parameter_changed_signal.connect(self.handle_parameter_changed)
        self.parser.param_list_signal.connect(self.parameter_window.update_param_list)
        self.parser.param_update_signal.connect(self.parameter_window.update_param_update)

        self.risk_window = RiskWindow(self.geometry())
        self.tabs.addTab(self.risk_window, "Risk")
        self.parser.risk_update_signal.connect(self.risk_window.update_risk)

        self.parser.base_price_signal.connect(self.update_base_price)
        self.parser.instruments_info_signal.connect(self.update_instruments_info)
        self.parser.metadata_signal.connect(self.update_metadata)
        self.parser.vol_fitting_signal.connect(self.update_vol_fitting)
        self.layout.addWidget(self.tabs)

        control_layout.addWidget(self.status_label)
        control_layout.addWidget(self.updated_time_label)
        control_layout.addStretch()
        control_layout.addWidget(self.request_metadata_button)
        self.layout.addLayout(control_layout)

        # Start the UDP worker thread
        self.thread = QThread()
        print(f"Starting listener on {UDP_IP}:{UDP_PORT}")
        self.worker = UDPWorker(UDP_IP, UDP_PORT, self.parser)
        self.worker.moveToThread(self.thread)

        # Connect signals from worker to slots in the main thread
        # self.worker.data_received.connect(self.update_table)
        # self.worker.error_occurred.connect(self.update_status)
        self.thread.started.connect(self.worker.run)
        self.thread.finished.connect(self.thread.deleteLater)

        self.thread.start()
        self.update_status(f"Listening on {UDP_IP}:{UDP_PORT}")
        # self.stop_button.clicked.connect(self.stop_listener)

    def request_metadata(self):
        """
        Creates and starts the UDP worker thread.
        """
        self.udp_sender.send("ui$start")
        self.update_status("Requesting metadata...")

    def update_base_price(self, timestamp, base_price):
        self.base_price_window.update_base_price(timestamp, base_price)
        self.update_time_label(timestamp)

    def update_instruments_info(self, timestamp, instruments_info):
        self.tab_instrument_info.update_instruments_info(timestamp, instruments_info)
        self.update_time_label(timestamp)

    def update_vol_fitting(self, timestamp, vol_fitting):
        self.vol_fitting_window.update_vol_fitting(timestamp, vol_fitting)
        self.update_time_label(timestamp)

    def handle_expiry_radio_changed(self, tab_code):
        self.udp_sender.send(tab_code)

    def handle_tab_switched(self, index):
        tab_text = self.tabs.tabText(index)
        tab_code = ""
        if tab_text == "Instrument Info":
            tab_code = "ui$tab$instrument_info"
            expiryDate = self.tab_instrument_info.selected_expiry_date
            tab_code = f"{tab_code}${expiryDate}"
        elif tab_text == "Instruments Greek":
            tab_code = "ui$tab$instruments_greek"
            expiryDate = self.tab_instruments_greek.selected_expiry_date
            tab_code = f"{tab_code}${expiryDate}"
        elif tab_text == "Base Price":
            tab_code = "ui$tab$base_price"
        elif tab_text == "Vol Fitting":
            tab_code = "ui$tab$vol_fitting"
            expiryDate = self.vol_fitting_window.selected_expiry_date
            tab_code = f"{tab_code}${expiryDate}"
        elif tab_text == "Parameters":
            tab_code = "ui$tab$param"
        elif tab_text == "Risk":
            tab_code = "ui$tab$risk"
        self.udp_sender.send(tab_code)

    def handle_parameter_changed(self, parameterChangeMessage):
        self.udp_sender.send(parameterChangeMessage)

    def update_metadata(self, metadata):
        self.update_status(f"Metadata received: {metadata.mUnderlying.decode('utf-8')}")
        self.setWindowTitle(f"Deribit Options Chain - {str(metadata.mUnderlying.decode('utf-8'))}")
        if metadata.mIsSimulation == 1:
            self.tab_instrument_info.set_simulation()
        for expiry in range(metadata.mNumExpiries):
            self.tab_instrument_info.add_expiry_dropdown(str(metadata.mExpiries[expiry]))
            self.tab_instrument_info.update()
            self.vol_fitting_window.add_expiry_dropdown(str(metadata.mExpiries[expiry]))
            self.vol_fitting_window.update()
            self.risk_window.add_expiry(str(metadata.mExpiries[expiry]))
            self.risk_window.update()

    @pyqtSlot(str)
    def update_status(self, message):
        """Updates the status label."""
        self.status_label.setText(message)

    
    @pyqtSlot(str)
    def update_time_label(self, timestamp):
        self.updated_time_label.setText(f"Last Updated: {QDateTime.fromSecsSinceEpoch(timestamp, Qt.TimeSpec.UTC).toString('yyyy/MM/dd HH:mm:ss')}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
