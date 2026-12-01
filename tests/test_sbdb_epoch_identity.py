from datetime import datetime, timezone

import pytest

from space_model.ingest import merge_bundles
from space_model.sources.jpl_sbdb import normalize_sbdb


ACCESSED_AT = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def _response(epoch, semi_major_axis):
    return {
        "url": "https://ssd-api.jpl.nasa.gov/sbdb.api?sstr=433",
        "payload": {
            "object": {
                "spkid": "2000433",
                "fullname": "433 Eros",
                "des": "433",
                "des_alt": [],
                "kind": "an",
                "soln_date": "2026-11-01",
            },
            "orbit": {
                "epoch": epoch,
                "equinox": "J2000",
                "elements": [
                    {"name": "a", "value": str(semi_major_axis), "units": "AU", "sigma": "0.0001"}
                ],
            },
        },
    }


def test_sbdb_measurement_identity_includes_orbit_epoch():
    first = normalize_sbdb(_response(2461375.5, 1.46), ACCESSED_AT)
    second = normalize_sbdb(_response(2461405.5, 1.47), ACCESSED_AT)

    first_id = first["measurements"][0]["measurement_id"]
    second_id = second["measurements"][0]["measurement_id"]
    assert first_id != second_id
    assert "2461375.5" in first_id
    assert "2461405.5" in second_id

    merged = merge_bundles(first, second)
    assert len(merged["measurements"]) == 2


def test_changed_sbdb_solution_at_same_epoch_is_a_merge_conflict():
    original = normalize_sbdb(_response(2461375.5, 1.46), ACCESSED_AT)
    revised = normalize_sbdb(_response(2461375.5, 1.47), ACCESSED_AT)

    with pytest.raises(ValueError, match="Conflicting measurements record"):
        merge_bundles(original, revised)
