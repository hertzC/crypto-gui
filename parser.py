from cpp_structs import (
    UIHeader,
    BasePriceUI,
    UI_MSG_TYPE_BASE_PRICE_UPDATE,
    InstrumentGreeksUI,
    UI_MSG_TYPE_INSTRUMENT_PARAMS_UPDATE,
    InstrumentParamsUI,
    UI_MSG_TYPE_INSTRUMENT_GREEKS_UPDATE,
    StartUIInfo,
    UI_MSG_TYPE_START_UI_INFO
)
from PyQt6.QtCore import pyqtSignal, QObject
import traceback

class Parser(QObject):

    base_price_signal = pyqtSignal(BasePriceUI)
    instruments_greek_signal = pyqtSignal(InstrumentGreeksUI)
    instruments_params_signal = pyqtSignal(InstrumentParamsUI)
    start_ui_info_signal = pyqtSignal(StartUIInfo)
    
    def __init__(self):
        super().__init__()

    def parse_base_price(self, data):
        base_price = BasePriceUI()
        base_price.unpack(data)
        self.base_price_signal.emit(base_price)
        # return base_price

    def parse_instruments_greek(self, data):
        instruments_greek = InstrumentGreeksUI()
        # print(f"Parsing instruments greek: {len(data)}  {InstrumentGreeksUI.size}")
        instruments_greek.unpack(data)
        # print(f"Parsing instruments greek: {instruments_greek}")
        self.instruments_greek_signal.emit(instruments_greek)

    def parse_instruments_params(self, data):
        instruments_params = InstrumentParamsUI()
        # print(f"Parsing instruments params: {len(data)}  {InstrumentParamsUI.size}")
        instruments_params.unpack(data)
        self.instruments_params_signal.emit(instruments_params)

    def parse_start_ui_info(self, data):
        start_ui_info = StartUIInfo()
        start_ui_info.unpack(data)
        self.start_ui_info_signal.emit(start_ui_info)

    def parse(self, data):
        # print(f"Parsing data (bytes, len={len(data)}): {data[:64]}{'...' if len(data)>64 else ''}")
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)
            print(f"Parsing header: {ui_header.message_code} {ui_header.component_id}")
            if ui_header.message_code == UI_MSG_TYPE_BASE_PRICE_UPDATE:
                self.parse_base_price(data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_INSTRUMENT_PARAMS_UPDATE:
                self.parse_instruments_params(data[UIHeader.size:])
            elif ui_header.message_code == UI_MSG_TYPE_START_UI_INFO:
                self.parse_start_ui_info(data[UIHeader.size:])
            # elif ui_header.message_code == UI_MSG_TYPE_INSTRUMENT_GREEKS_UPDATE:
            #     instrument_greeks = InstrumentGreeksUI()
            #     instrument_greeks.unpack(data[UIHeader.size:])
        except Exception as e:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()