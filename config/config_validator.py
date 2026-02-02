"""
Configuration Validation Utilities

Provides JSON schema validation for configuration files to ensure
they match expected structure and prevent runtime errors.
"""

import json
from pathlib import Path
from typing import Dict, Any, List


# JSON Schema for vol config files (vol_config_fitted.json, vol_config_fair.json)
VOL_CONFIG_SCHEMA = {
    "type": "object",
    "required": ["individual_increments", "bulk_increments"],
    "properties": {
        "individual_increments": {
            "type": "object",
            "description": "Individual increment values for each parameter column",
            "patternProperties": {
                ".*": {"type": "number", "minimum": 0}
            },
            "additionalProperties": False
        },
        "bulk_increments": {
            "type": "object",
            "description": "Bulk increment values for batch adjustments",
            "patternProperties": {
                ".*": {"type": "number", "minimum": 0}
            },
            "additionalProperties": False
        }
    },
    "additionalProperties": False
}

# Expected column names for vol params increments
EXPECTED_VOL_PARAM_COLUMNS = {
    "Vol Ref", "Slope", "PC", "CC", "DCO", "UCO",
    "DSm", "USm", "VCR", "SCR", "SSR"
}


class ConfigValidationError(Exception):
    """Raised when config validation fails."""
    pass


def validate_json_schema(data: Dict[str, Any], schema: Dict[str, Any], config_name: str = "config") -> None:
    """
    Validate JSON data against a schema (simple implementation without jsonschema library).

    Args:
        data: The JSON data to validate
        schema: The schema to validate against
        config_name: Name of the config file (for error messages)

    Raises:
        ConfigValidationError: If validation fails
    """
    # Check required fields
    if "required" in schema:
        for field in schema["required"]:
            if field not in data:
                raise ConfigValidationError(
                    f"{config_name}: Missing required field '{field}'"
                )

    # Check properties
    if "properties" in schema:
        for key, value in data.items():
            if key not in schema["properties"]:
                if not schema.get("additionalProperties", True):
                    raise ConfigValidationError(
                        f"{config_name}: Unexpected field '{key}'"
                    )
                continue

            prop_schema = schema["properties"][key]

            # Check type
            if "type" in prop_schema:
                expected_type = prop_schema["type"]
                if expected_type == "object" and not isinstance(value, dict):
                    raise ConfigValidationError(
                        f"{config_name}: Field '{key}' should be an object, got {type(value).__name__}"
                    )
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    raise ConfigValidationError(
                        f"{config_name}: Field '{key}' should be a number, got {type(value).__name__}"
                    )

            # Validate nested objects
            if isinstance(value, dict) and "patternProperties" in prop_schema:
                for nested_key, nested_value in value.items():
                    pattern_schema = list(prop_schema["patternProperties"].values())[0]

                    # Check nested type
                    if "type" in pattern_schema:
                        expected_type = pattern_schema["type"]
                        if expected_type == "number" and not isinstance(nested_value, (int, float)):
                            raise ConfigValidationError(
                                f"{config_name}: Field '{key}.{nested_key}' should be a number, got {type(nested_value).__name__}"
                            )

                    # Check minimum value
                    if "minimum" in pattern_schema:
                        if nested_value < pattern_schema["minimum"]:
                            raise ConfigValidationError(
                                f"{config_name}: Field '{key}.{nested_key}' value {nested_value} is below minimum {pattern_schema['minimum']}"
                            )


def validate_vol_config(config_path: Path) -> Dict[str, Any]:
    """
    Load and validate a vol config JSON file.

    Args:
        config_path: Path to the config file

    Returns:
        The validated config data

    Raises:
        ConfigValidationError: If validation fails
        FileNotFoundError: If config file doesn't exist
    """
    config_name = config_path.name

    # Load JSON
    try:
        with open(config_path, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ConfigValidationError(f"{config_name}: Invalid JSON - {e}")
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {config_path}")

    # Validate against schema
    validate_json_schema(data, VOL_CONFIG_SCHEMA, config_name)

    # Additional validation: check for expected column names
    individual = set(data.get("individual_increments", {}).keys())
    bulk = set(data.get("bulk_increments", {}).keys())

    # Check that both have the same keys
    if individual != bulk:
        missing_in_bulk = individual - bulk
        missing_in_individual = bulk - individual
        errors = []
        if missing_in_bulk:
            errors.append(f"Missing in bulk_increments: {missing_in_bulk}")
        if missing_in_individual:
            errors.append(f"Missing in individual_increments: {missing_in_individual}")
        raise ConfigValidationError(
            f"{config_name}: Mismatched keys between individual_increments and bulk_increments. {' '.join(errors)}"
        )

    # Warn about unexpected column names (non-fatal)
    unexpected = individual - EXPECTED_VOL_PARAM_COLUMNS
    missing = EXPECTED_VOL_PARAM_COLUMNS - individual

    if unexpected:
        print(f"Warning: {config_name} contains unexpected columns: {unexpected}")

    if missing:
        print(f"Warning: {config_name} is missing expected columns: {missing}")

    return data


def validate_all_configs(config_dir: Path) -> Dict[str, Dict[str, Any]]:
    """
    Validate all vol config files in the config directory.

    Args:
        config_dir: Path to the config directory

    Returns:
        Dictionary mapping config names to validated data

    Raises:
        ConfigValidationError: If any validation fails
    """
    results = {}

    # Find all vol_config_*.json files
    vol_configs = list(config_dir.glob("vol_config_*.json"))

    if not vol_configs:
        print(f"Warning: No vol config files found in {config_dir}")
        return results

    for config_file in vol_configs:
        try:
            print(f"Validating {config_file.name}...")
            data = validate_vol_config(config_file)
            results[config_file.stem] = data
            print(f"  ✅ {config_file.name} is valid")
        except ConfigValidationError as e:
            print(f"  ❌ {config_file.name} validation failed: {e}")
            raise

    return results


if __name__ == "__main__":
    """Run validation on all config files when executed directly."""
    import sys
    from pathlib import Path

    # Get config directory
    script_dir = Path(__file__).parent
    config_dir = script_dir

    print("=" * 60)
    print("Configuration Validation")
    print("=" * 60)

    try:
        results = validate_all_configs(config_dir)
        print(f"\n✅ All {len(results)} config file(s) validated successfully!")
        sys.exit(0)
    except ConfigValidationError as e:
        print(f"\n❌ Validation failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
