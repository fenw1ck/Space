"""Schema and cross-record validation for Space model bundles."""
from __future__ import annotations

import json
import math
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


STATE_VECTOR_UNITS = {
    "position_x": "AU", "position_y": "AU", "position_z": "AU",
    "velocity_x": "AU/d", "velocity_y": "AU/d", "velocity_z": "AU/d",
}
STATE_VECTOR_QUANTITIES = frozenset(STATE_VECTOR_UNITS)


def _state_vector_errors(records, frames, sources) -> list[str]:
    """Validate completeness and frame/unit semantics for Cartesian state vectors."""
    errors: list[str] = []
    groups: dict[tuple[str, str, str], dict[str, str]] = {}
    for index, record in enumerate(records):
        if not isinstance(record, dict) or record.get("quantity") not in STATE_VECTOR_QUANTITIES:
            continue
        label = f"measurements[{index}]"
        frame_id = record.get("reference_frame_id")
        epoch = record.get("epoch")
        if not frame_id:
            errors.append(f"{label}: state-vector component requires a reference_frame_id")
            continue
        if epoch is None:
            errors.append(f"{label}: state-vector component requires an epoch")
            continue
        frame = frames.get(frame_id)
        if frame is None:
            continue
        frame_time = str(frame.get("time_standard") or "").upper()
        if frame_time == "TDB":
            try:
                numeric_epoch = float(epoch)
                if not math.isfinite(numeric_epoch):
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{label}: TDB state-vector epoch must be a finite Julian Date")
        expected_unit = STATE_VECTOR_UNITS[record["quantity"]]
        is_horizons = record.get("method") == "JPL Horizons geometric state vector"
        if is_horizons and record.get("unit") != expected_unit:
            errors.append(f"{label}: JPL Horizons {record['quantity']} must use {expected_unit}, not {record.get('unit')!r}")
        if is_horizons:
            if frame.get("coordinate_system") != "ICRF":
                errors.append(f"{label}: JPL Horizons state vectors require an ICRF frame")
            if frame_time != "TDB":
                errors.append(f"{label}: JPL Horizons state vectors require the TDB time standard")
            frame_units = frame.get("units") or {}
            if not isinstance(frame_units, dict):
                frame_units = {}
            if frame_units.get("position") != "AU" or frame_units.get("velocity") != "AU/d":
                errors.append(f"{label}: JPL Horizons frame units must be AU and AU/d")
            for source_id in (record.get("source_ids") if isinstance(record.get("source_ids"), list) else []):
                source = sources.get(source_id)
                if source and (not source.get("uri") or not source.get("accessed_at")):
                    errors.append(f"{label}: JPL Horizons source {source_id!r} must retain its URI and retrieval timestamp")
        key = (str(record.get("subject_object_id")), str(frame_id), str(epoch))
        components = groups.setdefault(key, {})
        quantity = record["quantity"]
        if quantity in components:
            errors.append(f"{label}: duplicate {quantity} component for object/frame/epoch {key[0]}/{key[1]}/{key[2]}")
        else:
            components[quantity] = label
    required = set(STATE_VECTOR_QUANTITIES)
    for (object_id, frame_id, epoch), components in groups.items():
        missing = sorted(required - set(components))
        if missing:
            errors.append(f"state vector {object_id}/{frame_id}/{epoch}: missing components {', '.join(missing)}")
    return errors

GAIA_ASTROMETRY_METHOD = "Gaia DR3 five- or six-parameter astrometric solution"
GAIA_ASTROMETRY_COMPONENTS = {
    ".ra": ("angular_position", "deg", "mas"),
    ".dec": ("angular_position", "deg", "mas"),
    ".parallax": ("parallax", "mas", "mas"),
    ".pmra": ("proper_motion", "mas/yr", "mas/yr"),
    ".pmdec": ("proper_motion", "mas/yr", "mas/yr"),
}


