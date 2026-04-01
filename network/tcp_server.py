from PyQt6.QtNetwork import QTcpServer, QTcpSocket
from PyQt6.QtCore import QObject, pyqtSlot, pyqtSignal
from PyQt6.QtNetwork import QHostAddress
import sys
import logging
_logger = logging.getLogger(__name__)

class TCPServer(QObject):
    tcp_data_received_signal = pyqtSignal(int, str)
    client_id_disconnected_signal = pyqtSignal(int)

    def __init__(self, host: str, port: str):
        super().__init__()
        self.host = host
        self.port = int(port)
        self.clients = {}  # {QTcpSocket: client_id}
        self._id_count = 0

        # 1. Connect the core server signal

    @pyqtSlot()
    def start(self):
        self.tcp_server = QTcpServer(self)
        self.tcp_server.newConnection.connect(self._handle_new_connection)
        if not self.tcp_server.listen(QHostAddress(self.host), self.port):
            _logger.error("Failed to start server: %s", self.tcp_server.errorString())
            sys.exit(1)

    @pyqtSlot()
    def stop(self):
        if self.tcp_server.isListening():
            self.tcp_server.close()

        # Close all active client sockets
        for sock in list(self.clients.keys()):
            sock.close() 
            
        _logger.info("Server stopped.")

    @pyqtSlot()
    def _handle_new_connection(self):
        client_socket = self.tcp_server.nextPendingConnection()
        
        if client_socket:
            peer_address = client_socket.peerAddress().toString()
            peer_port = client_socket.peerPort()
            client_id = self._id_count
            self._id_count += 1
            self.clients[client_socket] = client_id

            _logger.info("[CONNECT] New client: %s %d", client_socket, client_id)

            # 2. Connect client socket signals
            client_socket.readyRead.connect(self._read_data_from_client)
            client_socket.disconnected.connect(self._handle_client_disconnect)
            
    @pyqtSlot()
    def _read_data_from_client(self):
        client_socket = self.sender() # Identify the socket that sent data

        client_id = self.clients[client_socket]
        _logger.debug("Reading data from client: %s %d", client_socket, client_id)
        if isinstance(client_socket, QTcpSocket):
            data = client_socket.readAll()
            _logger.debug("Received data from %s", client_socket)
            self.tcp_data_received_signal.emit(client_id, bytes(data).decode('utf-8'))

    @pyqtSlot()
    def _handle_client_disconnect(self):
        """Handles a client disconnection."""
        client_socket = self.sender()

        _logger.info("Client disconnected: %s", client_socket)
        if isinstance(client_socket, QTcpSocket):
            self.client_id_disconnected_signal.emit(self.clients[client_socket])
            client_id = self.clients.pop(client_socket, "UNKNOWN")
            client_socket.deleteLater()

    @pyqtSlot(bytes)
    def send(self, data: bytes):
        for client_socket in self.clients.keys():
            client_socket.write(data)