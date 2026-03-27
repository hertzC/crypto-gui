"""
Fitted Vol Parameters Window
Editable vol parameters with spinboxes and manual fitting controls.
"""

import json
import logging
import os

from PyQt6.QtWidgets import (
    QWidget, QTableWidgetItem, QVBoxLayout, QHBoxLayout,
    QDoubleSpinBox, QCheckBox, QLabel, QDialog
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QKeySequence, QShortcut

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.dual_spinbox_widget import DualSpinBoxWidget
from widgets.bulk_increment_dialog import BulkIncrementDialog
from config.vol_params_config import (
    FIELD_TYPES, COLUMN_CONFIG, COLUMN_RANGES,
    COLUMN_TO_FIELD, get_spinbox_columns)
from windows.vol_params_window import BaseVolParamsWindow
from config.palette import (
    CELL_BULK_ROW, SPINBOX_BULK_BG, SPINBOX_BULK_BORDER, SPINBOX_INCREMENT_FOCUS,
    STATUS_MODE_NORMAL, STATUS_MODE_INCREMENT, THEME_SUBTEXT,
)

_logger = logging.getLogger(__name__)

# Config directory path for saving increment settings
CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config')

# Fallback defaults if JSON file doesn't exist
_FALLBACK_DEFAULTS = {
    "Vol Ref": 0.0005,
    "Slope": 0.0005,
    "PC": 0.0005,
    "CC": 0.0005,
    "DCO": 0.005,
    "UCO": 0.005,
    "DSm": 0.1,
    "USm": 0.1,
    "VCR": 0.2,
    "SCR": 0.2,
    "SSR": 0.2,
}


class FittedVolParamsWindow(BaseVolParamsWindow):
    """Editable window for fitted volatility parameters.

    Extends BaseVolParamsWindow with:
        - Spinbox widgets for editing parameter values
        - Manual fitting checkboxes to enable/disable editing per expiry
        - Bulk row for adjusting all expiries at once
        - Keyboard shortcuts (Ctrl+I, Ctrl+B, Esc)
        - Increment mode for fine-tuning step sizes
    """

    # Mode constants
    MODE_NORMAL = 0
    MODE_INCREMENT = 1

    MODE_NAMES = {
        MODE_NORMAL: "Normal",
        MODE_INCREMENT: "Increment View (Ctrl+I)",
    }

    # Signal emitted when a vol parameter is changed
    # Format: "vol-fit$set${expiry}${field_name}${value}"
    vol_param_changed_signal = pyqtSignal(str)

    def __init__(self, title="Fitted Vol Parameters", param_type="fitted"):
        self.param_type = param_type
        self.config_file = os.path.join(CONFIG_DIR, f'vol_config_{param_type}.json')

        # Current mode
        self.current_mode = self.MODE_NORMAL

        # Store references to dual spinbox widgets: {expiry: {col_name: DualSpinBoxWidget}}
        self.dual_widgets = {}

        # Store bulk increment spinboxes (row 0): {col_name: QDoubleSpinBox}
        self.bulk_spinboxes = {}

        # Store manual fitting checkboxes: {expiry: QCheckBox}
        self.manual_fitting_checkboxes = {}

        # Store column increments (loaded from JSON config file)
        self.column_increments = {}

        # Store bulk increment values (loaded from JSON config file)
        self.bulk_increment_values = {}

        # Get spinbox column names from config
        self.spinbox_columns = get_spinbox_columns()

        # Load saved increments from JSON (source of truth for increment values)
        self.load_increments()

        # Call parent init (which calls _setup_ui)
        super().__init__(title=title, window_name="fitted_vol_params")

    def _setup_ui(self):
        """Setup the main UI layout with status bar and shortcuts."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Create table widget using CopyableTableWidget with config
        self.table_widget = CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            field_types=FIELD_TYPES,
            row_size=22
        )

        layout.addWidget(self.table_widget)

        # Status bar
        self.status_layout = QHBoxLayout()
        self.mode_label = QLabel()
        self.mode_label.setStyleSheet("font-weight: bold; padding: 2px 8px;")
        self.status_layout.addWidget(self.mode_label)
        self.status_layout.addStretch()

        from config.fonts import FONT_SIZE_SPINBOX
        self.shortcut_label = QLabel("Ctrl+I: Increment View | Ctrl+B: Bulk Increment | Esc: Normal Mode")
        self.shortcut_label.setStyleSheet(f"font-size: {FONT_SIZE_SPINBOX}pt; color: {THEME_SUBTEXT};")
        self.status_layout.addWidget(self.shortcut_label)

        layout.addLayout(self.status_layout)

        self._update_status_bar()
        self._setup_shortcuts()

    def _setup_shortcuts(self):
        """Setup keyboard shortcuts."""
        shortcut_increment = QShortcut(QKeySequence("Ctrl+I"), self)
        shortcut_increment.activated.connect(self._toggle_increment_mode)

        shortcut_bulk = QShortcut(QKeySequence("Ctrl+B"), self)
        shortcut_bulk.activated.connect(self._open_bulk_increment_dialog)

        shortcut_escape = QShortcut(QKeySequence("Escape"), self)
        shortcut_escape.activated.connect(self._set_normal_mode)

    def _update_status_bar(self):
        """Update the status bar with current mode."""
        mode_text = self.MODE_NAMES[self.current_mode]

        if self.current_mode == self.MODE_NORMAL:
            self.mode_label.setStyleSheet(
                f"font-weight: bold; padding: 2px 8px; background-color: {STATUS_MODE_NORMAL}; color: white; border-radius: 3px;"
            )
        else:
            self.mode_label.setStyleSheet(
                f"font-weight: bold; padding: 2px 8px; background-color: {STATUS_MODE_INCREMENT}; color: white; border-radius: 3px;"
            )

        self.mode_label.setText(f"Mode: {mode_text}")

    def _get_row_offset(self):
        """Row offset is 1 because of the bulk row."""
        return 1

    def _toggle_increment_mode(self):
        """Toggle between normal and increment view mode."""
        if self.current_mode == self.MODE_INCREMENT:
            self._set_normal_mode()
        else:
            self.current_mode = self.MODE_INCREMENT
            self._switch_to_increment_view()
            self._update_status_bar()

    def _set_normal_mode(self):
        """Set to normal mode and show value spinboxes."""
        self.current_mode = self.MODE_NORMAL
        self._switch_to_normal_view()
        self._update_status_bar()

    def _switch_to_increment_view(self):
        """Switch all dual widgets to show increment spinboxes."""
        for expiry in self.dual_widgets:
            for col_name, dual_widget in self.dual_widgets[expiry].items():
                dual_widget.show_increment_mode()

    def _switch_to_normal_view(self):
        """Switch all dual widgets to show value spinboxes."""
        for expiry in self.dual_widgets:
            for col_name, dual_widget in self.dual_widgets[expiry].items():
                dual_widget.show_value_mode()

    def _open_bulk_increment_dialog(self):
        """Open the bulk increment settings dialog."""
        dialog = BulkIncrementDialog(self.spinbox_columns, self.bulk_increment_values, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_increments = dialog.get_increments()
            self._apply_bulk_increments(new_increments)

    def _apply_bulk_increments(self, new_increments):
        """Apply new bulk increment values."""
        self.bulk_increment_values.update(new_increments)

        # Update bulk spinbox step sizes
        for col_name, value in new_increments.items():
            if col_name in self.bulk_spinboxes:
                spinbox = self.bulk_spinboxes[col_name]
                spinbox.blockSignals(True)
                spinbox.setSingleStep(value)
                spinbox.setValue(value)
                spinbox.setProperty("last_value", value)
                spinbox.blockSignals(False)

        self.save_increments()
        _logger.info("Applied bulk increments: %s", new_increments)

    def _setup_bulk_row(self):
        """Setup row 0 as the bulk increment row."""
        row = 0

        # Setup each column using named access
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            field_type = col_config.field_type
            is_spinbox = col_config.is_spinbox

            if col_name == "Expiry":
                # Expiry column gets an empty read-only cell with bulk row styling
                item = QTableWidgetItem("")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setBackground(CELL_BULK_ROW)
                self.table_widget.setItem(row, col_idx, item)
            elif is_spinbox:
                # Create bulk increment spinbox
                step_value = self.bulk_increment_values.get(col_name, 0.01)
                decimals = col_config.decimals or 0
                spinbox = QDoubleSpinBox()
                spinbox.setDecimals(decimals)
                spinbox.setRange(-100, 100)
                spinbox.setValue(step_value)
                spinbox.setSingleStep(step_value)
                from config.fonts import FONT_SIZE_SPINBOX as _SPINBOX_SIZE
                spinbox.setStyleSheet(f"""
                    QDoubleSpinBox {{
                        background-color: {SPINBOX_BULK_BG};
                        border: 2px solid {SPINBOX_BULK_BORDER};
                        border-radius: 3px;
                        padding: 2px;
                        font-weight: bold;
                        font-size: {_SPINBOX_SIZE}pt;
                    }}
                    QDoubleSpinBox:focus {{
                        border: 2px solid {SPINBOX_INCREMENT_FOCUS};
                    }}
                """)

                spinbox.setProperty("last_value", step_value)
                spinbox.valueChanged.connect(
                    lambda value, cn=col_name, sb=spinbox: self._on_bulk_spinbox_changed(cn, value, sb)
                )

                self.table_widget.setCellWidget(row, col_idx, spinbox)
                self.bulk_spinboxes[col_name] = spinbox
            else:
                # Non-spinbox columns get an empty styled cell
                item = QTableWidgetItem("")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setBackground(CELL_BULK_ROW)
                self.table_widget.setItem(row, col_idx, item)

    def _on_bulk_spinbox_changed(self, col_name, new_value, spinbox):
        """Handle bulk spinbox value change - adjust all values in that column."""
        last_value = spinbox.property("last_value")
        if last_value is None:
            last_value = self.bulk_increment_values.get(col_name, 0.01)

        delta = new_value - last_value
        if delta == 0:
            return

        # Apply delta to all expiry rows
        for expiry in self.dual_widgets:
            if col_name in self.dual_widgets[expiry]:
                dual_widget = self.dual_widgets[expiry][col_name]
                current_value = dual_widget.value_spinbox.value()
                new_val = current_value + delta

                # Respect the spinbox range
                min_val, max_val = COLUMN_RANGES.get(col_name, (-100, 100))
                new_val = max(min_val, min(max_val, new_val))

                dual_widget.value_spinbox.blockSignals(True)
                dual_widget.value_spinbox.setValue(new_val)
                dual_widget.value_spinbox.blockSignals(False)

                # Emit signal for this expiry
                field_name = COLUMN_TO_FIELD.get(col_name)
                if field_name:
                    self.vol_param_changed_signal.emit(f"vol-fit$set${expiry}${field_name}${new_val}")

        # Reset bulk spinbox to step value
        step_value = self.bulk_increment_values.get(col_name, 0.01)
        spinbox.blockSignals(True)
        spinbox.setValue(step_value)
        spinbox.setProperty("last_value", step_value)
        spinbox.blockSignals(False)

        _logger.info("Bulk adjusted %s by %+.4f across all expiries", col_name, delta)

    def _setup_expiry_row(self, row, expiry):
        """Setup a row for a specific expiry with editable spinboxes."""
        self.dual_widgets[expiry] = {}

        # Setup each column using named access
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            field_type = col_config.field_type
            is_spinbox = col_config.is_spinbox
            color = col_config.color

            if col_name == "Expiry":
                # Expiry column gets the expiry value as read-only text
                item = QTableWidgetItem(str(expiry))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if color:
                    item.setBackground(color)
                self.table_widget.setItem(row, col_idx, item)

            elif col_name == "Manual":
                # Checkbox for manual fitting
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

                checkbox = QCheckBox()
                checkbox.setChecked(False)
                checkbox.setStyleSheet("QCheckBox::indicator { border: 1px solid #888; background: #2a2a3a; }"
                                       "QCheckBox::indicator:checked { background: #4CAF50; }")
                checkbox.stateChanged.connect(lambda state, e=expiry: self._toggle_manual_fitting(e, state))
                checkbox_layout.addWidget(checkbox)

                self.table_widget.setCellWidget(row, col_idx, checkbox_widget)
                self.manual_fitting_checkboxes[expiry] = checkbox

            elif is_spinbox:
                # Create dual spinbox widget with config-based decimals
                decimals = col_config.decimals or 0
                dual_widget = DualSpinBoxWidget(decimals=decimals)

                # Configure value spinbox
                min_val, max_val = COLUMN_RANGES.get(col_name, (-100, 100))
                dual_widget.value_spinbox.setRange(min_val, max_val)

                # Set increment
                dual_widget.set_increment(self.column_increments.get(col_name, 0.01))

                # Initially disabled (manual fitting is off)
                dual_widget.value_spinbox.setEnabled(False)

                # Connect signals
                dual_widget.value_spinbox.valueChanged.connect(
                    lambda value, e=expiry, cn=col_name: self._on_value_changed(e, cn, value)
                )
                dual_widget.increment_spinbox.valueChanged.connect(
                    lambda value, cn=col_name: self._on_increment_changed(cn, value)
                )

                self.table_widget.setCellWidget(row, col_idx, dual_widget)
                self.dual_widgets[expiry][col_name] = dual_widget

            else:
                # Non-editable display columns (Ref Price, Last Updated)
                item = QTableWidgetItem("")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if color:
                    item.setBackground(color)
                self.table_widget.setItem(row, col_idx, item)

    def _toggle_manual_fitting(self, expiry, state):
        """Enable or disable spinboxes for an expiry based on manual fitting toggle."""
        is_enabled = state == Qt.CheckState.Checked.value

        if expiry in self.dual_widgets:
            for col_name, dual_widget in self.dual_widgets[expiry].items():
                dual_widget.value_spinbox.setEnabled(is_enabled)

        _logger.info("Manual fitting %s for expiry %s", "enabled" if is_enabled else "disabled", expiry)

        # Emit signal for autofit toggle
        self.vol_param_changed_signal.emit(f"vol-fit$autofit${expiry}${'false' if is_enabled else 'true'}")

    def _on_value_changed(self, expiry, col_name, value):
        """Handle when a parameter value is changed."""
        field_name = COLUMN_TO_FIELD.get(col_name)
        if field_name:
            self.vol_param_changed_signal.emit(f"vol-fit$set${expiry}${field_name}${value}")
            _logger.info("Expiry %s: %s changed to %.4f", expiry, col_name, value)

    def _on_increment_changed(self, col_name, new_value):
        """Handle when an increment value is changed."""
        self.column_increments[col_name] = new_value

        # Update all spinboxes for this column
        for expiry in self.dual_widgets:
            if col_name in self.dual_widgets[expiry]:
                self.dual_widgets[expiry][col_name].value_spinbox.setSingleStep(new_value)

        self.save_increments()
        _logger.info("Increment for %s changed to %.6g", col_name, new_value)

    def update_expiries(self, expiry_list):
        """Update the table with a new list of expiries."""
        expiry_list = sorted(expiry_list)

        if expiry_list == self.expiry_dates:
            return

        self.expiry_dates = expiry_list
        self.expiry_to_row.clear()

        # Clear widgets
        self.dual_widgets.clear()
        self.bulk_spinboxes.clear()
        self.manual_fitting_checkboxes.clear()

        row_offset = self._get_row_offset()

        # Set row count: bulk row + expiry rows
        self.table_widget.setRowCount(row_offset + len(self.expiry_dates))

        # Setup bulk row
        self._setup_bulk_row()

        # Setup expiry rows
        for idx, expiry in enumerate(self.expiry_dates):
            row = row_offset + idx
            self.expiry_to_row[expiry] = row
            self._setup_expiry_row(row, expiry)

    def _update_row_values(self, row_idx, vol_params):
        """Update spinbox values for a row."""
        # Find the expiry for this row
        expiry = None
        for exp, row in self.expiry_to_row.items():
            if row == row_idx:
                expiry = exp
                break

        if expiry is None or expiry not in self.dual_widgets:
            return

        # Update spinbox values
        for col_name, dual_widget in self.dual_widgets[expiry].items():
            field_name = COLUMN_TO_FIELD.get(col_name)
            if field_name:
                try:
                    value = getattr(vol_params, field_name)
                    dual_widget.value_spinbox.blockSignals(True)
                    dual_widget.value_spinbox.setValue(value)
                    dual_widget.value_spinbox.blockSignals(False)
                except (AttributeError, KeyError):
                    pass

    def save_increments(self):
        """Save increment values to JSON config file."""
        config = {
            'individual_increments': self.column_increments,
            'bulk_increments': self.bulk_increment_values
        }

        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            _logger.debug("Saved increments to %s", self.config_file)
        except Exception as e:
            _logger.error("Error saving config: %s", e)

    # ─── State Persistence ────────────────────────────────────────────

    def _save_settings(self) -> dict:
        return {"current_mode": self.current_mode}

    def _restore_settings(self, settings: dict):
        if "current_mode" in settings:
            mode = settings["current_mode"]
            if mode == self.MODE_INCREMENT:
                self.current_mode = self.MODE_INCREMENT
                self._switch_to_increment_view()
                self._update_status_bar()

    def load_increments(self):
        """Load increment values from JSON config file with validation.

        JSON is the single source of truth for increment values.
        If file doesn't exist, provides sensible fallback defaults.
        """
        from config.config_validator import validate_vol_config, ConfigValidationError
        from pathlib import Path

        if not os.path.exists(self.config_file):
            _logger.info("No config file found at %s, using fallback defaults", self.config_file)
            self.column_increments = dict(_FALLBACK_DEFAULTS)
            self.bulk_increment_values = dict(_FALLBACK_DEFAULTS)
            self.save_increments()
            return

        try:
            config = validate_vol_config(Path(self.config_file))

            individual = config.get('individual_increments', _FALLBACK_DEFAULTS)
            bulk = config.get('bulk_increments', _FALLBACK_DEFAULTS)

            self.column_increments = dict(individual)
            self.bulk_increment_values = dict(bulk)

            _logger.info("Loaded and validated increments from %s", self.config_file)
        except ConfigValidationError as e:
            _logger.error("Config validation failed: %s", e)
            self.column_increments = dict(_FALLBACK_DEFAULTS)
            self.bulk_increment_values = dict(_FALLBACK_DEFAULTS)
        except Exception as e:
            _logger.error("Error loading config: %s", e)
            self.column_increments = dict(_FALLBACK_DEFAULTS)
            self.bulk_increment_values = dict(_FALLBACK_DEFAULTS)
