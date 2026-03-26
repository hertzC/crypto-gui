import json
import logging
import signal
import sys

from PyQt6.QtCore import QThread, QCoreApplication

from network.udp_worker import UDPWorker
from network.udp_sender import UDPSender
from parser import Parser
from network.tcp_server import TCPServer

_logger = logging.getLogger(__name__)


def load_network_config() -> dict:
    """Load network config, extracting UDP ports from sim's iconfig.json."""
    with open('network_config.json', 'r') as f:
        config = json.load(f)

    # Read UDP ports from sim iconfig.json (single source of truth)
    sim_config_path = config.get('SIM_CONFIG')
    if sim_config_path:
        with open(sim_config_path, 'r') as f:
            sim_config = json.load(f)
        mcast = sim_config['mcast_channel_details'][0]
        # Sim sender → router listens on
        config['UDP_IP'] = mcast['sender']['address']
        config['UDP_PORT'] = mcast['sender']['port']
        # Sim receiver ← router sends to
        config['UDP_SEND_IP'] = mcast['receiver']['address']
        config['UDP_SEND_PORT'] = mcast['receiver']['port']
        print(f"UDP config from {sim_config_path}: "
              f"listen={config['UDP_IP']}:{config['UDP_PORT']}, "
              f"send={config['UDP_SEND_IP']}:{config['UDP_SEND_PORT']}")
    else:
        # Fallback: use explicit UDP settings from network_config.json
        print("Warning: No SIM_CONFIG path, using explicit UDP_IP/UDP_PORT from network_config.json")

    return config


class Router:
    def __init__(self):
        config = load_network_config()

        self.tcp_server = TCPServer(config['TCP_SERVER_IP'], config['TCP_SERVER_PORT'])
        self.udp_worker = UDPWorker(config['UDP_IP'], config['UDP_PORT'])
        self.udp_sender = UDPSender(config['UDP_SEND_IP'], config['UDP_SEND_PORT'])
        self.parser = Parser(self.udp_sender)
        self.parser.send_tcp_data_signal.connect(self.tcp_server.send)

        _logger.info("Starting listener on %s:%s", config['UDP_IP'], config['UDP_PORT'])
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
        _logger.info("Received SIGINT (Ctrl+C), shutting down cleanly...")
        self.thread.quit()
        self.thread_tcp.quit()
        sys.exit(0)

    def start(self):
        self.thread.start()
        self.thread_tcp.start()
        self.udp_sender.start()
        signal.signal(signal.SIGINT, self.handle_sigint)

if __name__ == "__main__":
    app = QCoreApplication(sys.argv)
    router = Router()
    router.start()
    sys.exit(app.exec())
