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
import logging
from network.udp_sender import UDPSender

_logger = logging.getLogger(__name__)


class Parser(QObject):
    send_tcp_data_signal = pyqtSignal(bytes)

    def __init__(self, udp_sender: UDPSender):
        super().__init__()
        self.udp_sender = udp_sender
        self.client_id_to_expiry = {}

    @pyqtSlot(int, str)
    def receive_tcp_data(self, client_id: int, data: str):
        command = data.split('$')
        _logger.info("Received TCP data: %s %s", data, command)
        if command[0] == "ui" and command[1] == "instrument_info":
            self.client_id_to_expiry[client_id] = command[2]
            all_expiry_dates = ','.join(list(self.client_id_to_expiry.values()))
            _logger.info("Sending instrument info to all clients: %s", all_expiry_dates)
            self.udp_sender.send(f"ui$instrument_info${all_expiry_dates}")
        else:
            self.udp_sender.send(data)

    @pyqtSlot(int)
    def client_id_disconnected(self, client_id: int):
        _logger.info("Client %d disconnected", client_id)
        self.client_id_to_expiry.pop(client_id, None)

    @pyqtSlot(bytes)
    def parse(self, data):
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)
            _logger.debug("Parsing header: %d %d", ui_header.message_code, len(data))
            self.send_tcp_data_signal.emit(data)
        except Exception:
            _logger.exception("Error in UIHeader.from_bytes or data unpacking")