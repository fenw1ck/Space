from pathlib import Path

import pytest

from space_model.ingest import merge_bundles
from space_model.validation import validate_bundle

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "model" / "schema"


def minimal_bundle():
    return {
        "objects": [
            {"object_id": "sol", "canonical_name": "Sun", "object_type": "star"},
            {"object_id": "earth", "canonical_name": "Earth", "object_type": "planet"},
        ],
        "measurements": [],
        "relationships": [
            {
                "relationship_id": "earth-orbits-sol",
                "subject_object_id": "earth",
                "predicate": "orbits",
                "object_object_id": "sol",
                "source_ids": ["src-test"],
            }
        ],
        "sources": [{"source_id": "src-test", "source_type": "other", "title": "Test source"}],
        "reference_frames": [],
    }


def test_minimal_bundle_passes():
    assert validate_bundle(minimal_bundle(), SCHEMAS) == []


def test_unknown_relationship_object_is_rejected():
    bundle = minimal_bundle()
    bundle["relationships"][0]["object_object_id"] = "missing"
    assert any("unknown object_object_id" in e for e in validate_bundle(bundle, SCHEMAS))


def test_unknown_source_is_rejected():
    bundle = minimal_bundle()
    bundle["relationships"][0]["source_ids"] = ["missing-source"]
    assert any("unknown source_id" in e for e in validate_bundle(bundle, SCHEMAS))


def test_measurement_requires_uncertainty_when_reported():
    bundle = minimal_bundle()
    bundle["measurements"].append({
        "measurement_id": "earth-distance",
        "subject_object_id": "earth",
        "quantity": "distance",
        "value": 1,
        "unit": "AU",
        "method": "example",
        "source_ids": ["src-test"],
        "uncertainty_status": "reported",
    })
    assert any("uncertainty" in e for e in validate_bundle(bundle, SCHEMAS))


def test_merge_rejects_silent_overwrite():
    current = minimal_bundle()
    incoming = {"objects": [{"object_id": "sol", "canonical_name": "Sol", "object_type": "star"}]}
    with pytest.raises(ValueError, match="Conflicting"):
        merge_bundles(current, incoming)


def test_merge_is_idempotent_for_identical_records():
    current = minimal_bundle()
    merged = merge_bundles(current, minimal_bundle())
    assert merged["objects"] == current["objects"]



def test_merge_unions_provenance_without_changing_scientific_values():
    existing = minimal_bundle()
    incoming = minimal_bundle()
    existing["objects"][0]["source_ids"] = ["src-old"]
    incoming["objects"][0]["source_ids"] = ["src-new"]
    existing["measurements"] = [{
        "measurement_id": "earth-distance",
        "subject_object_id": "earth",
        "quantity": "distance",
        "value": 1.0,
        "unit": "AU",
        "method": "test method",
        "source_ids": ["src-old"],
        "uncertainty_status": "not_reported",
    }]
    incoming["measurements"] = [{
        "measurement_id": "earth-distance",
        "subject_object_id": "earth",
        "quantity": "distance",
        "value": 1.0,
        "unit": "AU",
        "method": "test method",
        "source_ids": ["src-new"],
        "uncertainty_status": "not_reported",
    }]
    incoming["sources"].append({
        "source_id": "src-new",
        "source_type": "other",
        "title": "Second test source",
    })
    existing["sources"][0]["source_id"] = "src-old"
    merged = merge_bundles(existing, incoming)
    assert merged["objects"][0]["source_ids"] == ["src-old", "src-new"]
    assert merged["measurements"][0]["source_ids"] == ["src-old", "src-new"]
