"""Notional value calculator with explicit unit handling.

The crypto-gui has historically suffered from coin-vs-USD unit confusion
(see the ``apply_multiplier`` flag in ``config/option_window.py`` and the
recent fix in commit e9c8740 / 877445c for future qty in coin mode).
Every function in this module forces the caller to declare the unit of
``price`` and ``qty`` via the ``PriceUnits`` and ``QtyUnits`` enums, so a
silent unit flip is not possible.

Worked truth table (the doc-test of last resort):

    Spot BTC = 50_000 USD.

    1) BTC perp, BUY 0.5 contracts at price 51_000 USD (price_units=USD,
       qty_units=COIN):
            notional_usd = 0.5 * 51_000 = 25_500
       (Spot is unused — qty is already in coin and price is already in USD.)

    2) BTC perp, BUY 25_500 USD notional at price 51_000 (price_units=USD,
       qty_units=USD_NOTIONAL):
            notional_usd = 25_500            # qty already IS the notional
       (Useful for the C++ wire convention where future qty is USD notional
       — see commit e9c8740.) When ``qty_units == USD_NOTIONAL`` the
       ``price`` and ``spot_usd`` arguments are ignored for the math but
       preserved on the result for the audit trail. Sign of ``qty`` carries
       through as it does for COIN-qty (negative = SELL).

    3) BTC call option, BUY 1 contract at price 0.05 BTC (price_units=COIN,
       qty_units=CONTRACTS):
            premium_in_coin = 1 * 0.05 = 0.05 BTC
            notional_usd    = 0.05 * 50_000 = 2_500
       (Premium-style notional. We use the option premium × spot, not the
       strike-based delta exposure, because that is what the trader is
       actually paying / receiving.)

    4) Same call option, but the GUI is showing prices in USD already
       (apply_multiplier rendered for display, qty_units=CONTRACTS,
       price_units=USD):
            notional_usd = 1 * <price_in_usd>
       (Spot still unused; price is already converted.)
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class PriceUnits(Enum):
    """How the ``price`` argument is denominated.

    USD: price is already in USD per contract / per coin.
    COIN: price is in the underlying coin (typical for option premiums).
    """

    USD = "usd"
    COIN = "coin"


class QtyUnits(Enum):
    """How the ``qty`` argument is denominated.

    COIN: qty is in the underlying coin (e.g. 0.5 BTC).
    CONTRACTS: qty is a contract count (typical for options).
    USD_NOTIONAL: qty is itself a USD notional (rare; some perp wire
        conventions). When this is set the notional equals abs(qty) and
        ``price`` and ``spot_usd`` are not used in the calculation.
    """

    COIN = "coin"
    CONTRACTS = "contracts"
    USD_NOTIONAL = "usd_notional"


@dataclass(frozen=True)
class NotionalResult:
    """Result of a notional computation, with the inputs preserved for audit."""

    notional_usd: float           # always non-negative
    side_signed_usd: float        # +ve = buy notional, -ve = sell notional
    qty_used: float
    price_used: float
    spot_used: Optional[float]
    price_units: PriceUnits
    qty_units: QtyUnits


def compute_notional(
    qty: float,
    price: float,
    *,
    price_units: PriceUnits,
    qty_units: QtyUnits,
    spot_usd: Optional[float] = None,
) -> NotionalResult:
    """Compute the USD notional value of an order.

    Args:
        qty: Order quantity. Sign indicates side (positive = buy, negative
            = sell). The returned ``notional_usd`` is always non-negative;
            the signed value is on ``side_signed_usd``.
        price: Limit price.
        price_units: Whether ``price`` is in USD or in the underlying coin.
        qty_units: Whether ``qty`` is in coin, contracts, or USD notional.
        spot_usd: Spot price of the underlying in USD. Required only when
            ``price_units == COIN`` (to convert coin premium to USD) or
            when ``qty_units == COIN`` and ``price_units != USD``.

    Returns:
        ``NotionalResult`` carrying both magnitude and signed notional.

    Raises:
        ValueError: If a unit combination requires ``spot_usd`` but it was
            not provided, or if any numeric input is non-finite.
    """
    _require_finite("qty", qty)
    _require_finite("price", price)
    if spot_usd is not None:
        _require_finite("spot_usd", spot_usd)
        if spot_usd <= 0:
            raise ValueError(f"spot_usd must be > 0 when supplied, got {spot_usd}")

    if qty_units is QtyUnits.USD_NOTIONAL:
        notional = abs(qty)
        signed = float(qty)
        return NotionalResult(
            notional_usd=notional,
            side_signed_usd=signed,
            qty_used=float(qty),
            price_used=float(price),
            spot_used=spot_usd,
            price_units=price_units,
            qty_units=qty_units,
        )

    # Spot is needed only when price is denominated in the underlying coin.
    # qty units (COIN vs CONTRACTS) do not change the calculation here; they
    # are preserved on the result for downstream limits/display.
    needs_spot = price_units is PriceUnits.COIN
    if needs_spot and spot_usd is None:
        raise ValueError(
            f"spot_usd is required for price_units={price_units.value} "
            f"qty_units={qty_units.value}"
        )

    # Convert price to USD first.
    if price_units is PriceUnits.USD:
        price_usd = float(price)
    else:
        price_usd = float(price) * float(spot_usd)  # type: ignore[arg-type]

    # qty_units COIN and CONTRACTS both behave linearly: notional = |qty| * price_usd.
    # The semantic difference is only meaningful upstream (limits, display),
    # not in the multiplication itself.
    notional = abs(float(qty)) * price_usd
    signed = float(qty) * price_usd

    return NotionalResult(
        notional_usd=notional,
        side_signed_usd=signed,
        qty_used=float(qty),
        price_used=float(price),
        spot_used=spot_usd,
        price_units=price_units,
        qty_units=qty_units,
    )


def _require_finite(name: str, value: float) -> None:
    """Reject NaN / inf early — these silently corrupt downstream limit checks."""
    f = float(value)
    if f != f or f == float("inf") or f == float("-inf"):
        raise ValueError(f"{name} must be finite, got {value!r}")
