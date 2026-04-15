"""Risk limits singleton — fat-finger / notional / band thresholds for order entry.

Files:
    config/defaults/risk_limits_default.json  — team template, git-tracked
    config/risk_limits.json                   — per-trader working copy, gitignored

On first launch the working copy is seeded from the team template (identical to
``gui_config_manager`` / ``gui_config.json``). Traders edit the working copy;
the template is updated by the team and pulled via git.

Reload with ``reload()``; values are read on every getter call so callers always
see the current state after a reload.

Hard floors are baked into the loader: a misconfigured working copy (negative,
zero, or absent values for safety-critical limits) cannot disable trading
guardrails. See ``_HARD_MIN`` and ``_HARD_MAX`` for the floor values.

Usage:
    from config.risk_limits import get_limits
    limits = get_limits()
    if notional_usd > limits.max_clip_notional_usd:
        ...
"""

import json
import logging
import os
import shutil
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping, Optional, Sequence

_logger = logging.getLogger(__name__)

_CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULTS_FILE = os.path.join(_CONFIG_DIR, "defaults", "risk_limits_default.json")
_LOCAL_FILE = os.path.join(_CONFIG_DIR, "risk_limits.json")

# Hard floors that the file cannot weaken. A trader cannot accidentally
# (or maliciously) disable safety by setting a limit to 0 or a huge number.
_HARD_MIN: dict[str, float] = {
    "price_band_pct": 0.1,
    "price_band_warn_pct": 0.1,
    "price_band_ref_max_age_seconds": 0.5,
    "max_clip_qty_coin": 0.001,      # minimum sensible cap: 0.001 BTC-equivalent
    "max_clip_notional_usd": 100.0,
    "session_gross_notional_usd": 1000.0,
    "confirm_modal_arm_delay_ms": 50.0,
    "ack_timeout_seconds": 0.5,
}
_HARD_MAX: dict[str, float] = {
    "price_band_pct": 50.0,
    "price_band_warn_pct": 50.0,
    "price_band_ref_max_age_seconds": 30.0,
    "max_clip_qty_coin": 1000.0,     # hard ceiling: 1000 BTC-equivalent per clip
    "max_clip_notional_usd": 5_000_000.0,
    "session_gross_notional_usd": 50_000_000.0,
    "confirm_modal_arm_delay_ms": 5000.0,
    "ack_timeout_seconds": 60.0,
}

_FALLBACK: dict = {
    "price_band_pct": 5.0,
    "price_band_warn_pct": 2.0,
    "price_band_require_ref": True,
    "price_band_ref_max_age_seconds": 5.0,
    "max_clip_qty_coin": 1.0,        # 1 BTC-equivalent per clip
    "max_clip_notional_usd": 100_000.0,
    "session_gross_notional_usd": 250_000.0,
    "max_clip_qty_by_symbol": {},
    "confirm_modal_arm_delay_ms": 300,
    "ack_timeout_seconds": 5.0,
    "reconnect_backoff_ms": [500, 1000, 2000, 5000, 10000],
}


_EMPTY_QTY_MAP: Mapping[str, float] = MappingProxyType({})


@dataclass(frozen=True)
class RiskLimits:
    """Immutable snapshot of the current risk limits.

    Containers are wrapped (``MappingProxyType`` / ``tuple``) so a caller
    cannot mutate a shared snapshot and poison every other reader.
    """

    price_band_pct: float
    price_band_warn_pct: float
    price_band_require_ref: bool
    price_band_ref_max_age_seconds: float
    max_clip_qty_coin: float          # BTC-equivalent clip size limit
    max_clip_notional_usd: float      # USD notional clip limit (underlying, not premium)
    session_gross_notional_usd: float
    max_clip_qty_by_symbol: Mapping[str, float] = field(default_factory=lambda: _EMPTY_QTY_MAP)
    confirm_modal_arm_delay_ms: int = 300
    ack_timeout_seconds: float = 5.0
    reconnect_backoff_ms: Sequence[int] = field(default_factory=tuple)

    def max_clip_qty(self, symbol: str) -> Optional[float]:
        """Per-symbol qty override from ``max_clip_qty_by_symbol``, or None."""
        v = self.max_clip_qty_by_symbol.get(symbol)
        if v is None or v <= 0:
            return None
        return float(v)


