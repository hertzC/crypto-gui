"""
Visual Config Loader

Reads visual_config.json and provides getter functions for fonts, colors,
column settings, and window layouts. Falls back to hardcoded defaults when
the JSON file is missing or a key is absent.

Usage:
    from config.visual_config_loader import get_font, get_color, apply_column_overrides

    size = get_font("size_table_default", 9)
    columns = apply_column_overrides(COLUMN_CONFIG, "base_price")
"""

import json
import os
from dataclasses import replace
from typing import Optional

_CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
_CONFIG_FILE = os.path.join(_CONFIG_DIR, "visual_config.json")

_cache: dict | None = None


def _load() -> dict:
    """Load visual_config.json, returning empty dict on failure."""
    global _cache
    if _cache is not None:
        return _cache
    try:
        with open(_CONFIG_FILE, "r") as f:
            _cache = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        _cache = {}
    return _cache


def reload() -> None:
    """Force re-read of visual_config.json (for hot-reload)."""
    global _cache
    _cache = None
    _load()


def save(data: dict) -> None:
    """Write updated config back to visual_config.json."""
    global _cache
    _cache = data
    with open(_CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


# ─── Fonts ────────────────────────────────────────────────────────

def get_font(key: str, default: any = None) -> any:
    """Get a font setting by key. Returns default if not found."""
    return _load().get("fonts", {}).get(key, default)


# ─── Window Layouts ───────────────────────────────────────────────

def get_window_layout(window_key: str) -> dict | None:
    """Get window layout {x, y, width, height} for a window."""
    return _load().get("window_layouts", {}).get(window_key)


def get_all_window_layouts() -> dict:
    """Get all window layouts."""
    return _load().get("window_layouts", {})


# ─── Colors ───────────────────────────────────────────────────────

def get_color(section: str, key: str, default: any = None) -> any:
    """Get a color value by section and key.

    Args:
        section: Color group ("theme", "columns", "cells", "signals",
                 "text", "status", "spinbox", "plot")
        key: Color name within the group
        default: Fallback if not found

    Returns:
        Hex string or RGBA list depending on the color.
    """
    return _load().get("colors", {}).get(section, {}).get(key, default)


def get_color_section(section: str) -> dict:
    """Get an entire color section."""
    return _load().get("colors", {}).get(section, {})


# ─── Columns (width + decimals + tooltip) ─────────────────────────

def get_column_setting(window_key: str, column_name: str, field: str, default: any = None) -> any:
    """Get a specific column setting (width, decimals, or tooltip)."""
    return _load().get("columns", {}).get(window_key, {}).get(column_name, {}).get(field, default)


def apply_column_overrides(columns: list, window_key: str) -> list:
    """Apply column overrides (width, decimals, tooltip) from visual_config.json.

    For each column, if visual_config.json has settings for (window_key, column.name),
    replace width/decimals/tooltip. Otherwise keep the hardcoded default.

    Returns a new list (ColumnConfig is frozen, so we use dataclasses.replace).
    """
    overrides = _load().get("columns", {}).get(window_key, {})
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


# ─── Backward compat alias ────────────────────────────────────────

def apply_width_overrides(columns: list, window_key: str) -> list:
    """Alias for apply_column_overrides (backward compatibility)."""
    return apply_column_overrides(columns, window_key)
