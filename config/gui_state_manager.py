"""
GUI State Manager for window geometry and settings persistence.

Manages saving/loading window state (geometry, visibility, settings)
separately from the main gui_config.json. Falls back to defaults
when no saved state exists.
"""

import json
import os
from typing import Any, Optional


class GUIStateManager:
    """Manages window state persistence with defaults fallback."""

    def __init__(self, state_file: str, defaults_file: str):
        self._state_file = state_file
        self._defaults_file = defaults_file
        self._defaults: dict = {}
        self._state: dict = {}
        self._load()

    def _load(self) -> None:
        # Load defaults first
        if os.path.exists(self._defaults_file):
            self._defaults = self._read_json(self._defaults_file)

        # Load saved state, fall back to defaults
        if os.path.exists(self._state_file):
            saved = self._read_json(self._state_file)
            if saved:
                self._state = saved
                # Merge any defaults-only windows into state
                if self._defaults:
                    for name, default_entry in self._defaults.get("windows", {}).items():
                        if name not in self._state.get("windows", {}):
                            if "windows" not in self._state:
                                self._state["windows"] = {}
                            self._state["windows"][name] = default_entry
                return

        # No valid saved state — use defaults
        if self._defaults:
            self._state = {
                "version": self._defaults.get("version", 1),
                "windows": dict(self._defaults.get("windows", {})),
                "main_window": dict(self._defaults.get("main_window", {})),
            }
        else:
            self._state = {"version": 1, "windows": {}, "main_window": {}}

    def _read_json(self, path: str) -> dict:
        try:
            with open(path, "r") as f:
                content = f.read().strip()
                if not content:
                    return {}
                data = json.loads(content)
                return data if isinstance(data, dict) else {}
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {}

    def get_window_state(self, window_name: str) -> Optional[dict]:
        return self._state.get("windows", {}).get(window_name)

    def set_window_state(self, window_name: str, state: dict) -> None:
        if "windows" not in self._state:
            self._state["windows"] = {}
        self._state["windows"][window_name] = state

    def get_main_window_state(self) -> Optional[dict]:
        return self._state.get("main_window") or None

    def set_main_window_state(self, state: dict) -> None:
        self._state["main_window"] = state

    def save(self) -> None:
        os.makedirs(os.path.dirname(self._state_file), exist_ok=True)
        tmp = self._state_file + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self._state, f, indent=2)
            f.write("\n")
        os.replace(tmp, self._state_file)
