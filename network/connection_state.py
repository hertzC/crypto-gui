"""Process-wide connection-state signal bus.

Today the only `connection_status_changed` signal lives on a single
``TCPClient`` instance (see network/tcp_client.py:12). Phase-1+2 features
need that state available to:
    - the order-entry widget (gate the Send button)
    - the manual-confirm modal (display "PROD" or "DISCONNECTED")
    - the auto-pull-quotes-on-disconnect handler (Phase 2.0)
    - the audit log writer (record CONN_UP / CONN_DOWN events)
    - any future order-entry surface

Plumbing five widgets each to the TCPClient instance is brittle. Instead,
``main_window`` mirrors the TCPClient signal into this bus, and any
consumer subscribes to the bus by name.

Also tracks an in-flight order count so the disconnect handler can show
"you have N working orders" without each subscriber doing its own
bookkeeping. The count is incremented on send and decremented on ACK by
the message-handlers mixin (Phase 2.3 wiring).
"""

import threading
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal


class ConnectionStateBus(QObject):
    """Singleton broadcaster of the GUI's connection state.

    The in-flight ACK counter is mutated from at least two threads — the UI
    thread (on send) and the message-handler thread (on ACK). All counter
    transitions hold ``self._lock`` so the load-modify-store is atomic and
    no consumer ever observes a negative transient. Signal ``emit`` is
    safe to call under the lock: PyQt queues across threads automatically.

    Tip: call ``get_bus()`` once from the UI thread during startup so the
    QObject's thread affinity is the UI thread; queued signals to UI
    consumers then deliver on the right loop.
    """

    #: Emitted whenever the underlying TCP socket connects or disconnects.
    connection_changed = pyqtSignal(bool)

    #: Emitted right after a transition from disconnected -> connected.
    connection_recovered = pyqtSignal()

    #: Emitted whenever the in-flight (sent-but-unacked) order count changes.
    awaiting_ack_changed = pyqtSignal(int)

    def __init__(self) -> None:
        super().__init__()
        self._connected: bool = False
        self._awaiting_ack: int = 0
        self._lock = threading.Lock()

    # ─── connection state ─────────────────────────────────────────────

    def set_connected(self, connected: bool) -> None:
        """Mirror the TCPClient state. Idempotent."""
        connected = bool(connected)
        with self._lock:
            was = self._connected
            if was == connected:
                return
            self._connected = connected
        self.connection_changed.emit(connected)
        if connected and not was:
            self.connection_recovered.emit()

    def is_connected(self) -> bool:
        with self._lock:
            return self._connected

    # ─── in-flight order tracking ─────────────────────────────────────

    def note_order_sent(self) -> None:
        with self._lock:
            self._awaiting_ack += 1
            current = self._awaiting_ack
        self.awaiting_ack_changed.emit(current)

    def note_order_acked(self) -> None:
        # Floor at zero: a stray ACK without a matching send must not push
        # the counter negative (would mask real leaks).
        with self._lock:
            if self._awaiting_ack <= 0:
                return
            self._awaiting_ack -= 1
            current = self._awaiting_ack
        self.awaiting_ack_changed.emit(current)

    def reset_awaiting_ack(self) -> None:
        """Force the counter back to zero (e.g. on user-initiated cancel-all)."""
        with self._lock:
            if self._awaiting_ack == 0:
                return
            self._awaiting_ack = 0
        self.awaiting_ack_changed.emit(0)

    def awaiting_ack(self) -> int:
        with self._lock:
            return self._awaiting_ack


_instance: Optional[ConnectionStateBus] = None


def get_bus() -> ConnectionStateBus:
    """Process-wide ``ConnectionStateBus`` singleton."""
    global _instance
    if _instance is None:
        _instance = ConnectionStateBus()
    return _instance


def _reset_for_tests() -> None:
    """Drop the singleton so the next ``get_bus()`` rebuilds. Test-only."""
    global _instance
    _instance = None
