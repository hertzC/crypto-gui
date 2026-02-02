"""
Standard Abbreviations

Defines the canonical abbreviation mappings used throughout the application.
See ABBREVIATIONS.md for full documentation.
"""

# Abbreviation to full name mapping
ABBREVIATION_MAP = {
    # Volatility Parameters
    "Vol Ref": "Volume Reference",
    "Slope": "Volatility Slope",
    "PC": "Put Curve",
    "CC": "Call Curve",
    "DCO": "Down Cutoff",
    "UCO": "Up Cutoff",
    "DSm": "Down Smoothing",
    "USm": "Up Smoothing",
    "VCR": "Vol Change Rate",
    "SCR": "Slope Change Rate",
    "SSR": "Smile Shape Rate",

    # Risk Parameters
    "C. Delta": "Cash Delta",
    "C. Gamma": "Cash Gamma",
    "CC Risk": "Call Curvature Risk",
    "PC Risk": "Put Curvature Risk",
}

# Reverse mapping: full name to abbreviation
FULL_NAME_TO_ABBREV = {v: k for k, v in ABBREVIATION_MAP.items()}


def get_full_name(abbreviation: str) -> str:
    """
    Get the full name for an abbreviation.

    Args:
        abbreviation: The abbreviated name

    Returns:
        The full name, or the abbreviation itself if not found
    """
    return ABBREVIATION_MAP.get(abbreviation, abbreviation)


def get_abbreviation(full_name: str) -> str:
    """
    Get the abbreviation for a full name.

    Args:
        full_name: The full name

    Returns:
        The abbreviation, or the full name itself if not found
    """
    return FULL_NAME_TO_ABBREV.get(full_name, full_name)


def is_standard_abbreviation(name: str) -> bool:
    """
    Check if a name is a standard abbreviation.

    Args:
        name: The name to check

    Returns:
        True if the name is in the standard abbreviation map
    """
    return name in ABBREVIATION_MAP
