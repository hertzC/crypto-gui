from typing import Optional

from PyQt6.QtCore import pyqtSignal, QTimer
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config.exchange_info import InstrumentSpec
from config.gui_config_manager import get_manager as get_config_manager
from config.instrument_symbol_registry import get_registry as get_symbol_registry
from config.risk_limits import get_limits
from widgets.order_confirm_dialog import OrderConfirmDialog
from widgets.pricing.ref_price import RefPriceProvider
from widgets.session_risk_tracker import get_tracker


_SIZE_CONFIG_KEY = "manual_order_sender"


def _decimal_places(step: float) -> int:
    """Return the number of decimal places needed to represent ``step``."""
    if step >= 1.0:
        return 0
    s = f"{step:.10f}".rstrip("0")
    return len(s) - s.index(".") - 1

_STYLE_BUY_ON  = "background:#1a5c1a; color:#aaffaa; font-weight:bold; border-radius:3px;"
_STYLE_BUY_OFF = "background:#2a2a2a; color:#888;    font-weight:bold; border-radius:3px;"
_STYLE_SELL_ON  = "background:#6a1a1a; color:#ffaaaa; font-weight:bold; border-radius:3px;"
_STYLE_SELL_OFF = "background:#2a2a2a; color:#888;    font-weight:bold; border-radius:3px;"

# Fallback tick sizes used when no InstrumentSpec is available.
# These match Deribit BTC defaults so existing behaviour is preserved.
_FALLBACK_QTY_STEP_OPTION:   float = 0.1
_FALLBACK_QTY_STEP_FUTURE:   float = 10.0
_FALLBACK_PRICE_STEP_OPTION: float = 0.0001
_FALLBACK_PRICE_STEP_FUTURE: float = 0.5


