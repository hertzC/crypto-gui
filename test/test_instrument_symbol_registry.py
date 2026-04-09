"""End-to-end test: feed a real InstrumentSymbolMapUI ctypes buffer through
the registry and assert decode + lookup correctness."""

import os
import sys
import unittest

# Ensure project root on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# PyQt6 app is required because the registry is a QObject with signals.
from PyQt6.QtCore import QCoreApplication

from cpp_structs import InstrumentSymbolMapUI
from config.instrument_symbol_registry import InstrumentSymbolRegistry


_app = QCoreApplication.instance() or QCoreApplication(sys.argv)


def _make_map_ui(entries: list[tuple[int, bytes]]) -> InstrumentSymbolMapUI:
    m = InstrumentSymbolMapUI()
    for i, (token, symbol) in enumerate(entries):
        m.mInstrumentSymbolMap[i].mToken = token
        m.mInstrumentSymbolMap[i].mSymbol = symbol[:24]
    m.mCount = len(entries)
    return m


class InstrumentSymbolRegistryTests(unittest.TestCase):

    def test_basic_decode_and_lookup(self) -> None:
        reg = InstrumentSymbolRegistry()
        reg.update(_make_map_ui([
            (100, b"BTC-20260402-70000-C"),
            (101, b"BTC-20260402-70000-P"),
            (200, b"BTC-20260402-FUT"),
        ]))
        self.assertEqual(reg.get(100), "BTC-20260402-70000-C")
        self.assertEqual(reg.get(101), "BTC-20260402-70000-P")
        self.assertEqual(reg.get(200), "BTC-20260402-FUT")
        self.assertIsNone(reg.get(999))
        self.assertTrue(reg.is_ready())

    def test_require_raises_on_unknown(self) -> None:
        reg = InstrumentSymbolRegistry()
        reg.update(_make_map_ui([(1, b"FOO")]))
        self.assertEqual(reg.require(1), "FOO")
        with self.assertRaises(KeyError):
            reg.require(2)

    def test_get_or_token_fallback(self) -> None:
        reg = InstrumentSymbolRegistry()
        reg.update(_make_map_ui([(1, b"FOO")]))
        self.assertEqual(reg.get_or_token(1), "FOO")
        self.assertEqual(reg.get_or_token(42), "token:42")

    def test_update_replaces_map(self) -> None:
        reg = InstrumentSymbolRegistry()
        reg.update(_make_map_ui([(1, b"OLD")]))
        reg.update(_make_map_ui([(2, b"NEW")]))
        self.assertIsNone(reg.get(1))
        self.assertEqual(reg.get(2), "NEW")

    def test_signal_fires_once_on_first_update(self) -> None:
        reg = InstrumentSymbolRegistry()
        fired = []
        reg.symbol_map_ready.connect(lambda: fired.append(True))
        reg.update(_make_map_ui([(1, b"A")]))
        reg.update(_make_map_ui([(1, b"A")]))
        self.assertEqual(len(fired), 1)

    def test_symbol_with_null_and_padding(self) -> None:
        reg = InstrumentSymbolRegistry()
        # Symbol shorter than 24 bytes: rest is zero-padded
        reg.update(_make_map_ui([(1, b"SHORT")]))
        self.assertEqual(reg.get(1), "SHORT")

    def test_non_ascii_bytes_do_not_crash(self) -> None:
        reg = InstrumentSymbolRegistry()
        reg.update(_make_map_ui([(1, b"BAD\xff\xfeBYTES")]))
        # errors="replace" should keep it readable without raising
        self.assertIsNotNone(reg.get(1))


if __name__ == "__main__":
    unittest.main()
