"""Schema and cross-record validation for Space model bundles."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

COLLECTION_SCHEMAS = {
    "objects": "object.schema.json",
    "measurements": "measurement.schema.json",
    "relationships": "relationship.schema.json",
    "sources": "source.schema.json",
    "reference_frames": "reference-frame.schema.json",
}
ID_FIELDS = {
    "objects": "object_id",
    "measurements": "measurement_id",
    "relationships": "relationship_id",
    "sources": "source_id",
    "reference_frames": "reference_frame_id",
}


class ValidationFailure(Exception):
    """Raised when a bundle fails schema or referential-integrity checks."""


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _schema_errors(record: dict[str, Any], schema: dict[str, Any], label: str) -> list[str]:
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(record), key=lambda e: list(map(str, e.path)))
    return [
        f"{label}: /{'/'.join(map(str, error.absolute_path))}: {error.message}"
        for error in errors
    ]


def validate_bundle(bundle: dict[str, Any], schema_dir: Path) -> list[str]:
    """Return all schema, duplicate-ID, and cross-reference errors."""
    errors: list[str] = []
    loaded_schemas = {
        collection: load_json(schema_dir / filename)
        for collection, filename in COLLECTION_SCHEMAS.items()
    }

    ids: dict[str, set[str]] = {}
    records: dict[str, list[dict[str, Any]]] = {}
    for collection, schema in loaded_schemas.items():
        values = bundle.get(collection, [])
        if not isinstance(values, list):
            errors.append(f"{collection}: expected an array")
            records[collection] = []
            ids[collection] = set()
            continue
        records[collection] = values
        seen: set[str] = set()
        for index, record in enumerate(values):
            label = f"{collection}[{index}]"
            if not isinstance(record, dict):
                errors.append(f"{label}: expected an object")
                continue
            errors.extend(_schema_errors(record, schema, label))
            key = record.get(ID_FIELDS[collection])
            if isinstance(key, str):
                if key in seen:
                    errors.append(f"{label}: duplicate {ID_FIELDS[collection]} '{key}'")
                seen.add(key)
        ids[collection] = seen

    object_ids = ids["objects"]
    source_ids = ids["sources"]
    frame_ids = ids["reference_frames"]
    measurement_ids = ids["measurements"]

    for index, record in enumerate(records["measurements"]):
        if not isinstance(record, dict):
            continue
        label = f"measurements[{index}]"
        if record.get("subject_object_id") not in object_ids:
            errors.append(f"{label}: unknown subject_object_id '{record.get('subject_object_id')}'")
        frame_id = record.get("reference_frame_id")
        if frame_id and frame_id not in frame_ids:
            errors.append(f"{label}: unknown reference_frame_id '{frame_id}'")
        for source_id in record.get("source_ids", []):
            if source_id not in source_ids:
                errors.append(f"{label}: unknown source_id '{source_id}'")
        derivation = record.get("derivation", {})
        for input_id in derivation.get("input_measurement_ids", []):
            if input_id not in measurement_ids:
                errors.append(f"{label}: unknown input measurement '{input_id}'")

    for index, record in enumerate(records["relationships"]):
        if not isinstance(record, dict):
            continue
        label = f"relationships[{index}]"
        for field in ("subject_object_id", "object_object_id"):
            if record.get(field) not in object_ids:
                errors.append(f"{label}: unknown {field} '{record.get(field)}'")
        frame_id = record.get("reference_frame_id")
        if frame_id and frame_id not in frame_ids:
            errors.append(f"{label}: unknown reference_frame_id '{frame_id}'")
        for source_id in record.get("source_ids", []):
            if source_id not in source_ids:
                errors.append(f"{label}: unknown source_id '{source_id}'")

    for index, record in enumerate(records["objects"]):
        if not isinstance(record, dict):
            continue
        for source_id in record.get("source_ids", []):
            if source_id not in source_ids:
                errors.append(f"objects[{index}]: unknown source_id '{source_id}'")
        discovery = record.get("discovery", {})
        discovery_source = discovery.get("discovery_source_id")
        if discovery_source and discovery_source not in source_ids:
            errors.append(f"objects[{index}]: unknown discovery_source_id '{discovery_source}'")

    for index, record in enumerate(records["reference_frames"]):
        if not isinstance(record, dict):
            continue
        origin_id = record.get("origin_object_id")
        if origin_id and origin_id not in object_ids:
            errors.append(f"reference_frames[{index}]: unknown origin_object_id '{origin_id}'")
        for source_id in record.get("source_ids", []):
            if source_id not in source_ids:
                errors.append(f"reference_frames[{index}]: unknown source_id '{source_id}'")

    return errors


def validate_file(bundle_path: Path, schema_dir: Path) -> list[str]:
    bundle = load_json(bundle_path)
    if not isinstance(bundle, dict):
        return ["bundle root must be a JSON object"]
    return validate_bundle(bundle, schema_dir)
