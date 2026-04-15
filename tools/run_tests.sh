#!/usr/bin/env bash
# Run all known-good test suites. Exit 0 = all pass, exit 1 = any fail.
#
# Called from:
#   .git/hooks/pre-commit          (blocks any git commit on failure)
#   tools/pre_commit_hook.sh       (called by Claude Code PreToolUse hook)
#
# Tests are run individually because test/ has no __init__.py (each file
# sets up its own sys.path). The six pre-existing failures (pytest missing,
# state/ subdirectory import issue) are excluded until fixed.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$REPO/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
    echo "ERROR: $PYTHON not found — cannot run tests" >&2
    exit 1
fi

export QT_QPA_PLATFORM=offscreen

TESTS=(
    "test/test_imports_and_compile.py"
    "test/test_instrument_symbol_registry.py"
    "test/test_parameter_param_names.py"
)

# Phase-0 safety foundations (present on safety branch and forward)
[[ -f "$REPO/test/test_safety_phase0.py" ]] && TESTS+=("test/test_safety_phase0.py")

# Phase-1 safety (direction widget, price-band, notional, session tracker)
[[ -f "$REPO/test/test_safety_phase1.py" ]] && TESTS+=("test/test_safety_phase1.py")

# Phase-2 safety (TCP reconnect backoff, safe send/teardown)
[[ -f "$REPO/test/test_safety_phase2.py" ]] && TESTS+=("test/test_safety_phase2.py")

cd "$REPO"

FAILED=0
for f in "${TESTS[@]}"; do
    output=$("$PYTHON" "$f" 2>&1)
    rc=$?
    if [[ $rc -ne 0 ]]; then
        echo "FAIL: $f" >&2
        echo "$output" >&2
        FAILED=1
    else
        # Show just the summary line (last line: "Ran N tests in Xs — OK")
        echo "ok:   $f  $(echo "$output" | grep -E '^(Ran |Total)' | tail -1)"
    fi
done

if [[ $FAILED -ne 0 ]]; then
    echo "" >&2
    echo "One or more test suites FAILED." >&2
    exit 1
fi

echo "All test suites passed."
exit 0
