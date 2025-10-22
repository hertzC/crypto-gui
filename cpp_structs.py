# INSERT_YOUR_CODE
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
UI_MSG_TYPE_INSTRUMENT_PARAMS_UPDATE = 2
UI_MSG_TYPE_INSTRUMENT_GREEKS_UPDATE = 3
UI_MSG_TYPE_START_UI_INFO = 4

class UnderlyingInfo(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mUnderlying[16];
            uint32_t mUnderlyingIndex;
        }
    """

class UnderlyingMappingUI(cstruct.MemCStruct):
    __def__ = """
        typedef struct UnderlyingInfo UnderlyingInfo;
        struct {
            uint32_t mCount;
            UnderlyingInfo mUnderlyingInfo[10];
        }
    """

class BasePriceUI(cstruct.MemCStruct):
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

class InstrumentParamsUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mSymbol[24];
            uint32_t mInstrumentIndex;
            uint32_t mExpiryDate;
            double mBidPrice;
            double mAskPrice;
            double mPositionSize;
        }
    """

class InstrumentGreeksUI(cstruct.MemCStruct):
    __def__ = """
        struct {
            uint32_t mExpiryDate;
            double mStrikePrice;
            uint8_t mIsOption;
            uint8_t mIsCall;
            double mDelta;
            double mGamma;
            double mTheta;
            double mVega;
            double mIV;
        }
    """

class StartUIInfo(cstruct.MemCStruct):
    __def__ = """
        struct {
            char mUnderlying[16];
            uint32_t mNumExpiries;
            uint32_t mExpiries[30];
        }
    """