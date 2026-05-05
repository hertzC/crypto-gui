"""Message handler mixin for MultiWindowGUI.

Handles incoming TCP/UDP messages from the C++ backend, dispatching
each message type to the appropriate window update method.
"""

import struct
import time
import traceback

from datetime import datetime, timezone
from typing import Any

from cpp_structs import (
    UIHeader,
    UI_MSG_TYPE_BASE_PRICE_UPDATE,
    UI_MSG_TYPE_RISK_UPDATE,
    UI_MSG_TYPE_PARAM_UPDATE,
    UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE,
    UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE,
    UI_MSG_TYPE_VOL_FITTING_UPDATE,
    UI_MSG_TYPE_EXECUTOR_REQUEST_UPDATE,
    UI_MSG_TYPE_METADATA_UPDATE,
    UI_MSG_TYPE_TRADE_UPDATE,
    MetadataUI,
    BasePriceUI,
    RiskUpdateUI,
    ParamUpdateUI,
    InstrumentInfoExpiryUI,
    InstrumentSymbolMapUI,
    VolFittingUI,
    TradeListUI,
    ExecutorRequestUI,
)
from config.instrument_symbol_registry import get_registry as get_symbol_registry


class MessageHandlerMixin:
    """Mixin providing TCP message dispatch and per-type handlers.

    Expects the host class to have:
        - self._msg_throttle: dict
        - self._last_server_ts: int
        - self._server_time_label, self._perf, self._perf_label
        - All sub-window attributes (base_price_window, risk_window, etc.)
    """

    # --- Throttle helpers ---

    def _should_process(self, msg_type: Any, interval: float = 1.0) -> bool:
        now = time.time()
        last = self._msg_throttle.get(msg_type, 0)
        if now - last < interval:
            return False
        self._msg_throttle[msg_type] = now
        return True

    def _should_process_no_commit(self, msg_type: Any, interval: float = 1.0) -> bool:
        now = time.time()
        last = self._msg_throttle.get(msg_type, 0)
        return now - last >= interval

    def _commit_throttle(self, msg_type: Any) -> None:
        self._msg_throttle[msg_type] = time.time()

    # --- TCP message dispatch ---

    def on_tcp_data_received(self, data: bytes) -> None:
        try:
            header_bytes = data[:UIHeader.size]
            ui_header = UIHeader()
            ui_header.unpack(header_bytes)

            if ui_header.timestamp and ui_header.timestamp != self._last_server_ts:
                self._last_server_ts = ui_header.timestamp
                dt = datetime.fromtimestamp(ui_header.timestamp, tz=timezone.utc)
                self._server_time_label.setText(
                    f"\U0001f552 {dt.strftime('%Y-%m-%d %H:%M:%S')} UTC"
                )

            payload = data[UIHeader.size:]
            handler = self._msg_handlers.get(ui_header.message_code)
            if handler:
                handler(payload)
        except Exception:
            print("Error in UIHeader.from_bytes or data unpacking:")
            traceback.print_exc()

    def _init_msg_handlers(self) -> None:
        self._msg_handlers = {
            UI_MSG_TYPE_METADATA_UPDATE: self._handle_metadata,
            UI_MSG_TYPE_BASE_PRICE_UPDATE: self._handle_base_price,
            UI_MSG_TYPE_RISK_UPDATE: self._handle_risk_update,
            UI_MSG_TYPE_PARAM_UPDATE: self._handle_param_update,
            UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE: self._handle_instrument_info,
            UI_MSG_TYPE_INSTRUMENT_SYMBOL_MAP_UPDATE: self._handle_instrument_symbol_map,
            UI_MSG_TYPE_TRADE_UPDATE: self._handle_trade_update,
            UI_MSG_TYPE_VOL_FITTING_UPDATE: self._handle_vol_fitting,
            UI_MSG_TYPE_EXECUTOR_REQUEST_UPDATE: self._handle_executor_request,
        }

    # --- Per-type handlers ---

    def _handle_metadata(self, payload: bytes) -> None:
        metadata = MetadataUI()
        metadata.unpack(payload)
        self.update_metadata(metadata)

    def _handle_base_price(self, payload: bytes) -> None:
        if not self._should_process(UI_MSG_TYPE_BASE_PRICE_UPDATE):
            return
        base_price = BasePriceUI()
        base_price.unpack(payload)
        import ctypes
        print(f"DEBUG base_price: payload={len(payload)}B struct={ctypes.sizeof(BasePriceUI)}B mCount={base_price.mCount} expiries={[base_price.mBasePriceExpiry[i].mExpiryDate for i in range(min(base_price.mCount,5))]}")
        self.base_price_window.update_base_price(base_price)

    def _handle_risk_update(self, payload: bytes) -> None:
        if not self._should_process(UI_MSG_TYPE_RISK_UPDATE):
            return
        risk_update = RiskUpdateUI()
        risk_update.unpack(payload)
        self.risk_window.update_risk(risk_update)

    def _handle_param_update(self, payload: bytes) -> None:
        param_update = ParamUpdateUI()
        param_update.unpack(payload)
        self.parameter_window.update_param_update(param_update)
        param_name = param_update.mParamName.split(b'\x00', 1)[0].decode('utf-8')
        param_value = param_update.mValue.split(b'\x00', 1)[0].decode('utf-8')
        self.width_parameter_window.update_param(param_name, param_value)

    def _handle_instrument_info(self, payload: bytes) -> None:
        expiry_date = struct.unpack_from('<I', payload, 0)[0]
        expiry_key = (UI_MSG_TYPE_INSTRUMENT_INFO_UPDATE, expiry_date)
        if not self._should_process_no_commit(expiry_key):
            return
        t0 = time.perf_counter()
        instrument_info = InstrumentInfoExpiryUI()
        instrument_info.unpack(payload)
        t1 = time.perf_counter()
        if not self.instruments_info_window.update_instruments_info(instrument_info):
            return
        self._commit_throttle(expiry_key)
        t2 = time.perf_counter()
        self._perf.record(
            parse_ms=(t1 - t0) * 1000,
            render_ms=(t2 - t1) * 1000,
            inst_count=int(instrument_info.mCount),
        )
        self._perf_label.setText(self._perf.summary())

    def _handle_trade_update(self, payload: bytes) -> None:
        trade_list = TradeListUI()
        trade_list.unpack(payload)
        for index in range(int(trade_list.mCount)):
            trade = trade_list.mTrades[index]
            if trade.mIsOurOrder == 1:
                self.trade_window.add_trade(trade)
            else:
                self.market_trade_window.add_trade(trade)

    def _handle_vol_fitting(self, payload: bytes) -> None:
        if not self._should_process(UI_MSG_TYPE_VOL_FITTING_UPDATE):
            return
        vol_fitting = VolFittingUI()
        vol_fitting.unpack(payload)
        self.vol_fitting_window.update_vol_fitting(vol_fitting)
        for index in range(int(vol_fitting.mCount)):
            vfe = vol_fitting.mVolFittingExpiry[index]
            expiry = vfe.mExpiryDate
            error_fit = float(vfe.mErrorFit)
            fit_status = int(vfe.mFitStatus)
            last_fit_ns = int(vfe.mLastFitTimestampNs)
            self.fitted_vol_window.update_params(
                expiry, vfe.mVolParamsFitted, error_fit=error_fit,
                fit_status=fit_status, last_fit_ns=last_fit_ns
            )
            self.fair_vol_window.update_params(
                expiry, vfe.mVolParamsFair, error_fit=error_fit,
                fit_status=fit_status, last_fit_ns=last_fit_ns
            )

    def _handle_executor_request(self, payload: bytes) -> None:
        executor_request = ExecutorRequestUI()
        executor_request.unpack(payload)
        self.executor_request_window.add_request_update(executor_request)

    def _handle_instrument_symbol_map(self, payload: bytes) -> None:
        symbol_map = InstrumentSymbolMapUI()
        symbol_map.unpack(payload)
        get_symbol_registry().update(symbol_map)
        self.twap_executor_window.update_symbol_map(symbol_map)

    def update_metadata(self, metadata: MetadataUI) -> None:
        if metadata.mIsSimulation == 1:
            self.instruments_info_window.set_simulation()
        print(f"Updating metadata: {metadata.mNumExpiries}")
        self.parameter_window.update_param_list(
            metadata.mParamCount, metadata.mParamNameValue
        )
        for i in range(metadata.mParamCount):
            entry = metadata.mParamNameValue[i].mData.split(b'\x00', 1)[0].decode('utf-8')
            parts = entry.split('$', 1)
            if len(parts) == 2:
                self.width_parameter_window.update_param(
                    parts[0], parts[1], full_rebuild=True
                )
        self.width_parameter_window.rebuild()
        for expiry in range(metadata.mNumExpiries):
            self.instruments_info_window.add_expiry_dropdown(
                str(metadata.mExpiries[expiry])
            )
            self.vol_fitting_window.add_expiry_dropdown(
                str(metadata.mExpiries[expiry])
            )
            self.risk_window.add_expiry(str(metadata.mExpiries[expiry]))
            self.vol_fitting_window.update()
            self.risk_window.update()

        selected = self.instruments_info_window.selected_expiry_dates
        if selected:
            self.instruments_info_window.tab_change_signal.emit(
                f"ui$instrument_info${','.join(str(e) for e in selected)}"
            )

    # --- Request ID management ---

    def _sync_next_request_id(self, next_request_id: int) -> None:
        self._next_request_id = max(self._next_request_id, int(next_request_id))
        self.instruments_info_window.set_request_count(self._next_request_id)
        self.twap_executor_window.set_request_id(self._next_request_id)

    def _reserve_request_id_from_message(self, message: str) -> None:
        if not isinstance(message, str):
            return
        parts = message.split("$")
        if len(parts) < 2 or parts[0] != "executor":
            return
        action = parts[1]
        request_id = None
        if action in {"new-order", "take-position"} and len(parts) >= 6:
            request_id = parts[-1]
        elif action == "twap-executor" and len(parts) >= 4:
            request_id = parts[3]
        if request_id is None:
            return
        try:
            self._sync_next_request_id(int(request_id) + 1)
        except ValueError:
            return
