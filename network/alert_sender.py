"""Sends TCP alert messages to the local viewer via SSH reverse tunnel."""

import json
import socket
import threading

DEFAULT_ALERT_PORT = 5982


def _load_alert_port() -> int:
    try:
        with open("network_config.json", "r") as f:
            return json.load(f).get("ALERT_PORT", DEFAULT_ALERT_PORT)
    except (FileNotFoundError, json.JSONDecodeError):
        return DEFAULT_ALERT_PORT


ALERT_PORT = _load_alert_port()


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
