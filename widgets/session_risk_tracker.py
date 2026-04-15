"""Session gross notional tracker — Phase 1 safety foundation.

Tracks the cumulative absolute notional of every order *confirmed* this
session. The tracker is write-once-per-order: a check is advisory only
(``would_exceed``); the commit (``record``) happens only after the user
confirms the order in the dialog. This prevents the dialog-cancel case
from polluting the accumulator.

Usage::

    from widgets.session_risk_tracker import get_tracker
    tracker = get_tracker()

    # Check before showing confirm dialog:
    exceeded, msg = tracker.would_exceed(notional, limits.session_gross_notional_usd)
    if exceeded:
        show_error(msg); return

    # After user confirms:
    tracker.record(notional)
    emit_order(...)
"""

import threading
from typing import Optional


class SessionRiskTracker:
    """Thread-safe accumulator for session gross notional."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._session_gross: float = 0.0

    @property
    def session_gross(self) -> float:
        """Current session gross notional (read-only snapshot)."""
        with self._lock:
            return self._session_gross

    def would_exceed(self, notional: float, limit: float) -> tuple[bool, str]:
        """Check whether adding ``notional`` would breach ``limit``.

        Does NOT modify state — call ``record`` after the user confirms.

        Returns:
            ``(False, "")`` if within limit.
            ``(True, reason_msg)`` if it would breach.
        """
        amt = abs(float(notional))
        with self._lock:
            new_total = self._session_gross + amt
        if new_total > limit:
            return (
                True,
                f"Session gross notional would reach ${new_total:,.0f} "
                f"(limit: ${limit:,.0f}).\n\n"
                f"Traded so far this session: ${self._session_gross:,.0f}",
            )
        return (False, "")

    def record(self, notional: float) -> None:
        """Commit ``notional`` to the session accumulator after order is sent."""
        with self._lock:
            self._session_gross += abs(float(notional))

    def reset(self) -> None:
        """Reset accumulator. For testing or manual session reset only."""
        with self._lock:
            self._session_gross = 0.0


_instance: Optional[SessionRiskTracker] = None


def get_tracker() -> SessionRiskTracker:
    """Process-wide SessionRiskTracker singleton."""
    global _instance
    if _instance is None:
        _instance = SessionRiskTracker()
    return _instance


def _reset_for_tests() -> None:
    """Drop the singleton so the next ``get_tracker()`` rebuilds. Test-only."""
    global _instance
    _instance = None
