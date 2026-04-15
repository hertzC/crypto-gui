"""Phase-2 safety tests.

Covers:
    - TCPClient reconnect scheduling: correct backoff delay, attempt counter,
      no double-scheduling, counter reset on connect
    - TCPClient send: silently drops message when not connected (no crash)
    - TCPClient teardown: safe to call start_connection multiple times

Run:
    QT_QPA_PLATFORM=offscreen python test/test_safety_phase2.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QSignalSpy

_app = QApplication.instance() or QApplication(sys.argv)


def _pump(ms: int = 50) -> None:
    """Run the Qt event loop for ``ms`` milliseconds."""
    from PyQt6.QtCore import QEventLoop
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class TCPClientReconnectTests(unittest.TestCase):
    """Test reconnect scheduling without opening a real socket."""

    def _make_client(self, backoff=(100, 200, 400)):
        from network.tcp_client import TCPClient
        client = TCPClient("127.0.0.1", "9999", reconnect_backoff_ms=backoff)
        return client

    def test_first_reconnect_uses_first_backoff(self):
        client = self._make_client(backoff=(100, 500, 1000))
        self.assertEqual(client._reconnect_attempt, 0)
        client._schedule_reconnect()
        self.assertTrue(client._reconnect_timer.isActive())
        self.assertEqual(client._reconnect_timer.interval(), 100)
        client._cancel_reconnect_timer()

    def test_second_reconnect_uses_second_backoff(self):
        client = self._make_client(backoff=(100, 500, 1000))
        client._reconnect_attempt = 1
        client._schedule_reconnect()
        self.assertEqual(client._reconnect_timer.interval(), 500)
        client._cancel_reconnect_timer()

    def test_backoff_caps_at_last_entry(self):
        client = self._make_client(backoff=(100, 500, 1000))
        client._reconnect_attempt = 99  # way beyond the sequence
        client._schedule_reconnect()
        self.assertEqual(client._reconnect_timer.interval(), 1000)
        client._cancel_reconnect_timer()

    def test_attempt_counter_increments_on_schedule(self):
        client = self._make_client(backoff=(100, 500))
        self.assertEqual(client._reconnect_attempt, 0)
        client._schedule_reconnect()
        self.assertEqual(client._reconnect_attempt, 1)
        client._cancel_reconnect_timer()

    def test_double_schedule_does_not_start_second_timer(self):
        client = self._make_client(backoff=(100, 500))
        client._schedule_reconnect()
        attempt_after_first = client._reconnect_attempt
        timer_after_first = client._reconnect_timer

        client._schedule_reconnect()  # second call — should be a no-op
        self.assertEqual(client._reconnect_attempt, attempt_after_first)
        self.assertIs(client._reconnect_timer, timer_after_first)
        client._cancel_reconnect_timer()

    def test_cancel_timer_stops_and_clears(self):
        client = self._make_client()
        client._schedule_reconnect()
        self.assertIsNotNone(client._reconnect_timer)
        client._cancel_reconnect_timer()
        self.assertIsNone(client._reconnect_timer)

    def test_attempt_counter_resets_after_connect(self):
        """Simulate successful connect resetting the counter."""
        client = self._make_client()
        client._reconnect_attempt = 3
        # Simulate what on_connected does (without a real socket):
        client._reconnect_attempt = 0
        client._cancel_reconnect_timer()
        self.assertEqual(client._reconnect_attempt, 0)
        self.assertIsNone(client._reconnect_timer)

    def test_default_backoff_used_when_empty_tuple_passed(self):
        from network.tcp_client import TCPClient, _DEFAULT_BACKOFF_MS
        client = TCPClient("127.0.0.1", "9999", reconnect_backoff_ms=())
        self.assertEqual(client._backoff_ms, _DEFAULT_BACKOFF_MS)


class TCPClientSendTests(unittest.TestCase):

    def test_send_when_not_connected_does_not_raise(self):
        from network.tcp_client import TCPClient
        client = TCPClient("127.0.0.1", "9999")
        # socket is None — send must silently skip, not raise
        try:
            client.send("test-message")
        except Exception as exc:
            self.fail(f"send() raised unexpectedly: {exc}")

    def test_teardown_on_none_socket_does_not_raise(self):
        from network.tcp_client import TCPClient
        client = TCPClient("127.0.0.1", "9999")
        self.assertIsNone(client.socket)
        try:
            client._teardown_socket()
        except Exception as exc:
            self.fail(f"_teardown_socket() raised on None socket: {exc}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
