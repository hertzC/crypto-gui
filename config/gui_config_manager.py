"""
Unified GUI Config Manager

Single source of truth for all GUI configuration: window positions, column
widths, fonts, colors, decimals, tooltips, and per-window runtime state.

Files:
    config/gui_config.json          — live config (gitignored, per-trader)
    config/defaults/gui_config_default.json — team template (git-tracked)

First launch: if gui_config.json doesn't exist, seeds from the default
template. If legacy files (visual_config.json, gui_state.json) exist,
migrates them automatically.

Usage:
    from config.gui_config_manager import get_font, get_color, get_window_position
"""

import json
import os
import shutil
from dataclasses import replace
from typing import Any, Optional

_CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
_CONFIG_FILE = os.path.join(_CONFIG_DIR, "gui_config.json")
_DEFAULTS_FILE = os.path.join(_CONFIG_DIR, "defaults", "gui_config_default.json")
_LEGACY_VISUAL = os.path.join(_CONFIG_DIR, "visual_config.json")
_LEGACY_STATE = os.path.join(_CONFIG_DIR, "gui_state.json")

# Layout keys used by window files → registry names used in gui_config.json
LAYOUT_KEY_TO_REGISTRY_NAME: dict[str, str] = {
    "base_price": "Base Price",
    "option_trading": "Option Trading",
    "execution": "Execution Control",
    "executor_request": "Executor Requests",
    "twap_executor": "TWAP Executor",
    "log": "Execution Log",
    "risk": "Risk",
    "parameter": "Retreat Parameters",
    "width_parameter": "Width Parameters",
    "vol_plotting": "Vol Plotting",
    "fitted_vol_params": "Fitted Vol Params",
    "fair_vol_params": "Fair Vol Params",
    "market_trade": "Market Trades",
    "own_trade": "Own Trades",
}

_REGISTRY_NAME_TO_LAYOUT_KEY: dict[str, str] = {v: k for k, v in LAYOUT_KEY_TO_REGISTRY_NAME.items()}

_DEFAULT_GEOMETRY: dict[str, dict] = {
    "base_price": {"x": 5, "y": 10, "width": 730, "height": 650},
    "option_trading": {"x": 148, "y": 56, "width": 1320, "height": 650},
    "execution": {"x": 1478, "y": 288, "width": 397, "height": 92},
    "executor_request": {"x": 838, "y": 620, "width": 608, "height": 173},
    "twap_executor": {"x": 1460, "y": 384, "width": 455, "height": 410},
    "log": {"x": 915, "y": 995, "width": 498, "height": 200},
    "risk": {"x": 1468, "y": 56, "width": 407, "height": 198},
    "parameter": {"x": 1415, "y": 695, "width": 500, "height": 250},
    "width_parameter": {"x": 1415, "y": 950, "width": 500, "height": 200},
    "vol_plotting": {"x": 0, "y": 0, "width": 800, "height": 600},
    "fitted_vol_params": {"x": 0, "y": 1025, "width": 850, "height": 170},
    "fair_vol_params": {"x": 0, "y": 840, "width": 850, "height": 150},
    "market_trade": {"x": 1243, "y": 408, "width": 672, "height": 199},
    "own_trade": {"x": 838, "y": 787, "width": 608, "height": 173},
}


