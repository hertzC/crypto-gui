"""Singleton registry mapping instrument token (uint64) → exchange symbol string.

Populated once per session from an ``InstrumentSymbolMapUI`` message (msg type 7)
that the C++ server emits right after the GUI sends ``start``. Readers access
``get()`` from the Qt UI thread; the writer (``update()``) runs on the message
thread. We avoid locks by doing an atomic single-reference dict swap — Python
dict reads are GIL-safe and we never mutate the published dict in place.
"""

import logging
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal

from cpp_structs import InstrumentSymbolMapUI

_logger = logging.getLogger(__name__)


class InstrumentSymbolRegistry(QObject):
    """Thread-safe (via atomic swap) token → symbol lookup."""

    #: Emitted on the message thread the first time the map is populated.
    #: Connect with Qt.ConnectionType.QueuedConnection from the UI thread if
    #: needed — pyqtSignal auto-marshals across threads for QObject receivers.
    symbol_map_ready = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._map: dict[int, str] = {}
        self._ready: bool = False

    def update(self, map_ui: InstrumentSymbolMapUI) -> None:
        """Replace the current map with fresh entries from an unpacked message."""
        count = int(map_ui.mCount)
        new_map: dict[int, str] = {}
        for i in range(count):
            entry = map_ui.mInstrumentSymbolMap[i]
            token = int(entry.mToken)
            symbol_bytes = bytes(entry.mSymbol)
            # Strip trailing NULs and decode defensively — exchange symbols are ASCII.
            symbol = symbol_bytes.split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
            if symbol:
                new_map[token] = symbol

        # Atomic publish: a single reference assignment. Readers always see
        # either the old dict or the new one, never a half-built state.
        self._map = new_map
        was_ready = self._ready
        self._ready = True

        _logger.info("InstrumentSymbolRegistry updated: %d entries", len(new_map))

        if not was_ready:
            self.symbol_map_ready.emit()

    def get(self, token: int) -> Optional[str]:
        """Return the symbol for a token, or None if unknown."""
        return self._map.get(int(token))

    def get_or_token(self, token: int) -> str:
        """Return the symbol, or a ``token:<id>`` fallback string for display."""
        sym = self._map.get(int(token))
        if sym is not None:
            return sym
        _warn_unknown(int(token))
        return f"token:{int(token)}"

    def require(self, token: int) -> str:
        """Return the symbol or raise KeyError. Use on order-submission path."""
        sym = self._map.get(int(token))
        if sym is None:
            raise KeyError(f"Unknown instrument token {token} — symbol map not loaded or stale")
        return sym

    def is_ready(self) -> bool:
        return self._ready


# ─── Log-once-per-unknown-token helper ────────────────────────────────

_warned_tokens: set[int] = set()


def _warn_unknown(token: int) -> None:
    if token in _warned_tokens:
        return
    _warned_tokens.add(token)
    _logger.warning("No symbol found for instrument token %d", token)


# ─── Singleton accessor ───────────────────────────────────────────────

_instance: Optional[InstrumentSymbolRegistry] = None


def get_registry() -> InstrumentSymbolRegistry:
    """Return the process-wide InstrumentSymbolRegistry singleton."""
    global _instance
    if _instance is None:
        _instance = InstrumentSymbolRegistry()
    return _instance
