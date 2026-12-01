"""Derive reproducible parent-relative Solar System state vectors.

Raw JPL Horizons vectors remain barycentric. This module creates separate
heliocentric and planet-centred measurements by subtracting states at matching
TDB epochs; it never interpolates or mixes epochs/reference frames.
"""
from __future__ import annotations

from typing import Any

from .sources.jpl_horizons import COMPONENTS, FRAME_ID, SSB_ID

MODEL_NAME = "same-epoch barycentric state subtraction"
MODEL_VERSION = "1.0.0"
DYNAMICAL_PARENTS = {
    "mercury": "sol", "venus": "sol", "earth": "sol", "mars": "sol",
    "jupiter": "sol", "saturn": "sol", "uranus": "sol", "neptune": "sol", "pluto": "sol",
    "moon": "earth", "phobos": "mars", "deimos": "mars",
    "io": "jupiter", "europa": "jupiter", "ganymede": "jupiter", "callisto": "jupiter",
    "mimas": "saturn", "enceladus": "saturn", "tethys": "saturn", "dione": "saturn",
    "rhea": "saturn", "titan": "saturn", "iapetus": "saturn",
    "miranda": "uranus", "ariel": "uranus", "umbriel": "uranus", "titania": "uranus", "oberon": "uranus",
    "triton": "neptune", "charon": "pluto",
}
DYNAMICS_FRAME_PREFIX = "jpl-horizons-relative-icrf-tdb"


def _measurement_index(bundle: dict[str, Any]) -> dict[tuple[str, str, str], dict[str, Any]]:
    index: dict[tuple[str, str, str], dict[str, Any]] = {}
    for record in bundle.get("measurements", []):
        if record.get("reference_frame_id") != FRAME_ID:
            continue
        if record.get("quantity") not in {
            "position_x", "position_y", "position_z",
            "velocity_x", "velocity_y", "velocity_z",
        }:
            continue
        key = (record["subject_object_id"], record["epoch"], record["quantity"])
        index[key] = record
    return index


def derive_relative_states(bundle: dict[str, Any]) -> dict[str, Any]:
    """Return derived measurements/frames/relationships for the imported body set.

    Sun: SSB-relative raw vectors are already present.
    Planets: barycentric body state minus barycentric Sun state.
    Natural satellites: barycentric moon state minus barycentric parent state.
    """
    objects = {item["object_id"]: item for item in bundle.get("objects", [])}
    index = _measurement_index(bundle)
    frames: dict[str, dict[str, Any]] = {}
    measurements: list[dict[str, Any]] = []
    relationships: dict[str, dict[str, Any]] = {}

    # Every imported planet and satellite must have a declared dynamical parent.
    for obj in objects.values():
        object_id = obj["object_id"]
        if object_id in (SSB_ID, "sol"):
            continue
        parent_id = DYNAMICAL_PARENTS.get(object_id)
        if not parent_id:
            continue
        if parent_id not in objects:
            raise ValueError(f"{object_id} has missing dynamical parent {parent_id}")

        frame_id = (
            f"{DYNAMICS_FRAME_PREFIX}-heliocentric"
            if parent_id == "sol"
            else f"{DYNAMICS_FRAME_PREFIX}-{parent_id}"
        )
        frame_kind = "heliocentric" if parent_id == "sol" else "body_centered"
        frames[frame_id] = {
            "reference_frame_id": frame_id,
            "name": (
                "Heliocentric ICRF frame (TDB)"
                if parent_id == "sol"
                else f"ICRF frame centered on {objects[parent_id]['canonical_name']} (TDB)"
            ),
            "frame_kind": frame_kind,
            "origin_object_id": parent_id,
            "orientation_definition": "Axes parallel to ICRF; origin translates with the parent body.",
            "coordinate_system": "ICRF",
            "time_standard": "TDB",
            "units": {"position": "AU", "velocity": "AU/d"},
            "notes": (
                "Derived by subtracting the parent body's JPL Horizons barycentric state "
                "from the target body's barycentric state at identical TDB epochs. "
                "No interpolation or light-time correction; VEC_CORR=NONE."
            ),
        }

        predicate = "orbits" if parent_id == "sol" else "natural_satellite_of"
        relationship_id = f"{object_id}-{predicate}-{parent_id}"
        relationships[relationship_id] = {
            "relationship_id": relationship_id,
            "subject_object_id": object_id,
            "predicate": predicate,
            "relationship_domain": "physical",
            "object_object_id": parent_id,
            "directionality": "directed",
            "reference_frame_id": frame_id,
            "source_ids": sorted(set(obj.get("source_ids", []) + objects[parent_id].get("source_ids", []))),
            "notes": "Parent-relative trajectory is derived from simultaneous barycentric state vectors; this relationship describes the dynamical hierarchy, not a fixed Keplerian ellipse.",
        }

        # Epochs are taken from the target records; all required parent components
        # must exist at the exact same epoch or the entire batch is rejected.
        epochs = sorted({
            epoch for (subject, epoch, _quantity) in index if subject == object_id
        })
        for epoch in epochs:
            for component, quantity, unit in COMPONENTS:
                child = index.get((object_id, epoch, quantity))
                parent = index.get((parent_id, epoch, quantity))
                if child is None or parent is None:
                    raise ValueError(
                        f"Cannot derive {object_id} relative to {parent_id} at TDB JD {epoch}: "
                        f"missing {quantity} for child or parent at the identical epoch"
                    )
                input_ids = [child["measurement_id"], parent["measurement_id"]]
                value = float(child["value"]) - float(parent["value"])
                source_ids = sorted(set(child.get("source_ids", []) + parent.get("source_ids", [])))
                measurement_id = f"{object_id}.relative-to-{parent_id}.{epoch}.{component}"
                measurements.append({
                    "measurement_id": measurement_id,
                    "subject_object_id": object_id,
                    "quantity": quantity,
                    "value": value,
                    "unit": unit,
                    "method": "same-epoch barycentric state-vector subtraction",
                    "method_details": (
                        f"{object_id} {component} minus {parent_id} {component}; "
                        f"TDB Julian Date {epoch}; no interpolation."
                    ),
                    "reference_frame_id": frame_id,
                    "epoch": epoch,
                    "assumptions": [
                        "Both source vectors use the same JPL Horizons ICRF barycentric frame.",
                        "Both vectors refer to the identical TDB epoch.",
                        "Vectors are geometric (VEC_CORR=NONE).",
                    ],
                    "derivation": {
                        "kind": "derived",
                        "method_description": "r_relative = r_child,SSB - r_parent,SSB; v_relative = v_child,SSB - v_parent,SSB.",
                        "input_measurement_ids": input_ids,
                        "model_name": MODEL_NAME,
                        "model_version": MODEL_VERSION,
                        "software": "Space Python model",
                        "software_version": "0.1.0",
                    },
                    "source_ids": source_ids,
                    "uncertainty_status": "not_reported",
                })

    # Return additions only; the caller performs conflict-safe merge and validation.
    return {
        "objects": [],
        "measurements": measurements,
        "relationships": list(relationships.values()),
        "sources": [],
        "reference_frames": list(frames.values()),
    }
