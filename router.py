import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QLabel,
    QHBoxLayout,
    QHeaderView,
    QTabWidget
)
from PyQt6.QtCore import QThread, pyqtSlot
from udp_worker import UDPWorker
from udp_sender import UDPSender
from parser import Parser
from cpp_structs import BasePriceUI
from instruments_greek_window import InstrumentsGreekWindow
from base_price_window import BasePriceWindow
from instruments_info_window import InstrumentsInfoWindow

# --- Configuration ---
UDP_IP = "127.0.0.1"  # Listen on localhost
UDP_PORT = 25005      # Port to listen on
UDP_SEND_IP = "127.0.0.1"
UDP_SEND_PORT = 35005

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BTCUSD Deribit Options Chain")
        self.setGeometry(100, 100, 900, 600)

        # --- Member Variables ---
        self.thread = None
        self.worker = None

        # --- UI Setup ---
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.parser = Parser()
        self.udp_sender = UDPSender(UDP_SEND_IP, UDP_SEND_PORT)

        # Status and Control Bar
        control_layout = QHBoxLayout()
        self.status_label = QLabel("Status: Not Listening")
        self.start_button = QPushButton("Start Listening")
        self.start_button.clicked.connect(self.start_listener)
        # self.stop_button = QPushButton("Stop Listening")
        # self.stop_button.setEnabled(False)
        

        self.tabs = QTabWidget()
        self.base_price_window = BasePriceWindow()
        self.tab_instrument_info = InstrumentsInfoWindow()
        self.tab_instruments_greek = InstrumentsGreekWindow()

        self.tabs.addTab(self.base_price_window, "Base Price")
        self.tabs.addTab(self.tab_instrument_info, "Instrument Info")
        self.tabs.addTab(self.tab_instruments_greek, "Instruments Greek")

        self.tabs.currentChanged.connect(self.handle_tab_switched)
        self.tab_instrument_info.tab_change_signal.connect(self.handle_expiry_radio_changed)
        

        self.parser.base_price_signal.connect(self.update_base_price)
        self.parser.instruments_greek_signal.connect(self.update_instruments_greek)
        self.parser.instruments_params_signal.connect(self.update_instruments_params)
        self.parser.start_ui_info_signal.connect(self.update_start_ui_info)

        self.layout.addWidget(self.tabs)

        control_layout.addWidget(self.status_label)
        control_layout.addStretch()
        control_layout.addWidget(self.start_button)
        # control_layout.addWidget(self.stop_button)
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

    def start_listener(self):
        """
        Creates and starts the UDP worker thread.
        """
        self.udp_sender.send("ui-start")

    def stop_listener(self):
        """
        Stops the UDP worker thread.
        """
        # if self.thread and self.thread.isRunning():
        #     self.worker.stop()
        #     self.thread.quit()
        #     self.thread.wait() # Wait for the thread to finish cleanly

        # self.start_button.setEnabled(True)
        # self.stop_button.setEnabled(False)
        # self.update_status("Status: Not Listening")


    def update_base_price(self, base_price):
        self.base_price_window.update_base_price(base_price)

    def update_instruments_greek(self, instruments_greek):
        self.tab_instruments_greek.update_instruments_greek(instruments_greek)

    def update_instruments_params(self, instruments_params):
        self.tab_instrument_info.update_instruments_params(instruments_params)

    def handle_expiry_radio_changed(self, tab_code):
        self.udp_sender.send(tab_code)

    def handle_tab_switched(self, index):
        tab_text = self.tabs.tabText(index)
        tab_code = ""
        if tab_text == "Instrument Info":
            tab_code = "ui-tab-instrument_info"
            expiryDate = self.tab_instrument_info.selected_expiry_date
            tab_code = f"{tab_code}-{expiryDate}"
        elif tab_text == "Instruments Greek":
            tab_code = "ui-tab-instruments_greek"
            expiryDate = self.tab_instruments_greek.selected_expiry_date
            tab_code = f"{tab_code}-{expiryDate}"
        elif tab_text == "Base Price":
            tab_code = "ui-tab-base_price"
        self.udp_sender.send(tab_code)

    def update_start_ui_info(self, start_ui_info):
        print(f"Updating start UI info: {start_ui_info}")
        self.setWindowTitle(f"Deribit Options Chain - {str(start_ui_info.mUnderlying.decode('utf-8'))}")
        for expiry in range(start_ui_info.mNumExpiries):
            self.tab_instrument_info.add_expiry_radio_button(start_ui_info.mExpiries[expiry])
            self.tab_instrument_info.repaint()
            # self.tab_instruments_greek.add_expiry_radio_button(start_ui_info.mExpiries[expiry])
            # self.tab_instruments_greek.repaint()

    @pyqtSlot(str)
    def update_status(self, message):
        """Updates the status label."""
        self.status_label.setText(message)

    def closeEvent(self, event):
        """
        Ensure the worker thread is stopped when the window is closed.
        """
        self.stop_listener()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
