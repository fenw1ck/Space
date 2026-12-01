"""Conservative bundle merge helpers.

Adapters should normalize external source records into the canonical bundle shape.
They must not fabricate missing values or silently replace existing measurements.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

COLLECTIONS = ("objects", "measurements", "relationships", "sources", "reference_frames")
ID_FIELDS = {
    "objects": "object_id",
    "measurements": "measurement_id",
    "relationships": "relationship_id",
    "sources": "source_id",
    "reference_frames": "reference_frame_id",
}


def read_bundle(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("Input bundle must be a JSON object")
    for collection in COLLECTIONS:
        value.setdefault(collection, [])
        if not isinstance(value[collection], list):
            raise ValueError(f"'{collection}' must be an array")
    return value


def merge_bundles(existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    """Merge by stable IDs; identical records are ignored, conflicts are rejected."""
    merged = {**existing}
    for collection in COLLECTIONS:
        current = list(existing.get(collection, []))
        by_id = {item[ID_FIELDS[collection]]: item for item in current}
        for item in incoming.get(collection, []):
            if ID_FIELDS[collection] not in item:
                raise ValueError(f"{collection} record missing {ID_FIELDS[collection]}")
            record_id = item[ID_FIELDS[collection]]
            if record_id in by_id:
                if by_id[record_id] != item:
                    raise ValueError(
                        f"Conflicting {collection} record '{record_id}'. "
                        "Create a new version or resolve the conflict explicitly."
                    )
                continue
            current.append(item)
            by_id[record_id] = item
        merged[collection] = current
    return merged


def write_bundle(bundle: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(bundle, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    temporary.replace(path)
