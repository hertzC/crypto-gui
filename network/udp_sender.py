import logging
import socket
from cpp_structs import UIHeader

_logger = logging.getLogger(__name__)


class UDPSender:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.socket = None

    def start(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(self, data):
        payload = UIHeader(message_code=12, component_id=1, message_length=len(data), timestamp=0).pack()
        payload = payload + data.encode('utf-8')
        _logger.debug("Sending payload: %s %s %d", payload, data, len(data))
        self.socket.sendto(payload, (self.host, self.port))

