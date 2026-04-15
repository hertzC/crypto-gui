"""Phase-0 safety foundations: notional calc, risk limits, ref price, audit, conn bus."""

import json
import os
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from widgets.pricing.notional import (
    PriceUnits,
    QtyUnits,
    compute_notional,
)
from widgets.pricing.ref_price import (
    DictRefPriceProvider,
    OptionWindowRefPriceProvider,
    RefPrice,
)
from audit.audit_log import AuditEvent, AuditLogWriter
from network.connection_state import ConnectionStateBus


class NotionalTests(unittest.TestCase):
    """Truth-table tests from the docstring of widgets/pricing/notional.py."""

    def test_perp_buy_coin_qty_usd_price(self):
        r = compute_notional(
            qty=0.5, price=51_000.0,
            price_units=PriceUnits.USD, qty_units=QtyUnits.COIN,
        )
        self.assertAlmostEqual(r.notional_usd, 25_500.0)
        self.assertAlmostEqual(r.side_signed_usd, 25_500.0)

    def test_perp_sell_signed(self):
        r = compute_notional(
            qty=-0.5, price=51_000.0,
            price_units=PriceUnits.USD, qty_units=QtyUnits.COIN,
        )
        self.assertAlmostEqual(r.notional_usd, 25_500.0)
        self.assertAlmostEqual(r.side_signed_usd, -25_500.0)

    def test_usd_notional_qty_ignores_price_and_spot(self):
        r = compute_notional(
            qty=25_500.0, price=999_999.0,
            price_units=PriceUnits.USD, qty_units=QtyUnits.USD_NOTIONAL,
        )
        self.assertAlmostEqual(r.notional_usd, 25_500.0)

    def test_option_premium_in_coin_requires_spot(self):
        with self.assertRaises(ValueError):
            compute_notional(
                qty=1.0, price=0.05,
                price_units=PriceUnits.COIN, qty_units=QtyUnits.CONTRACTS,
            )

    def test_option_premium_in_coin_with_spot(self):
        r = compute_notional(
            qty=1.0, price=0.05,
            price_units=PriceUnits.COIN, qty_units=QtyUnits.CONTRACTS,
            spot_usd=50_000.0,
        )
        self.assertAlmostEqual(r.notional_usd, 2_500.0)

    def test_option_already_in_usd(self):
        r = compute_notional(
            qty=1.0, price=2_500.0,
            price_units=PriceUnits.USD, qty_units=QtyUnits.CONTRACTS,
        )
        self.assertAlmostEqual(r.notional_usd, 2_500.0)

    def test_rejects_nan(self):
        with self.assertRaises(ValueError):
            compute_notional(
                qty=float("nan"), price=1.0,
                price_units=PriceUnits.USD, qty_units=QtyUnits.COIN,
            )

    def test_rejects_inf(self):
        with self.assertRaises(ValueError):
            compute_notional(
                qty=1.0, price=float("inf"),
                price_units=PriceUnits.USD, qty_units=QtyUnits.COIN,
            )

    def test_rejects_zero_spot(self):
        with self.assertRaises(ValueError):
            compute_notional(
                qty=1.0, price=0.05,
                price_units=PriceUnits.COIN, qty_units=QtyUnits.CONTRACTS,
                spot_usd=0.0,
            )


