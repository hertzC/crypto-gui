"""
Vol Parameters Windows
Displays volatility parameters for all expiries.

Classes:
    - BaseVolParamsWindow: Read-only display of vol parameters (base class)
    - FairVolParamsWindow: Simple alias for BaseVolParamsWindow (read-only fair vol display)
    - FittedVolParamsWindow: Editable vol parameters with spinboxes and manual fitting controls
"""

import json
import os
import time
from PyQt6.QtWidgets import (
    QWidget, QTableWidgetItem, QVBoxLayout, QHBoxLayout,
    QDoubleSpinBox, QCheckBox, QLabel, QDialog
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QKeySequence, QShortcut, QColor

from widgets.copyable_table_widget import CopyableTableWidget
from widgets.dual_spinbox_widget import DualSpinBoxWidget
from widgets.bulk_increment_dialog import BulkIncrementDialog
from config.vol_params_config import (
    FIELD_TYPES, COLUMN_CONFIG, COLUMN_RANGES,
    COLUMN_TO_FIELD, get_spinbox_columns)
from config.window_layout_config import get_window_position


# Config directory path for saving increment settings
CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config')


# =============================================================================
# Base Class - Read-only display
# =============================================================================

class BaseVolParamsWindow(QWidget):
    """Base class for vol parameters windows.
    
    Provides read-only display of volatility parameters for all expiries.
    Uses CopyableTableWidget with shared column config.
    
    Subclasses can override:
        - _setup_expiry_row(): To add editable widgets
        - _setup_ui(): To add status bars, shortcuts, etc.
    """
    
    def __init__(self, title="Vol Parameters", parent=None, window_name="fair_vol_params"):
        """
        Initialize the vol params window.

        Args:
            title: Window title
            parent: Parent widget
            window_name: Key for window layout config (default: "fair_vol_params")
        """
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window)
        self._base_title = title
        x_pos, y_pos, width, height = get_window_position(window_name)
        self.setGeometry(x_pos, y_pos, width, height)
        
        # Store expiry dates (will be populated dynamically)
        self.expiry_dates = []  # List of expiry dates as integers
        
        # Store vol params data per expiry
        self.vol_params_data = {}  # {expiry: VolParamsUI object}
        self._last_render_time = 0
        
        # Row index mapping: {expiry: row_index}
        self.expiry_to_row = {}
        
        # Setup UI
        self._setup_ui()

    def moveEvent(self, event):
        """Update window title with position when window is moved."""
        super().moveEvent(event)
        self._update_title_with_geometry()

    def resizeEvent(self, event):
        """Update window title with size when window is resized."""
        super().resizeEvent(event)
        self._update_title_with_geometry()

    def _update_title_with_geometry(self):
        """Update window title to show current geometry."""
        geo = self.geometry()
        self.setWindowTitle(f"{self._base_title} [{geo.x()}, {geo.y()}, {geo.width()}x{geo.height()}]")
    
    def _setup_ui(self):
        """Setup the main UI layout. Override in subclasses to add extra elements."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        
        # Create table widget using CopyableTableWidget with config
        self.table_widget = CopyableTableWidget(
            column_config=COLUMN_CONFIG,
            field_types=FIELD_TYPES,
            row_size=22,
            font_size=8,
            header_font_size=8
        )
        
        # Make table read-only by default
        self.table_widget.setEditTriggers(CopyableTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.table_widget)
    
    def _get_row_offset(self):
        """Get the row offset for expiry rows. Override if there's a header row (e.g., bulk row)."""
        return 0
    
    def _setup_expiry_row(self, row, expiry):
        """
        Setup a row for a specific expiry.
        
        Base implementation creates read-only text items.
        Override in subclasses for editable widgets.
        
        Args:
            row: Row index in the table
            expiry: Expiry date (integer)
        """
        # Setup each column as read-only text using named access
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            color = col_config.color

            # Special handling for Expiry column
            if col_name == "Expiry":
                item = QTableWidgetItem(str(expiry))
            else:
                item = QTableWidgetItem("")

            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if color:
                item.setBackground(color)
            self.table_widget.setItem(row, col_idx, item)
    
    def update_expiries(self, expiry_list):
        """
        Update the table with a new list of expiries.
        
        Args:
            expiry_list: List of expiry dates (integers)
        """
        expiry_list = sorted(expiry_list)
        
        if expiry_list == self.expiry_dates:
            return
        
        self.expiry_dates = expiry_list
        self.expiry_to_row.clear()
        
        row_offset = self._get_row_offset()
        
        # Set row count
        self.table_widget.setRowCount(row_offset + len(self.expiry_dates))
        
        # Setup expiry rows
        for idx, expiry in enumerate(self.expiry_dates):
            row = row_offset + idx
            self.expiry_to_row[expiry] = row
            self._setup_expiry_row(row, expiry)
    
    def update_params(self, expiry, vol_params):
        """
        Update the parameters for a specific expiry.

        Args:
            expiry: Expiry date (integer)
            vol_params: VolParamsUI object with mVolRef, mSlope, etc.
        """
        # Store the params
        self.vol_params_data[expiry] = vol_params

        # Add expiry if not present
        if expiry not in self.expiry_dates:
            self.update_expiries(list(self.vol_params_data.keys()))

        # Get row index for this expiry
        row_idx = self.expiry_to_row.get(expiry)
        if row_idx is None:
            return

        # Update the cell values for this expiry
        self._update_row_values(row_idx, vol_params)
    
    def _update_row_values(self, row_idx, vol_params):
        """
        Update cell values for a row.
        
        Base implementation updates text items.
        Override in subclasses for spinbox updates.
        
        Args:
            row_idx: Row index in the table
            vol_params: VolParamsUI object
        """
        for col_idx, col_config in enumerate(COLUMN_CONFIG):
            col_name = col_config.name
            field_type = col_config.field_type
            field_name = col_config.field_name

            # Skip Expiry column - it's set during row setup
            if col_name == "Expiry":
                continue

            if field_name:
                try:
                    value = getattr(vol_params, field_name)
                    item = self.table_widget.item(row_idx, col_idx)
                    if item:
                        # Get decimal places from field type config
                        decimals = FIELD_TYPES.get(field_type, (60, 4))[1]
                        item.setText(f"{value:.{decimals}f}")
                except (AttributeError, KeyError):
                    # Field not supported yet in VolParamsUI struct, leave empty
                    pass

    # ─── State Persistence ────────────────────────────────────────────

    def save_state(self) -> dict:
        geo = self.geometry()
        return {
            "geometry": {"x": geo.x(), "y": geo.y(), "width": geo.width(), "height": geo.height()},
            "visible": self.isVisible(),
            "settings": self._save_settings(),
        }

    def restore_state(self, state: dict):
        if "geometry" in state:
            g = state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])
        if "settings" in state:
            self._restore_settings(state["settings"])

    def _save_settings(self) -> dict:
        return {}

    def _restore_settings(self, settings: dict):
        pass