def _gaia_astrometry_errors(records, frames, sources) -> list[str]:
    """Validate Gaia DR3 five-parameter groups and their provenance/frame metadata."""
    errors: list[str] = []
    groups: dict[tuple[str, str, str], set[str]] = {}
    for index, record in enumerate(records):
        if not isinstance(record, dict) or record.get("method") != GAIA_ASTROMETRY_METHOD:
            continue
        label = f"measurements[{index}]"
        measurement_id = str(record.get("measurement_id") or "")
        component = next((suffix for suffix in GAIA_ASTROMETRY_COMPONENTS if measurement_id.endswith(suffix)), None)
        if component is None:
            errors.append(f"{label}: Gaia DR3 astrometry measurement ID must identify its parameter component")
            continue
        expected_quantity, expected_unit, expected_error_unit = GAIA_ASTROMETRY_COMPONENTS[component]
        if record.get("quantity") != expected_quantity:
            errors.append(f"{label}: Gaia DR3 {component[1:]} must use quantity {expected_quantity}")
        if record.get("unit") != expected_unit:
            errors.append(f"{label}: Gaia DR3 {component[1:]} must use {expected_unit}")
        if record.get("reference_frame_id") != "gaia-dr3-icrs-j2016-tcb":
            errors.append(f"{label}: Gaia DR3 astrometry requires the Gaia ICRS J2016.0 TCB frame")
        if record.get("epoch") != "J2016.0 TCB":
            errors.append(f"{label}: Gaia DR3 astrometry epoch must be J2016.0 TCB")
        if record.get("uncertainty_status") != "reported":
            errors.append(f"{label}: Gaia DR3 five-parameter astrometry requires reported formal uncertainty")
        uncertainty = record.get("uncertainty")
        if not isinstance(uncertainty, dict):
            uncertainty = {}
        if uncertainty.get("unit") != expected_error_unit:
            errors.append(f"{label}: Gaia DR3 {component[1:]} uncertainty must use {expected_error_unit}")
        frame = frames.get("gaia-dr3-icrs-j2016-tcb")
        if frame and (frame.get("coordinate_system") != "ICRS" or frame.get("time_standard") != "TCB" or frame.get("reference_epoch") != "J2016.0"):
            errors.append(f"{label}: Gaia DR3 reference frame metadata must be ICRS, J2016.0, and TCB")
        dataset_sources = [
            sources[source_id] for source_id in (record.get("source_ids") if isinstance(record.get("source_ids"), list) else [])
            if isinstance(source_id, str) and source_id in sources
            and sources[source_id].get("source_type") == "dataset"
            and sources[source_id].get("dataset_version") == "Gaia DR3"
        ]
        if not dataset_sources:
            errors.append(f"{label}: Gaia DR3 astrometry requires a Gaia DR3 dataset source record")
        frame_source_ids = frame.get("source_ids") if frame and isinstance(frame.get("source_ids"), list) else []
        for source in dataset_sources:
            if not source.get("uri") or not source.get("accessed_at"):
                errors.append(f"{label}: Gaia DR3 source must retain its query URI and retrieval timestamp")
            if frame and source.get("source_id") not in frame_source_ids:
                errors.append(f"{label}: Gaia DR3 source must be linked from the reference-frame provenance")
        value = record.get("value")
        if component == ".ra" and isinstance(value, (int, float)) and not 0 <= value < 360:
            errors.append(f"{label}: Gaia right ascension must be in [0, 360) degrees")
        if component == ".dec" and isinstance(value, (int, float)) and not -90 <= value <= 90:
            errors.append(f"{label}: Gaia declination must be in [-90, 90] degrees")
        key = (str(record.get("subject_object_id")), str(record.get("reference_frame_id")), str(record.get("epoch")))
        components = groups.setdefault(key, set())
        if component in components:
            errors.append(f"{label}: duplicate Gaia DR3 {component[1:]} component for object/frame/epoch")
        components.add(component)
    required = set(GAIA_ASTROMETRY_COMPONENTS)
    for (object_id, frame_id, epoch), components in groups.items():
        missing = sorted(required - components)
        if missing:
            errors.append(f"Gaia DR3 astrometry {object_id}/{frame_id}/{epoch}: missing components {', '.join(missing)}")
    return errors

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

    frame_records = {
        item["reference_frame_id"]: item for item in records["reference_frames"]
        if isinstance(item, dict) and isinstance(item.get("reference_frame_id"), str)
    }
    source_records = {
        item["source_id"]: item for item in records["sources"]
        if isinstance(item, dict) and isinstance(item.get("source_id"), str)
    }
    errors.extend(_state_vector_errors(records["measurements"], frame_records, source_records))
    errors.extend(_gaia_astrometry_errors(records["measurements"], frame_records, source_records))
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