class RiskLimitsTests(unittest.TestCase):
    """Limits clamp hard floors regardless of file content."""

    def setUp(self):
        # Import lazily so we can monkey-patch the module's file paths.
        import config.risk_limits as rl
        self._rl = rl
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def _make_manager(self, defaults: dict, local: dict | None = None):
        d = os.path.join(self._tmp.name, "defaults.json")
        with open(d, "w") as f:
            json.dump(defaults, f)
        l_path = os.path.join(self._tmp.name, "local.json")
        if local is not None:
            with open(l_path, "w") as f:
                json.dump(local, f)
        return self._rl.RiskLimitsManager(defaults_file=d, local_file=l_path)

    def test_zero_max_clip_is_clamped_to_floor(self):
        # A misconfigured 0 must NOT silently disable the cap.
        mgr = self._make_manager({"max_clip_notional_usd": 0.0})
        self.assertGreaterEqual(mgr.snapshot().max_clip_notional_usd, 100.0)

    def test_warn_band_above_hard_band_clamps_warn_down(self):
        # Critical: must NOT raise the hard band; that would silently widen
        # the fat-finger threshold.
        mgr = self._make_manager({"price_band_pct": 1.0, "price_band_warn_pct": 3.0})
        snap = mgr.snapshot()
        self.assertEqual(snap.price_band_pct, 1.0)
        self.assertEqual(snap.price_band_warn_pct, 1.0)

    def test_snapshot_containers_are_immutable(self):
        mgr = self._make_manager({"max_clip_qty_by_symbol": {"BTC": 1.0}})
        snap = mgr.snapshot()
        with self.assertRaises(TypeError):
            snap.max_clip_qty_by_symbol["BTC"] = 9e9  # MappingProxyType
        with self.assertRaises((AttributeError, TypeError)):
            snap.reconnect_backoff_ms.append(99999)  # tuple has no append

    def test_local_overrides_defaults(self):
        mgr = self._make_manager(
            {"max_clip_notional_usd": 25_000.0},
            {"max_clip_notional_usd": 12_345.0},
        )
        self.assertAlmostEqual(mgr.snapshot().max_clip_notional_usd, 12_345.0)

    def test_max_clip_qty_per_symbol(self):
        mgr = self._make_manager({
            "max_clip_qty_by_symbol": {"BTC-PERPETUAL": 5.0},
        })
        snap = mgr.snapshot()
        self.assertEqual(snap.max_clip_qty("BTC-PERPETUAL"), 5.0)
        self.assertIsNone(snap.max_clip_qty("ETH-PERPETUAL"))

    def test_corrupt_json_falls_back(self):
        d = os.path.join(self._tmp.name, "bad.json")
        with open(d, "w") as f:
            f.write("{ not valid json")
        mgr = self._rl.RiskLimitsManager(defaults_file=d, local_file="/nonexistent")
        # Should not raise, should clamp from fallbacks.
        snap = mgr.snapshot()
        self.assertGreater(snap.max_clip_notional_usd, 0)


class RefPriceTests(unittest.TestCase):
    def test_dict_provider_roundtrip(self):
        rp = RefPrice(bid=100.0, ask=102.0, fair=101.0, queried_at_monotonic=time.monotonic())
        prov = DictRefPriceProvider({42: rp})
        got = prov.get(42)
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got.mid, 101.0)
        self.assertAlmostEqual(got.best_reference(), 101.0)
        self.assertIsNone(prov.get(99))

    def test_one_sided_book_no_mid(self):
        rp = RefPrice(bid=0.0, ask=100.0, fair=99.0, queried_at_monotonic=0.0)
        self.assertIsNone(rp.mid)
        # Falls back to fair.
        self.assertAlmostEqual(rp.best_reference(), 99.0)

    def test_no_data_returns_none(self):
        rp = RefPrice(bid=None, ask=None, fair=None, queried_at_monotonic=0.0)
        self.assertIsNone(rp.mid)
        self.assertIsNone(rp.best_reference())

    def test_adapter_does_not_raise_on_malformed_window(self):
        # Garbage window state must NOT crash the order-entry path.
        broken = SimpleNamespace(data={20260619: "not a dict"}, futures_info=None)
        prov = OptionWindowRefPriceProvider(broken)
        self.assertIsNone(prov.get(1234))

    def test_option_window_adapter(self):
        # Duck-typed window with the data dict shape used by OptionTradingWindow.
        info_call = SimpleNamespace(mToken=1234, mBidPrice=0.04, mAskPrice=0.06, mFairPrice=0.05)
        info_put = SimpleNamespace(mToken=5678, mBidPrice=0.03, mAskPrice=0.05, mFairPrice=0.04)
        window = SimpleNamespace(data={20260619: {50_000_00: {0: info_put, 1: info_call}}}, futures_info={})
        prov = OptionWindowRefPriceProvider(window)
        got = prov.get(1234)
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got.mid, 0.05)
        self.assertIsNone(prov.get(99999))

    def test_option_window_falls_back_to_futures(self):
        fut_info = SimpleNamespace(mToken=777, mBidPrice=49_999.0, mAskPrice=50_001.0, mFairPrice=50_000.0)
        window = SimpleNamespace(data={}, futures_info={0: fut_info})
        prov = OptionWindowRefPriceProvider(window)
        got = prov.get(777)
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got.mid, 50_000.0)


