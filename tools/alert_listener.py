"""Run on your LOCAL machine. Listens for alert packets and speaks alerts.

Usage:
    python alert_listener.py sim      # port 5982
    python alert_listener.py prod     # port 5981
"""

import socket
import subprocess
import platform
import sys

ENVIRONMENTS = {
    "sim":  5982,
    "prod": 5981,
}

VOICE_MESSAGES = {
    "quoter_on":   "Quoter On",
    "quoter_off":  "Quoter Off",
    "dms_warning": "Warning, 30 seconds to Dead Man Switch",
    "dms_timeout": "Dead Man Switch Timeout",
    "trade":       "Trade Fill",
}


def speak(alert_type: str, env: str) -> None:
    text = VOICE_MESSAGES.get(alert_type, alert_type)
    text = f"{env}, {text}"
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
    if len(sys.argv) < 2 or sys.argv[1] not in ENVIRONMENTS:
        print(f"Usage: python alert_listener.py <{'|'.join(ENVIRONMENTS)}>")
        sys.exit(1)

    env = sys.argv[1]
    port = ENVIRONMENTS[env]

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", port))
    server.listen(5)
    print(f"[{env}] Listening for alerts on localhost:{port} (TCP)...")
    print()
    print("Alert types: quoter_on, quoter_off, dms_warning, dms_timeout, trade")

    while True:
        conn, addr = server.accept()
        data = conn.recv(64)
        conn.close()
        if data:
            alert_type = data.decode().strip()
            print(f"[{env}] [{alert_type}]")
            speak(alert_type, env)


if __name__ == "__main__":
    main()
