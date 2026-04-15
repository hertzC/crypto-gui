"""Phase-1 safety tests.

Covers:
    - SessionRiskTracker: check-only contract, recording, accumulation,
      thread safety
    - ManualOrderSender._check_price_band: all four outcomes
    - ManualOrderSender._compute_notional: with/without spot_usd
    - ManualOrderSender direction widget: BUY/SELL pre-selection,
      qty always positive, signed qty composition
    - ManualOrderSender._check_price_band: no provider → always ok

Run:
    QT_QPA_PLATFORM=offscreen python test/test_safety_phase1.py
"""

import os
import sys
import threading
import time
import unittest

# Allow imports from the project root.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

_app = QApplication.instance() or QApplication(sys.argv)


# ─── helpers ─────────────────────────────────────────────────────────────────

def _make_limits(
    price_band_pct: float = 5.0,
    price_band_warn_pct: float = 2.0,
    price_band_require_ref: bool = True,
    max_clip_qty_coin: float = 1.0,
    max_clip_notional_usd: float = 100_000.0,
    session_gross_notional_usd: float = 250_000.0,
    max_clip_qty_by_symbol: dict | None = None,
    confirm_modal_arm_delay_ms: int = 300,
):
    from types import MappingProxyType
    from config.risk_limits import RiskLimits
    return RiskLimits(
        price_band_pct=price_band_pct,
        price_band_warn_pct=price_band_warn_pct,
        price_band_require_ref=price_band_require_ref,
        price_band_ref_max_age_seconds=5.0,
        max_clip_qty_coin=max_clip_qty_coin,
        max_clip_notional_usd=max_clip_notional_usd,
        session_gross_notional_usd=session_gross_notional_usd,
        max_clip_qty_by_symbol=MappingProxyType(max_clip_qty_by_symbol or {}),
        confirm_modal_arm_delay_ms=confirm_modal_arm_delay_ms,
        ack_timeout_seconds=5.0,
    )


def _make_ref_price(bid: float, ask: float):
    from widgets.pricing.ref_price import RefPrice
    return RefPrice(bid=bid, ask=ask, fair=None, queried_at_monotonic=time.monotonic())


def _make_sender(
    token_id: int = 1,
    initial_size: float = 1.0,
    provider=None,
    spot_usd=None,
    is_option: bool = True,
):
    """Build a ManualOrderSender without showing it."""
    from widgets.manual_order_sender import ManualOrderSender
    from widgets.session_risk_tracker import _reset_for_tests
    _reset_for_tests()
    return ManualOrderSender(
        token_id=token_id,
        initial_size=initial_size,
        ref_price_provider=provider,
        spot_usd=spot_usd,
        is_option=is_option,
    )


# ─── SessionRiskTracker ──────────────────────────────────────────────────────

