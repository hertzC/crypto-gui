"""Exchange instrument specifications — tick sizes, lot sizes, qty units.

Loaded from ``config/exchange_info.json`` (git-tracked; not per-trader).
Exchange tick sizes are fixed by the exchange, not configurable per trader.

Usage::

    from config.exchange_info import get_spec
    spec = get_spec("deribit", "BTC", "option")
    if spec:
        qty_step  = spec.qty_step              # 0.1 BTC
        tick      = spec.price_tick_for(0.005) # 0.0001 (cheap option tier)
        tick      = spec.price_tick_for(0.05)  # 0.0005 (expensive option tier)
"""

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Optional

_logger = logging.getLogger(__name__)

_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exchange_info.json")


@dataclass(frozen=True)
class PriceTier:
    """One entry in a tiered price-tick schedule.

    ``up_to``: upper bound (inclusive) for this tier; ``None`` = catch-all.
    ``tick``:  minimum price increment at this tier.

    Example (Deribit BTC inverse options):
        PriceTier(up_to=0.005, tick=0.0001)  — price ≤ 0.005 BTC
        PriceTier(up_to=None,  tick=0.0005)  — price > 0.005 BTC (catch-all)
    """
    up_to: Optional[float]
    tick: float


@dataclass(frozen=True)
class InstrumentSpec:
    """Immutable tick-size specification for one (exchange, coin, instrument_type) triple.

    Attributes:
        exchange:        e.g. ``"deribit"``
        coin:            e.g. ``"BTC"``, ``"ETH"``
        instrument_type: ``"option"``, ``"future"``, or ``"perp"``
        qty_step:        minimum order size / lot increment
        qty_unit:        ``"coin"`` (BTC/ETH) or ``"usd"``
        price_tiers:     ordered tiers; scan top-to-bottom, first match wins
        price_unit:      ``"coin"`` or ``"usd"``
    """
    exchange: str
    coin: str
    instrument_type: str
    qty_step: float
    qty_unit: str
    price_tiers: tuple[PriceTier, ...]
    price_unit: str

    def price_tick_for(self, price: float) -> float:
        """Return the price tick size applicable at ``price``.

        Scans tiers top-to-bottom; uses the first tier whose ``up_to``
        threshold ``price`` is less than or equal to. The last tier must be
        a catch-all (``up_to=None``) so this always returns a value.

        Example (Deribit BTC options):
            price_tick_for(0.005)  → 0.0001  (≤ 0.005)
            price_tick_for(0.0051) → 0.0005  (> 0.005, catch-all)
        """
        for tier in self.price_tiers:
            if tier.up_to is None or price <= tier.up_to:
                return tier.tick
        return self.price_tiers[-1].tick  # safety fallback


class ExchangeInfoManager:
    """Loads and caches exchange instrument specs from ``exchange_info.json``."""

    def __init__(self, config_file: str = _CONFIG_FILE) -> None:
        self._config_file = config_file
        self._data: dict = self._load()

    def get_spec(
        self,
        exchange: str,
        coin: str,
        instrument_type: str,
    ) -> Optional[InstrumentSpec]:
        """Return the ``InstrumentSpec`` for the given triple, or ``None`` if unknown.

        Args:
            exchange:        Case-insensitive exchange name (e.g. ``"deribit"``).
            coin:            Uppercase coin symbol (e.g. ``"BTC"``).
            instrument_type: ``"option"``, ``"future"``, or ``"perp"``.
        """
        exch = self._data.get(exchange.lower()) or self._data.get(exchange)
        if not exch:
            _logger.debug("exchange_info: unknown exchange %r", exchange)
            return None
        coin_data = exch.get(coin.upper()) or exch.get(coin)
        if not coin_data:
            _logger.debug("exchange_info: unknown coin %r for %r", coin, exchange)
            return None
        inst = coin_data.get(instrument_type.lower()) or coin_data.get(instrument_type)
        if not inst:
            _logger.debug(
                "exchange_info: unknown instrument_type %r for %r/%r",
                instrument_type, exchange, coin,
            )
            return None

        try:
            tiers = tuple(
                PriceTier(up_to=t.get("up_to"), tick=float(t["tick"]))
                for t in inst["price_ticks"]
            )
            return InstrumentSpec(
                exchange=exchange.lower(),
                coin=coin.upper(),
                instrument_type=instrument_type.lower(),
                qty_step=float(inst["qty_step"]),
                qty_unit=inst["qty_unit"],
                price_tiers=tiers,
                price_unit=inst["price_unit"],
            )
        except (KeyError, TypeError, ValueError) as exc:
            _logger.error(
                "exchange_info: malformed entry for %s/%s/%s: %s",
                exchange, coin, instrument_type, exc,
            )
            return None

    # ─── internals ────────────────────────────────────────────────────

    def _load(self) -> dict:
        if not os.path.exists(self._config_file):
            _logger.warning("exchange_info: config file not found: %s", self._config_file)
            return {}
        try:
            with open(self._config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                _logger.error("exchange_info: JSON root is not an object")
                return {}
            # Strip metadata keys.
            return {k: v for k, v in data.items() if not k.startswith("_")}
        except (json.JSONDecodeError, OSError) as exc:
            _logger.error("exchange_info: failed to load %s: %s", self._config_file, exc)
            return {}


_instance: Optional[ExchangeInfoManager] = None


def get_manager() -> ExchangeInfoManager:
    """Process-wide ``ExchangeInfoManager`` singleton."""
    global _instance
    if _instance is None:
        _instance = ExchangeInfoManager()
    return _instance


def get_spec(
    exchange: str,
    coin: str,
    instrument_type: str,
) -> Optional[InstrumentSpec]:
    """Convenience wrapper: look up a spec from the singleton manager."""
    return get_manager().get_spec(exchange, coin, instrument_type)


def _reset_for_tests() -> None:
    """Drop the singleton. Test-only."""
    global _instance
    _instance = None
