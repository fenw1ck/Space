from pathlib import Path

import pytest

from space_model.dynamics import derive_relative_states
from space_model.sources.jpl_horizons import COMPONENTS, FRAME_ID, SSB_ID


def _record(object_id, epoch, values, source_id):
    records = []
    for component, quantity, unit in COMPONENTS:
        records.append({
            "measurement_id": f"{object_id}.{epoch}.{component}",
            "subject_object_id": object_id,
            "quantity": quantity,
            "value": values[component],
            "unit": unit,
            "method": "fixture",
            "reference_frame_id": FRAME_ID,
            "epoch": epoch,
            "source_ids": [source_id],
            "uncertainty_status": "not_reported",
        })
    return records


def test_derives_heliocentric_and_moon_relative_states_at_same_epoch():
    epoch = "2461375.5"
    bundle = {
        "objects": [
            {"object_id": SSB_ID, "canonical_name": "SSB", "object_type": "other"},
            {"object_id": "sol", "canonical_name": "Sun", "object_type": "star", "source_ids": ["sun-src"]},
            {"object_id": "earth", "canonical_name": "Earth", "object_type": "planet", "source_ids": ["earth-src"]},
            {"object_id": "moon", "canonical_name": "Moon", "object_type": "natural_satellite", "source_ids": ["moon-src"]},
        ],
        "measurements": (
            _record("sol", epoch, {"x": 1.0, "y": 2.0, "z": 3.0, "vx": 0.1, "vy": 0.2, "vz": 0.3}, "sun-src")
            + _record("earth", epoch, {"x": 2.0, "y": 4.0, "z": 6.0, "vx": 0.4, "vy": 0.6, "vz": 0.8}, "earth-src")
            + _record("moon", epoch, {"x": 2.01, "y": 4.02, "z": 6.03, "vx": 0.41, "vy": 0.62, "vz": 0.83}, "moon-src")
        ),
    }

    derived = derive_relative_states(bundle)
    values = {m["measurement_id"]: m["value"] for m in derived["measurements"]}

    assert values[f"earth.relative-to-sol.{epoch}.x"] == pytest.approx(1.0)
    assert values[f"earth.relative-to-sol.{epoch}.vx"] == pytest.approx(0.3)
    assert values[f"moon.relative-to-earth.{epoch}.x"] == pytest.approx(0.01)
    assert values[f"moon.relative-to-earth.{epoch}.vz"] == pytest.approx(0.03)
    assert {f["frame_kind"] for f in derived["reference_frames"]} == {"heliocentric", "body_centered"}
    assert len(derived["relationships"]) == 2


def test_refuses_to_subtract_different_or_missing_epochs():
    epoch = "2461375.5"
    bundle = {
        "objects": [
            {"object_id": SSB_ID, "canonical_name": "SSB", "object_type": "other"},
            {"object_id": "sol", "canonical_name": "Sun", "object_type": "star", "source_ids": ["sun-src"]},
            {"object_id": "earth", "canonical_name": "Earth", "object_type": "planet", "source_ids": ["earth-src"]},
        ],
        "measurements": _record(
            "earth", epoch,
            {"x": 2.0, "y": 4.0, "z": 6.0, "vx": 0.4, "vy": 0.6, "vz": 0.8},
            "earth-src",
        ),
    }
    with pytest.raises(ValueError, match="identical epoch"):
        derive_relative_states(bundle)


def test_fast_moon_target_set_contains_every_parent_needed_for_derivation():
    from space_model.dynamics import DYNAMICAL_PARENTS
    from space_model.sources.jpl_horizons import FAST_MOON_DYNAMICS_TARGETS

    target_ids = {item["object_id"] for item in FAST_MOON_DYNAMICS_TARGETS}
    assert len(target_ids) == len(FAST_MOON_DYNAMICS_TARGETS)
    assert "sol" in target_ids
    for object_id in target_ids - {"sol"}:
        assert DYNAMICAL_PARENTS[object_id] in target_ids



def test_trajectory_interpolation_uses_position_and_velocity_without_extrapolation():
    from space_model.trajectory import TrajectoryError, interpolate_state

    bundle = {"measurements": []}
    quantities = (
        ("position_x", "AU", 0.0, 2.0),
        ("position_y", "AU", 0.0, 0.0),
        ("position_z", "AU", 0.0, 0.0),
        ("velocity_x", "AU/d", 1.0, 1.0),
        ("velocity_y", "AU/d", 0.0, 0.0),
        ("velocity_z", "AU/d", 0.0, 0.0),
    )
    for quantity, unit, first, last in quantities:
        for epoch, value in (("1", first), ("3", last)):
            bundle["measurements"].append({
                "measurement_id": f"earth.{epoch}.{quantity}",
                "subject_object_id": "earth",
                "quantity": quantity,
                "value": value,
                "unit": unit,
                "reference_frame_id": "heliocentric-test",
                "epoch": epoch,
            })

    state = interpolate_state(bundle, "earth", "heliocentric-test", 2.0)
    assert state["position_au"] == pytest.approx([1.0, 0.0, 0.0])
    assert state["velocity_au_per_day"] == pytest.approx([1.0, 0.0, 0.0])
    assert state["method"] == "cubic_hermite_position_velocity_interpolation"

    exact = interpolate_state(bundle, "earth", "heliocentric-test", 1.0)
    assert exact["method"] == "exact_source_epoch"
    with pytest.raises(TrajectoryError, match="extrapolation is disabled"):
        interpolate_state(bundle, "earth", "heliocentric-test", 0.5)
