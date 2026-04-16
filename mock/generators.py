"""
Pure data-generation functions for mock trading data.

Each function builds and returns a single C++ struct instance.
They are stateless — all varying inputs (spot, expiry, etc.) are
passed as parameters so the caller controls the random walk.
"""

import math
import random
import time
from datetime import datetime

from cpp_structs import (
    BasePriceUI, InstrumentInfoExpiryUI, VolFittingUI, RiskUpdateUI,
    TradeListUI,
)


# ── Helpers ──────────────────────────────────────────────────────


def _round_opt_btc(price_btc: float) -> float:
    """Round a BTC-denominated option price to the nearest valid Deribit tick.

    Deribit BTC inverse option tick schedule:
        price ≤ 0.005 BTC  →  0.0001 BTC/tick
        price > 0.005 BTC  →  0.0005 BTC/tick
    """
    tick = 0.0001 if price_btc <= 0.005 else 0.0005
    rounded = round(price_btc / tick) * tick
    return max(rounded, tick)   # floor at 1 tick; never return 0.0


def _days_to_expiry(expiry: int) -> float:
    exp_date = datetime.strptime(str(expiry), "%Y%m%d")
    now = datetime.now()
    return max((exp_date - now).total_seconds() / 86400, 0.01)


# ── Instrument Info (options expiry) ─────────────────────────────


def generate_instrument_info(
    spot: float,
    expiry: int,
    strikes_per_expiry: int,
    strike_spacing: int,
) -> InstrumentInfoExpiryUI:
    """Build an InstrumentInfoExpiryUI for one options expiry."""
    info = InstrumentInfoExpiryUI()
    info.mExpiryDate = expiry
    info.mGlobalTradingOn = 1

    days = _days_to_expiry(expiry)
    tte = max(days / 365.0, 0.001)
    forward = spot * math.exp(0.04 * tte)
    atm_strike = round(forward / strike_spacing) * strike_spacing
    vol_ref = 0.55 + random.gauss(0, 0.01)

    idx = 0
    # Future instrument
    fut = info.mInstrumentInfo[idx]
    fut.mToken = expiry * 1000
    fut.mExpiryDate = expiry
    fut.mBasePrice = spot
    fut.mForwardPrice = forward
    fut.mStrikePrice = 0
    fut.mIsOption = 0
    fut.mIsCall = 0
    fut.mBidPrice = forward - 0.5   # USD, matching Deribit $0.5 tick
    fut.mAskPrice = forward + 0.5
    fut.mBidQty = random.uniform(1, 10)
    fut.mAskQty = random.uniform(1, 10)
    fut.mDelta = 1.0
    idx += 1

    half = strikes_per_expiry // 2
    for strike_offset in range(-half, half):
        strike = atm_strike + strike_offset * strike_spacing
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
            inst.mBasePrice = spot
            inst.mForwardPrice = forward
            inst.mStrikePrice = strike
            inst.mIsOption = 1
            inst.mIsCall = is_call
            inst.mIsTradeable = 1 if random.random() > 0.3 else 0
            inst.mQuotingType = random.choice([1, 1, 1, 2, 3])

            price = call_price if is_call else put_price
            price = max(price, 1.0)
            spread = min(spread, price * 0.95)
            bid = max(price - spread / 2, 0.01)
            ask = price + spread / 2

            bid_btc = _round_opt_btc(bid / spot)
            ask_btc = _round_opt_btc(ask / spot)
            # Guarantee bid < ask after rounding; add one tick if equal or inverted.
            if ask_btc <= bid_btc:
                ask_btc = bid_btc + (0.0001 if bid_btc <= 0.005 else 0.0005)
            inst.mBidPrice = bid_btc
            inst.mAskPrice = ask_btc
            inst.mBidQty = random.uniform(0.1, 5.0)
            inst.mAskQty = random.uniform(0.1, 5.0)
            inst.mFittedPrice = price / spot

            fair = max(price + random.gauss(0, 0.5), 0.01)
            inst.mFairPrice = fair / spot
            inst.mFairBidPrice = max(fair - spread / 2, 0.01) / spot
            inst.mFairAskPrice = (fair + spread / 2) / spot
            inst.mPositionSize = random.choice([0, 0, 0, 0, random.uniform(-5, 5)])

            delta = call_delta if is_call else call_delta - 1
            inst.mDelta = delta
            inst.mGamma = gamma
            inst.mTheta = theta / spot
            inst.mVega = vega / spot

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
    return info


# ── Perp ─────────────────────────────────────────────────────────


def generate_perp_info(
    spot: float,
    perp_expiry: int,
    perp_token: int,
) -> InstrumentInfoExpiryUI:
    """Build a one-instrument expiry payload representing BTC-PERPETUAL."""
    info = InstrumentInfoExpiryUI()
    info.mExpiryDate = perp_expiry
    info.mGlobalTradingOn = 1

    perp = info.mInstrumentInfo[0]
    perp.mToken = perp_token
    perp.mExpiryDate = perp_expiry
    perp.mBasePrice = spot
    perp.mForwardPrice = spot
    perp.mStrikePrice = 0
    perp.mIsOption = 0
    perp.mIsCall = 0
    perp.mBidPrice = spot - random.uniform(0.5, 2.0)
    perp.mAskPrice = spot + random.uniform(0.5, 2.0)
    perp.mBidQty = random.uniform(5, 50)
    perp.mAskQty = random.uniform(5, 50)
    perp.mDelta = 1.0
    perp.mPositionSize = random.choice([0, 0, 0, random.uniform(-3, 3)])

    info.mCount = 1
    return info


