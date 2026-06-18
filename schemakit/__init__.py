"""schemakit — dependency-free CSV schema validation.

Declare per-column rules (type, required, range, allowed values, regex) and
validate a CSV against them, collecting precise per-cell errors for data-quality
gating in a pipeline.
"""
from .validator import (
    Column,
    Schema,
    ValidationError,
    validate_rows,
    validate_csv,
)

__all__ = [
    "Column",
    "Schema",
    "ValidationError",
    "validate_rows",
    "validate_csv",
]