class SessionRiskTrackerTests(unittest.TestCase):

    def setUp(self):
        from widgets.session_risk_tracker import _reset_for_tests
        _reset_for_tests()

    def _tracker(self):
        from widgets.session_risk_tracker import get_tracker
        return get_tracker()

    def test_would_exceed_does_not_mutate(self):
        t = self._tracker()
        exceeded, _ = t.would_exceed(1000, 250_000)
        self.assertFalse(exceeded)
        self.assertEqual(t.session_gross, 0.0, "would_exceed must not record")

    def test_record_accumulates(self):
        t = self._tracker()
        t.record(1000)
        t.record(500)
        self.assertAlmostEqual(t.session_gross, 1500.0)

    def test_would_exceed_reflects_recorded_total(self):
        t = self._tracker()
        t.record(249_000)
        exceeded, msg = t.would_exceed(1_001, 250_000)
        self.assertTrue(exceeded)
        self.assertIn("250,001", msg)

    def test_within_limit_after_partial_recording(self):
        t = self._tracker()
        t.record(100_000)
        exceeded, _ = t.would_exceed(100_000, 250_000)
        self.assertFalse(exceeded)

    def test_record_treats_negative_as_abs(self):
        t = self._tracker()
        t.record(-500)
        self.assertAlmostEqual(t.session_gross, 500.0)

    def test_reset_clears_accumulator(self):
        t = self._tracker()
        t.record(50_000)
        t.reset()
        self.assertEqual(t.session_gross, 0.0)

    def test_concurrent_records_no_lost_updates(self):
        """4 threads each record 1000 × 250 — total must be exactly 1_000_000."""
        t = self._tracker()
        def worker():
            for _ in range(1000):
                t.record(250)
        threads = [threading.Thread(target=worker) for _ in range(4)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertAlmostEqual(t.session_gross, 1_000_000.0)


# ─── ManualOrderSender — direction / qty UI ──────────────────────────────────

class ManualOrderSenderDirectionTests(unittest.TestCase):

    def test_positive_initial_size_selects_buy(self):
        sender = _make_sender(initial_size=2.5)
        self.assertEqual(sender.direction, "BUY")

    def test_negative_initial_size_selects_sell(self):
        sender = _make_sender(initial_size=-3.0)
        self.assertEqual(sender.direction, "SELL")

    def test_zero_initial_size_selects_buy(self):
        # Zero is treated as BUY (non-negative).
        sender = _make_sender(initial_size=0.0)
        self.assertEqual(sender.direction, "BUY")

    def test_size_spinbox_always_positive_for_buy(self):
        sender = _make_sender(initial_size=5.0)
        self.assertGreaterEqual(sender.size_spinbox.value(), 0.0)

    def test_size_spinbox_always_positive_for_sell(self):
        sender = _make_sender(initial_size=-7.0)
        self.assertGreaterEqual(sender.size_spinbox.value(), 0.0)

    def test_size_spinbox_abs_value_preserved(self):
        sender = _make_sender(initial_size=-3.75)
        self.assertAlmostEqual(sender.size_spinbox.value(), 3.75)

    def test_size_spinbox_minimum_is_zero(self):
        sender = _make_sender()
        self.assertEqual(sender.size_spinbox.minimum(), 0.0)

    def test_toggle_buy_to_sell(self):
        sender = _make_sender(initial_size=1.0)
        self.assertEqual(sender.direction, "BUY")
        sender._set_direction("SELL")
        self.assertEqual(sender.direction, "SELL")

    def test_toggle_sell_to_buy(self):
        sender = _make_sender(initial_size=-1.0)
        self.assertEqual(sender.direction, "SELL")
        sender._set_direction("BUY")
        self.assertEqual(sender.direction, "BUY")

    def test_buy_button_checked_when_buy(self):
        sender = _make_sender(initial_size=1.0)
        self.assertTrue(sender._buy_btn.isChecked())
        self.assertFalse(sender._sell_btn.isChecked())

    def test_sell_button_checked_when_sell(self):
        sender = _make_sender(initial_size=-1.0)
        self.assertFalse(sender._buy_btn.isChecked())
        self.assertTrue(sender._sell_btn.isChecked())


# ─── ManualOrderSender — price band check ────────────────────────────────────
#
# Market: bid=99, ask=101, mid=100.  band=5%, warn=2%.
#
# BUY:  passive  = price ≤ 99 (≤ bid)   → always ok, no band check.
#       at ask   = price = 101           → ok (price ≤ ask reference).
#       warn     = price > ask and deviation > warn_pct: 101×1.02=103.02
#       reject   = price > ask and deviation > hard_pct: 101×1.05=106.05
#
# SELL: passive  = price ≥ 101 (≥ ask)  → always ok, no band check.
#       at bid   = price = 99            → ok (price ≥ bid reference).
#       warn     = price < bid and deviation > warn_pct: 99×0.98=97.02
#       reject   = price < bid and deviation > hard_pct: 99×0.95=94.05

class PriceBandTests(unittest.TestCase):

    def _sender_with_ref(self, bid: float, ask: float, token_id: int = 42):
        from widgets.pricing.ref_price import DictRefPriceProvider
        data = {token_id: _make_ref_price(bid, ask)}
        provider = DictRefPriceProvider(data)
        return _make_sender(token_id=token_id, provider=provider)

    # --- BUY: passive cases (price ≤ bid) ---

    def test_buy_at_bid_is_ok(self):
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(99.0, "BUY", _make_limits())
        self.assertEqual(status, "ok")

    def test_buy_below_bid_is_ok(self):
        # Bidding well below market — conservative, never a fat-finger risk.
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(50.0, "BUY", _make_limits())
        self.assertEqual(status, "ok")

    # --- BUY: within spread ---

    def test_buy_inside_spread_is_ok(self):
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(100.0, "BUY", _make_limits())
        self.assertEqual(status, "ok")

    def test_buy_at_ask_is_ok(self):
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(101.0, "BUY", _make_limits())
        self.assertEqual(status, "ok")

    # --- BUY: aggressive (above ask) ---

    def test_buy_slightly_above_ask_within_warn_is_ok(self):
        # 101 × 1.01 = 102.01 → 1% above ask, below warn threshold (2%)
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(102.0, "BUY", _make_limits())
        self.assertEqual(status, "ok")

    def test_buy_above_ask_exceeds_warn_is_warn(self):
        # 101 × 1.03 = 104.03 → 3% above ask, above warn (2%) within hard (5%)
        sender = self._sender_with_ref(99.0, 101.0)
        status, msg = sender._check_price_band(104.03, "BUY", _make_limits())
        self.assertEqual(status, "warn")
        self.assertIn("above", msg)
        self.assertIn("ask", msg)

    def test_buy_above_ask_exceeds_hard_is_reject(self):
        # 101 × 1.06 = 107.06 → 6% above ask → reject
        sender = self._sender_with_ref(99.0, 101.0)
        status, msg = sender._check_price_band(107.06, "BUY", _make_limits())
        self.assertEqual(status, "reject")
        self.assertIn("above", msg)

    # --- SELL: passive cases (price ≥ ask) ---

    def test_sell_at_ask_is_ok(self):
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(101.0, "SELL", _make_limits())
        self.assertEqual(status, "ok")

    def test_sell_above_ask_is_ok(self):
        # Offering above the market — conservative.
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(200.0, "SELL", _make_limits())
        self.assertEqual(status, "ok")

    # --- SELL: within spread ---

    def test_sell_inside_spread_is_ok(self):
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(100.0, "SELL", _make_limits())
        self.assertEqual(status, "ok")

    def test_sell_at_bid_is_ok(self):
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(99.0, "SELL", _make_limits())
        self.assertEqual(status, "ok")

    # --- SELL: aggressive (below bid) ---

    def test_sell_slightly_below_bid_within_warn_is_ok(self):
        # 99 × 0.99 = 98.01 → 1% below bid, below warn (2%)
        sender = self._sender_with_ref(99.0, 101.0)
        status, _ = sender._check_price_band(98.01, "SELL", _make_limits())
        self.assertEqual(status, "ok")

    def test_sell_below_bid_exceeds_warn_is_warn(self):
        # 99 × 0.97 = 96.03 → 3% below bid → warn
        sender = self._sender_with_ref(99.0, 101.0)
        status, msg = sender._check_price_band(96.03, "SELL", _make_limits())
        self.assertEqual(status, "warn")
        self.assertIn("below", msg)
        self.assertIn("bid", msg)

    def test_sell_below_bid_exceeds_hard_is_reject(self):
        # 99 × 0.94 = 93.06 → 6% below bid → reject
        sender = self._sender_with_ref(99.0, 101.0)
        status, msg = sender._check_price_band(93.06, "SELL", _make_limits())
        self.assertEqual(status, "reject")
        self.assertIn("below", msg)

    # --- No reference ---

    def test_no_ref_data_require_ref_true_returns_no_ref(self):
        from widgets.pricing.ref_price import DictRefPriceProvider
        provider = DictRefPriceProvider({})
        sender = _make_sender(token_id=99, provider=provider)
        status, _ = sender._check_price_band(100.0, "BUY", _make_limits(price_band_require_ref=True))
        self.assertEqual(status, "no_ref")

    def test_no_ref_data_require_ref_false_returns_ok(self):
        from widgets.pricing.ref_price import DictRefPriceProvider
        provider = DictRefPriceProvider({})
        sender = _make_sender(token_id=99, provider=provider)
        status, _ = sender._check_price_band(100.0, "BUY", _make_limits(price_band_require_ref=False))
        self.assertEqual(status, "ok")

    def test_no_provider_always_ok(self):
        sender = _make_sender(provider=None)
        status, _ = sender._check_price_band(999_999.0, "BUY", _make_limits())
        self.assertEqual(status, "ok")


# ─── ManualOrderSender — notional and qty-coin computation ───────────────────
#
# Notional = underlying USD exposure, not premium paid:
#   Options:      qty_btc × spot_usd   (e.g. 0.5 BTC option at $50k = $25k notional)
#   Futures/Perp: qty_usd              (Deribit futures qty IS in USD)

class NotionalComputationTests(unittest.TestCase):

    # --- options ---

    def test_option_notional_with_spot(self):
        # 0.5 BTC option at $50k spot → $25,000 notional
        sender = _make_sender(spot_usd=50_000.0, is_option=True)
        self.assertAlmostEqual(sender._compute_notional(0.5), 25_000.0)

    def test_option_notional_without_spot_returns_raw_btc(self):
        sender = _make_sender(spot_usd=None, is_option=True)
        self.assertAlmostEqual(sender._compute_notional(0.5), 0.5)

    def test_option_notional_spot_zero_returns_raw_btc(self):
        sender = _make_sender(spot_usd=0.0, is_option=True)
        self.assertAlmostEqual(sender._compute_notional(1.0), 1.0)

    def test_option_fmt_notional_with_spot(self):
        sender = _make_sender(spot_usd=50_000.0, is_option=True)
        label = sender._fmt_notional(25_000.0)
        self.assertIn("$", label)
        self.assertIn("USD", label)

    def test_option_fmt_notional_no_spot(self):
        sender = _make_sender(spot_usd=None, is_option=True)
        label = sender._fmt_notional(0.5)
        self.assertIn("BTC", label)

    # --- futures / perp ---

    def test_futures_notional_is_qty_usd(self):
        # Futures qty IS in USD on Deribit — notional = qty directly.
        sender = _make_sender(spot_usd=50_000.0, is_option=False)
        self.assertAlmostEqual(sender._compute_notional(10_000.0), 10_000.0)

    def test_futures_fmt_notional(self):
        sender = _make_sender(spot_usd=50_000.0, is_option=False)
        label = sender._fmt_notional(10_000.0)
        self.assertIn("$", label)
        self.assertIn("USD", label)

    # --- qty_in_coin ---

    def test_option_qty_coin_is_identity(self):
        sender = _make_sender(spot_usd=50_000.0, is_option=True)
        qty_coin, ok, _ = sender._qty_in_coin(1.5)
        self.assertTrue(ok)
        self.assertAlmostEqual(qty_coin, 1.5)

    def test_futures_qty_coin_divides_by_spot(self):
        # $50,000 USD futures at BTC=$50k → 1 BTC-equivalent
        sender = _make_sender(spot_usd=50_000.0, is_option=False)
        qty_coin, ok, _ = sender._qty_in_coin(50_000.0)
        self.assertTrue(ok)
        self.assertAlmostEqual(qty_coin, 1.0)

    def test_futures_qty_coin_no_spot_returns_not_ok(self):
        sender = _make_sender(spot_usd=None, is_option=False)
        qty_coin, ok, msg = sender._qty_in_coin(50_000.0)
        self.assertFalse(ok)
        self.assertIn("spot_usd", msg)


if __name__ == "__main__":
    unittest.main(verbosity=2)
