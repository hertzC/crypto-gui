from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtNetwork import QUdpSocket, QHostAddress
class UDPWorker(QObject):
    """
    A worker that runs in a separate thread to listen for UDP packets.
    Emits a signal with the received data.
    """

    udp_data_received = pyqtSignal(bytes)

    def __init__(self, host, port):
        super().__init__()
        self.host = QHostAddress(host)
        self.port = int(port)
        self.running = False
        self.socket = None

    def run(self):
        """
        Starts the UDP listener loop.
        """
        self.udp_socket = QUdpSocket(self)
        
        # IMPORTANT: The socket is created and bound in the new thread!
        if not self.udp_socket.bind(self.host, self.port):
             print(f"Error binding UDP socket: {self.udp_socket.errorString()}")
             return

        # Connect the readyRead signal to a slot (method)
        self.udp_socket.readyRead.connect(self.read_pending_datagrams)
        print(f"UDP worker started on {self.host}:{self.port}")


    def read_pending_datagrams(self):
        while self.udp_socket.hasPendingDatagrams():
            # Get the data and sender info
            datagram, host, port = self.udp_socket.readDatagram(self.udp_socket.pendingDatagramSize())
            self.udp_data_received.emit(bytes(datagram))

    def stop(self):
        if self.udp_socket:
            self.udp_socket.close()

