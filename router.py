import sys
import signal
from network.udp_worker import UDPWorker
from network.udp_sender import UDPSender
from parser import Parser
from network.tcp_server import TCPServer
from PyQt6.QtCore import QThread, QCoreApplication
import json
import threading

class Router():
    def __init__(self):
        with open('network_config.json', 'r') as f:
            config = json.load(f)
        UDP_IP = config['UDP_IP']
        UDP_PORT = config['UDP_PORT']
        UDP_SEND_IP = config['UDP_SEND_IP']
        UDP_SEND_PORT = config['UDP_SEND_PORT']
        TCP_SERVER_IP = config['TCP_SERVER_IP']
        TCP_SERVER_PORT = config['TCP_SERVER_PORT']
        
        self.tcp_server = TCPServer(TCP_SERVER_IP, TCP_SERVER_PORT)
        self.udp_worker = UDPWorker(UDP_IP, UDP_PORT)
        self.udp_sender = UDPSender(UDP_SEND_IP, UDP_SEND_PORT)
        self.parser = Parser(self.udp_sender)
        self.parser.send_tcp_data_signal.connect(self.tcp_server.send)

        
        # Start the UDP worker thread using standard Python threading
        print(f"Starting listener on {UDP_IP}:{UDP_PORT}")
        self.thread = QThread()
        self.udp_worker.moveToThread(self.thread)
        self.thread.started.connect(self.udp_worker.run)
        self.thread.finished.connect(self.thread.deleteLater)
        self.udp_worker.udp_data_received.connect(self.parser.parse)

        self.thread_tcp = QThread()
        self.tcp_server.moveToThread(self.thread_tcp)
        self.thread_tcp.started.connect(self.tcp_server.start)
        self.thread_tcp.finished.connect(self.thread_tcp.deleteLater)
        self.tcp_server.tcp_data_received_signal.connect(self.parser.receive_tcp_data)
        self.tcp_server.client_id_disconnected_signal.connect(self.parser.client_id_disconnected)

    def handle_sigint(self, signum, frame):
        print("Received SIGINT (Ctrl+C), shutting down cleanly...")
        # self.udp_worker.stop()
        # self.tcp_server.stop()
        self.thread.quit()
        self.thread_tcp.quit()
        sys.exit(0)

    def start(self):
        self.thread.start()
        self.thread_tcp.start()
        self.udp_sender.start()
        # self.udp_sender.send("ui$start")


        signal.signal(signal.SIGINT, self.handle_sigint)

if __name__ == "__main__":
    app = QCoreApplication(sys.argv)
    router = Router()
    router.start()
    sys.exit(app.exec())
