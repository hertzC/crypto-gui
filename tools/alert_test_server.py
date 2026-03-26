"""Test button on the server that sends a TCP alert packet."""

import socket
import sys

from PyQt6.QtWidgets import QApplication, QPushButton, QWidget, QVBoxLayout, QLabel

ALERT_PORT = 5980


class AlertTestWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Alert Test")

        layout = QVBoxLayout(self)
        self.label = QLabel("Click to send alert to localhost:5910")
        layout.addWidget(self.label)

        btn = QPushButton("TRADE ALERT")
        btn.setFixedSize(200, 60)
        btn.clicked.connect(self.send_alert)
        layout.addWidget(btn)

    def send_alert(self) -> None:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            sock.connect(("127.0.0.1", ALERT_PORT))
            sock.sendall(b"trade\n")
            sock.close()
            self.label.setText("Sent!")
        except Exception as e:
            self.label.setText(f"Error: {e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = AlertTestWindow()
    w.show()
    sys.exit(app.exec())
