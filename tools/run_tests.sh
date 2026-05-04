#!/usr/bin/env bash
set -e
REPO="$(git rev-parse --show-toplevel)"
cd "$REPO"
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest \
    test/test_imports_and_compile.py \
    test/test_column_config_migration.py \
    test/test_parameter_param_names.py \
    test/test_signal_emissions.py \
    test/test_vol_params_update.py \
    test/test_instrument_symbol_registry.py \
    -q 2>&1
