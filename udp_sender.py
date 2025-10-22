import socket
from PyQt6.QtCore import QObject
from cpp_structs import UIHeader


class UDPSender(QObject):
    def __init__(self, host, port):
        super().__init__()
        self.socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.host = host
        self.port = port

    def send(self, data):
        payload = UIHeader(message_code = 12, component_id = 1, message_length = len(data), timestamp = 0).pack()
        payload = payload + data.encode('utf-8')

        print(f"Sending payload: {payload}")

        xx = UIHeader()
        xx.unpack(payload[:UIHeader.size])
        print(xx, str(payload[UIHeader.size:]))

        self.socket.sendto(payload, (self.host, self.port))