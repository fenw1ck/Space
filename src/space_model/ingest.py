"""Conservative bundle merge helpers.

Provenance arrays are additive. Scientific values are never overwritten:
a changed value under an existing measurement ID is a conflict requiring review.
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
MERGEABLE_ARRAYS = {
    "objects": ("source_ids", "alternate_names", "catalog_identifiers"),
    "measurements": ("source_ids",),
    "relationships": ("source_ids",),
    "sources": (),
    "reference_frames": ("source_ids",),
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


def _union(values_a: list[Any], values_b: list[Any]) -> list[Any]:
    result = list(values_a)
    for value in values_b:
        if value not in result:
            result.append(value)
    return result


def merge_bundles(existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    """Merge by stable IDs, unioning provenance and rejecting scientific conflicts."""
    merged = {**existing}
    for collection in COLLECTIONS:
        current = list(existing.get(collection, []))
        by_id = {item[ID_FIELDS[collection]]: item for item in current}
        additive_fields = MERGEABLE_ARRAYS[collection]
        for item in incoming.get(collection, []):
            id_field = ID_FIELDS[collection]
            if id_field not in item:
                raise ValueError(f"{collection} record missing {id_field}")
            record_id = item[id_field]
            if record_id in by_id:
                previous = by_id[record_id]
                previous_core = {k: v for k, v in previous.items() if k not in additive_fields}
                incoming_core = {k: v for k, v in item.items() if k not in additive_fields}
                if previous_core != incoming_core:
                    raise ValueError(
                        f"Conflicting {collection} record '{record_id}'. "
                        "Scientific values are not overwritten; review and version the changed record."
                    )
                combined = dict(previous)
                for field in additive_fields:
                    if field in previous or field in item:
                        combined[field] = _union(previous.get(field, []), item.get(field, []))
                index = current.index(previous)
                current[index] = combined
                by_id[record_id] = combined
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
