"""Reference price lookup — used by the fat-finger / price-band check.

Phase-0 deliverable: define the provider protocol and a concrete adapter
that reads from ``OptionTradingWindow.data`` (already populated locally
from ``InstrumentInfoExpiryUI`` messages, so no new network plumbing is
needed). Phase-1 widgets construct against the protocol; tests can pass a
``DictRefPriceProvider`` for deterministic behavior.

Staleness:
    The adapter does not currently track per-update timestamps because
    ``InstrumentInfoUI`` does not expose one (see cpp_structs.py). The
    ``queried_at_monotonic`` field on ``RefPrice`` is the moment the
    adapter was *queried*, not when the underlying data arrived — Phase 1
    (price-band) must NOT use it as a freshness check. The field is on
    the dataclass only for log/audit. To get real staleness, Phase 1
    needs to either:
        a) wire a per-token update timestamp from message_handlers.py
           (recommended), or
        b) treat the price-band check as best-effort and rely on the
           server-side DMS as the real backstop.
"""

import time
from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass(frozen=True)
class RefPrice:
    """A reference-price snapshot for one token.

    All prices are in the *raw* unit emitted by the server (typically coin
    for options, USD for futures/perp). Callers that need USD must convert
    via ``widgets.pricing.notional`` with the correct ``PriceUnits``.
    """

    bid: Optional[float]
    ask: Optional[float]
    fair: Optional[float]
    #: When this snapshot was *queried*, NOT when underlying data arrived.
    #: Do not use for staleness checks until per-token update timestamps
    #: are wired through (see module docstring).
    queried_at_monotonic: float

    @property
    def mid(self) -> Optional[float]:
        """Bid-ask mid, or None if the book is one-sided / empty."""
        if self.bid is None or self.ask is None:
            return None
        if self.bid <= 0 or self.ask <= 0:
            return None
        return 0.5 * (self.bid + self.ask)

    def best_reference(self) -> Optional[float]:
        """Pick the most reliable reference: mid → fair → None.

        Used by the price-band check when the user sets a limit far from
        any of these. Last-traded is intentionally not included here —
        a stale last-trade can mislead in a fast-moving market.
        """
        m = self.mid
        if m is not None:
            return m
        if self.fair is not None and self.fair > 0:
            return float(self.fair)
        return None


class RefPriceProvider(Protocol):
    """Anything that can answer 'what is the reference price for token X?'"""

    def get(self, token_id: int) -> Optional[RefPrice]:
        """Return a RefPrice or None if the token is unknown / has no data."""
        ...


class DictRefPriceProvider:
    """Test/dev provider backed by a plain dict. Mutate ``data`` directly."""

    def __init__(self, data: Optional[dict[int, RefPrice]] = None) -> None:
        self.data: dict[int, RefPrice] = dict(data or {})

    def get(self, token_id: int) -> Optional[RefPrice]:
        return self.data.get(int(token_id))


class OptionWindowRefPriceProvider:
    """Adapter that reads from an ``OptionTradingWindow.data`` dict.

    The window stores ``data[expiry][strike] = {0: put_info, 1: call_info}``
    (see option_window.py:164). We build a reverse index ``token -> info``
    on every lookup; the dict is small (one expiry × N strikes × 2 sides),
    so the per-call cost is acceptable for order-entry flows. If profiling
    shows it on a hot path, cache by ``id(data)`` and dirty on update.

    This adapter intentionally does not import OptionTradingWindow —
    it only requires a duck-typed object with a ``data`` attribute. That
    keeps the dependency direction one-way (window → pricing layer is OK,
    pricing layer → window would create a cycle).
    """

    def __init__(self, option_window) -> None:  # type: ignore[no-untyped-def]
        self._window = option_window

    def get(self, token_id: int) -> Optional[RefPrice]:
        token_id = int(token_id)
        # The adapter sits on the order-entry hot path; a malformed window
        # state must NEVER raise into the trading flow. Wrap defensively.
        try:
            data = getattr(self._window, "data", None) or {}
            info = self._find_info(data, token_id) if data else None
            if info is None:
                futures = getattr(self._window, "futures_info", None) or {}
                for fut_info in futures.values():
                    if int(getattr(fut_info, "mToken", -1)) == token_id:
                        info = fut_info
                        break
            if info is None:
                return None
            return RefPrice(
                bid=_safe_float(getattr(info, "mBidPrice", None)),
                ask=_safe_float(getattr(info, "mAskPrice", None)),
                fair=_safe_float(getattr(info, "mFairPrice", None)),
                queried_at_monotonic=time.monotonic(),
            )
        except Exception:  # pragma: no cover — defensive
            return None

    @staticmethod
    def _find_info(data: dict, token_id: int):  # type: ignore[no-untyped-def]
        for strikes in data.values():
            if not isinstance(strikes, dict):
                continue
            for sides in strikes.values():
                if not isinstance(sides, dict):
                    continue
                for info in sides.values():
                    if info is None:
                        continue
                    if int(getattr(info, "mToken", -1)) == token_id:
                        return info
        return None


def _safe_float(value) -> Optional[float]:  # type: ignore[no-untyped-def]
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN
        return None
    return f
