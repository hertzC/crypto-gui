import ctypes



class UIHeader(ctypes.LittleEndianStructure):
    _fields_ = [
        ("message_code", ctypes.c_int32),
        ("component_id", ctypes.c_int32),
        ("message_length", ctypes.c_int32),
        ("timestamp", ctypes.c_int32),
    ]
    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


# Enum replacement: UI_MSG_TYPE
UI_MSG_TYPE_BASE_PRICE_UPDATE = 1
UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE = 2
UI_MSG_TYPE_METADATA_UPDATE = 3
UI_MSG_TYPE_VOL_FITTING_UPDATE = 4
UI_MSG_TYPE_PARAM_UPDATE = 5
UI_MSG_TYPE_RISK_UPDATE = 6
UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE = 7
UI_MSG_TYPE_TRADE_UPDATE = 8
UI_MSG_TYPE_EXECUTOR_REQUEST_UPDATE = 9

QUOTING_TYPE_BASE = 1
QUOTING_TYPE_JOIN = 2
QUOTING_TYPE_DIME = 3


class BasePriceExpiryUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mExpiryDate", ctypes.c_uint32),
        ("mSpotPrice", ctypes.c_double),
        ("mForwardPrice", ctypes.c_double),
        ("mDiscountFactor", ctypes.c_double),
        ("mInterestRate", ctypes.c_double),
        ("mTimeToExpiry", ctypes.c_double),
        ("mManualFit", ctypes.c_uint8),   # added in origin/master aefdca7
        ("mDfStatus", ctypes.c_uint8),    # TODO: populate in C++ UIStructs.hpp
    ]


class BasePriceUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mCount", ctypes.c_int32),
        ("mBasePriceExpiry", BasePriceExpiryUI * 30),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


class InstrumentInfoUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mToken", ctypes.c_uint64),
        ("mInstrumentIndex", ctypes.c_uint32),
        ("mExpiryDate", ctypes.c_uint32),
        ("mBasePrice", ctypes.c_double),
        ("mForwardPrice", ctypes.c_double),
        ("mBidPrice", ctypes.c_double),
        ("mBidQty", ctypes.c_double),
        ("mAskPrice", ctypes.c_double),
        ("mAskQty", ctypes.c_double),
        ("mFittedPrice", ctypes.c_double),
        ("mFairPrice", ctypes.c_double),
        ("mFairBidPrice", ctypes.c_double),
        ("mFairAskPrice", ctypes.c_double),
        ("mPositionSize", ctypes.c_double),
        ("mStrikePrice", ctypes.c_double),
        ("mIsOption", ctypes.c_uint8),
        ("mIsCall", ctypes.c_uint8),
        ("mIsTradeable", ctypes.c_uint8),
        ("mDelta", ctypes.c_double),
        ("mGamma", ctypes.c_double),
        ("mTheta", ctypes.c_double),
        ("mVega", ctypes.c_double),
        ("mTargetIvBid", ctypes.c_double),
        ("mTargetIvAsk", ctypes.c_double),
        ("mFittedIv", ctypes.c_double),
        ("mFairIv", ctypes.c_double),
        ("mSensitivityToVolRef", ctypes.c_double),
        ("mSensitivityToSlope", ctypes.c_double),
        ("mSensitivityToPutCurve", ctypes.c_double),
        ("mSensitivityToCallCurve", ctypes.c_double),
        ("mMinDimeQuantity", ctypes.c_double),
        ("mQuotingType", ctypes.c_uint8),
    ]


class InstrumentInfoExpiryUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mExpiryDate", ctypes.c_uint32),
        ("mCount", ctypes.c_int32),
        ("mGlobalTradingOn", ctypes.c_uint8),
        ("mInstrumentInfo", InstrumentInfoUI * 200),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


class ParamEntry(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mData", ctypes.c_char * 60),
    ]


class MetadataUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mUnderlying", ctypes.c_char * 16),
        ("mNumExpiries", ctypes.c_uint32),
        ("mExpiries", ctypes.c_uint32 * 30),
        ("mNumInstruments", ctypes.c_uint32 * 30),
        ("mIsSimulation", ctypes.c_uint8),
        ("mParamCount", ctypes.c_uint32),
        ("mParamNameValue", ParamEntry * 200),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


class VolParamsUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mVolRef", ctypes.c_double),
        ("mSlope", ctypes.c_double),
        ("mPutCurve", ctypes.c_double),
        ("mCallCurve", ctypes.c_double),
        ("mDownCutoff", ctypes.c_double),
        ("mUpCutoff", ctypes.c_double),
        ("mDownSmoothing", ctypes.c_double),
        ("mUpSmoothing", ctypes.c_double),
    ]


class VolFittingExpiryUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mCount", ctypes.c_int32),
        ("mExpiryDate", ctypes.c_uint32),
        ("mErrorFit", ctypes.c_double),
        ("mIsVolFittingAuto", ctypes.c_uint8),
        ("mVolParamsFitted", VolParamsUI),
        ("mVolParamsFair", VolParamsUI),
        ("mStrikes", ctypes.c_float * 60),
        ("mTargetIvBid", ctypes.c_float * 60),
        ("mTargetIvAsk", ctypes.c_float * 60),
        ("mFittedIv", ctypes.c_float * 60),
        ("mFairIv", ctypes.c_float * 60),
        ("mFitStatus", ctypes.c_uint8),
        ("mLastFitTimestampNs", ctypes.c_uint64),
    ]


class _VolFittingExpiryUI_Legacy(ctypes.LittleEndianStructure):
    """Pre-FitStatus layout — no mFitStatus / mLastFitTimestampNs.

    Used only when the C++ server hasn't been rebuilt with the new
    fields yet. Detected by payload size at unpack time.
    """
    _fields_ = [
        ("mCount", ctypes.c_int32),
        ("mExpiryDate", ctypes.c_uint32),
        ("mErrorFit", ctypes.c_double),
        ("mIsVolFittingAuto", ctypes.c_uint8),
        ("mVolParamsFitted", VolParamsUI),
        ("mVolParamsFair", VolParamsUI),
        ("mStrikes", ctypes.c_float * 60),
        ("mTargetIvBid", ctypes.c_float * 60),
        ("mTargetIvAsk", ctypes.c_float * 60),
        ("mFittedIv", ctypes.c_float * 60),
        ("mFairIv", ctypes.c_float * 60),
    ]


class VolFittingUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mCount", ctypes.c_uint32),
        ("mVolFittingExpiry", VolFittingExpiryUI * 30),
    ]

    def unpack(self, data: bytes) -> None:
        """Unpack, auto-detecting legacy (no FitStatus) vs new wire format.

        C++ sends a variable-size payload: `8-byte header + mCount * record_size`.
        The per-record size differs between legacy (1352) and new (1368) C++
        builds (16-byte difference from mFitStatus + 7-byte align +
        mLastFitTimestampNs). We read mCount first, then pick the layout
        whose `8 + mCount * size` matches the payload length. Legacy
        records are copied with legacy stride; FitStatus/LastFit stay zero.

        Debug: set env var VOLFIT_DEBUG=1 to log payload size + detected layout.
        """
        import os
        debug = os.environ.get("VOLFIT_DEBUG") == "1"

        # Zero the destination so any unused array slots are clean
        ctypes.memset(ctypes.addressof(self), 0, ctypes.sizeof(self))

        if len(data) < 8:
            if debug:
                print(f"[VOLFIT] payload too small: {len(data)} bytes")
            ctypes.memmove(ctypes.addressof(self), data, len(data))
            return

        # Peek mCount (uint32 at offset 0)
        count = int.from_bytes(data[0:4], 'little')
        array_offset = VolFittingUI.mVolFittingExpiry.offset
        new_rec = ctypes.sizeof(VolFittingExpiryUI)
        legacy_rec = ctypes.sizeof(_VolFittingExpiryUI_Legacy)

        # C++ GetSize() in UIStructs.hpp:130 always adds a 16-byte trailer
        # after the records, regardless of struct layout. Account for it.
        TRAILER = 16
        expected_new_size = array_offset + max(count, 0) * new_rec + TRAILER
        expected_legacy_size = array_offset + max(count, 0) * legacy_rec + TRAILER

        # Clamp count to the array capacity to avoid writing past the end
        max_count = min(max(count, 0), 30)

        # Match the size that the wire actually has (with TRAILER tolerance).
        if len(data) == expected_new_size or len(data) == expected_new_size - TRAILER:
            pick_new = True
        elif len(data) == expected_legacy_size or len(data) == expected_legacy_size - TRAILER:
            pick_new = False
        elif len(data) >= expected_new_size:
            pick_new = True
        elif len(data) >= expected_legacy_size:
            pick_new = False
        else:
            if debug:
                print(f"[VOLFIT] payload={len(data)} count={count} "
                      f"expected_new={expected_new_size} "
                      f"expected_legacy={expected_legacy_size} "
                      f"-> NEITHER MATCH, fallback memmove")
            ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))
            return

        if debug:
            print(f"[VOLFIT] payload={len(data)} count={count} "
                  f"expected_new={expected_new_size} "
                  f"expected_legacy={expected_legacy_size} "
                  f"-> {'NEW' if pick_new else 'LEGACY'}")

        # Copy the header bytes (mCount + padding)
        ctypes.memmove(ctypes.addressof(self), data, array_offset)

        rec_size = new_rec if pick_new else legacy_rec
        for i in range(max_count):
            src_off = array_offset + i * rec_size
            if src_off + rec_size > len(data):
                break
            dst = ctypes.addressof(self) + array_offset + i * new_rec
            ctypes.memmove(dst, data[src_off:src_off + rec_size], rec_size)

        if debug:
            for i in range(max_count):
                r = self.mVolFittingExpiry[i]
                print(f"[VOLFIT]   [{i}] expiry={r.mExpiryDate} "
                      f"err={r.mErrorFit:.5f} "
                      f"fit_status={r.mFitStatus} "
                      f"last_fit_ns={r.mLastFitTimestampNs}")


class ParamUpdateUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mParamName", ctypes.c_char * 40),
        ("mValue", ctypes.c_char * 30),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


class RiskInfoUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mExpiryDate", ctypes.c_uint32),
        ("mDelta", ctypes.c_float),
        ("mCashDelta", ctypes.c_float),
        ("mGamma", ctypes.c_float),
        ("mTheta", ctypes.c_float),
        ("mVega", ctypes.c_float),
        ("mIVRisk", ctypes.c_float),
        ("mSlopeRisk", ctypes.c_float),
        ("mCallCurvatureRisk", ctypes.c_float),
        ("mPutCurvatureRisk", ctypes.c_float),
    ]


class RiskUpdateUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mCount", ctypes.c_uint32),
        ("mTotalRiskInfo", RiskInfoUI),
        ("mRiskInfo", RiskInfoUI * 15),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


class _InstrumentSymbolEntry(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mToken", ctypes.c_uint64),
        ("mSymbol", ctypes.c_char * 24),
    ]


class InstrumentSymbolMapUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mCount", ctypes.c_uint32),
        ("mInstrumentSymbolMap", _InstrumentSymbolEntry * 2000),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))



class Trade(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mSymbol", ctypes.c_char * 24),
        ("mTradeTime", ctypes.c_uint64),
        ("mPrice", ctypes.c_double),
        ("mQuantity", ctypes.c_double),
        ("mIsBuySide", ctypes.c_uint8),
        ("mCurrentPosition", ctypes.c_double),
        ("mIsOurOrder", ctypes.c_uint8),
    ]


class TradeListUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mCount", ctypes.c_uint32),
        ("mTrades", Trade * 100),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))


# Enum replacement: OrderStatus
ORDER_STATUS_ORDER_SENT = 0
ORDER_STATUS_ORDER_CONFIRMED = 1
ORDER_STATUS_ORDER_FILLED = 2
ORDER_STATUS_ORDER_CANCEL_SENT = 3
ORDER_STATUS_ORDER_CANCEL_CONFIRMED = 4
ORDER_STATUS_ORDER_REJECTED = 5
ORDER_STATUS_ORDER_CANCEL_REJECTED = 6
ORDER_STATUS_TWAP_EXECUTOR_UPDATE = 7,


class ExecutorRequestUI(ctypes.LittleEndianStructure):
    _fields_ = [
        ("mId", ctypes.c_uint32),
        ("mToken", ctypes.c_uint64),
        ("mOpenQty", ctypes.c_double),
        ("mFilledQty", ctypes.c_double),
        ("mOrderStatus", ctypes.c_uint8),  # Corresponds to OrderStatus enum
        ("mOrderSide", ctypes.c_uint8),  # Corresponds to side enum
        ("mIsIBIT", ctypes.c_uint8),
        ("mSecondsRemaining", ctypes.c_int32),
        ("mAverageFillPrice", ctypes.c_double),
    ]

    def unpack(self, data: bytes) -> None:
        ctypes.memmove(ctypes.addressof(self), data, min(len(data), ctypes.sizeof(self)))

# Set UIHeader.size class attribute for backward compatibility
UIHeader.size = ctypes.sizeof(UIHeader)
