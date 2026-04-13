"""
Vol Increment Configuration — Pure I/O helpers for increment persistence.

Loads and saves per-column increment values (individual and bulk) to a JSON
config file.  No Qt dependency; works standalone.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

_logger = logging.getLogger(__name__)

# Directory that holds all config JSON files
CONFIG_DIR: str = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config"
)

# Sensible fallback defaults when no JSON file exists yet
DEFAULT_INCREMENTS: dict[str, float] = {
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


def config_file_path(param_type: str) -> str:
    """Return the absolute path of the vol-config JSON for *param_type*.

    Args:
        param_type: e.g. ``"fitted"`` or ``"fair"``.

    Returns:
        Full path such as ``<project>/config/vol_config_fitted.json``.
    """
    return os.path.join(CONFIG_DIR, f"vol_config_{param_type}.json")


def save_increments(
    config_file: str,
    column_increments: dict[str, float],
    bulk_increment_values: dict[str, float],
) -> None:
    """Persist increment values to *config_file* as JSON.

    Args:
        config_file: Absolute path to the JSON file.
        column_increments: Per-column individual increment values.
        bulk_increment_values: Per-column bulk increment values.
    """
    config: dict[str, Any] = {
        "individual_increments": column_increments,
        "bulk_increments": bulk_increment_values,
    }

    try:
        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)
        _logger.debug("Saved increments to %s", config_file)
    except Exception as e:
        _logger.error("Error saving config: %s", e)


def load_increments(
    config_file: str,
) -> tuple[dict[str, float], dict[str, float]]:
    """Load increment values from *config_file* with validation.

    The JSON file is the single source of truth.  When it does not exist (or
    fails validation) sensible fallback defaults are returned and a fresh
    config file is written.

    Args:
        config_file: Absolute path to the JSON file.

    Returns:
        A ``(column_increments, bulk_increment_values)`` tuple.
    """
    from config.config_validator import validate_vol_config, ConfigValidationError

    if not os.path.exists(config_file):
        _logger.info(
            "No config file found at %s, using fallback defaults", config_file
        )
        column_increments = dict(DEFAULT_INCREMENTS)
        bulk_increment_values = dict(DEFAULT_INCREMENTS)
        save_increments(config_file, column_increments, bulk_increment_values)
        return column_increments, bulk_increment_values

    try:
        config = validate_vol_config(Path(config_file))

        individual = config.get("individual_increments", DEFAULT_INCREMENTS)
        bulk = config.get("bulk_increments", DEFAULT_INCREMENTS)

        column_increments = dict(individual)
        bulk_increment_values = dict(bulk)

        _logger.info("Loaded and validated increments from %s", config_file)
        return column_increments, bulk_increment_values

    except ConfigValidationError as e:
        _logger.error("Config validation failed: %s", e)
    except Exception as e:
        _logger.error("Error loading config: %s", e)

    return dict(DEFAULT_INCREMENTS), dict(DEFAULT_INCREMENTS)
