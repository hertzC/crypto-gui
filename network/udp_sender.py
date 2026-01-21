import socket
from cpp_structs import UIHeader


class UDPSender():
    def __init__(self, host, port):
        super().__init__()
        
        self.host = host
        self.port = port
        self.socket = None

    def start(self):
        self.socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)

    def send(self, data):
        payload = UIHeader(message_code = 12, component_id = 3434, message_length = len(data), timestamp = 0).pack()
        payload = payload + data.encode('utf-8')

        print(f"Sending payload: {payload} {data} {len(data)}")

        self.socket.sendto(payload, (self.host, self.port))

