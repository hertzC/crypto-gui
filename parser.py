from cpp_structs import UIHeader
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
        # The TCP client appends '/' as a message terminator. When the GUI
        # sends multiple messages in rapid succession (e.g. a batch parameter
        # edit), TCP coalesces them into a single read here, so a single
        # `data` payload can contain several '/'-terminated commands. Split
        # them and process each independently — otherwise the C++ peer only
        # honors the first command in the blob and silently drops the rest.
        for raw in data.split('/'):
            message = raw.strip()
            if not message:
                continue
            self._dispatch_message(client_id, message)

    def _dispatch_message(self, client_id: int, message: str) -> None:
        command = message.split('$')
        _logger.info("Received TCP data: %s %s", message, command)
        if len(command) >= 3 and command[0] == "ui" and command[1] == "instrument_info":
            self.client_id_to_expiry[client_id] = command[2]
            all_expiry_dates = ','.join(list(self.client_id_to_expiry.values()))
            _logger.info("Sending instrument info to all clients: %s", all_expiry_dates)
            self.udp_sender.send(f"ui$instrument_info${all_expiry_dates}")
        else:
            self.udp_sender.send(message)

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