# =============================================================================
# Fair Vol Window - Read-only (simple subclass of base)
# =============================================================================

class FairVolParamsWindow(BaseVolParamsWindow):
    """Read-only window displaying fair volatility parameters.

    Shows the final vol parameters after vol retreat.
    No editing capabilities - just displays values.
    """

    def __init__(self, title="Fair Vol Parameters"):
        super().__init__(title=title, window_name="fair_vol_params")


# Backwards compatibility alias
VolParamsWindow = FairVolParamsWindow


# =============================================================================
# Fitted Vol Window - Editable with spinboxes
# =============================================================================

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
        """
        Initialize the fitted vol params window.
        
        Args:
            title: Window title
            param_type: Config file identifier (for saving increments)
        """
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
            row_size=22,
            font_size=8,
            header_font_size=8
        )
                
        layout.addWidget(self.table_widget)
        
        # Status bar
        self.status_layout = QHBoxLayout()
        self.mode_label = QLabel()
        self.mode_label.setStyleSheet("font-weight: bold; padding: 2px 8px;")
        self.status_layout.addWidget(self.mode_label)
        self.status_layout.addStretch()
        
        self.shortcut_label = QLabel("Ctrl+I: Increment View | Ctrl+B: Bulk Increment | Esc: Normal Mode")
        self.shortcut_label.setStyleSheet("font-size: 8pt; color: gray;")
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
                "font-weight: bold; padding: 2px 8px; background-color: #4CAF50; color: white; border-radius: 3px;"
            )
        else:
            self.mode_label.setStyleSheet(
                "font-weight: bold; padding: 2px 8px; background-color: #FF9800; color: white; border-radius: 3px;"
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
        print(f"Applied bulk increments: {new_increments}")
    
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
                item.setBackground(QColor("#FFE0B2"))
                self.table_widget.setItem(row, col_idx, item)
            elif is_spinbox:
                # Create bulk increment spinbox
                step_value = self.bulk_increment_values.get(col_name, 0.01)
                decimals = FIELD_TYPES.get(field_type, (60, 4))[1]
                spinbox = QDoubleSpinBox()
                spinbox.setDecimals(decimals)
                spinbox.setRange(-100, 100)
                spinbox.setValue(step_value)
                spinbox.setSingleStep(step_value)
                spinbox.setStyleSheet("""
                    QDoubleSpinBox {
                        background-color: #FFE0B2;
                        border: 2px solid #FF9800;
                        border-radius: 3px;
                        padding: 2px;
                        font-weight: bold;
                        font-size: 8pt;
                    }
                    QDoubleSpinBox:focus {
                        border: 2px solid #F57C00;
                    }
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
                item.setBackground(QColor("#FFE0B2"))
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
        
        print(f"Bulk adjusted {col_name} by {delta:+.4f} across all expiries")
    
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
                checkbox.stateChanged.connect(lambda state, e=expiry: self._toggle_manual_fitting(e, state))
                checkbox_layout.addWidget(checkbox)

                self.table_widget.setCellWidget(row, col_idx, checkbox_widget)
                self.manual_fitting_checkboxes[expiry] = checkbox

            elif is_spinbox:
                # Create dual spinbox widget with config-based decimals
                decimals = FIELD_TYPES.get(field_type, (60, 4))[1]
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
        
        status = "enabled" if is_enabled else "disabled"
        print(f"Manual fitting {status} for expiry {expiry}")
        
        # Emit signal for autofit toggle
        self.vol_param_changed_signal.emit(f"vol-fit$autofit${expiry}${'false' if is_enabled else 'true'}")
    
    def _on_value_changed(self, expiry, col_name, value):
        """Handle when a parameter value is changed."""
        field_name = COLUMN_TO_FIELD.get(col_name)
        if field_name:
            self.vol_param_changed_signal.emit(f"vol-fit$set${expiry}${field_name}${value}")
            print(f"Expiry {expiry}: {col_name} changed to {value:.4f}")
    
    def _on_increment_changed(self, col_name, new_value):
        """Handle when an increment value is changed."""
        self.column_increments[col_name] = new_value
        
        # Update all spinboxes for this column
        for expiry in self.dual_widgets:
            if col_name in self.dual_widgets[expiry]:
                self.dual_widgets[expiry][col_name].value_spinbox.setSingleStep(new_value)
        
        self.save_increments()
        print(f"Increment for {col_name} changed to {new_value:.6g}")
    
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
                    # Field not supported yet in VolParamsUI struct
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
            print(f"Saved increments to {self.config_file}")
        except Exception as e:
            print(f"Error saving config: {e}")
    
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
        # Import validator
        from config.config_validator import validate_vol_config, ConfigValidationError
        from pathlib import Path

        # Fallback defaults if JSON file doesn't exist
        fallback_defaults = {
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

        if not os.path.exists(self.config_file):
            print(f"No config file found at {self.config_file}, using fallback defaults")
            self.column_increments = dict(fallback_defaults)
            self.bulk_increment_values = dict(fallback_defaults)
            # Save defaults to create the file
            self.save_increments()
            return

        try:
            # Validate and load config (validate_vol_config returns the loaded data)
            config = validate_vol_config(Path(self.config_file))

            individual = config.get('individual_increments', fallback_defaults)
            bulk = config.get('bulk_increments', fallback_defaults)

            self.column_increments = dict(individual)
            self.bulk_increment_values = dict(bulk)

            print(f"✅ Loaded and validated increments from {self.config_file}")
        except ConfigValidationError as e:
            print(f"❌ Config validation failed: {e}")
            print(f"   Using fallback defaults")
            self.column_increments = dict(fallback_defaults)
            self.bulk_increment_values = dict(fallback_defaults)
        except Exception as e:
            print(f"❌ Error loading config: {e}")
            print(f"   Using fallback defaults")
            self.column_increments = dict(fallback_defaults)
            self.bulk_increment_values = dict(fallback_defaults)
