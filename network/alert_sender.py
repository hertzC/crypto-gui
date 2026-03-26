"""Sends TCP alert messages to the local viewer via SSH reverse tunnel."""

import socket
import threading

ALERT_PORT = 5980


def send_alert(alert_type: str) -> None:
    """Send an alert in a background thread to avoid blocking the GUI."""
    threading.Thread(target=_send, args=(alert_type,), daemon=True).start()


def _send(alert_type: str) -> None:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        sock.connect(("127.0.0.1", ALERT_PORT))
        sock.sendall(f"{alert_type}\n".encode())
        sock.close()
    except OSError:
        pass  # Listener not running — silent fail
