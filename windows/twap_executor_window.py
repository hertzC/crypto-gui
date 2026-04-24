import math

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QRadioButton,
)

from config.gui_config_manager import get_window_position
from cpp_structs import InstrumentSymbolMapUI


class TwapExecutorWindow(QWidget):
    send_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        x_pos, y_pos, width, height = get_window_position("twap_executor")
        self.setGeometry(x_pos, y_pos, width, height)
        self.setWindowTitle("TWAP Executor")
        self._next_request_id = 0
        self._symbol_entries: list[tuple[str, int]] = []
        self._instrument_rows: list[tuple[QComboBox, QLabel, QDoubleSpinBox]] = []
        self._build_ui()
        self.set_request_id(0)
        self.reqType="OMM"

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        header_label = QLabel(
            "<b>TWAP executor request</b><br/>"
            "Choose between 1 and 10 instruments, set target position sizes, "
            "and specify how many seconds the execution should take."
        )
        header_label.setWordWrap(True)
        layout.addWidget(header_label)

        form_layout = QFormLayout()

        self.seconds_spinbox = QSpinBox()
        self.seconds_spinbox.setRange(1, 86_400)
        self.seconds_spinbox.setValue(60)
        form_layout.addRow("Execution Seconds", self.seconds_spinbox)

        self.request_id_label = QLabel("0")
        self.request_id_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        form_layout.addRow("Request ID", self.request_id_label)
        layout.addLayout(form_layout)

        radio_layout = QHBoxLayout()
        self.omm_radio = QRadioButton("OMM")
        self.ibit_radio = QRadioButton("IBIT")
        self.omm_radio.setChecked(True)  # Default to OMM

        self.omm_radio.toggled.connect(lambda checked: setattr(self, "reqType", "OMM" if checked else "IBIT"))

        radio_layout.addWidget(self.omm_radio)
        radio_layout.addWidget(self.ibit_radio)
        form_layout.addRow("Request Type", radio_layout)
   

        grid_layout = QGridLayout()
        grid_layout.addWidget(QLabel("#"), 0, 0)
        grid_layout.addWidget(QLabel("Instrument"), 0, 1)
        grid_layout.addWidget(QLabel("Token"), 0, 2)
        grid_layout.addWidget(QLabel("Position"), 0, 3)
        grid_layout.setColumnStretch(1, 1)

        for row_idx in range(10):
            combo_box = QComboBox()
            combo_box.setMinimumContentsLength(20)
            combo_box.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            self._configure_searchable_combo_box(combo_box)

            token_label = QLabel("-")
            token_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            size_spinbox = QDoubleSpinBox()
            size_spinbox.setDecimals(4)
            size_spinbox.setRange(-1_000_000_000.0, 1_000_000_000.0)
            size_spinbox.setSingleStep(1.0)

            combo_box.currentIndexChanged.connect(
                lambda _idx, lbl=token_label, combo=combo_box: self._update_token_label(
                    combo, lbl
                )
            )
            combo_box.editTextChanged.connect(
                lambda _text, lbl=token_label, combo=combo_box: self._update_token_label(
                    combo, lbl
                )
            )

            self._instrument_rows.append((combo_box, token_label, size_spinbox))

            grid_layout.addWidget(QLabel(str(row_idx + 1)), row_idx + 1, 0)
            grid_layout.addWidget(combo_box, row_idx + 1, 1)
            grid_layout.addWidget(token_label, row_idx + 1, 2)
            grid_layout.addWidget(size_spinbox, row_idx + 1, 3)

        layout.addLayout(grid_layout)

        button_layout = QHBoxLayout()

        send_button = QPushButton("Send Request")
        send_button.clicked.connect(self._emit_send_requested)
        button_layout.addWidget(send_button)

        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self._clear_form)
        button_layout.addWidget(clear_button)

        button_layout.addStretch()
        layout.addLayout(button_layout)

        self.status_label = QLabel("Waiting for symbol map.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self._refresh_symbol_dropdowns()

    def save_state(self) -> dict:
        geometry = self.geometry()
        return {
            "geometry": {
                "x": geometry.x(),
                "y": geometry.y(),
                "width": geometry.width(),
                "height": geometry.height(),
            },
            "visible": self.isVisible(),
        }

    def restore_state(self, state: dict) -> None:
        geometry = state.get("geometry")
        if geometry:
            self.setGeometry(
                geometry["x"],
                geometry["y"],
                geometry["width"],
                geometry["height"],
            )

    def set_request_id(self, request_id: int) -> None:
        self._next_request_id = int(request_id)
        self.request_id_label.setText(str(self._next_request_id))

    def update_symbol_map(self, symbol_map: InstrumentSymbolMapUI) -> None:
        selected_tokens = [
            self._get_selected_token(combo_box)
            for combo_box, _token_label, _size_spinbox in self._instrument_rows
        ]

        entries: list[tuple[str, int]] = []
        seen_tokens: set[int] = set()
        for index in range(min(int(symbol_map.mCount), len(symbol_map.mInstrumentSymbolMap))):
            entry = symbol_map.mInstrumentSymbolMap[index]
            symbol = bytes(entry.mSymbol).split(b"\x00", 1)[0].decode("utf-8").strip()
            token = int(entry.mToken)
            if not symbol or token in seen_tokens:
                continue
            seen_tokens.add(token)
            entries.append((symbol, token))

        self._symbol_entries = sorted(entries, key=lambda item: (item[0], item[1]))
        self._refresh_symbol_dropdowns(selected_tokens)

        if self._symbol_entries:
            self._set_status(
                f"Loaded {len(self._symbol_entries)} instruments from symbol map."
            )
        else:
            self._set_status("Symbol map is empty.", is_error=True)

    def _refresh_symbol_dropdowns(self, selected_tokens: list[int | None] | None = None) -> None:
        if selected_tokens is None:
            selected_tokens = [None] * len(self._instrument_rows)

        for row_idx, (combo_box, token_label, _size_spinbox) in enumerate(self._instrument_rows):
            previous_token = selected_tokens[row_idx]
            combo_box.blockSignals(True)
            combo_box.clear()
            combo_box.addItem("", None)
            for symbol, token in self._symbol_entries:
                combo_box.addItem(symbol, token)

            if previous_token is not None:
                combo_index = combo_box.findData(previous_token)
                combo_box.setCurrentIndex(combo_index if combo_index >= 0 else 0)
            else:
                combo_box.setCurrentIndex(0)
            combo_box.blockSignals(False)
            self._update_token_label(combo_box, token_label)

    def _configure_searchable_combo_box(self, combo_box: QComboBox) -> None:
        combo_box.setEditable(True)
        combo_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        line_edit = combo_box.lineEdit()
        if line_edit is None:
            return

        line_edit.setPlaceholderText("Search instrument")

        completer = combo_box.completer()
        if completer is None:
            completer = QCompleter(combo_box.model(), combo_box)
            combo_box.setCompleter(completer)

        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.activated[str].connect(
            lambda text, combo=combo_box: self._select_combo_item_by_text(combo, text)
        )

    def _select_combo_item_by_text(self, combo_box: QComboBox, text: str) -> None:
        combo_index = combo_box.findText(text, Qt.MatchFlag.MatchFixedString)
        combo_box.setCurrentIndex(combo_index if combo_index >= 0 else 0)

    def _get_selected_token(self, combo_box: QComboBox) -> int | None:
        current_text = combo_box.currentText().strip()
        if not current_text:
            return None

        combo_index = combo_box.findText(current_text, Qt.MatchFlag.MatchFixedString)
        if combo_index < 0:
            return None

        token = combo_box.itemData(combo_index)
        return None if token is None else int(token)

    def _update_token_label(self, combo_box: QComboBox, token_label: QLabel) -> None:
        token = self._get_selected_token(combo_box)
        token_label.setText("-" if token is None else str(token))

    def _collect_request_rows(self) -> tuple[list[tuple[int, float]], str | None]:
        request_rows: list[tuple[int, float]] = []
        seen_tokens: set[int] = set()

        for row_number, (combo_box, _token_label, size_spinbox) in enumerate(
            self._instrument_rows, start=1
        ):
            token = self._get_selected_token(combo_box)
            size = float(size_spinbox.value())

            if token is None:
                if not math.isclose(size, 0.0, abs_tol=1e-9):
                    return [], f"Row {row_number}: choose an instrument for the position size."
                continue

            if math.isclose(size, 0.0, abs_tol=1e-9):
                return [], f"Row {row_number}: position size cannot be 0."

            token_int = int(token)
            if token_int in seen_tokens:
                return [], f"Row {row_number}: duplicate instrument selection."
            seen_tokens.add(token_int)
            request_rows.append((token_int, size))

        if not request_rows:
            return [], "Select at least one instrument."

        return request_rows, None

    def _emit_send_requested(self) -> None:
        request_rows, error_message = self._collect_request_rows()
        if error_message is not None:
            self._set_status(error_message, is_error=True)
            return

        request_id = self._next_request_id
        message_parts = [
            "executor",
            "twap-executor" if self.reqType == "OMM" else "twap-executor-ibit",
            str(int(self.seconds_spinbox.value())),
            str(request_id),
        ]
        for token, size in request_rows:
            message_parts.extend([str(token), self._format_size(size)])

        self.send_requested.emit("$".join(message_parts))
        self.set_request_id(request_id + 1)
        self._set_status(
            f"Sent TWAP request {request_id} for {len(request_rows)} instrument(s)."
        )

    def _clear_form(self) -> None:
        for combo_box, _token_label, size_spinbox in self._instrument_rows:
            combo_box.setCurrentIndex(0)
            size_spinbox.setValue(0.0)
        self._set_status("Cleared request form.")

    def _set_status(self, message: str, is_error: bool = False) -> None:
        color = "#ff6b6b" if is_error else "#cfcfcf"
        self.status_label.setStyleSheet(f"color: {color};")
        self.status_label.setText(message)

    @staticmethod
    def _format_size(size: float) -> str:
        formatted = format(size, ".10f").rstrip("0").rstrip(".")
        return formatted if formatted else "0"
