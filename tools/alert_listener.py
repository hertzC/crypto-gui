"""Run on your LOCAL machine. Listens for alert packets and speaks alerts.

Usage:
    python alert_listener.py          # default port 5982 (sim)
    python alert_listener.py 5981     # prod
"""

import socket
import subprocess
import platform
import sys

DEFAULT_PORT = 5982

VOICE_MESSAGES = {
    "quoter_on":   "Quoter On",
    "quoter_off":  "Quoter Off",
    "dms_warning": "Warning, 30 seconds to Dead Man Switch",
    "dms_timeout": "Dead Man Switch Timeout",
    "trade":       "Trade Fill",
}


def speak(alert_type: str) -> None:
    text = VOICE_MESSAGES.get(alert_type, alert_type)
    os_name = platform.system()
    if os_name == "Darwin":
        subprocess.Popen(["say", text])
    elif os_name == "Linux":
        subprocess.Popen(["espeak", text])
    else:
        subprocess.Popen(["powershell", "-Command",
                          f'Add-Type -AssemblyName System.Speech; '
                          f'(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{text}")'])


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", port))
    server.listen(5)
    print(f"Listening for alerts on localhost:{port} (TCP)...")
    print()
    print("Alert types: quoter_on, quoter_off, dms_warning, dms_timeout, trade")

    while True:
        conn, addr = server.accept()
        data = conn.recv(64)
        conn.close()
        if data:
            alert_type = data.decode().strip()
            print(f"[{alert_type}]")
            speak(alert_type)


if __name__ == "__main__":
    main()
