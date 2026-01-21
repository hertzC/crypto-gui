import sys
from PyQt6.QtCore import QObject, pyqtSlot, pyqtSignal
from PyQt6.QtNetwork import QTcpSocket
from cpp_structs import UIHeader


class TCPClient(QObject):
    tcp_data_received = pyqtSignal(bytes)
    def __init__(self, host: str, port: str):
        super().__init__()
        self.host = host
        self.port = int(port)
        self.pending_data = []

    @pyqtSlot()
    def start_connection(self):
        self.socket = QTcpSocket()
        self.socket.readyRead.connect(self.read_data)
        self.socket.connected.connect(self.on_connected)
        self.socket.disconnected.connect(self.on_disconnected)
        self.socket.connectToHost(self.host, self.port)

    @pyqtSlot()
    def on_connected(self):
        print("Connected to the server!")
        # Send "ui$start" when connected
        self.socket.write(b"ui$start")

    @pyqtSlot()
    def on_disconnected(self):
        print("Disconnected from the server.")

    @pyqtSlot()
    def read_data(self):
        data = self.socket.readAll().data()
        # print(f"Reading data..  {len(data)}")
        self.pending_data.extend(data)
        while True:
            # print(f"Pending data: {len(self.pending_data)}")
            if len(self.pending_data) < UIHeader.size:
                return
            header_bytes = self.pending_data[:UIHeader.size]
            # print(f"Header bytes: {header_bytes}")
            ui_header = UIHeader()
            ui_header.unpack(bytes(header_bytes))
            print(f"Parsing header: {ui_header.message_code} {ui_header.message_length}")
            packet_length = ui_header.message_length
            if len(self.pending_data) < packet_length + UIHeader.size:
                return
            packet = self.pending_data[:packet_length + UIHeader.size]
            # print(f"Emitting packet: {len(packet)}")
            self.tcp_data_received.emit(bytes(packet))
            self.pending_data = self.pending_data[packet_length + UIHeader.size:]

    @pyqtSlot(QTcpSocket.SocketError)
    def on_error(self, socket_error):
        error_string = self.socket.errorString()
        print(f"Error: {error_string} (Code: {socket_error.name})")
        self.socket.close()
        sys.exit(1)

    @pyqtSlot(str)
    def send(self, message):
        message = message+"/"
        self.socket.write(message.encode('utf-8'))
        print(f"Sent message to router: {message}")

