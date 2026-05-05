import logging
import sys
from PyQt6.QtCore import QObject, pyqtSlot, pyqtSignal
from PyQt6.QtNetwork import QTcpSocket
from cpp_structs import UIHeader

_logger = logging.getLogger(__name__)


class TCPClient(QObject):
    tcp_data_received = pyqtSignal(bytes)
    connection_status_changed = pyqtSignal(bool)

    def __init__(self, host: str, port: str):
        super().__init__()
        self.host = host
        self.port = int(port)
        self.pending_data = bytearray()

    @pyqtSlot()
    def start_connection(self) -> None:
        self.socket = QTcpSocket()
        self.socket.readyRead.connect(self.read_data)
        self.socket.connected.connect(self.on_connected)
        self.socket.disconnected.connect(self.on_disconnected)
        self.socket.connectToHost(self.host, self.port)

    @pyqtSlot()
    def on_connected(self) -> None:
        _logger.info("Connected to the server!")
        self.socket.write(b"ui$start")
        self.connection_status_changed.emit(True)

    @pyqtSlot()
    def on_disconnected(self) -> None:
        _logger.info("Disconnected from the server.")
        self.connection_status_changed.emit(False)

    @pyqtSlot()
    def read_data(self) -> None:
        data = self.socket.readAll().data()
        self.pending_data.extend(data)
        while len(self.pending_data) >= UIHeader.size:
            ui_header = UIHeader()
            ui_header.unpack(bytes(self.pending_data[:UIHeader.size]))
            _logger.debug("Parsing header: %d %d", ui_header.message_code, ui_header.message_length)
            packet_length = ui_header.message_length
            if packet_length < 0 or packet_length > 1_000_000:
                _logger.error("Corrupt header: message_length=%d — resetting buffer", packet_length)
                self.pending_data.clear()
                return
            total = packet_length + UIHeader.size
            if len(self.pending_data) < total:
                return
            packet = bytes(self.pending_data[:total])
            self.tcp_data_received.emit(packet)
            del self.pending_data[:total]

    @pyqtSlot(QTcpSocket.SocketError)
    def on_error(self, socket_error: QTcpSocket.SocketError) -> None:
        _logger.error("Socket error: %s (Code: %s)", self.socket.errorString(), socket_error.name)
        self.socket.close()
        sys.exit(1)

    @pyqtSlot(str)
    def send(self, message: str) -> None:
        message = message + "/"
        self.socket.write(message.encode('utf-8'))
        _logger.debug("Sent message to router: %s", message)
