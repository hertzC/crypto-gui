from cpp_structs import (
    UIHeader,
    BasePriceUI,
    UI_MSG_TYPE_BASE_PRICE_UPDATE,
    InstrumentInfoUI,
    UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE,
    MetadataUI,
    UI_MSG_TYPE_METADATA_UPDATE,
    VolFittingUI,
    UI_MSG_TYPE_VOL_FITTING_UPDATE,
    ParamListUI,
    UI_MSG_TYPE_PARAM_LIST,
    ParamUpdateUI,
    UI_MSG_TYPE_PARAM_UPDATE,
    RiskUpdateUI,
    UI_MSG_TYPE_RISK_UPDATE
)
from PyQt6.QtCore import pyqtSignal, QObject
import traceback

class Parser(QObject):

    base_price_signal = pyqtSignal(int,BasePriceUI)
    instruments_info_signal = pyqtSignal(int,InstrumentInfoUI)
    metadata_signal = pyqtSignal(MetadataUI)
    vol_fitting_signal = pyqtSignal(int, VolFittingUI)
    param_list_signal = pyqtSignal(ParamListUI)
    param_update_signal = pyqtSignal(ParamUpdateUI)
    risk_update_signal = pyqtSignal(RiskUpdateUI)
    def __init__(self):
        super().__init__()

    def parse_base_price(self, timestamp, data):
        base_price = BasePriceUI()
        base_price.unpack(data)
        self.base_price_signal.emit(timestamp, base_price)

    def parse_instruments_info(self, timestamp, data):
        instruments_info = InstrumentInfoUI()
        instruments_info.unpack(data)
        self.instruments_info_signal.emit(timestamp, instruments_info)

    def parse_metadata(self, data):
        metadata = MetadataUI()
        metadata.unpack(data)
        self.metadata_signal.emit(metadata)
    
    def parse_vol_fitting(self, timestamp, data):
        vol_fitting = VolFittingUI()
        vol_fitting.unpack(data)
        self.vol_fitting_signal.emit(timestamp, vol_fitting)

    def parse_param_list(self, timestamp, data):
        param_list = ParamListUI()
        param_list.unpack(data)
        self.param_list_signal.emit(param_list)

    def parse_param_update(self, timestamp, data):
        #print(f"Parsing param update: {data}")
        param_update = ParamUpdateUI()
        param_update.unpack(data)
        self.param_update_signal.emit(param_update)
    
    def parse_risk_update(self, data):
        risk_update = RiskUpdateUI()
        risk_update.unpack(data)
        self.risk_update_signal.emit(risk_update)
    
    def parse(self, data):
        # print(f"Parsing data (bytes, len={len(data)}): {data[:64]}{'...' if len(data)>64 else ''}")
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)
            print(f"Parsing header: {ui_header.message_code}")
            if ui_header.message_code == UI_MSG_TYPE_BASE_PRICE_UPDATE:
                self.parse_base_price(ui_header.timestamp, data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE:
                self.parse_instruments_info(ui_header.timestamp, data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_METADATA_UPDATE:
                self.parse_metadata(data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_VOL_FITTING_UPDATE:
                self.parse_vol_fitting(ui_header.timestamp, data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_PARAM_LIST:
                self.parse_param_list(ui_header.timestamp, data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_PARAM_UPDATE:
                self.parse_param_update(ui_header.timestamp, data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_RISK_UPDATE:
                self.parse_risk_update(data[UIHeader.size:])
        except Exception as e:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()