"""
Mock executor handler — intercepts outbound TCP commands and echoes
fake order lifecycle updates (SENT -> CONFIRMED -> partial fill -> FILLED)
back into the GUI's executor request window.
"""

from cpp_structs import (
    ExecutorRequestUI,
    ORDER_STATUS_ORDER_SENT, ORDER_STATUS_ORDER_CONFIRMED, ORDER_STATUS_ORDER_FILLED,
)


class MockExecutorHandler:
    """Tracks fake executor requests and advances them through order states."""

    def __init__(self, gui: 'MultiWindowGUI') -> None:
        self._gui = gui
        self._requests: dict[int, dict] = {}

    def on_outbound_command(self, message: str) -> None:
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
            state = self._requests.get(req_id)
            if state is not None:
                state["status"] = ORDER_STATUS_ORDER_FILLED  # treat as terminal
                state["open_qty"] = 0.0
                self._emit_update(req_id)
            return

        # new-order / take-position / twap all carry <token>,<size>,<price>,<req_id>
        if len(parts) < 6:
            return
        try:
            token = int(parts[2])
            size = float(parts[3])
            req_id = int(parts[-1])
        except (ValueError, IndexError):
            return

        self._requests[req_id] = {
            "token": token,
            "total_qty": abs(size),
            "open_qty": abs(size),
            "filled_qty": 0.0,
            "side": 0 if size >= 0 else 1,  # 0=buy, 1=sell
            "status": ORDER_STATUS_ORDER_SENT,
            "ticks_since_sent": 0,
        }
        self._emit_update(req_id)

    def advance_requests(self) -> None:
        """Walk fake orders through SENT -> CONFIRMED -> partial fill -> FILLED."""
        for req_id, state in list(self._requests.items()):
            if state["status"] == ORDER_STATUS_ORDER_FILLED:
                continue
            state["ticks_since_sent"] += 1
            if state["status"] == ORDER_STATUS_ORDER_SENT and state["ticks_since_sent"] >= 1:
                state["status"] = ORDER_STATUS_ORDER_CONFIRMED
                self._emit_update(req_id)
                continue
            if state["status"] == ORDER_STATUS_ORDER_CONFIRMED and state["ticks_since_sent"] >= 2:
                half = state["total_qty"] / 2
                if state["filled_qty"] < half:
                    state["filled_qty"] = half
                    state["open_qty"] = state["total_qty"] - half
                else:
                    state["filled_qty"] = state["total_qty"]
                    state["open_qty"] = 0.0
                    state["status"] = ORDER_STATUS_ORDER_FILLED
                self._emit_update(req_id)

    def _emit_update(self, req_id: int) -> None:
        state = self._requests.get(req_id)
        if state is None:
            return
        req = ExecutorRequestUI()
        req.mId = req_id
        req.mToken = state["token"]
        req.mOpenQty = state["open_qty"]
        req.mFilledQty = state["filled_qty"]
        req.mOrderStatus = state["status"]
        req.mOrderSide = state["side"]
        self._gui.executor_request_window.add_request_update(req)