class RiskLimitsManager:
    """Loader + cache for ``RiskLimits``. Singleton via ``get_limits()``."""

    def __init__(
        self,
        defaults_file: str = _DEFAULTS_FILE,
        local_file: str = _LOCAL_FILE,
    ) -> None:
        self._defaults_file = defaults_file
        self._local_file = local_file
        self._seed_if_missing()
        self._snapshot: RiskLimits = self._build()

    def reload(self) -> None:
        self._snapshot = self._build()

    def snapshot(self) -> RiskLimits:
        return self._snapshot

    # ─── internals ────────────────────────────────────────────────────

    def _seed_if_missing(self) -> None:
        """Copy the team template → local working copy on first launch."""
        if os.path.exists(self._local_file):
            return
        if not os.path.exists(self._defaults_file):
            _logger.warning(
                "risk_limits: defaults file %s not found; will use hard-coded fallback",
                self._defaults_file,
            )
            return
        try:
            shutil.copy2(self._defaults_file, self._local_file)
            _logger.info("risk_limits: seeded %s from %s", self._local_file, self._defaults_file)
        except OSError as exc:
            _logger.error("risk_limits: failed to seed local file: %s", exc)

    def _build(self) -> RiskLimits:
        merged: dict = dict(_FALLBACK)
        merged.update(self._read_json_safe(self._defaults_file, required=False))
        merged.update(self._read_json_safe(self._local_file, required=False))
        # Strip non-config metadata keys (e.g. _comment).
        merged = {k: v for k, v in merged.items() if not k.startswith("_")}
        clamped = self._clamp(merged)
        qty_map = dict(clamped.get("max_clip_qty_by_symbol", {}))
        backoff = tuple(int(x) for x in clamped.get("reconnect_backoff_ms", []))
        return RiskLimits(
            price_band_pct=float(clamped["price_band_pct"]),
            price_band_warn_pct=float(clamped["price_band_warn_pct"]),
            price_band_require_ref=bool(clamped["price_band_require_ref"]),
            price_band_ref_max_age_seconds=float(clamped["price_band_ref_max_age_seconds"]),
            max_clip_qty_coin=float(clamped["max_clip_qty_coin"]),
            max_clip_notional_usd=float(clamped["max_clip_notional_usd"]),
            session_gross_notional_usd=float(clamped["session_gross_notional_usd"]),
            max_clip_qty_by_symbol=MappingProxyType(qty_map),
            confirm_modal_arm_delay_ms=int(clamped["confirm_modal_arm_delay_ms"]),
            ack_timeout_seconds=float(clamped["ack_timeout_seconds"]),
            reconnect_backoff_ms=backoff,
        )

    @staticmethod
    def _read_json_safe(path: str, required: bool) -> dict:
        if not os.path.exists(path):
            if required:
                raise FileNotFoundError(path)
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                _logger.warning("Risk limits file %s is not a JSON object; ignoring", path)
                return {}
            return data
        except (json.JSONDecodeError, OSError) as exc:
            _logger.error("Failed to read risk limits from %s: %s — using fallback", path, exc)
            return {}

    @staticmethod
    def _clamp(merged: dict) -> dict:
        out = dict(merged)
        for key, floor in _HARD_MIN.items():
            try:
                v = float(out.get(key, _FALLBACK[key]))
            except (TypeError, ValueError):
                v = float(_FALLBACK[key])
            if v < floor:
                _logger.warning("risk_limits: %s=%s below hard floor %s; clamping", key, v, floor)
                v = floor
            out[key] = v
        for key, ceiling in _HARD_MAX.items():
            v = float(out.get(key, _FALLBACK[key]))
            if v > ceiling:
                _logger.warning("risk_limits: %s=%s above hard ceiling %s; clamping", key, v, ceiling)
                v = ceiling
            out[key] = v
        # warn-band must be <= hard-band. Clamp warn DOWN to hard, never
        # the reverse — widening the hard band is the unsafe direction.
        if out["price_band_warn_pct"] > out["price_band_pct"]:
            _logger.warning(
                "risk_limits: warn-band (%s) > hard-band (%s); clamping warn down to hard",
                out["price_band_warn_pct"], out["price_band_pct"],
            )
            out["price_band_warn_pct"] = out["price_band_pct"]
        return out


_instance: Optional[RiskLimitsManager] = None


def get_manager() -> RiskLimitsManager:
    """Process-wide ``RiskLimitsManager`` singleton."""
    global _instance
    if _instance is None:
        _instance = RiskLimitsManager()
    return _instance


def get_limits() -> RiskLimits:
    """Convenience: current risk limits snapshot."""
    return get_manager().snapshot()


def _reset_for_tests() -> None:
    """Drop the singleton so the next ``get_manager()`` rebuilds. Test-only."""
    global _instance
    _instance = None
