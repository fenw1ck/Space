"""Command-line interface for Space data validation and ingestion."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ingest import merge_bundles, read_bundle, write_bundle
from .validation import validate_bundle, validate_file


def _default_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(prog="space-data")
    parser.add_argument("--root", type=Path, default=_default_root(),
                        help="Repository root (defaults to detected project root)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a canonical JSON bundle")
    validate_parser.add_argument("bundle", type=Path)

    merge_parser = subparsers.add_parser("merge-json", help="Merge an incoming canonical JSON bundle")
    merge_parser.add_argument("incoming", type=Path)
    merge_parser.add_argument("--into", type=Path, required=True)

    args = parser.parse_args()
    schema_dir = args.root / "model" / "schema"

    try:
        if args.command == "validate":
            errors = validate_file(args.bundle, schema_dir)
        else:
            existing = read_bundle(args.into)
            incoming = read_bundle(args.incoming)
            merged = merge_bundles(existing, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                print(f"Validated and merged into {args.into}")
                return 0

        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
            return 1
        print("Validation passed.")
        return 0
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
