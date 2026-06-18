#!/usr/bin/env python3
"""Command-line interface for schemakit.

Define the schema in a small JSON file and validate a CSV against it:

    python cli.py data.csv --schema schema.json

schema.json is a list of column rules, e.g.:
    [
      {"name": "id", "type": "int", "required": true, "minimum": 1},
      {"name": "email", "pattern": "[^@]+@[^@]+\\\\.[^@]+"},
      {"name": "status", "allowed": ["active", "closed"]}
    ]
"""
import argparse
import json

from schemakit import Column, Schema, validate_csv


def _load_schema(path: str) -> Schema:
    with open(path, encoding="utf-8") as fh:
        spec = json.load(fh)
    return Schema([Column(**rule) for rule in spec])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate a CSV against a schema.")
    parser.add_argument("csv")
    parser.add_argument("--schema", required=True, help="JSON schema file")
    parser.add_argument("--limit", type=int, default=50, help="max errors to print")
    args = parser.parse_args(argv)

    schema = _load_schema(args.schema)
    errors = validate_csv(args.csv, schema)
    if not errors:
        print("VALID — no schema violations.")
        return 0
    print(f"{len(errors)} violation(s):")
    for e in errors[:args.limit]:
        print(f"  {e}")
    if len(errors) > args.limit:
        print(f"  ... and {len(errors) - args.limit} more")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
