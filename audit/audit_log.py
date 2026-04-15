"""Append-only JSONL audit log of every order-relevant event.

Phase-0 deliverable: writer skeleton only. Phase-3 wires it from
``MultiWindowGUI.send_message_to_router`` (every outbound) and the
ExecutorRequest message handler (acks/fills/cancels).

Design notes:
    - One file per UTC date: ``<dir>/audit-YYYYMMDD.jsonl``.
    - Every record is one JSON object per line, no pretty-printing.
    - ``flush`` after every write; ``fsync`` only on critical events
      (default: INTENT, SENT, REJECT, FILL, CANCEL — see
      ``_FSYNC_EVENTS``) because fsync per-line on a hot path is slow.
    - ``session_id`` is a UUID minted at writer construction; it is on
      every record so a day's log can be sliced by GUI restart.
    - Thread-safe via a ``threading.Lock``: messages can arrive on the
      message thread or the UI thread, both write through ``record()``.
    - On any IO failure we log to stderr (via the standard logger) and
      drop the event — the audit log must never crash the trading GUI.
"""

import json
import logging
import os
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

_logger = logging.getLogger(__name__)

_DEFAULT_DIR = os.path.join(
    os.path.expanduser("~"),
    ".cache",
    "crypto-gui",
    "audit",
)

# Events that get an fsync after write — these are the ones we'd need
# during an incident or regulatory query.
_FSYNC_EVENTS: frozenset[str] = frozenset({
    "INTENT", "SENT", "REJECT", "FILL", "CANCEL", "CONN_DOWN", "PANIC",
})


@dataclass
class AuditEvent:
    """One row in the audit log.

    All fields are optional except ``event``; the writer fills in
    ``ts_iso``, ``ts_monotonic``, and ``session_id`` automatically.
    """

    event: str                                 # INTENT | SENT | ACK | REJECT | FILL | CANCEL | CONN_UP | CONN_DOWN | PANIC | ...
    token_id: Optional[int] = None
    symbol: Optional[str] = None
    side: Optional[str] = None                 # "BUY" | "SELL"
    qty: Optional[float] = None                # absolute, never signed
    price: Optional[float] = None
    notional_usd: Optional[float] = None
    tif: Optional[str] = None
    request_id: Optional[int] = None
    venue: Optional[str] = None
    mock_mode: Optional[bool] = None
    extra: dict[str, Any] = field(default_factory=dict)


class AuditLogWriter:
    """JSONL writer with per-date file rotation and thread safety."""

    def __init__(
        self,
        log_dir: str = _DEFAULT_DIR,
        session_id: Optional[str] = None,
    ) -> None:
        self._log_dir = log_dir
        self._session_id = session_id or uuid.uuid4().hex
        self._lock = threading.Lock()
        self._current_date: Optional[str] = None
        self._fp = None  # Optional[IO[str]]; can't import IO without runtime cost
        self._dropped_events: int = 0
        self._ensure_dir()

    @property
    def dropped_events(self) -> int:
        """Number of events dropped due to IO failure since startup."""
        return self._dropped_events

    @property
    def session_id(self) -> str:
        return self._session_id

    def record(self, event: AuditEvent) -> None:
        """Append one event to the log. Never raises — logs and drops on error."""
        try:
            payload = self._build_payload(event)
            line = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
            self._write_line(line, event.event)
        except Exception as exc:  # pragma: no cover — defensive
            _logger.error("Audit log write failed for event=%s: %s", event.event, exc)

    def close(self) -> None:
        with self._lock:
            self._close_locked()

    # ─── internals ────────────────────────────────────────────────────

    def _build_payload(self, event: AuditEvent) -> dict:
        d = asdict(event)
        # Enforce: qty is always magnitude. Side carries direction. This
        # prevents a signed qty + a "BUY" side from telling two stories.
        if d.get("qty") is not None:
            d["qty"] = abs(float(d["qty"]))
        d["ts_iso"] = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        d["ts_monotonic"] = time.monotonic()
        d["session_id"] = self._session_id
        # Drop None-valued top-level fields to keep the line compact and
        # parsers simple. Keep ``extra`` even if empty for shape stability.
        return {k: v for k, v in d.items() if v is not None or k == "extra"}

    def _write_line(self, line: str, event_kind: str) -> None:
        with self._lock:
            self._rotate_if_needed_locked()
            if self._fp is None:
                # Open failed (disk full, dir gone, etc.). Drop the event
                # and count it; rotate retry on the next call.
                self._dropped_events += 1
                _logger.warning(
                    "Audit log unavailable; dropped event=%s (total dropped: %d)",
                    event_kind, self._dropped_events,
                )
                return
            self._fp.write(line)
            self._fp.write("\n")
            self._fp.flush()
            if event_kind in _FSYNC_EVENTS:
                try:
                    os.fsync(self._fp.fileno())
                except OSError as exc:  # pragma: no cover
                    _logger.warning("Audit log fsync failed: %s", exc)

    def _rotate_if_needed_locked(self) -> None:
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        if today == self._current_date and self._fp is not None:
            return
        self._close_locked()
        path = os.path.join(self._log_dir, f"audit-{today}.jsonl")
        try:
            self._fp = open(path, "a", encoding="utf-8")
            self._current_date = today
        except OSError as exc:
            # Leave _fp as None; _write_line will count and drop.
            _logger.error("Audit log open failed for %s: %s", path, exc)
            self._fp = None
            self._current_date = None

    def _close_locked(self) -> None:
        if self._fp is not None:
            try:
                self._fp.flush()
                self._fp.close()
            except OSError as exc:  # pragma: no cover
                _logger.warning("Audit log close failed: %s", exc)
            self._fp = None
        self._current_date = None

    def _ensure_dir(self) -> None:
        try:
            os.makedirs(self._log_dir, exist_ok=True)
        except OSError as exc:
            _logger.error("Failed to create audit log dir %s: %s", self._log_dir, exc)


_instance: Optional[AuditLogWriter] = None


def get_writer() -> AuditLogWriter:
    """Process-wide ``AuditLogWriter`` singleton."""
    global _instance
    if _instance is None:
        _instance = AuditLogWriter()
    return _instance


def _reset_for_tests() -> None:
    """Drop the singleton so the next ``get_writer()`` rebuilds. Test-only."""
    global _instance
    if _instance is not None:
        _instance.close()
    _instance = None