class GUIConfigManager:
    """Single manager for all GUI configuration."""

    def __init__(self, config_file: str = _CONFIG_FILE, defaults_file: str = _DEFAULTS_FILE):
        self._config_file = config_file
        self._defaults_file = defaults_file
        self._data: dict = {}
        self._load()

    # ─── Load / Save / Reload ─────────────────────────────────────

    def _load(self) -> None:
        if os.path.exists(self._config_file):
            self._data = self._read_json(self._config_file)
        elif os.path.exists(_LEGACY_VISUAL) or os.path.exists(_LEGACY_STATE):
            self._migrate_legacy()
        else:
            self._seed_from_defaults()

    def _read_json(self, path: str) -> dict:
        try:
            with open(path, "r") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {}

    def _seed_from_defaults(self) -> None:
        if os.path.exists(self._defaults_file):
            shutil.copy2(self._defaults_file, self._config_file)
            self._data = self._read_json(self._config_file)
        else:
            self._data = {"version": 2, "fonts": {}, "colors": {}, "columns": {}, "windows": {}, "main_window": {}}
            self.save()

    def _migrate_legacy(self) -> None:
        """Merge legacy visual_config.json + gui_state.json into unified format."""
        visual = self._read_json(_LEGACY_VISUAL) if os.path.exists(_LEGACY_VISUAL) else {}
        state = self._read_json(_LEGACY_STATE) if os.path.exists(_LEGACY_STATE) else {}

        self._data = {
            "version": 2,
            "fonts": visual.get("fonts", {}),
            "colors": visual.get("colors", {}),
            "columns": visual.get("columns", {}),
            "windows": {},
            "main_window": state.get("main_window", {}),
        }

        # Merge window data: geometry from gui_state (more recent), with visual_config layouts as fallback
        visual_layouts = visual.get("window_layouts", {})
        state_windows = state.get("windows", {})

        for registry_name in set(list(state_windows.keys()) + [LAYOUT_KEY_TO_REGISTRY_NAME.get(k, k) for k in visual_layouts]):
            window_entry: dict[str, Any] = {}
            layout_key = _REGISTRY_NAME_TO_LAYOUT_KEY.get(registry_name, "")

            # Geometry: prefer gui_state, fallback to visual_config layouts
            if registry_name in state_windows and "geometry" in state_windows[registry_name]:
                window_entry["geometry"] = state_windows[registry_name]["geometry"]
            elif layout_key in visual_layouts:
                window_entry["geometry"] = visual_layouts[layout_key]

            # Visibility, settings, column_widths from gui_state
            if registry_name in state_windows:
                sw = state_windows[registry_name]
                if "visible" in sw:
                    window_entry["visible"] = sw["visible"]
                if "settings" in sw:
                    window_entry["settings"] = sw["settings"]
                if "column_widths" in sw:
                    window_entry["column_widths"] = sw["column_widths"]

            if window_entry:
                self._data["windows"][registry_name] = window_entry

        self.save()

        # Rename legacy files
        for legacy in (_LEGACY_VISUAL, _LEGACY_STATE):
            if os.path.exists(legacy):
                os.rename(legacy, legacy + ".bak")
        print(f"Migrated legacy config files → {self._config_file}")

    def save(self) -> None:
        os.makedirs(os.path.dirname(self._config_file), exist_ok=True)
        tmp = self._config_file + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self._data, f, indent=2)
            f.write("\n")
        os.replace(tmp, self._config_file)

    def reload(self) -> None:
        self._data = self._read_json(self._config_file)

    def reset_to_defaults(self) -> None:
        self._seed_from_defaults()

    def preview_defaults(self) -> None:
        """Load defaults into memory without writing to disk.
        Use reload() to revert back to the saved gui_config.json."""
        if os.path.exists(self._defaults_file):
            self._data = self._read_json(self._defaults_file)
        else:
            self._data = {"version": 2, "fonts": {}, "colors": {}, "columns": {}, "windows": {}, "main_window": {}}

    @property
    def data(self) -> dict:
        return self._data

    # ─── Fonts ────────────────────────────────────────────────────

    def get_font(self, key: str, default: Any = None) -> Any:
        return self._data.get("fonts", {}).get(key, default)

    # ─── Colors ───────────────────────────────────────────────────

    def get_color(self, section: str, key: str, default: Any = None) -> Any:
        return self._data.get("colors", {}).get(section, {}).get(key, default)

    def get_color_section(self, section: str) -> dict:
        return self._data.get("colors", {}).get(section, {})

    # ─── Columns ──────────────────────────────────────────────────

    def get_column_setting(self, window_key: str, column_name: str, field: str, default: Any = None) -> Any:
        return self._data.get("columns", {}).get(window_key, {}).get(column_name, {}).get(field, default)

    def apply_column_overrides(self, columns: list, window_key: str) -> list:
        overrides = self._data.get("columns", {}).get(window_key, {})
        if not overrides:
            return columns
        result = []
        for col in columns:
            if col.name in overrides:
                col_overrides = overrides[col.name]
                kwargs = {}
                if "width" in col_overrides:
                    kwargs["width"] = col_overrides["width"]
                if "decimals" in col_overrides:
                    kwargs["decimals"] = col_overrides["decimals"]
                if "tooltip" in col_overrides and col_overrides["tooltip"]:
                    kwargs["tooltip"] = col_overrides["tooltip"]
                if kwargs:
                    result.append(replace(col, **kwargs))
                else:
                    result.append(col)
            else:
                result.append(col)
        return result

    # ─── Window State ─────────────────────────────────────────────

    def get_window_state(self, window_name: str) -> Optional[dict]:
        return self._data.get("windows", {}).get(window_name)

    def set_window_state(self, window_name: str, state: dict) -> None:
        if "windows" not in self._data:
            self._data["windows"] = {}
        self._data["windows"][window_name] = state

    def get_main_window_state(self) -> Optional[dict]:
        return self._data.get("main_window")

    def set_main_window_state(self, state: dict) -> None:
        self._data["main_window"] = state

    # ─── Window Position (by layout key) ──────────────────────────

    def get_window_position(self, layout_key: str) -> tuple[int, int, int, int]:
        registry_name = LAYOUT_KEY_TO_REGISTRY_NAME.get(layout_key, layout_key)
        geom = (self._data.get("windows", {}).get(registry_name, {}).get("geometry")
                or _DEFAULT_GEOMETRY.get(layout_key, {"x": 0, "y": 0, "width": 800, "height": 600}))
        return geom["x"], geom["y"], geom["width"], geom["height"]


# ─── Singleton ────────────────────────────────────────────────────

_instance: Optional[GUIConfigManager] = None


def get_manager() -> GUIConfigManager:
    global _instance
    if _instance is None:
        _instance = GUIConfigManager()
    return _instance


# ─── Convenience functions (drop-in replacements for old API) ─────

def get_font(key: str, default: Any = None) -> Any:
    return get_manager().get_font(key, default)

def get_color(section: str, key: str, default: Any = None) -> Any:
    return get_manager().get_color(section, key, default)

def get_color_section(section: str) -> dict:
    return get_manager().get_color_section(section)

def get_column_setting(window_key: str, column_name: str, field: str, default: Any = None) -> Any:
    return get_manager().get_column_setting(window_key, column_name, field, default)

def apply_column_overrides(columns: list, window_key: str) -> list:
    return get_manager().apply_column_overrides(columns, window_key)

def apply_width_overrides(columns: list, window_key: str) -> list:
    return get_manager().apply_column_overrides(columns, window_key)

def get_window_position(layout_key: str) -> tuple[int, int, int, int]:
    return get_manager().get_window_position(layout_key)

def reload() -> None:
    get_manager().reload()

def save() -> None:
    get_manager().save()
