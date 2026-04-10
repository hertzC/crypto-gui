"""
Mock data provider for GUI testing without a live server.

Usage: python gui.py --mock

Generates realistic crypto options data and feeds it directly
to the GUI's handler methods on a timer.
"""

import math
import random
import time
from datetime import datetime, timedelta

from PyQt6.QtCore import QTimer, QObject

from cpp_structs import (
    BasePriceUI, InstrumentInfoExpiryUI, VolFittingUI, RiskUpdateUI,
    MetadataUI, TradeListUI, ParamUpdateUI, InstrumentSymbolMapUI,
    ExecutorRequestUI,
    ORDER_STATUS_ORDER_SENT, ORDER_STATUS_ORDER_CONFIRMED, ORDER_STATUS_ORDER_FILLED,
)
from config.instrument_symbol_registry import get_registry as get_symbol_registry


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
        # Fake executor request state: request_id -> dict
        self._executor_requests: dict[int, dict] = {}

        # Intercept outbound TCP commands so the mock can react to
        # manual orders / TWAP requests and echo fake executor updates
        # back into the GUI. In mock mode send_tcp_data_signal has no
        # real TCP peer, so without this hook the manual order panel
        # would appear to do nothing on Send.
        self._gui.send_tcp_data_signal.connect(self._on_outbound_command)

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

        self._send_base_price()
        # Rotate through expiries — send one per tick to mimic real behavior.
        # The perp is sent on its own rotation slot after the options expiries.
        rotation = EXPIRIES + [PERP_EXPIRY]
        expiry_idx = self._tick % len(rotation)
        target_expiry = rotation[expiry_idx]
        if target_expiry == PERP_EXPIRY:
            self._send_perp_info()
        else:
            self._send_instrument_info(target_expiry)
        self._send_vol_fitting()
        if self._tick % 3 == 0:
            self._send_risk()
        if self._tick % 10 == 0:
            self._send_trade()
        # Advance fake executor requests (confirm -> partial fill -> full fill)
        self._advance_executor_requests()

    # ─── Metadata ─────────────────────────────────────────────────

    def _send_metadata(self) -> None:
        metadata = MetadataUI()
        metadata.mUnderlying = b"BTC"
        # Expose the perp as an extra expiry slot so the option window
        # treats it as a valid target for future_info rendering.
        all_expiries = EXPIRIES + [PERP_EXPIRY]
        metadata.mNumExpiries = len(all_expiries)
        metadata.mIsSimulation = 1
        for i, exp in enumerate(all_expiries):
            metadata.mExpiries[i] = exp
            # Perp has a single instrument (itself); options expiries have
            # STRIKES_PER_EXPIRY calls + puts plus 1 future.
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

        # pos_mult and pos_pow per expiry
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
        # Perp entry — distinct token outside the per-expiry option range.
        symbol_map.mInstrumentSymbolMap[idx].mToken = PERP_TOKEN
        symbol_map.mInstrumentSymbolMap[idx].mSymbol = b"BTC-PERPETUAL"
        idx += 1
        for exp in EXPIRIES:
            # Future token = expiry * 1000 (see _send_instrument_info)
            fut_token = exp * 1000
            fut_symbol = f"BTC-{exp}-FUT".encode("ascii")[:24]
            symbol_map.mInstrumentSymbolMap[idx].mToken = fut_token
            symbol_map.mInstrumentSymbolMap[idx].mSymbol = fut_symbol
            idx += 1

            # Options — mirror token arithmetic in _send_instrument_info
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

    # ─── Base Price ───────────────────────────────────────────────

    def _send_base_price(self) -> None:
        bp = BasePriceUI()
        bp.mCount = len(EXPIRIES)
        for i, exp in enumerate(EXPIRIES):
            days = self._days_to_expiry(exp)
            tte = max(days / 365.0, 0.001)
            rate = 0.04 + random.gauss(0, 0.002)
            forward = self._spot * math.exp(rate * tte)

            bp.mBasePriceExpiry[i].mExpiryDate = exp
            bp.mBasePriceExpiry[i].mSpotPrice = self._spot
            bp.mBasePriceExpiry[i].mForwardPrice = forward
            bp.mBasePriceExpiry[i].mDiscountFactor = math.exp(-rate * tte)
            bp.mBasePriceExpiry[i].mInterestRate = rate
            bp.mBasePriceExpiry[i].mTimeToExpiry = tte

        self._gui.base_price_window.update_base_price(bp)

    # ─── Instrument Info ──────────────────────────────────────────

    def _send_instrument_info(self, expiry: int) -> None:
        info = InstrumentInfoExpiryUI()
        info.mExpiryDate = expiry
        info.mGlobalTradingOn = 1

        days = self._days_to_expiry(expiry)
        tte = max(days / 365.0, 0.001)
        forward = self._spot * math.exp(0.04 * tte)
        atm_strike = round(forward / STRIKE_SPACING) * STRIKE_SPACING
        vol_ref = 0.55 + random.gauss(0, 0.01)

        idx = 0
        # Add future instrument
        fut = info.mInstrumentInfo[idx]
        fut.mToken = expiry * 1000
        fut.mExpiryDate = expiry
        fut.mBasePrice = self._spot
        fut.mForwardPrice = forward
        fut.mStrikePrice = 0
        fut.mIsOption = 0
        fut.mIsCall = 0
        fut.mBidPrice = (forward - 5) / self._spot
        fut.mAskPrice = (forward + 5) / self._spot
        fut.mBidQty = random.uniform(1, 10)
        fut.mAskQty = random.uniform(1, 10)
        fut.mDelta = 1.0
        idx += 1

        half = STRIKES_PER_EXPIRY // 2
        for strike_offset in range(-half, half):
            strike = atm_strike + strike_offset * STRIKE_SPACING
            moneyness = math.log(strike / forward) / math.sqrt(tte)

            # Simple vol smile
            vol = vol_ref + 0.0003 * moneyness ** 2 - 0.01 * moneyness
            vol = max(vol, 0.1)
            vol += random.gauss(0, 0.005)

            d1 = (math.log(forward / strike) + 0.5 * vol ** 2 * tte) / (vol * math.sqrt(tte))
            nd1 = 0.5 * (1 + math.erf(d1 / math.sqrt(2)))
            call_delta = nd1
            npdf = math.exp(-0.5 * d1 ** 2) / math.sqrt(2 * math.pi)
            gamma = npdf / (forward * vol * math.sqrt(tte))
            vega = forward * npdf * math.sqrt(tte)
            theta = -(forward * npdf * vol) / (2 * math.sqrt(tte))

            # BS call price
            d2 = d1 - vol * math.sqrt(tte)
            nd2 = 0.5 * (1 + math.erf(d2 / math.sqrt(2)))
            call_price = (forward * nd1 - strike * nd2) * math.exp(-0.04 * tte)
            put_price = call_price - (forward - strike) * math.exp(-0.04 * tte)

            spread = max(call_price * 0.02, 0.5)

            for is_call in [1, 0]:
                inst = info.mInstrumentInfo[idx]
                inst.mToken = expiry * 1000 + abs(strike_offset) * 2 + (1 - is_call) + 1
                inst.mInstrumentIndex = idx
                inst.mExpiryDate = expiry
                inst.mBasePrice = self._spot
                inst.mForwardPrice = forward
                inst.mStrikePrice = strike
                inst.mIsOption = 1
                inst.mIsCall = is_call
                inst.mIsTradeable = 1 if random.random() > 0.3 else 0
                inst.mQuotingType = random.choice([1, 1, 1, 2, 3])

                price = call_price if is_call else put_price
                price = max(price, 1.0)
                # Ensure spread doesn't exceed the price — otherwise
                # bid goes negative.
                spread = min(spread, price * 0.95)
                bid = max(price - spread / 2, 0.01)
                ask = price + spread / 2
                inst.mBidPrice = bid / self._spot
                inst.mAskPrice = ask / self._spot
                inst.mBidQty = random.uniform(0.1, 5.0)
                inst.mAskQty = random.uniform(0.1, 5.0)
                inst.mFittedPrice = price / self._spot
                fair = max(price + random.gauss(0, 0.5), 0.01)
                inst.mFairPrice = fair / self._spot
                inst.mFairBidPrice = max(fair - spread / 2, 0.01) / self._spot
                inst.mFairAskPrice = (fair + spread / 2) / self._spot
                inst.mPositionSize = random.choice([0, 0, 0, 0, random.uniform(-5, 5)])

                delta = call_delta if is_call else call_delta - 1
                inst.mDelta = delta
                inst.mGamma = gamma
                inst.mTheta = theta / self._spot
                inst.mVega = vega / self._spot

                bid_vol = max(vol - 0.005, 0.01)
                ask_vol = vol + 0.005
                inst.mTargetIvBid = bid_vol
                inst.mTargetIvAsk = ask_vol
                inst.mFittedIv = max(vol, 0.01)
                inst.mFairIv = max(vol + random.gauss(0, 0.003), 0.01)

                inst.mSensitivityToVolRef = vega * 0.01
                inst.mSensitivityToSlope = vega * 0.005
                inst.mSensitivityToPutCurve = vega * 0.003 if not is_call else 0
                inst.mSensitivityToCallCurve = vega * 0.003 if is_call else 0
                inst.mMinDimeQuantity = random.choice([0.1, 0.5, 1.0])

                idx += 1

        info.mCount = idx
        self._gui.instruments_info_window.update_instruments_info(info)

    # ─── Perp ─────────────────────────────────────────────────────

    def _send_perp_info(self) -> None:
        """Emit a one-instrument expiry payload representing BTC-PERPETUAL.

        The GUI routes any mIsOption==0 instrument into futures_info keyed
        by its expiry, so a dedicated sentinel expiry gives the perp its
        own row in the option window without disturbing the dated futures.
        """
        info = InstrumentInfoExpiryUI()
        info.mExpiryDate = PERP_EXPIRY
        info.mGlobalTradingOn = 1

        perp = info.mInstrumentInfo[0]
        perp.mToken = PERP_TOKEN
        perp.mExpiryDate = PERP_EXPIRY
        perp.mBasePrice = self._spot
        perp.mForwardPrice = self._spot
        perp.mStrikePrice = 0
        perp.mIsOption = 0
        perp.mIsCall = 0
        # Perp bid/ask stored as absolute USD (same convention the option
        # window uses for futures after the force_native_decimals fix).
        perp.mBidPrice = self._spot - random.uniform(0.5, 2.0)
        perp.mAskPrice = self._spot + random.uniform(0.5, 2.0)
        perp.mBidQty = random.uniform(5, 50)
        perp.mAskQty = random.uniform(5, 50)
        perp.mDelta = 1.0
        perp.mPositionSize = random.choice([0, 0, 0, random.uniform(-3, 3)])

        info.mCount = 1
        self._gui.instruments_info_window.update_instruments_info(info)

    # ─── Executor Requests (manual order / TWAP echo) ────────────

    def _on_outbound_command(self, message: str) -> None:
        """Intercept outbound TCP commands from the GUI and echo fake state
        back into the executor request window.

        Recognizes the command forms the manual order sender and TWAP
        panel emit:
            executor$new-order$<token>$<size>$<price>$<req_id>
            executor$take-position$<token>$<size>$<price>$<req_id>
            executor$twap$...$<req_id>
            executor$cancel$<req_id>
        """
        if not isinstance(message, str) or not message.startswith("executor$"):
            return
        parts = message.split("$")
        if len(parts) < 2:
            return
        verb = parts[1]

        if verb == "cancel" and len(parts) >= 3:
            try:
                req_id = int(parts[2])
            except ValueError:
                return
            state = self._executor_requests.get(req_id)
            if state is not None:
                state["status"] = ORDER_STATUS_ORDER_FILLED  # treat as terminal
                state["open_qty"] = 0.0
                self._emit_executor_update(req_id)
            return

        # new-order / take-position / twap all carry <token>,<size>,<price>,<req_id>
        # (different positions depending on verb, but the last four fields
        # are consistently token,size,price,req_id in the current protocol).
        if len(parts) < 6:
            return
        try:
            token = int(parts[2])
            size = float(parts[3])
            req_id = int(parts[-1])
        except (ValueError, IndexError):
            return

        self._executor_requests[req_id] = {
            "token": token,
            "total_qty": abs(size),
            "open_qty": abs(size),
            "filled_qty": 0.0,
            "side": 0 if size >= 0 else 1,  # 0=buy, 1=sell (mock convention)
            "status": ORDER_STATUS_ORDER_SENT,
            "ticks_since_sent": 0,
        }
        self._emit_executor_update(req_id)

    def _advance_executor_requests(self) -> None:
        """Walk fake orders through SENT -> CONFIRMED -> partial fill -> FILLED."""
        for req_id, state in list(self._executor_requests.items()):
            if state["status"] == ORDER_STATUS_ORDER_FILLED:
                continue
            state["ticks_since_sent"] += 1
            if state["status"] == ORDER_STATUS_ORDER_SENT and state["ticks_since_sent"] >= 1:
                state["status"] = ORDER_STATUS_ORDER_CONFIRMED
                self._emit_executor_update(req_id)
                continue
            if state["status"] == ORDER_STATUS_ORDER_CONFIRMED and state["ticks_since_sent"] >= 2:
                # Fill half, then fully on the next tick
                half = state["total_qty"] / 2
                if state["filled_qty"] < half:
                    state["filled_qty"] = half
                    state["open_qty"] = state["total_qty"] - half
                else:
                    state["filled_qty"] = state["total_qty"]
                    state["open_qty"] = 0.0
                    state["status"] = ORDER_STATUS_ORDER_FILLED
                self._emit_executor_update(req_id)

    def _emit_executor_update(self, req_id: int) -> None:
        state = self._executor_requests.get(req_id)
        if state is None:
            return
        req = ExecutorRequestUI()
        req.mId = req_id
        req.mToken = state["token"]
        req.mOpenQty = state["open_qty"]
        req.mFilledQty = state["filled_qty"]
        req.mOrderStatus = state["status"]
        req.mOrderSide = state["side"]
        # New fields added by TWAP window commit — fine to leave as 0.
        self._gui.executor_request_window.add_request_update(req)

    # ─── Vol Fitting ──────────────────────────────────────────────

    def _send_vol_fitting(self) -> None:
        vf = VolFittingUI()
        vf.mCount = len(EXPIRIES)

        for i, exp in enumerate(EXPIRIES):
            days = self._days_to_expiry(exp)
            tte = max(days / 365.0, 0.001)
            forward = self._spot * math.exp(0.04 * tte)
            atm_strike = round(forward / STRIKE_SPACING) * STRIKE_SPACING
            vol_ref = 0.55 + random.gauss(0, 0.005)

            vfe = vf.mVolFittingExpiry[i]
            vfe.mExpiryDate = exp
            vfe.mErrorFit = random.uniform(0.00001, 0.001)
            vfe.mIsVolFittingAuto = 1

            vfe.mVolParamsFitted.mVolRef = vol_ref
            vfe.mVolParamsFitted.mSlope = -0.08 + random.gauss(0, 0.005)
            vfe.mVolParamsFitted.mPutCurve = 0.03 + random.gauss(0, 0.002)
            vfe.mVolParamsFitted.mCallCurve = 0.04 + random.gauss(0, 0.002)
            vfe.mVolParamsFitted.mDownCutoff = -0.9
            vfe.mVolParamsFitted.mUpCutoff = 0.01
            vfe.mVolParamsFitted.mDownSmoothing = 2.3
            vfe.mVolParamsFitted.mUpSmoothing = 1.0

            vfe.mVolParamsFair.mVolRef = vol_ref + random.gauss(0, 0.002)
            vfe.mVolParamsFair.mSlope = vfe.mVolParamsFitted.mSlope + random.gauss(0, 0.001)
            vfe.mVolParamsFair.mPutCurve = vfe.mVolParamsFitted.mPutCurve + random.gauss(0, 0.001)
            vfe.mVolParamsFair.mCallCurve = vfe.mVolParamsFitted.mCallCurve + random.gauss(0, 0.001)
            vfe.mVolParamsFair.mDownCutoff = vfe.mVolParamsFitted.mDownCutoff
            vfe.mVolParamsFair.mUpCutoff = vfe.mVolParamsFitted.mUpCutoff
            vfe.mVolParamsFair.mDownSmoothing = vfe.mVolParamsFitted.mDownSmoothing
            vfe.mVolParamsFair.mUpSmoothing = vfe.mVolParamsFitted.mUpSmoothing

            half = STRIKES_PER_EXPIRY // 2
            n_strikes = min(STRIKES_PER_EXPIRY, 60)
            vfe.mCount = n_strikes
            for j in range(n_strikes):
                strike = atm_strike + (j - half) * STRIKE_SPACING
                moneyness = math.log(strike / forward) / math.sqrt(tte)
                vol = vol_ref + 0.0003 * moneyness ** 2 - 0.01 * moneyness
                vol = max(vol, 0.1)

                vfe.mStrikes[j] = strike
                vfe.mTargetIvBid[j] = vol - 0.005
                vfe.mTargetIvAsk[j] = vol + 0.005
                vfe.mFittedIv[j] = vol + random.gauss(0, 0.002)
                vfe.mFairIv[j] = vol + random.gauss(0, 0.003)

        self._gui.vol_fitting_window.update_vol_fitting(vf)
        # Update vol params windows
        for i in range(int(vf.mCount)):
            vfe = vf.mVolFittingExpiry[i]
            self._gui.fitted_vol_window.update_params(
                vfe.mExpiryDate, vfe.mVolParamsFitted, error_fit=float(vfe.mErrorFit))
            self._gui.fair_vol_window.update_params(
                vfe.mExpiryDate, vfe.mVolParamsFair, error_fit=float(vfe.mErrorFit))

    # ─── Risk ─────────────────────────────────────────────────────

    def _send_risk(self) -> None:
        risk = RiskUpdateUI()
        risk.mCount = len(EXPIRIES)

        total_delta = total_gamma = total_theta = total_vega = 0
        for i, exp in enumerate(EXPIRIES):
            r = risk.mRiskInfo[i]
            r.mExpiryDate = exp
            r.mDelta = random.gauss(0, 2)
            r.mCashDelta = r.mDelta * self._spot
            r.mGamma = random.gauss(0, 500)
            r.mTheta = random.uniform(-200, -10)
            r.mVega = random.uniform(50, 500)
            r.mIVRisk = random.gauss(0, 1)
            r.mSlopeRisk = random.gauss(0, 0.5)
            r.mCallCurvatureRisk = random.gauss(0, 0.3)
            r.mPutCurvatureRisk = random.gauss(0, 0.3)
            total_delta += r.mDelta
            total_gamma += r.mGamma
            total_theta += r.mTheta
            total_vega += r.mVega

        risk.mTotalRiskInfo.mDelta = total_delta
        risk.mTotalRiskInfo.mCashDelta = total_delta * self._spot
        risk.mTotalRiskInfo.mGamma = total_gamma
        risk.mTotalRiskInfo.mTheta = total_theta
        risk.mTotalRiskInfo.mVega = total_vega

        self._gui.risk_window.update_risk(risk)

    # ─── Trades ───────────────────────────────────────────────────

    def _send_trade(self) -> None:
        trade_list = TradeListUI()
        trade_list.mCount = 1
        t = trade_list.mTrades[0]
        exp = random.choice(EXPIRIES)
        strike = round(self._spot / STRIKE_SPACING) * STRIKE_SPACING + random.choice([-2, -1, 0, 1, 2]) * STRIKE_SPACING
        side = "C" if random.random() > 0.5 else "P"
        t.mSymbol = f"BTC-{exp}-{strike}-{side}".encode()[:23]
        t.mTradeTime = int(time.time() * 1000)
        t.mPrice = random.uniform(0.001, 0.05)
        t.mQuantity = random.uniform(0.1, 2.0)
        t.mIsBuySide = random.choice([0, 1])
        t.mCurrentPosition = random.uniform(-5, 5)
        t.mIsOurOrder = random.choice([0, 0, 1])  # 1/3 chance it's ours

        if t.mIsOurOrder:
            self._gui.trade_window.add_trade(t)
        else:
            self._gui.market_trade_window.add_trade(t)

    # ─── Helpers ──────────────────────────────────────────────────

    def _days_to_expiry(self, expiry: int) -> float:
        exp_date = datetime.strptime(str(expiry), "%Y%m%d")
        now = datetime.now()
        return max((exp_date - now).total_seconds() / 86400, 0.01)
