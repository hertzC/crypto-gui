from PyQt6.QtGui import QDoubleValidator


def create_numeric_validator(min_value: float = 0.0, max_value: float | None = None, decimals: int = 4) -> QDoubleValidator:
    """Return a numeric validator with lower bound and optional upper bound.

    Args:
        min_value: Inclusive lower bound (default 0.0).
        max_value: Optional inclusive upper bound. If None, no explicit upper cap.
        decimals: Number of decimal places allowed.
    """
    validator = QDoubleValidator()
    validator.setDecimals(decimals)
    validator.setBottom(min_value)
    if max_value is not None:
        validator.setTop(max_value)
    # Standard notation avoids scientific notation in the line edit
    validator.setNotation(QDoubleValidator.Notation.StandardNotation)
    return validator
