# Abbreviation Standards

This document defines the standard abbreviations used throughout the crypto-gui application.

## Philosophy

We use **abbreviations in identifiers** (column names, config keys, code) for compact display and efficient coding, but **full names in user-facing text** (tooltips, documentation) for clarity.

## Standard Abbreviations

### Volatility Parameters

| Abbreviation | Full Name | Context | Tooltip/Description |
|--------------|-----------|---------|---------------------|
| **Vol Ref** | Volume Reference | Volatility reference level | Reference volatility level |
| **Slope** | Volatility Slope | Smile slope parameter | Volatility smile slope |
| **PC** | Put Curve | Put side curvature | Put side curvature |
| **CC** | Call Curve | Call side curvature | Call side curvature |
| **DCO** | Down Cutoff | Lower cutoff point | Lower cutoff point |
| **UCO** | Up Cutoff | Upper cutoff point | Upper cutoff point |
| **DSm** | Down Smoothing | Lower smoothing factor | Lower smoothing factor |
| **USm** | Up Smoothing | Upper smoothing factor | Upper smoothing factor |
| **VCR** | Vol Change Rate | Volatility change rate | Vol Change Rate |
| **SCR** | Slope Change Rate | Slope change rate | Slope Change Rate |
| **SSR** | Smile Shape Rate | Smile shape rate | Smile Shape Rate |

### Risk Parameters

| Abbreviation | Full Name | Context | Tooltip/Description |
|--------------|-----------|---------|---------------------|
| **C. Delta** | Cash Delta | Cash delta exposure | Cash delta exposure |
| **C. Gamma** | Cash Gamma | Cash gamma exposure | Gamma exposure |
| **CC Risk** | Call Curvature Risk | Call curvature risk | Call curvature risk |
| **PC Risk** | Put Curvature Risk | Put curvature risk | Put curvature risk |

## Usage Guidelines

### ✅ DO Use Abbreviations For:

1. **Column Headers** - Keep UI compact
   ```python
   ColumnConfig(name="DCO", ...)
   ```

2. **JSON Config Keys** - Match column names
   ```json
   {
     "DCO": 0.005,
     "UCO": 0.005
   }
   ```

3. **Code Identifiers** - When referencing columns
   ```python
   spinbox_columns = ["Vol Ref", "Slope", "PC", "CC", ...]
   ```

### ✅ DO Use Full Names For:

1. **Tooltips** - User-facing descriptions
   ```python
   ColumnConfig(
       name="DCO",
       tooltip="Lower cutoff point"  # Full description
   )
   ```

2. **Documentation** - Comments, docstrings
   ```python
   # Down Cutoff (DCO): Controls the lower bound...
   ```

3. **Error Messages** - Clear communication
   ```python
   print("Down Cutoff value out of range")
   ```

### ❌ DON'T Mix Styles

```python
# ❌ BAD - Inconsistent
ColumnConfig(name="Down Cutoff", ...)  # Too long for header
config["DownCutoff"] = 0.005  # Doesn't match column name

# ✅ GOOD - Consistent
ColumnConfig(
    name="DCO",
    tooltip="Lower cutoff point"
)
config["DCO"] = 0.005
```

## Abbreviation Map (for code reference)

```python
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

# Reverse mapping for lookups
FULL_NAME_TO_ABBREV = {v: k for k, v in ABBREVIATION_MAP.items()}
```

## Validation

The `config_validator.py` module validates that JSON configs use the standard abbreviations defined in `EXPECTED_VOL_PARAM_COLUMNS`.

## Adding New Abbreviations

When adding new abbreviated column names:

1. Add to this documentation
2. Update `EXPECTED_VOL_PARAM_COLUMNS` in `config_validator.py`
3. Ensure tooltip uses full name
4. Update relevant COLUMN_CONFIG with both abbreviated name and full tooltip

## Historical Note

This pattern was standardized in Phase 2 of the codebase cleanup (Feb 2026) to ensure consistency across all configuration files while maintaining compact UI display.
