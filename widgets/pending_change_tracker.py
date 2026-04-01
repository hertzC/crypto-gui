"""
Tracks pending UI changes awaiting server confirmation.

When the user toggles a trade status or mode, the change is applied optimistically
and a timer starts. If the server confirms within the timeout, the pending state
clears. If not, the change reverts to the original value.
"""

import logging
import time
from typing import Any, Callable

from PyQt6.QtCore import QTimer, QObject

_logger = logging.getLogger(__name__)

# Timeout for pending changes (in milliseconds)
PENDING_TIMEOUT_MS = 5000


class PendingChangeTracker(QObject):
    """Manages optimistic UI changes with server confirmation and timeout revert."""

    def __init__(self, revert_callback: Callable[[int, str, Any], None],
                 render_callback: Callable[[], None], parent: QObject | None = None):
        """
        Args:
            revert_callback: Called on timeout with (token, field_name, original_value)
            render_callback: Called after revert to refresh the UI
        """
        super().__init__(parent)
        self._revert_callback = revert_callback
        self._render_callback = render_callback
        self._pending: dict[tuple[int, str], dict] = {}
        self._recently_timed_out: dict[tuple[int, str], dict] = {}

    def set_pending(self, token: int, field: str, original_value: Any, pending_value: Any) -> None:
        """Register a pending change with timeout."""
        key = (token, field)
        if key in self._pending:
            self._pending[key]['timer'].stop()

        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self._handle_timeout(token, field))
        self._pending[key] = {
            'original': original_value,
            'pending': pending_value,
            'timer': timer,
            'timestamp': time.time(),
        }
        timer.start(PENDING_TIMEOUT_MS)

    def confirm(self, token: int, field: str, confirmed_value: Any) -> bool:
        """Server confirmed a value. Returns True if accepted, False if stale."""
        key = (token, field)
        if key not in self._pending:
            return True  # No pending change — accept server value

        pending_info = self._pending[key]
        if pending_info['pending'] == confirmed_value:
            pending_info['timer'].stop()
            _logger.debug("Confirmed %s for token %s: %s", field, token, confirmed_value)
            del self._pending[key]
            return True

        _logger.debug("Stale value for token %s %s: expected %s, got %s",
                       token, field, pending_info['pending'], confirmed_value)
        return False

    def is_pending(self, token: int, field: str) -> bool:
        return (token, field) in self._pending

    def get_pending_value(self, token: int, field: str) -> Any:
        """Return the pending value, or None if not pending."""
        entry = self._pending.get((token, field))
        return entry['pending'] if entry else None

    def clear_timed_out(self, token: int) -> None:
        """Clear recently-timed-out entries for a token (called when server data arrives)."""
        for field in ('mQuotingType', 'mIsTradeable'):
            self._recently_timed_out.pop((token, field), None)

    def _handle_timeout(self, token: int, field: str) -> None:
        key = (token, field)
        if key not in self._pending:
            return
        pending_info = self._pending[key]
        original = pending_info['original']
        _logger.warning("Timeout for token %s field %s, reverting to %s", token, field, original)

        self._recently_timed_out[key] = {
            'timestamp': time.time(),
            'pending_value': pending_info['pending'],
        }

        self._revert_callback(token, field, original)
        del self._pending[key]
        self._render_callback()