class TieredPriceSpinBox(QDoubleSpinBox):
    """Price spinbox that steps by the correct tick at each price tier boundary.

    Overrides ``stepBy`` so pressing Up at a tier boundary immediately applies
    the *next* tier's step instead of stepping by the current (smaller) tick
    and only switching on the following keypress.

    Direction rule:
        Up   (steps > 0): look up tick at ``price + ε`` — at boundary, the
                          new (larger) tier applies immediately.
        Down (steps < 0): look up tick at ``price`` — step down stays in the
                          current tier until crossing below its lower edge.

    ``valueChanged`` is connected internally to keep ``singleStep`` and
    ``decimals`` in sync when the user types a price manually.
    """

    def __init__(self, spec: InstrumentSpec, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._spec = spec
        self._price_is_coin = spec.price_unit == "coin"
        self.valueChanged.connect(self._sync_step)

    def stepBy(self, steps: int) -> None:  # type: ignore[override]
        price = self.value()
        # Look ahead for up-steps so the next tier takes effect at its boundary.
        tick = self._spec.price_tick_for(price + 1e-9 if steps > 0 else price)
        new_price = price + steps * tick
        # Re-snap to the tick grid to prevent floating-point drift over many steps.
        new_price = round(new_price / tick) * tick
        new_price = max(self.minimum(), min(self.maximum(), new_price))
        self.setValue(new_price)

    def _sync_step(self, price: float) -> None:
        """Keep singleStep and decimals in sync with the current price tier."""
        tick = self._spec.price_tick_for(price)
        if tick == self.singleStep():
            return
        self.setSingleStep(tick)
        decimals = (max(4, _decimal_places(tick)) if self._price_is_coin
                    else max(2, _decimal_places(tick)))
        self.setDecimals(decimals)
        self.setToolTip(f"Limit price. Tick: {tick:g} (tiered by price level)")


class ManualOrderSender(QWidget):
    """Small popup used to send a manual order for one token.

    Direction (BUY / SELL) is set via explicit toggle buttons — qty is
    always positive. The sign is composed internally when the signal is
    emitted so the wire format stays unchanged.

    Phase-1 additions:
        * ``mock_mode``          — MOCK/PROD badge in the confirm dialog.
        * ``ref_price_provider`` — fat-finger price-band check.
        * ``spot_usd``           — converts coin-unit option prices to USD
          notional; when ``None``, notional = abs(qty) × price (raw).

    Order flow:
        1. Unknown-symbol warning (existing, user may proceed).
        2. Price-band check vs reference price.
        3. Per-symbol qty cap + clip/session notional limits.
        4. Confirm dialog (Confirm arm-delayed by ``arm_delay_ms``).
        5. On confirm: record notional → emit signal → close.
    """

    send_requested = pyqtSignal(int, float, float, str)
    closed = pyqtSignal(int)

    def __init__(
        self,
        token_id: int,
        parent: QWidget | None = None,
        initial_size: float = 1.0,
        initial_price: float = 0.0,
        mock_mode: bool = False,
        ref_price_provider: Optional[RefPriceProvider] = None,
        spot_usd: Optional[float] = None,
        is_option: bool = True,
        instrument_spec: Optional[InstrumentSpec] = None,
    ) -> None:
        super().__init__(parent)
        self.token_id = int(token_id)
        self._symbol = get_symbol_registry().get(self.token_id)
        self._initial_direction = "BUY" if initial_size >= 0 else "SELL"
        self._initial_abs_size = abs(initial_size)
        self._initial_price = initial_price
        self._mock_mode = mock_mode
        self._ref_price_provider = ref_price_provider
        self._spot_usd = spot_usd
        self._is_option = is_option
        self._spec = instrument_spec
        self.setWindowTitle("Manual Order")
        self.setMinimumWidth(210)
        self._build_ui()
        self._restore_size()

    # ─── UI construction ─────────────────────────────────────────────

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        # Instrument header
        header_text = self._symbol if self._symbol is not None else f"⚠ Unknown token {self.token_id}"
        header_label = QLabel(header_text)
        font = header_label.font()
        font.setBold(True)
        header_label.setFont(font)
        if self._symbol is None:
            header_label.setStyleSheet("color: #cc3333;")
        layout.addWidget(header_label)

        # BUY / SELL toggle
        dir_row = QHBoxLayout()
        dir_row.setSpacing(4)
        self._buy_btn = QPushButton("BUY")
        self._buy_btn.setCheckable(True)
        self._buy_btn.setMinimumHeight(28)
        self._sell_btn = QPushButton("SELL")
        self._sell_btn.setCheckable(True)
        self._sell_btn.setMinimumHeight(28)
        self._buy_btn.clicked.connect(lambda: self._set_direction("BUY"))
        self._sell_btn.clicked.connect(lambda: self._set_direction("SELL"))
        dir_row.addWidget(self._buy_btn)
        dir_row.addWidget(self._sell_btn)
        layout.addLayout(dir_row)

        # Initialize direction state without re-triggering _set_direction logic
        self._direction = self._initial_direction
        self._apply_direction_style()

        # Form fields
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(3)

        if self._spec is not None:
            qty_step    = self._spec.qty_step
            qty_unit    = self._spec.qty_unit.upper()   # "COIN" or "USD"
            price_unit  = self._spec.price_unit.upper()
            coin        = self._spec.coin               # e.g. "BTC"
            qty_label   = f"Qty ({coin})"   if qty_unit   == "COIN" else "Qty (USD)"
            price_label = f"Price ({coin})" if price_unit == "COIN" else "Price (USD)"
            init_price_step = self._spec.price_tick_for(self._initial_price)
        else:
            # Fallback: Deribit BTC defaults, preserved for backward compat.
            qty_step        = _FALLBACK_QTY_STEP_OPTION   if self._is_option else _FALLBACK_QTY_STEP_FUTURE
            init_price_step = _FALLBACK_PRICE_STEP_OPTION if self._is_option else _FALLBACK_PRICE_STEP_FUTURE
            qty_label       = "Qty (BTC)"   if self._is_option else "Qty (USD)"
            price_label     = "Price (BTC)" if self._is_option else "Price (USD)"

        # Coin quantities need more precision than the step (e.g. 0.1 BTC step
        # but users may enter 0.15 BTC). USD quantities only need step precision.
        if self._spec is not None:
            qty_is_coin = self._spec.qty_unit == "coin"
            price_is_coin = self._spec.price_unit == "coin"
        else:
            qty_is_coin = self._is_option
            price_is_coin = self._is_option
        qty_decimals   = max(4, _decimal_places(qty_step))   if qty_is_coin   else max(1, _decimal_places(qty_step))
        price_decimals = max(4, _decimal_places(init_price_step)) if price_is_coin else max(2, _decimal_places(init_price_step))

        self.size_spinbox = QDoubleSpinBox()
        self.size_spinbox.setDecimals(qty_decimals)
        self.size_spinbox.setRange(0.0, 1_000_000_000.0)
        self.size_spinbox.setValue(self._initial_abs_size)
        self.size_spinbox.setSingleStep(qty_step)
        self.size_spinbox.setToolTip(
            f"Order quantity (always positive; direction set above). Step: {qty_step:g}"
        )
        form.addRow(qty_label, self.size_spinbox)

        if self._spec and len(self._spec.price_tiers) > 1:
            self.price_spinbox: QDoubleSpinBox = TieredPriceSpinBox(self._spec)
        else:
            self.price_spinbox = QDoubleSpinBox()
        self.price_spinbox.setDecimals(price_decimals)
        self.price_spinbox.setRange(0.0, 1_000_000_000.0)
        self.price_spinbox.setSingleStep(init_price_step)
        self.price_spinbox.setValue(self._initial_price)
        self.price_spinbox.setToolTip(
            f"Limit price. Tick: {init_price_step:g}"
            + (" (tiered by price level)" if self._spec and len(self._spec.price_tiers) > 1 else "")
        )
        form.addRow(price_label, self.price_spinbox)

        self.tif_combo = QComboBox()
        self.tif_combo.addItems(["GTC", "IOC"])
        form.addRow("TIF", self.tif_combo)

        layout.addLayout(form)

        # ESC to close
        from PyQt6.QtGui import QKeySequence, QShortcut
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.close)

        button_row = QHBoxLayout()
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self._emit_send_requested)
        button_row.addWidget(self.send_button)
        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.close)
        button_row.addWidget(self.close_button)
        layout.addLayout(button_row)

    def _set_direction(self, direction: str) -> None:
        self._direction = direction
        self._apply_direction_style()

    def _apply_direction_style(self) -> None:
        is_buy = self._direction == "BUY"
        self._buy_btn.setChecked(is_buy)
        self._sell_btn.setChecked(not is_buy)
        self._buy_btn.setStyleSheet(_STYLE_BUY_ON if is_buy else _STYLE_BUY_OFF)
        self._sell_btn.setStyleSheet(_STYLE_SELL_ON if not is_buy else _STYLE_SELL_OFF)

    @property
    def direction(self) -> str:
        """Current selected direction: ``"BUY"`` or ``"SELL"``."""
        return self._direction

    # ─── Order flow ──────────────────────────────────────────────────

    def _emit_send_requested(self) -> None:
        # Step 1: Warn on unknown symbol.
        registry = get_symbol_registry()
        symbol = registry.get(self.token_id)
        if symbol is None:
            reply = QMessageBox.warning(
                self,
                "Unknown instrument",
                f"No symbol is known for token {self.token_id}.\n\n"
                "The instrument symbol map has not been received, or this token "
                "is not in the map. Submitting an order without a verified "
                "symbol is strongly discouraged.\n\n"
                "Send anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        abs_qty = float(self.size_spinbox.value())

        # Step 0: Reject zero qty before any further check.
        if self._spec is not None:
            qty_step = self._spec.qty_step
            qty_unit_label = self._spec.coin if self._spec.qty_unit == "coin" else "USD"
        else:
            qty_step = _FALLBACK_QTY_STEP_OPTION if self._is_option else _FALLBACK_QTY_STEP_FUTURE
            qty_unit_label = "BTC" if self._is_option else "USD"
        if abs_qty <= 0.0:
            QMessageBox.critical(
                self,
                "Invalid quantity",
                f"Quantity must be greater than zero.\n\n"
                f"Minimum lot size: {qty_step:g} {qty_unit_label}",
            )
            return

        price = float(self.price_spinbox.value())

        # Step 0b: Reject zero price regardless of direction.
        if price <= 0.0:
            QMessageBox.critical(
                self,
                "Invalid price",
                "Price must be greater than zero.",
            )
            return

        tif = self.tif_combo.currentText()
        direction = self._direction
        # Wire format uses signed qty: positive = BUY, negative = SELL.
        signed_qty = abs_qty if direction == "BUY" else -abs_qty
        limits = get_limits()

        # Step 2: Price-band check.
        band_status, band_msg = self._check_price_band(price, direction, limits)
        if band_status == "reject":
            QMessageBox.critical(self, "Price rejected", band_msg)
            return
        if band_status == "no_ref":
            reply = QMessageBox.warning(
                self,
                "No reference price",
                band_msg + "\n\nProceed without price-band check?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        # Step 3: BTC-equivalent qty cap.
        qty_coin, qty_coin_ok, qty_coin_msg = self._qty_in_coin(abs_qty)
        if qty_coin_ok and qty_coin > limits.max_clip_qty_coin:
            QMessageBox.critical(
                self,
                "Qty rejected",
                f"Order qty {qty_coin:.4g} BTC-equivalent exceeds clip limit "
                f"{limits.max_clip_qty_coin:.4g} BTC.\n\n"
                f"(Futures/perp qty is in USD; converted at spot ${self._spot_usd:,.0f}.)"
                if not self._is_option and self._spot_usd else
                f"Order qty {qty_coin:.4g} BTC exceeds clip limit "
                f"{limits.max_clip_qty_coin:.4g} BTC.",
            )
            return
        if not qty_coin_ok:
            # spot_usd missing for a futures/perp order — warn and let through
            # (notional check below will catch gross errors).
            pass

        # Step 4: Notional clip and session checks.
        # Notional = underlying exposure, not premium:
        #   Options:     qty_btc × spot_usd   (how much BTC you control)
        #   Futures/Perp: qty_usd             (already denominated in USD)
        notional = self._compute_notional(abs_qty)

        if notional > limits.max_clip_notional_usd:
            QMessageBox.critical(
                self,
                "Notional rejected",
                f"Clip notional {self._fmt_notional(notional)} exceeds "
                f"limit ${limits.max_clip_notional_usd:,.0f}.",
            )
            return

        exceeded, session_msg = get_tracker().would_exceed(notional, limits.session_gross_notional_usd)
        if exceeded:
            QMessageBox.critical(self, "Session limit", session_msg)
            return

        # Step 5: Confirm dialog.
        warning = band_msg if band_status == "warn" else None
        dlg = OrderConfirmDialog(
            symbol=symbol or f"token:{self.token_id}",
            direction=direction,
            qty=abs_qty,
            price=price,
            notional_label=self._fmt_notional(notional),
            tif=tif,
            mock_mode=self._mock_mode,
            arm_delay_ms=limits.confirm_modal_arm_delay_ms,
            warning=warning,
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        # Step 6: Confirmed — commit notional, emit signed qty, close.
        get_tracker().record(notional)
        self.send_requested.emit(self.token_id, signed_qty, price, tif)
        QTimer.singleShot(0, self.close)

    # ─── Checks ──────────────────────────────────────────────────────

    def _check_price_band(self, price: float, direction: str, limits) -> tuple[str, str]:
        """Directional fat-finger price-band check. Returns (status, message).

        Conservative orders are always allowed without any band check:
            BUY  price ≤ bid  — buying below the market; you may never fill,
                                but you are not overpaying.
            SELL price ≥ ask  — selling above the market; same logic.

        For aggressive orders the check is one-sided:
            BUY:  measures how far above the ask the price is.
            SELL: measures how far below the bid the price is.

        When the relevant side of the book is absent, falls back to mid then
        fair as the reference. If no reference can be determined and
        ``price_band_require_ref`` is True, returns ``"no_ref"``.

        status values:
            ``"ok"``     — passive order, or within both thresholds.
            ``"warn"``   — aggressive but within hard limit (shown in dialog).
            ``"no_ref"`` — cannot check; ``price_band_require_ref`` is True.
            ``"reject"`` — too aggressive; order must be repriced.
        """
        if self._ref_price_provider is None:
            return ("ok", "")

        rp = self._ref_price_provider.get(self.token_id)

        if direction == "BUY":
            # Passive: buying at or below the bid is always ok.
            bid = rp.bid if rp is not None else None
            if bid is not None and bid > 0 and price <= bid:
                return ("ok", "")
            # Aggressive reference: ask → mid → fair.
            ref, ref_label = self._aggressive_ref_buy(rp)
        else:  # SELL
            # Passive: selling at or above the ask is always ok.
            ask = rp.ask if rp is not None else None
            if ask is not None and ask > 0 and price >= ask:
                return ("ok", "")
            # Aggressive reference: bid → mid → fair.
            ref, ref_label = self._aggressive_ref_sell(rp)

        if ref is None or ref <= 0:
            if limits.price_band_require_ref:
                return (
                    "no_ref",
                    "No reference price is available for this instrument.\n"
                    "Trading without a reference bypasses the fat-finger "
                    "price-band check.",
                )
            return ("ok", "")

        if direction == "BUY":
            if price <= ref:
                return ("ok", "")  # inside spread or at the ask
            pct = (price - ref) / ref * 100.0
            direction_word = "above"
        else:
            if price >= ref:
                return ("ok", "")  # inside spread or at the bid
            pct = (ref - price) / ref * 100.0
            direction_word = "below"

        ref_desc = f"{ref_label} {ref:g}"
        if pct > limits.price_band_pct:
            return (
                "reject",
                f"{direction} price {price:g} is {pct:.1f}% {direction_word} "
                f"{ref_desc} (hard limit: {limits.price_band_pct:.1f}%).\n\n"
                "Adjust your price or check the reference.",
            )
        if pct > limits.price_band_warn_pct:
            return (
                "warn",
                f"{direction} price {price:g} is {pct:.1f}% {direction_word} "
                f"{ref_desc} (warn threshold: {limits.price_band_warn_pct:.1f}%).",
            )
        return ("ok", "")

    @staticmethod
    def _aggressive_ref_buy(rp) -> tuple[Optional[float], str]:
        """Upper reference for a BUY order: ask → mid only.

        Bid and ask come directly from the exchange in the instrument's native
        price unit (BTC for options, USD for futures/perp), so they are always
        unit-consistent with the order price.

        TV / fair price (mFairPrice) is intentionally excluded: its unit is
        server-implementation-defined and may differ from the order price unit
        (e.g. the server could store TV in USD for all instruments). Mixing
        units in the band check would produce nonsense percentage deviations.
        If neither side of the book is available, the caller gets no_ref.
        """
        if rp is None:
            return (None, "ask")
        if rp.ask is not None and rp.ask > 0:
            return (rp.ask, "ask")
        mid = rp.mid
        if mid is not None:
            return (mid, "mid")
        return (None, "ask")

    @staticmethod
    def _aggressive_ref_sell(rp) -> tuple[Optional[float], str]:
        """Lower reference for a SELL order: bid → mid only.

        See _aggressive_ref_buy for the rationale on excluding TV/fair price.
        """
        if rp is None:
            return (None, "bid")
        if rp.bid is not None and rp.bid > 0:
            return (rp.bid, "bid")
        mid = rp.mid
        if mid is not None:
            return (mid, "mid")
        return (None, "bid")

    # ─── Helpers ─────────────────────────────────────────────────────

    def _qty_in_coin(self, abs_qty: float) -> tuple[float, bool, str]:
        """Convert qty to BTC-equivalent for the clip cap check.

        Returns ``(qty_coin, conversion_ok, warning_msg)``.
        For options: qty is already in BTC → ``(abs_qty, True, "")``.
        For futures/perp: qty is in USD → divide by spot.
            If spot is unavailable returns ``(abs_qty, False, reason)``
            so the caller can decide whether to let through or block.
        """
        if self._is_option:
            return (abs_qty, True, "")
        if self._spot_usd and self._spot_usd > 0:
            return (abs_qty / self._spot_usd, True, "")
        return (abs_qty, False, "spot_usd unavailable; BTC-equivalent check skipped")

    def _compute_notional(self, abs_qty: float) -> float:
        """USD notional = underlying exposure, not premium.

        Options:      qty_btc × spot_usd  (BTC controlled, not premium paid)
        Futures/Perp: qty_usd             (already USD-denominated on Deribit)

        Returns raw qty when spot is unavailable (options without spot).
        """
        if self._is_option:
            if self._spot_usd and self._spot_usd > 0:
                return abs_qty * self._spot_usd
            return abs_qty          # best-effort: raw BTC qty
        return abs_qty              # futures/perp: qty IS in USD on Deribit

    def _fmt_notional(self, notional: float) -> str:
        if self._is_option:
            if self._spot_usd and self._spot_usd > 0:
                return f"~${notional:,.0f} USD"
            return f"{notional:g} BTC (spot unavailable)"
        return f"${notional:,.0f} USD"

    # ─── Size persistence ────────────────────────────────────────────

    def _restore_size(self) -> None:
        state = get_config_manager().get_window_state(_SIZE_CONFIG_KEY) or {}
        geom = state.get("geometry") or {}
        width = int(geom.get("width") or 220)
        height = int(geom.get("height") or 160)
        self.resize(width, height)

    def _save_size(self) -> None:
        mgr = get_config_manager()
        state = mgr.get_window_state(_SIZE_CONFIG_KEY) or {}
        state["geometry"] = {
            "x": self.x(), "y": self.y(),
            "width": self.width(), "height": self.height(),
        }
        mgr.set_window_state(_SIZE_CONFIG_KEY, state)

    def closeEvent(self, event) -> None:
        self._save_size()
        self.closed.emit(self.token_id)
        super().closeEvent(event)
