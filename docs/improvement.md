# GUI Improvement Plan

## Table of Contents

1. [Completed Work](#1-completed-work)
2. [Window Management & Tabbed Containers](#2-window-management--tabbed-containers)
3. [State Persistence (`gui_state.json`)](#3-state-persistence-gui_statejson)
4. [Performance Optimizations](#4-performance-optimizations)
5. [Visual & Theme Improvements](#5-visual--theme-improvements)
6. [Config Architecture Restructure](#6-config-architecture-restructure)
7. [Remaining UI Fixes](#7-remaining-ui-fixes)
8. [Implementation Phases](#8-implementation-phases)

---

## 1. Completed Work

### 1.1 Execution Control Window (Dead Man's Switch)

- **Merged quoter control + dead man's switch** into a single horizontal grid row (`ExecutionWindow`) using `CopyableTableWidget` with columns: `Quoter | DMS | Status | Countdown | Reset`.
- Quoter is a checkbox with green/red background color.
- Dead man's switch only activates when quoter is ON.
- Pauses countdown when app loses focus.
- Fires safety timeout: disables quoter, emits `cancel_quotes_requested`, shows warning dialog.
- Activity detection via global `ActivityEventFilter` (mouse, keyboard, scroll events).
- All events logged to `LogWindow`.
- Config: `config/dead_mans_switch_config.py`, `config/execution_window_config.py`.

### 1.2 Main Window Manager

- `MultiWindowGUI(QMainWindow)` acts as a compact control hub with a **View menu**.
- Each window has a **checkable QAction** in the View menu to show/hide.
- **Safety-critical windows** (Execution Control): closing disables the quoter and logs a warning.
- All window open/close events are logged to the Execution Log.
- Closing the main window disables the quoter and exits the app.
- Window close events are intercepted via `eventFilter` — windows hide instead of being destroyed.

### 1.3 Refactored Windows to BaseTableWindow

- `LogWindow`, `TradeWindow`, and `ExecutionWindow` now inherit from `BaseTableWindow`.
- Consistent font sizes (8pt) across all table windows.

---

## 2. Window Management & Tabbed Containers

### 2.1 Goal

Allow users to **freely combine any windows into tabbed groups** to reduce screen clutter. No predefined groupings — fully user-driven.

### 2.2 `TabbedContainer` Widget

**New file:** `widgets/tabbed_container.py`

```python
class TabbedContainer(QWidget):
    """
    A floating window that holds 1+ sub-windows as tabs.
    
    Behavior:
    - Single tab: tab bar hidden, looks like a normal window.
    - Multiple tabs: tab bar visible, tabs are closable and reorderable.
    - Closing a tab detaches the window back to standalone.
    - Closing the last tab destroys the container.
    """
```

**Key features:**
- `add_window(name, widget)` — adds a window as a new tab.
- `detach_tab(index)` — removes a tab, re-wraps it as a standalone window.
- `QTabWidget` with `setTabsClosable(True)`, `setMovable(True)`.
- Tab close button triggers detach (not destroy).
- Safety-critical windows: detaching triggers the same safety logic as closing.

### 2.3 User Interactions

| Action | How |
|--------|-----|
| **Merge windows** | View menu → "Merge Windows..." submenu. Select 2+ windows to combine. |
| **Detach a tab** | Click the X on a tab, or right-click tab → "Detach to standalone" |
| **Reorder tabs** | Drag tabs within the tab bar |
| **Show/hide** | Same View menu checkable actions as today |

### 2.4 View Menu Structure

```
View
├── ☑ Option Trading
├── ☑ Base Price
├── ☑ Risk
├── ☑ Parameters
├── ☑ Vol Plotting
├── ☑ Fitted Vol Params
├── ☑ Fair Vol Params
├── ☑ Own Trades
├── ☑ Market Trades
├── ☑ Execution Control (Safety)
├── ☑ Execution Log
├── ─────────────────
├── Merge Windows...       → opens dialog to select windows to group
└── Detach All Tabs        → breaks all tab groups into standalone windows
```

---

## 3. State Persistence (`gui_state.json`)

### 3.1 Goal

Save all user-customized GUI state to a JSON file so the GUI can restore the exact layout, settings, and tab arrangement on next launch.

### 3.2 Architecture

```
config/
  defaults/
    window_defaults.json     ← ships with code (factory default positions, settings)
  gui_state.json             ← user's runtime state (auto-saved, gitignored)
  gui_state_manager.py       ← load/save/merge logic
```

**Load priority:** `gui_state.json` → `defaults/window_defaults.json` → hardcoded Python defaults.

### 3.3 `gui_state.json` Schema

```json
{
  "version": 1,
  "windows": {
    "Option Trading": {
      "geometry": {"x": 100, "y": 100, "width": 1320, "height": 650},
      "visible": true,
      "container_id": null,
      "settings": {
        "price_mode": "USD",
        "quantity_mode": "Coin",
        "delta_min": 0.05,
        "delta_max": 0.95,
        "selected_expiries": ["20260327"],
        "column_preset": "F1",
        "hidden_columns": [3, 7, 12]
      }
    },
    "Execution Control": {
      "geometry": {"x": 1478, "y": 288, "width": 397, "height": 92},
      "visible": true,
      "container_id": "container_1",
      "settings": {
        "dms_enabled": true,
        "timeout_seconds": 300
      }
    },
    "Execution Log": {
      "geometry": {"x": 910, "y": 745, "width": 460, "height": 250},
      "visible": true,
      "container_id": "container_1",
      "settings": {}
    },
    "Fitted Vol Params": {
      "geometry": {"x": 0, "y": 1000, "width": 900, "height": 600},
      "visible": true,
      "container_id": "container_2",
      "settings": {
        "individual_increments": {"Vol Ref": 0.0005, "Slope": 0.0005},
        "bulk_increments": {"Vol Ref": 0.0005, "Slope": 0.0005}
      }
    }
  },
  "containers": {
    "container_1": {
      "geometry": {"x": 1478, "y": 288, "width": 500, "height": 350},
      "active_tab": 0,
      "tabs": ["Execution Control", "Execution Log"]
    },
    "container_2": {
      "geometry": {"x": 0, "y": 0, "width": 900, "height": 600},
      "active_tab": 1,
      "tabs": ["Vol Plotting", "Fitted Vol Params", "Fair Vol Params"]
    }
  },
  "main_window": {
    "geometry": {"x": 50, "y": 50, "width": 320, "height": 120}
  },
  "theme": "dark"
}
```

### 3.4 `GUIStateManager` Class

**New file:** `config/gui_state_manager.py`

```python
class GUIStateManager:
    """Manages loading, saving, and merging GUI state."""
    
    def __init__(self, state_file="config/gui_state.json", 
                       defaults_file="config/defaults/window_defaults.json"):
        ...
    
    def load(self) -> dict:
        """Load state with fallback chain: state_file → defaults_file → hardcoded."""
        ...
    
    def save(self, state: dict):
        """Save state to gui_state.json."""
        ...
    
    def get_window_state(self, window_name: str) -> dict:
        """Get state for a specific window."""
        ...
    
    def set_window_state(self, window_name: str, state: dict):
        """Update state for a specific window."""
        ...
```

### 3.5 `BaseTableWindow` Save/Restore Interface

```python
class BaseTableWindow(QWidget, ABC):
    def save_state(self) -> dict:
        """Return serializable state dict. Override to add window-specific settings."""
        geo = self.geometry()
        return {
            "geometry": {"x": geo.x(), "y": geo.y(), 
                         "width": geo.width(), "height": geo.height()},
            "visible": self.isVisible(),
            "settings": self._save_settings()
        }
    
    def restore_state(self, state: dict):
        """Restore from saved state dict. Override for window-specific settings."""
        if "geometry" in state:
            g = state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])
        if "settings" in state:
            self._restore_settings(state["settings"])
    
    def _save_settings(self) -> dict:
        """Override in subclasses to save custom settings."""
        return {}
    
    def _restore_settings(self, settings: dict):
        """Override in subclasses to restore custom settings."""
        pass
```

### 3.6 Save Triggers

| Trigger | Debounce | What's Saved |
|---------|----------|-------------|
| Window moved/resized | 500ms | Geometry only |
| Settings changed (delta, price mode, etc.) | Immediate | Window settings |
| Tab merged/detached | Immediate | Container layout |
| App close | Immediate | Full state |

---

## 4. Performance Optimizations

### 4.1 Batch Table Updates with `setUpdatesEnabled(False)`

**Problem:** `OptionTradingWindow._render()` calls `setItem()` hundreds of times per cycle. Each call triggers a Qt repaint event.

**Fix:** Wrap the entire render loop:
```python
def _render(self, force=False):
    self.table_widget.setUpdatesEnabled(False)
    try:
        # ... existing render logic ...
    finally:
        self.table_widget.setUpdatesEnabled(True)
```

**Impact:** 5-10x faster renders. Eliminates visible flicker.

**Apply to:** `OptionTradingWindow._render()`, `RiskWindow._refresh_table()`, `BasePriceWindow.update_base_price()`.

### 4.2 Reuse `QTableWidgetItem` Instead of Recreating

**Problem:** `_render()` creates new `QTableWidgetItem` objects every update. Allocation + GC overhead.

**Fix:** Check if an item already exists at `(row, col)`. If yes, update its text and background. If no, create new.
```python
item = self.table_widget.item(row_idx, col_idx)
if item is None:
    item = self.table_widget.create_styled_item(value, field_type)
    self.table_widget.setItem(row_idx, col_idx, item)
else:
    item.setText(self.table_widget.format_cell_value(value, field_type))
    if color:
        item.setBackground(color)
```

**Impact:** Reduces memory churn and GC pauses during rapid market data updates.

### 4.3 Rolling Row Eviction for Trade/Log Windows

**Problem:** `TradeWindow` and `LogWindow` call `insertRow()` indefinitely. Over hours of trading, row count grows unbounded → scroll lag, memory bloat.

**Fix:** Add configurable max rows with FIFO eviction:
```python
MAX_LOG_ROWS = 5000
MAX_TRADE_ROWS = 10000

def append_log(self, message: str):
    # ... insert row ...
    while self.table_widget.rowCount() > MAX_LOG_ROWS:
        self.table_widget.removeRow(0)  # Remove oldest
```

**Config:** Add `max_rows` to `dead_mans_switch_config.py` or a new `gui_limits_config.py`.

### 4.4 Skip Redundant Redraws

**Problem:** `RiskWindow.update_risk()` always calls `_refresh_table()` even if data hasn't changed.

**Fix:** Hash the incoming data and skip redraw if identical:
```python
def update_risk(self, risk_update):
    data_hash = hash(risk_update.raw_bytes)
    if data_hash == self._last_data_hash:
        return
    self._last_data_hash = data_hash
    # ... process and render ...
```

---

## 5. Visual & Theme Improvements

### 5.1 Dark Theme Stylesheet

Apply a professional dark theme at the `QApplication` level. Trading GUIs universally use dark themes for reduced eye strain during long sessions.

**New file:** `config/theme.py`

```python
DARK_THEME = """
QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: "Consolas", "Courier New", monospace;
}
QTableWidget {
    background-color: #181825;
    gridline-color: #313244;
    alternate-background-color: #1e1e2e;
}
QHeaderView::section {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    padding: 2px;
}
QMenuBar { background-color: #181825; color: #cdd6f4; }
QMenuBar::item:selected { background-color: #45475a; }
QPushButton { background-color: #313244; color: #cdd6f4; border: 1px solid #45475a; padding: 4px 8px; }
QPushButton:hover { background-color: #45475a; }
QCheckBox { color: #cdd6f4; }
"""
```

**Usage in `gui.py`:**
```python
app = QApplication(sys.argv)
app.setStyleSheet(DARK_THEME)
```

### 5.2 Alternating Row Colors

Enable `setAlternatingRowColors(True)` on all data tables (Base Price, Risk, Parameters). Currently only `TradeWindow` has this.

### 5.3 Live Status Bar in Main Window

Replace the static "Window Manager" labels with live indicators:

```
[● Connected]  [Quoter: ON ■]  [DMS: 245s]
```

- TCP connection status (green dot / red dot)
- Quoter state (green/red background)
- Dead man's switch countdown

---

## 6. Config Architecture Restructure

### 6.1 Current Problem

Config files are scattered and inconsistent:
- `window_layout_config.py` — hardcoded positions (Python dict)
- `vol_config_fitted.json` — vol increments (JSON)
- `dead_mans_switch_config.py` — DMS defaults (Python constants)
- `execution_window_config.py` — colors and columns (Python)
- Each window has its own config file with different patterns

### 6.2 Proposed Structure

```
config/
  defaults/
    window_defaults.json      ← factory default positions & settings for all windows
  gui_state.json              ← user runtime state (auto-saved, gitignored)
  gui_state_manager.py        ← load/save/merge logic
  theme.py                    ← dark/light theme stylesheets
  
  column_config.py            ← ColumnConfig dataclass (shared)
  field_types.py              ← (moved from widgets/) ValueType, FontStyle enums
  
  windows/                    ← per-window column/field configs (static, code-level)
    option_window_config.py
    base_price_config.py
    risk_window_config.py
    parameter_window_config.py
    vol_params_config.py
    execution_window_config.py
```

**Principle:** 
- **Static config** (column definitions, field types, calculated fields) stays in Python files under `config/windows/`.
- **Dynamic state** (geometry, visibility, user settings) goes to `gui_state.json`.
- **Factory defaults** for dynamic state go to `defaults/window_defaults.json`.

### 6.3 Centralized Theme Colors

**New file:** `config/theme.py`

All hardcoded colors moved here:
```python
# Colors used across windows
COLORS = {
    "atm_row": QColor(210, 180, 140),
    "pending": QColor(255, 255, 150),
    "quoter_on": "#90EE90",
    "quoter_off": "#FFB6C1",
    "trade_buy": QColor(144, 238, 144),
    "trade_sell": QColor(255, 182, 193),
    "mode_dime": QColor(255, 200, 150),
    "mode_join": QColor(200, 220, 255),
    "mode_base": QColor(240, 240, 240),
    "separator": QColor(60, 60, 60),
}
```

---

## 7. Remaining UI Fixes

These items from the previous improvement list are still pending:

1. ~~Quoter checkbox with green/red coloring~~ — **DONE** (moved to ExecutionWindow)
2. **Parameter window: multi-cell select + Enter to update** — remove individual Update buttons, allow selecting cells and pressing Enter to commit all at once.
3. **Risk window: `pos_mult` and `pos_pow` columns not updating** — debug and fix the value update path.
4. **Remove obsolete buttons** ("Update Vol Retreats", "Update Width Params", retreat multiplier buttons) once #2 is complete.

---

## 8. Implementation Phases

| Phase | Scope | Files Changed | Effort |
|-------|-------|---------------|--------|
| **Phase 1** | `GUIStateManager` + `save_state()`/`restore_state()` on `BaseTableWindow` | `config/gui_state_manager.py`, `config/defaults/window_defaults.json`, `widgets/base_table_window.py` | 1 session |
| **Phase 2** | `TabbedContainer` widget + View menu merge/detach + `gui.py` integration | `widgets/tabbed_container.py`, `gui.py` | 1 session |
| **Phase 3** | Wire state persistence into all windows (implement `_save_settings()`/`_restore_settings()` per window) | All `windows/*.py` files | 1 session |
| **Phase 4** | Performance: `setUpdatesEnabled`, item reuse, rolling eviction, skip redundant redraws | `windows/option_window.py`, `windows/risk_window.py`, `windows/base_price_window.py`, `windows/log_window.py`, `windows/trade_window.py` | 1 session |
| **Phase 5** | Dark theme + centralized colors + live status bar | `config/theme.py`, `gui.py`, various windows | 0.5 session |
| **Phase 6** | Config restructure (move configs to `config/windows/`, create `defaults/`) | `config/` directory restructure | 0.5 session |
| **Phase 7** | Remaining UI fixes (#2, #3, #4 from Section 7) | `windows/parameter_window.py`, `windows/risk_window.py` | 1 session |