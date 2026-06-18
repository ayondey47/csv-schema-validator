"""Rule-based CSV schema validation.

A ``Schema`` is an ordered set of ``Column`` rules. Validation returns a list of
``ValidationError`` (row number, column, value, message); an empty list means the
data is clean.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

_TYPES = {
    "int": int,
    "float": float,
    "str": str,
}


@dataclass(frozen=True)
class ValidationError:
    row: int            # 1-based data row number (header excluded)
    column: str
    value: str
    message: str

    def __str__(self) -> str:  # pragma: no cover - convenience
        return f"row {self.row}, column '{self.column}': {self.message} (got {self.value!r})"


@dataclass
class Column:
    name: str
    type: str = "str"               # int / float / str
    required: bool = True           # value must be present and non-empty
    minimum: Optional[float] = None  # numeric lower bound (inclusive)
    maximum: Optional[float] = None  # numeric upper bound (inclusive)
    allowed: Optional[Sequence[str]] = None  # enumerated allowed raw values
    pattern: Optional[str] = None   # regex the raw value must fully match

    def __post_init__(self) -> None:
        if self.type not in _TYPES:
            raise ValueError(f"unknown type {self.type!r}; use int/float/str")
        self._regex = re.compile(self.pattern) if self.pattern else None


@dataclass
class Schema:
    columns: List[Column] = field(default_factory=list)

    @property
    def names(self) -> List[str]:
        return [c.name for c in self.columns]


def _check_cell(col: Column, raw: str, row_no: int) -> List[ValidationError]:
    errors: List[ValidationError] = []
    value = raw.strip()

    if value == "":
        if col.required:
            errors.append(ValidationError(row_no, col.name, raw, "value is required"))
        return errors  # nothing else to check on an empty optional field

    # Type check.
    typed = None
    if col.type in ("int", "float"):
        try:
            typed = _TYPES[col.type](value)
        except ValueError:
            errors.append(ValidationError(row_no, col.name, raw,
                                          f"not a valid {col.type}"))
            return errors  # range checks meaningless without a number

    # Range checks (numeric only).
    if typed is not None:
        if col.minimum is not None and typed < col.minimum:
            errors.append(ValidationError(row_no, col.name, raw,
                                          f"below minimum {col.minimum}"))
        if col.maximum is not None and typed > col.maximum:
            errors.append(ValidationError(row_no, col.name, raw,
                                          f"above maximum {col.maximum}"))

    # Allowed set.
    if col.allowed is not None and value not in col.allowed:
        errors.append(ValidationError(row_no, col.name, raw,
                                      f"not in allowed set {list(col.allowed)}"))

    # Regex.
    if col._regex is not None and not col._regex.fullmatch(value):
        errors.append(ValidationError(row_no, col.name, raw,
                                      f"does not match pattern {col.pattern!r}"))
    return errors


def validate_rows(rows: Sequence[Dict[str, str]], schema: Schema) -> List[ValidationError]:
    """Validate a sequence of dict rows against *schema*."""
    errors: List[ValidationError] = []
    for i, row in enumerate(rows, start=1):
        for col in schema.columns:
            if col.name not in row:
                errors.append(ValidationError(i, col.name, "", "column missing from row"))
                continue
            errors.extend(_check_cell(col, row.get(col.name) or "", i))
    return errors


def validate_csv(path: str, schema: Schema) -> List[ValidationError]:
    """Validate a CSV file at *path* against *schema*.

    Reports missing required columns once (as row 0) before per-row checks.
    """
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        errors: List[ValidationError] = []
        for col in schema.columns:
            if col.name not in header:
                errors.append(ValidationError(0, col.name, "", "column missing from header"))
        rows = list(reader)
    # Only run row checks for columns that exist in the header.
    present = Schema([c for c in schema.columns if c.name in header])
    errors.extend(validate_rows(rows, present))
    return errors
