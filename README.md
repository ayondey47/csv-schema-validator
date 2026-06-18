# CSV Schema Validator

[![tests](https://github.com/ayondey47/csv-schema-validator/actions/workflows/tests.yml/badge.svg)](https://github.com/ayondey47/csv-schema-validator/actions/workflows/tests.yml)

A dependency-free **data-quality gate** for CSV files. Declare per-column rules —
type, required, numeric range, allowed values, regex — and validate a file
against them, getting precise **per-cell errors** (row, column, value, reason).
Drop it into a pipeline to reject bad data before it lands downstream.

## Install

Python 3.10+ standard library only.

```bash
git clone https://github.com/ayondey47/csv-schema-validator.git
cd csv-schema-validator
```

## Usage

Define the schema as JSON and validate:

```json
[
  {"name": "id", "type": "int", "required": true, "minimum": 1},
  {"name": "email", "pattern": "[^@]+@[^@]+\\.[^@]+"},
  {"name": "status", "allowed": ["active", "closed"]}
]
```

```bash
python cli.py data.csv --schema schema.json
#   2 violation(s):
#     row 3, column 'id': not a valid int (got 'abc')
#     row 5, column 'status': not in allowed set ['active', 'closed'] (got 'pending')
```

Exits non-zero when any rule is violated, so it gates a CI or ETL step.

## Library use

```python
from schemakit import Column, Schema, validate_csv, validate_rows

schema = Schema([
    Column("id", type="int", required=True, minimum=1),
    Column("age", type="int", required=False, minimum=0, maximum=120),
    Column("email", pattern=r"[^@]+@[^@]+\.[^@]+"),
    Column("status", allowed=["active", "closed"]),
])

errors = validate_csv("data.csv", schema)   # [] means clean
for e in errors:
    print(e.row, e.column, e.message)
```

Empty optional fields pass; empty required fields fail. Missing header columns
are reported once (as row 0). Each cell can produce multiple errors (e.g. out of
range *and* not in the allowed set).

## Tests

```bash
python -m pytest
```

14 tests cover clean data, each rule type (int/float, required, min/max,
allowed, regex), optional-empty passing, missing row/header columns, 1-based row
numbering, multiple errors per cell, and end-to-end `validate_csv`.

## License

MIT — see [LICENSE](LICENSE).