class AuditLogTests(unittest.TestCase):
    def test_records_one_event_per_line(self):
        with tempfile.TemporaryDirectory() as d:
            w = AuditLogWriter(log_dir=d, session_id="testsession")
            w.record(AuditEvent(event="INTENT", token_id=42, symbol="BTC-PERP",
                                side="BUY", qty=0.5, price=51_000.0,
                                notional_usd=25_500.0, mock_mode=True))
            w.record(AuditEvent(event="ACK", request_id=7))
            w.close()
            files = [f for f in os.listdir(d) if f.endswith(".jsonl")]
            self.assertEqual(len(files), 1)
            with open(os.path.join(d, files[0])) as f:
                lines = f.readlines()
            self.assertEqual(len(lines), 2)
            row1 = json.loads(lines[0])
            self.assertEqual(row1["event"], "INTENT")
            self.assertEqual(row1["session_id"], "testsession")
            self.assertEqual(row1["symbol"], "BTC-PERP")
            self.assertNotIn("venue", row1)  # None fields stripped
            self.assertIn("ts_iso", row1)

    def test_does_not_raise_on_io_error_and_counts_drops(self):
        # Writing into a non-existent directory we can't create should
        # log, drop, and increment the dropped-events counter.
        bad_dir = "/proc/1/cant_write_here"
        w = AuditLogWriter(log_dir=bad_dir, session_id="s")
        w.record(AuditEvent(event="INTENT"))
        w.record(AuditEvent(event="SENT"))
        self.assertEqual(w.dropped_events, 2)

    def test_qty_is_always_magnitude(self):
        with tempfile.TemporaryDirectory() as d:
            w = AuditLogWriter(log_dir=d, session_id="qtytest")
            w.record(AuditEvent(event="INTENT", side="SELL", qty=-3.5, price=100.0))
            w.close()
            files = [f for f in os.listdir(d) if f.endswith(".jsonl")]
            with open(os.path.join(d, files[0])) as f:
                row = json.loads(f.readline())
            self.assertEqual(row["qty"], 3.5)
            self.assertEqual(row["side"], "SELL")


class ConnectionStateBusTests(unittest.TestCase):
    def setUp(self):
        # Need a QApplication for signal delivery in same thread.
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None:
            self._app = QApplication([])
        self.bus = ConnectionStateBus()

    def test_idempotent_set(self):
        seen = []
        self.bus.connection_changed.connect(lambda c: seen.append(c))
        self.bus.set_connected(False)  # already False, no emit
        self.bus.set_connected(True)
        self.bus.set_connected(True)   # no emit
        self.bus.set_connected(False)
        self.assertEqual(seen, [True, False])

    def test_recovered_only_on_transition_to_true(self):
        seen = []
        self.bus.connection_recovered.connect(lambda: seen.append(True))
        self.bus.set_connected(True)
        self.bus.set_connected(False)
        self.bus.set_connected(True)
        self.assertEqual(len(seen), 2)

    def test_awaiting_ack_floor_at_zero(self):
        self.bus.note_order_acked()  # without prior send — must stay at 0
        self.assertEqual(self.bus.awaiting_ack(), 0)
        self.bus.note_order_sent()
        self.bus.note_order_sent()
        self.assertEqual(self.bus.awaiting_ack(), 2)
        self.bus.note_order_acked()
        self.assertEqual(self.bus.awaiting_ack(), 1)
        self.bus.reset_awaiting_ack()
        self.assertEqual(self.bus.awaiting_ack(), 0)

    def test_awaiting_ack_concurrent_send_ack_balanced(self):
        # Hammer note_order_sent and note_order_acked from multiple threads;
        # net counter should equal sends - acks (here 0), with no negative
        # transient and no lost increments.
        import threading as _t
        N = 5000
        T = 4

        def sender():
            for _ in range(N):
                self.bus.note_order_sent()

        def acker():
            for _ in range(N):
                self.bus.note_order_acked()

        # Pre-load enough sends so ackers always have work and the counter
        # isn't floored to zero by racing acks.
        for _ in range(N * T):
            self.bus.note_order_sent()

        threads = []
        for _ in range(T):
            threads.append(_t.Thread(target=sender))
            threads.append(_t.Thread(target=acker))
        for t in threads: t.start()
        for t in threads: t.join()

        # Sent: N*T preload + N*T from senders = 2*N*T. Acked: N*T.
        # Final counter = N*T.
        self.assertEqual(self.bus.awaiting_ack(), N * T)


if __name__ == "__main__":
    unittest.main()
