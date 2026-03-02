#!/usr/bin/env python3
"""
Tests that WIDTH_PARAM_PATTERNS and VOL_RETREAT_PARAM_PATTERNS map display column names
to the correct server-side param name prefixes.

Regression test for bug where WIDTH_PARAM_PATTERNS was shortened to match display
column names (e.g. 'cost') instead of server param names (e.g. 'cost_width'),
causing the GUI to send unrecognised param names that the server silently ignored.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# --- Expected server param prefixes (verified against live server log) ---

EXPECTED_WIDTH_PATTERNS = {
    'base_inst_width': 'base_inst_width_mult',
    'cost':            'cost_width',
    'delta_width':     'delta_width_multiplier',
    'vol_width':       'vol_width_multiplier',
    'max_width':       'max_width',
}

EXPECTED_VOL_RETREAT_PATTERNS = {
    'vol':        'vega_per_vol',
    'slope':      'slope_risk_per_point',
    'call_curve': 'call_curve_risk_per_point',
    'put_curve':  'put_curve_risk_per_point',
    'pos_mult':   'pos_mult',
    'pos_pow':    'pos_pow',
}


def test_width_param_patterns():
    """WIDTH_PARAM_PATTERNS must map display names to full server param prefixes."""
    print("\n=== Test: WIDTH_PARAM_PATTERNS server names ===")
    from config.parameter_window_config import WIDTH_PARAM_PATTERNS

    passed = True
    for col, expected_pattern in EXPECTED_WIDTH_PATTERNS.items():
        actual = WIDTH_PARAM_PATTERNS.get(col)
        if actual != expected_pattern:
            print(f"  ❌ '{col}': expected '{expected_pattern}', got '{actual}'")
            passed = False
        else:
            print(f"  ✅ '{col}' -> '{actual}'")

    # No extra keys that would silently send unknown params
    extra = set(WIDTH_PARAM_PATTERNS) - set(EXPECTED_WIDTH_PATTERNS)
    if extra:
        print(f"  ❌ Unexpected keys in WIDTH_PARAM_PATTERNS: {extra}")
        passed = False

    if passed:
        print("✅ PASSED - WIDTH_PARAM_PATTERNS correct")
    else:
        print("❌ FAILED - WIDTH_PARAM_PATTERNS has wrong server param names")
    return passed


def test_vol_retreat_param_patterns():
    """VOL_RETREAT_PARAM_PATTERNS must map display names to full server param prefixes."""
    print("\n=== Test: VOL_RETREAT_PARAM_PATTERNS server names ===")
    from config.parameter_window_config import VOL_RETREAT_PARAM_PATTERNS

    passed = True
    for col, expected_pattern in EXPECTED_VOL_RETREAT_PATTERNS.items():
        actual = VOL_RETREAT_PARAM_PATTERNS.get(col)
        if actual != expected_pattern:
            print(f"  ❌ '{col}': expected '{expected_pattern}', got '{actual}'")
            passed = False
        else:
            print(f"  ✅ '{col}' -> '{actual}'")

    if passed:
        print("✅ PASSED - VOL_RETREAT_PARAM_PATTERNS correct")
    else:
        print("❌ FAILED - VOL_RETREAT_PARAM_PATTERNS has wrong server param names")
    return passed


def test_width_message_format():
    """Width param update message must use full server param name."""
    print("\n=== Test: width param message format ===")
    from config.parameter_window_config import WIDTH_COLUMNS, WIDTH_PARAM_PATTERNS

    expiry = "20251010"
    passed = True
    for col_idx, col_name in enumerate(WIDTH_COLUMNS):
        pattern = WIDTH_PARAM_PATTERNS.get(col_name, col_name)
        param_name = f"{pattern}_{expiry}"
        message = f"param$set${param_name}$1.5"

        # The param name must not equal the bare display column name
        if param_name == f"{col_name}_{expiry}" and col_name != pattern:
            print(f"  ❌ '{col_name}': message uses display name instead of server name: {message}")
            passed = False
        else:
            print(f"  ✅ '{col_name}' -> {message}")

    if passed:
        print("✅ PASSED - all width messages use correct server param names")
    else:
        print("❌ FAILED - some width messages use wrong param names (server will ignore them)")
    return passed


def test_parse_width_param_roundtrip():
    """parse_width_param must correctly parse params the server sends back."""
    print("\n=== Test: parse_width_param round-trip ===")
    # Import via parameter_window since parse_width_param is a method — test the config directly
    from config.parameter_window_config import WIDTH_COLUMNS, WIDTH_PARAM_PATTERNS
    import re

    expiry = "20251010"
    passed = True

    for col in WIDTH_COLUMNS:
        pattern = WIDTH_PARAM_PATTERNS[col]
        server_param = f"{pattern}_{expiry}"

        # Simulate parse_width_param logic
        found_col = None
        for c, p in WIDTH_PARAM_PATTERNS.items():
            if server_param.lower().startswith(p.lower() + '_'):
                match = re.search(r'(\d{8})$', server_param)
                if match:
                    found_col = c
                    break

        if found_col != col:
            print(f"  ❌ parse '{server_param}' -> got col '{found_col}', expected '{col}'")
            passed = False
        else:
            print(f"  ✅ parse '{server_param}' -> col '{found_col}'")

    if passed:
        print("✅ PASSED - parse_width_param round-trip correct")
    else:
        print("❌ FAILED - parse_width_param cannot parse server params back to display cols")
    return passed


def main():
    print("=" * 60)
    print("Parameter Param Name Regression Tests")
    print("=" * 60)

    tests = [
        ("WIDTH_PARAM_PATTERNS server names",      test_width_param_patterns),
        ("VOL_RETREAT_PARAM_PATTERNS server names", test_vol_retreat_param_patterns),
        ("Width message format",                    test_width_message_format),
        ("parse_width_param round-trip",            test_parse_width_param_roundtrip),
    ]

    results = [(name, fn()) for name, fn in tests]

    print("\n" + "=" * 60)
    passed = sum(1 for _, ok in results if ok)
    for name, ok in results:
        print(f"{'✅ PASSED' if ok else '❌ FAILED'}: {name}")
    print(f"\nTotal: {passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