# ── Base Price ───────────────────────────────────────────────────


def generate_base_price(
    spot: float,
    expiries: list[int],
) -> BasePriceUI:
    """Build a BasePriceUI covering all dated expiries."""
    bp = BasePriceUI()
    bp.mCount = len(expiries)
    for i, exp in enumerate(expiries):
        days = _days_to_expiry(exp)
        tte = max(days / 365.0, 0.001)
        rate = 0.04 + random.gauss(0, 0.002)
        forward = spot * math.exp(rate * tte)

        bp.mBasePriceExpiry[i].mExpiryDate = exp
        bp.mBasePriceExpiry[i].mSpotPrice = spot
        bp.mBasePriceExpiry[i].mForwardPrice = forward
        bp.mBasePriceExpiry[i].mDiscountFactor = math.exp(-rate * tte)
        bp.mBasePriceExpiry[i].mInterestRate = rate
        bp.mBasePriceExpiry[i].mTimeToExpiry = tte
    return bp


# ── Vol Fitting ──────────────────────────────────────────────────


def generate_vol_fitting(
    spot: float,
    expiries: list[int],
    strikes_per_expiry: int,
    strike_spacing: int,
) -> VolFittingUI:
    """Build a VolFittingUI covering all dated expiries."""
    vf = VolFittingUI()
    vf.mCount = len(expiries)

    for i, exp in enumerate(expiries):
        days = _days_to_expiry(exp)
        tte = max(days / 365.0, 0.001)
        forward = spot * math.exp(0.04 * tte)
        atm_strike = round(forward / strike_spacing) * strike_spacing
        vol_ref = 0.55 + random.gauss(0, 0.005)

        vfe = vf.mVolFittingExpiry[i]
        vfe.mExpiryDate = exp
        vfe.mErrorFit = random.uniform(0.00001, 0.001)
        vfe.mIsVolFittingAuto = 1
        # FitStatus enum: 0=GOOD, 1=ACCEPTABLE, 2=POOR, 3=BAD_FIT, 4=TTE_EXPIRED,
        # 5=LOW_STRIKES, 6=DTE_TOO_LOW, 7=ARB_DETECTED, 8=WARMUP.
        # Front month gets a flaky LOW_STRIKES once in a while; everything
        # else is GOOD with the occasional ACCEPTABLE blip.
        if i == 0 and random.random() < 0.3:
            vfe.mFitStatus = 5  # LOW_STRIKES
        elif random.random() < 0.05:
            vfe.mFitStatus = 1  # ACCEPTABLE
        else:
            vfe.mFitStatus = 0  # GOOD
        # Last fit timestamp ~ now, with a small per-expiry jitter so the
        # column shows distinct values for staleness checks.
        vfe.mLastFitTimestampNs = int(time.time_ns()) - random.randint(0, 5_000_000_000)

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

        half = strikes_per_expiry // 2
        n_strikes = min(strikes_per_expiry, 60)
        vfe.mCount = n_strikes
        for j in range(n_strikes):
            strike = atm_strike + (j - half) * strike_spacing
            moneyness = math.log(strike / forward) / math.sqrt(tte)
            vol = vol_ref + 0.0003 * moneyness ** 2 - 0.01 * moneyness
            vol = max(vol, 0.1)

            vfe.mStrikes[j] = strike
            vfe.mTargetIvBid[j] = vol - 0.005
            vfe.mTargetIvAsk[j] = vol + 0.005
            vfe.mFittedIv[j] = vol + random.gauss(0, 0.002)
            vfe.mFairIv[j] = vol + random.gauss(0, 0.003)

    return vf


# ── Risk ─────────────────────────────────────────────────────────


def generate_risk(
    spot: float,
    expiries: list[int],
) -> RiskUpdateUI:
    """Build a RiskUpdateUI covering all dated expiries."""
    risk = RiskUpdateUI()
    risk.mCount = len(expiries)

    total_delta = total_gamma = total_theta = total_vega = 0.0
    for i, exp in enumerate(expiries):
        r = risk.mRiskInfo[i]
        r.mExpiryDate = exp
        r.mDelta = random.gauss(0, 2)
        r.mCashDelta = r.mDelta * spot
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
    risk.mTotalRiskInfo.mCashDelta = total_delta * spot
    risk.mTotalRiskInfo.mGamma = total_gamma
    risk.mTotalRiskInfo.mTheta = total_theta
    risk.mTotalRiskInfo.mVega = total_vega

    return risk


# ── Trades ───────────────────────────────────────────────────────


def generate_trade(
    spot: float,
    expiries: list[int],
    strike_spacing: int,
) -> TradeListUI:
    """Build a TradeListUI with a single random trade."""
    trade_list = TradeListUI()
    trade_list.mCount = 1
    t = trade_list.mTrades[0]
    exp = random.choice(expiries)
    strike = (round(spot / strike_spacing) * strike_spacing
              + random.choice([-2, -1, 0, 1, 2]) * strike_spacing)
    side = "C" if random.random() > 0.5 else "P"
    t.mSymbol = f"BTC-{exp}-{strike}-{side}".encode()[:23]
    t.mTradeTime = int(time.time() * 1000)
    t.mPrice = random.uniform(0.001, 0.05)
    t.mQuantity = random.uniform(0.1, 2.0)
    t.mIsBuySide = random.choice([0, 1])
    t.mCurrentPosition = random.uniform(-5, 5)
    t.mIsOurOrder = random.choice([0, 0, 1])  # 1/3 chance it's ours
    return trade_list
