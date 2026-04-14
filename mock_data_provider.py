"""
Mock data provider for GUI testing without a live server.

Usage: python gui.py --mock

Generates realistic crypto options data and feeds it directly
to the GUI's handler methods on a timer.
"""

import random

from PyQt6.QtCore import QTimer, QObject

from cpp_structs import MetadataUI, InstrumentSymbolMapUI
from config.instrument_symbol_registry import get_registry as get_symbol_registry
from mock.generators import (
    generate_instrument_info, generate_perp_info, generate_base_price,
    generate_vol_fitting, generate_risk, generate_trade,
)
from mock.executor import MockExecutorHandler


# ── Configuration ─────────────────────────────────────────────────

SPOT_PRICE = 66_000.0
EXPIRIES = [20260402, 20260403, 20260404, 20260406, 20260410]
# Expiry used to model the perpetual. The C++ backend sends perps with
# mIsOption=0 and mExpiryDate=0 (prod convention); the GUI's futures_info
# dict keys off the raw expiry value, so 0 becomes its own slot and sits
# alongside the dated futures without colliding with any options expiry.
PERP_EXPIRY = 0
# Token ID for the perp — chosen outside the per-expiry range used for
# options so it never collides with an option token.
PERP_TOKEN = 999_999_001
STRIKES_PER_EXPIRY = 20
STRIKE_SPACING = 1000
UPDATE_INTERVAL_MS = 1000  # 1 second


