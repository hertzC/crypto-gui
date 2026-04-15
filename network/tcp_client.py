import logging
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtNetwork import QTcpSocket

from cpp_structs import UIHeader

_logger = logging.getLogger(__name__)

# Default backoff sequence (ms). Overridden at construction from risk_limits.
_DEFAULT_BACKOFF_MS: tuple[int, ...] = (500, 1000, 2000, 5000, 10_000)


class TCPClient(QObject):
    tcp_data_received = pyqtSignal(bytes)
    connection_status_changed = pyqtSignal(bool)

    def __init__(
        self,
        host: str,
        port: str,
        reconnect_backoff_ms: tuple[int, ...] = _DEFAULT_BACKOFF_MS,
    ) -> None:
        super().__init__()
        self.host = host
        self.port = int(port)
        self.pending_data = bytearray()
        self._backoff_ms = reconnect_backoff_ms if reconnect_backoff_ms else _DEFAULT_BACKOFF_MS
        self._reconnect_attempt: int = 0
        self._reconnect_timer: Optional[QTimer] = None
        self.socket: Optional[QTcpSocket] = None

    @pyqtSlot()
    def start_connection(self) -> None:
        """Create a fresh socket and attempt connection.

        Safe to call repeatedly (e.g. on reconnect): tears down any existing
        socket first so signals are not duplicated.
        """
        self._teardown_socket()
        self.socket = QTcpSocket()
        self.socket.readyRead.connect(self.read_data)
        self.socket.connected.connect(self.on_connected)
        self.socket.disconnected.connect(self.on_disconnected)
        self.socket.errorOccurred.connect(self.on_error)
        self.socket.connectToHost(self.host, self.port)

    @pyqtSlot()
    def on_connected(self) -> None:
        _logger.info("Connected to server.")
        self._reconnect_attempt = 0
        self._cancel_reconnect_timer()
        self.socket.write(b"ui$start")
        self.connection_status_changed.emit(True)

    @pyqtSlot()
    def on_disconnected(self) -> None:
        _logger.warning("Disconnected from server.")
        self.connection_status_changed.emit(False)
        self._schedule_reconnect()

    @pyqtSlot(QTcpSocket.SocketError)
    def on_error(self, socket_error: QTcpSocket.SocketError) -> None:
        # on_disconnected fires after errorOccurred in most error paths —
        # log the error here, but let on_disconnected drive the reconnect
        # schedule so we never start two timers.
        _logger.error(
            "Socket error: %s (code %s)",
            self.socket.errorString() if self.socket else "?",
            socket_error.name,
        )

    @pyqtSlot(str)
    def send(self, message: str) -> None:
        if self.socket and self.socket.state() == QTcpSocket.SocketState.ConnectedState:
            self.socket.write((message + "/").encode("utf-8"))
            _logger.debug("Sent: %s", message)
        else:
            _logger.warning("Send skipped — socket not connected: %s", message)

    @pyqtSlot(str)
    def send_blocking(self, message: str, timeout_ms: int = 2000) -> None:
        """Write a message and block until bytes are flushed or timeout.

        Must be called via BlockingQueuedConnection from another thread so
        that it executes on the worker thread that owns the socket.
        """
        if self.socket and self.socket.state() == QTcpSocket.SocketState.ConnectedState:
            self.socket.write((message + "/").encode("utf-8"))
            self.socket.waitForBytesWritten(timeout_ms)
            _logger.info("send_blocking: flushed %s", message)
        else:
            _logger.warning("send_blocking skipped — socket not connected: %s", message)

    @pyqtSlot()
    def read_data(self) -> None:
        data = self.socket.readAll().data()
        self.pending_data.extend(data)
        while len(self.pending_data) >= UIHeader.size:
            ui_header = UIHeader()
            ui_header.unpack(bytes(self.pending_data[: UIHeader.size]))
            _logger.debug(
                "Parsing header: %d %d",
                ui_header.message_code,
                ui_header.message_length,
            )
            total = ui_header.message_length + UIHeader.size
            if len(self.pending_data) < total:
                return
            packet = bytes(self.pending_data[:total])
            self.tcp_data_received.emit(packet)
            del self.pending_data[:total]

    # ─── Reconnect logic ─────────────────────────────────────────────

    def _schedule_reconnect(self) -> None:
        """Schedule the next connection attempt using the backoff sequence."""
        if self._reconnect_timer and self._reconnect_timer.isActive():
            return  # already scheduled

        idx = min(self._reconnect_attempt, len(self._backoff_ms) - 1)
        delay_ms = self._backoff_ms[idx]
        self._reconnect_attempt += 1

        _logger.info(
            "Reconnect attempt %d scheduled in %dms", self._reconnect_attempt, delay_ms
        )
        self._reconnect_timer = QTimer(self)
        self._reconnect_timer.setSingleShot(True)
        self._reconnect_timer.timeout.connect(self.start_connection)
        self._reconnect_timer.start(delay_ms)

    def _cancel_reconnect_timer(self) -> None:
        if self._reconnect_timer is not None:
            self._reconnect_timer.stop()
            self._reconnect_timer = None

    def _teardown_socket(self) -> None:
        """Disconnect signals and close any existing socket before creating a new one."""
        if self.socket is None:
            return
        try:
            self.socket.readyRead.disconnect()
            self.socket.connected.disconnect()
            self.socket.disconnected.disconnect()
            self.socket.errorOccurred.disconnect()
        except RuntimeError:
            pass  # already disconnected or socket destroyed
        self.socket.abort()
        self.socket.deleteLater()
        self.socket = None
