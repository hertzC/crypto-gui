import socket
import json
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot
from parser import Parser

class UDPWorker(QObject):
    """
    A worker that runs in a separate thread to listen for UDP packets.
    Emits a signal with the received data.
    """
    error_occurred = pyqtSignal(str)

    def __init__(self, host, port, parser):
        super().__init__()
        self.host = host
        self.port = port
        self.running = False
        self.socket = None
        self.parser = parser


    @pyqtSlot()
    def run(self):
        """
        Starts the UDP listener loop.
        """
        self.running = True
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # Set a timeout so the socket doesn't block forever and can be stopped
            self.socket.settimeout(1.0)
            self.socket.bind((self.host, self.port))
        except Exception as e:
            self.error_occurred.emit(f"Socket Error: {e}")
            self.running = False
            return

        while self.running:
            try:
                data, addr = self.socket.recvfrom(2000)  # buffer size is 1024 bytes
                if data:
                    try:
                        # Decode and parse the JSON data
                        # decoded_data = data.decode('utf-8')
                        # payload = json.loads(decoded_data)
                        self.parser.parse(data)
                        # self.data_received.emit(payload)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Ignore malformed packets
                        pass
            except socket.timeout:
                # This allows the loop to check self.running periodically
                continue
            except Exception as e:
                self.error_occurred.emit(f"Receiving Error: {e}")

        if self.socket:
            self.socket.close()

    def stop(self):
        self.running = False

