"""
GUIStateManager: Manages loading, saving, and merging GUI window state.

Persists window geometry (and later, per-window settings) to a JSON file
so the GUI can restore the exact layout on next launch.

Fallback chain: gui_state.json -> defaults/window_defaults.json -> empty state
"""

import json
import os

_CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(_CONFIG_DIR, "gui_state.json")
DEFAULTS_FILE = os.path.join(_CONFIG_DIR, "defaults", "window_defaults.json")


class GUIStateManager:
    def __init__(self, state_file=None, defaults_file=None):
        self._state_file = state_file or STATE_FILE
        self._defaults_file = defaults_file or DEFAULTS_FILE
        self._defaults = self._load_defaults()
        self._state = self._load()

    def _load_defaults(self) -> dict:
        """Load factory defaults from window_defaults.json."""
        try:
            with open(self._defaults_file, "r") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            pass
        return {"version": 1, "windows": {}, "main_window": {}}

    def _load(self) -> dict:
        """Load gui_state.json. Falls back to defaults if missing/corrupt."""
        try:
            with open(self._state_file, "r") as f:
                data = json.load(f)
                if isinstance(data, dict) and "windows" in data:
                    return data
        except FileNotFoundError:
            pass
        except (json.JSONDecodeError, OSError) as e:
            print(f"Warning: corrupt gui_state.json, using defaults: {e}")
        return {
            "version": self._defaults.get("version", 1),
            "windows": dict(self._defaults.get("windows", {})),
            "main_window": dict(self._defaults.get("main_window", {})),
        }

    def save(self):
        """Write current state to gui_state.json."""
        os.makedirs(os.path.dirname(self._state_file), exist_ok=True)
        with open(self._state_file, "w") as f:
            json.dump(self._state, f, indent=2)

    def get_window_state(self, window_name: str) -> dict | None:
        """Get saved state for a window by registry name.

        Falls back to defaults if the window is not in the saved state.
        Returns None if the window is not found anywhere.
        """
        state = self._state.get("windows", {}).get(window_name)
        if state is not None:
            return state
        return self._defaults.get("windows", {}).get(window_name)

    def set_window_state(self, window_name: str, state: dict):
        """Update state for a window in memory. Call save() to persist."""
        if "windows" not in self._state:
            self._state["windows"] = {}
        self._state["windows"][window_name] = state

    def get_main_window_state(self) -> dict | None:
        """Get saved state for the main window."""
        state = self._state.get("main_window")
        if state:
            return state
        return self._defaults.get("main_window")

    def set_main_window_state(self, state: dict):
        """Update main window state in memory."""
        self._state["main_window"] = state
