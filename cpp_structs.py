import cstruct
class UIHeader(cstruct.MemCStruct):
    __def__ = """
        struct {
            int32_t message_code;
            int32_t component_id;
            int32_t message_length;
            int32_t timestamp;
        }
    """

# Enum replacement: UI_MSG_TYPE
UI_MSG_TYPE_BASE_PRICE_UPDATE = 1
UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE = 2
UI_MSG_TYPE_METADATA_UPDATE = 3
UI_MSG_TYPE_VOL_FITTING_UPDATE = 4
UI_MSG_TYPE_PARAM_UPDATE = 5
UI_MSG_TYPE_RISK_UPDATE = 6
UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE = 7
UI_MSG_TYPE_TRADE_UPDATE = 8

QUOTING_TYPE_BASE = 1
QUOTING_TYPE_JOIN = 1
QUOTING_TYPE_DIME = 1


class BasePriceExpiryUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mExpiryDate;
            double mSpotPrice;
            double mForwardPrice;
            double mDiscountFactor;
            double mInterestRate;
            double mTimeToExpiry;
        }
    """

class BasePriceUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            int32_t mCount;
            struct BasePriceExpiryUI mBasePriceExpiry[30];
        }
    """


class InstrumentInfoUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint64_t mToken;
            uint32_t mInstrumentIndex;
            uint32_t mExpiryDate;
            double mBasePrice;
            double mForwardPrice;
            double mBidPrice;
            double mBidQty;
            double mAskPrice;
            double mAskQty;
            double mFittedPrice;
            double mFairPrice;
            double mFairBidPrice;
            double mFairAskPrice;
            double mPositionSize;
            double mStrikePrice;
            uint8_t mIsOption;
            uint8_t mIsCall;
            uint8_t mIsTradeable;
            double mDelta;
            double mGamma;
            double mTheta;
            double mVega;
            double mTargetIvBid;
            double mTargetIvAsk;
            double mFittedIv;
            double mFairIv;
            double mSensitivityToVolRef;
            double mSensitivityToSlope;
            double mSensitivityToPutCurve;
            double mSensitivityToCallCurve;
            double mMinDimeQuantity;
            uint8_t mQuotingType;
        }
    """

class ParamEntry(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mData[60];
        }
    """


class InstrumentInfoExpiryUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mExpiryDate;
            int32_t mCount;
            uint8_t mGlobalTradingOn;
            struct InstrumentInfoUI mInstrumentInfo[200];
        }
    """

class MetadataUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mUnderlying[16];
            uint32_t mNumExpiries;
            uint32_t mExpiries[30];
            uint32_t mNumInstruments[30];
            uint8_t mIsSimulation;
            uint32_t mParamCount;
            struct ParamEntry mParamNameValue[200];
        }
    """

class VolParamsUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            double mVolRef;
            double mSlope;
            double mPutCurve;
            double mCallCurve;
            double mDownCutoff;
            double mUpCutoff;
            double mDownSmoothing;
            double mUpSmoothing;
        }
    """

class VolFittingExpiryUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            int32_t mCount;
            uint32_t mExpiryDate;
            double mErrorFit;
            uint8_t mIsVolFittingAuto;
            struct VolParamsUI mVolParamsFitted;
            struct VolParamsUI mVolParamsFair;
            float mStrikes[60];
            float mTargetIvBid[60];
            float mTargetIvAsk[60];
            float mFittedIv[60];
            float mFairIv[60];
        }
    """

class VolFittingUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mCount;
            struct VolFittingExpiryUI mVolFittingExpiry[30];
        }
    """

class ParamUpdateUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mParamName[40];
            char mValue[30];
        }
    """

class RiskInfoUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mExpiryDate;
            float mDelta;
            float mCashDelta;
            float mGamma;
            float mTheta;
            float mVega;
            float mIVRisk;
            float mSlopeRisk;
            float mCallCurvatureRisk;
            float mPutCurvatureRisk;
        }
    """
    
class RiskUpdateUI(cstruct.MemCStruct):
    __def__ = """
    struct {
        uint32_t mCount;
        struct RiskInfoUI mTotalRiskInfo;
        struct RiskInfoUI mRiskInfo[15];
    }
"""

class InstrumentSymbolMapUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mCount;
            struct {
                uint64_t mToken;
                char mSymbol[24];
            } mInstrumentSymbolMap[2000];
        }
    """

class TradeUI(cstruct.MemCStruct):
    __def__ = """
        struct {
        char mSymbol[24];
        uint64_t mTradeTime;
        double mPrice;
        double mQuantity;
        uint8_t mIsBuySide;     // 1 for buy, 0 for sell
        double mCurrentPosition;
    }"""

class Trade(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mSymbol[24];
            uint64_t mTradeTime;
            double mPrice;
            double mQuantity;
            uint8_t mIsBuySide;     // 1 for buy, 0 for sell
            double mCurrentPosition;
            uint8_t mIsOurOrder;      // 1 for our order, 0 for market order
        }"""

class TradeListUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mCount;
            struct Trade mTrades[100];
        }
    """