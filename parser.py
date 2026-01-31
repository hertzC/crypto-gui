from cpp_structs import (
    UIHeader,
    BasePriceExpiryUI,
    BasePriceUI,
    UI_MSG_TYPE_BASE_PRICE_UPDATE,
    InstrumentInfoExpiryUI,
    UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE,
    MetadataUI,
    UI_MSG_TYPE_METADATA_UPDATE,
    VolFittingExpiryUI,
    VolFittingUI,
    VolParamsUI,
    UI_MSG_TYPE_VOL_FITTING_UPDATE,
    ParamUpdateUI,
    UI_MSG_TYPE_PARAM_UPDATE,
    RiskUpdateUI,
    UI_MSG_TYPE_RISK_UPDATE,
    InstrumentSymbolMapUI,
    UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE
)
from PyQt6.QtCore import QObject, pyqtSlot, pyqtSignal
import traceback
from network.udp_sender import UDPSender
from network.tcp_server import TCPServer

class Parser(QObject):
    send_tcp_data_signal = pyqtSignal(bytes)
    client_id_to_expiry = {}
    def __init__(self, udp_sender: UDPSender):
        super().__init__()
        self.udp_sender = udp_sender

    @pyqtSlot(int,str)
    def receive_tcp_data(self, client_id: int, data: str):
        command = data.split('$')
        print(f"Received TCP data: {data} {command}")
        if command[0] == "ui" and command[1] == "instrument_info":
            self.client_id_to_expiry[client_id] = command[2]
            all_expiry_dates = ','.join(list(self.client_id_to_expiry.values()))
            print(f"Sending instrument info to all clients: {all_expiry_dates}")
            self.udp_sender.send(f"ui$instrument_info${all_expiry_dates}")
        else:
            self.udp_sender.send(data)


    @pyqtSlot(int)
    def client_id_disconnected(self, client_id: int):
        print(f"Client {client_id} disconnected")
        self.client_id_to_expiry.pop(client_id, None)  # Use default to avoid KeyError if not in dict

    @pyqtSlot(bytes)
    def parse(self, data):
        ## receive data from udp worker
        # print(f"Parsing data (bytes, len={len(data)}): {data[:64]}{'...' if len(data)>64 else ''}")
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)
            print(f"Parsing header: {ui_header.message_code} {len(data)}")
            self.send_tcp_data_signal.emit(data)
            # if ui_header.message_code == UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE:
            #     self.parse_instruments_info(ui_header.timestamp, data[UIHeader.size:])
            # else:

        except Exception as e:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()