class MockDataProvider(QObject):
    """Generates mock trading data and pushes it to GUI handler methods."""

    def __init__(self, gui: 'MultiWindowGUI', parent: QObject | None = None):
        super().__init__(parent)
        self._gui = gui
        self._tick = 0
        self._spot = SPOT_PRICE
        self._executor = MockExecutorHandler(gui)

        # Intercept outbound TCP commands so the mock can react to
        # manual orders / TWAP requests and echo fake executor updates
        # back into the GUI.
        self._gui.send_tcp_data_signal.connect(self._executor.on_outbound_command)

        # Send metadata first (expiries, params)
        self._send_metadata()
        self._send_instrument_symbol_map()

        # Start periodic updates
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(UPDATE_INTERVAL_MS)

    def _on_tick(self) -> None:
        self._tick += 1
        # Small random walk on spot
        self._spot += random.gauss(0, 50)

        bp = generate_base_price(self._spot, EXPIRIES)
        self._gui.base_price_window.update_base_price(bp)

        # Rotate through expiries — send one per tick to mimic real behavior.
        rotation = EXPIRIES + [PERP_EXPIRY]
        expiry_idx = self._tick % len(rotation)
        target_expiry = rotation[expiry_idx]
        if target_expiry == PERP_EXPIRY:
            info = generate_perp_info(self._spot, PERP_EXPIRY, PERP_TOKEN)
        else:
            info = generate_instrument_info(
                self._spot, target_expiry, STRIKES_PER_EXPIRY, STRIKE_SPACING)
        self._gui.instruments_info_window.update_instruments_info(info)

        vf = generate_vol_fitting(
            self._spot, EXPIRIES, STRIKES_PER_EXPIRY, STRIKE_SPACING)
        self._gui.vol_fitting_window.update_vol_fitting(vf)
        for i in range(int(vf.mCount)):
            vfe = vf.mVolFittingExpiry[i]
            common = dict(
                error_fit=float(vfe.mErrorFit),
                fit_status=int(vfe.mFitStatus),
                last_fit_ns=int(vfe.mLastFitTimestampNs),
            )
            self._gui.fitted_vol_window.update_params(
                vfe.mExpiryDate, vfe.mVolParamsFitted, **common)
            self._gui.fair_vol_window.update_params(
                vfe.mExpiryDate, vfe.mVolParamsFair, **common)

        if self._tick % 3 == 0:
            risk = generate_risk(self._spot, EXPIRIES)
            self._gui.risk_window.update_risk(risk)

        if self._tick % 10 == 0:
            trade_list = generate_trade(self._spot, EXPIRIES, STRIKE_SPACING)
            t = trade_list.mTrades[0]
            if t.mIsOurOrder:
                self._gui.trade_window.add_trade(t)
            else:
                self._gui.market_trade_window.add_trade(t)

        self._executor.advance_requests()

    # ─── Metadata ─────────────────────────────────────────────────

    def _send_metadata(self) -> None:
        metadata = MetadataUI()
        metadata.mUnderlying = b"BTC"
        all_expiries = EXPIRIES + [PERP_EXPIRY]
        metadata.mNumExpiries = len(all_expiries)
        metadata.mIsSimulation = 1
        for i, exp in enumerate(all_expiries):
            metadata.mExpiries[i] = exp
            metadata.mNumInstruments[i] = 1 if exp == PERP_EXPIRY else STRIKES_PER_EXPIRY * 2 + 1

        # Generate initial params
        param_idx = 0
        for exp in EXPIRIES:
            for name, pattern in [
                ("vega", "vega_per_vol"),
                ("slope", "slope_risk_per_point"),
                ("PC", "put_curve_risk_per_point"),
                ("CC", "call_curve_risk_per_point"),
            ]:
                entry = f"{pattern}_{exp}${random.uniform(100, 1000):.0f}"
                metadata.mParamNameValue[param_idx].mData = entry.encode()[:59]
                param_idx += 1
            for name, pattern in [
                ("base_inst_width", "base_inst_width_mult"),
                ("cost", "cost_width"),
                ("delta_width", "delta_width_multiplier"),
                ("vol_width", "vol_width"),
                ("max_width", "max_width"),
            ]:
                entry = f"{pattern}_{exp}${random.uniform(0.5, 3.0):.2f}"
                metadata.mParamNameValue[param_idx].mData = entry.encode()[:59]
                param_idx += 1
        for param_type in ["roll", "delta"]:
            entry = f"{param_type}_risk_per_{param_type}_point${random.uniform(50, 200):.0f}"
            metadata.mParamNameValue[param_idx].mData = entry.encode()[:59]
            param_idx += 1

        for exp in EXPIRIES:
            for name in ["pos_mult", "pos_pow"]:
                entry = f"{name}_{exp}${random.uniform(0.5, 2.0):.2f}"
                metadata.mParamNameValue[param_idx].mData = entry.encode()[:59]
                param_idx += 1

        metadata.mParamCount = param_idx
        self._gui.update_metadata(metadata)

    # ─── Instrument Symbol Map ────────────────────────────────────

    def _send_instrument_symbol_map(self) -> None:
        """Emit a fake symbol map matching the token scheme used for instruments."""
        symbol_map = InstrumentSymbolMapUI()
        idx = 0
        # Perp entry
        symbol_map.mInstrumentSymbolMap[idx].mToken = PERP_TOKEN
        symbol_map.mInstrumentSymbolMap[idx].mSymbol = b"BTC-PERPETUAL"
        idx += 1
        for exp in EXPIRIES:
            fut_token = exp * 1000
            fut_symbol = f"BTC-{exp}-FUT".encode("ascii")[:24]
            symbol_map.mInstrumentSymbolMap[idx].mToken = fut_token
            symbol_map.mInstrumentSymbolMap[idx].mSymbol = fut_symbol
            idx += 1

            half = STRIKES_PER_EXPIRY // 2
            forward = self._spot
            atm_strike = round(forward / STRIKE_SPACING) * STRIKE_SPACING
            for strike_offset in range(-half, half):
                strike = atm_strike + strike_offset * STRIKE_SPACING
                for is_call in (1, 0):
                    token = exp * 1000 + abs(strike_offset) * 2 + (1 - is_call) + 1
                    side = "C" if is_call else "P"
                    sym = f"BTC-{exp}-{int(strike)}-{side}".encode("ascii")[:24]
                    if idx >= 2000:
                        break
                    symbol_map.mInstrumentSymbolMap[idx].mToken = token
                    symbol_map.mInstrumentSymbolMap[idx].mSymbol = sym
                    idx += 1
        symbol_map.mCount = idx
        get_symbol_registry().update(symbol_map)
