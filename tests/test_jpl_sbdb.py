from datetime import datetime, timezone
from pathlib import Path

from space_model.sources.jpl_sbdb import normalize_sbdb
from space_model.validation import validate_bundle

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "model" / "schema"


def test_sbdb_normalization_preserves_orbit_epoch_uncertainty_and_provenance():
    response = {
        "url": "https://ssd-api.jpl.nasa.gov/sbdb.api?sstr=Eros",
        "payload": {
            "object": {
                "spkid": "2000433",
                "fullname": "433 Eros (A898 PA)",
                "des": "433",
                "des_alt": ["1898 DQ"],
                "kind": "an",
                "soln_date": "2026-01-01",
            },
            "orbit": {
                "epoch": 2460000.5,
                "elements": [
                    {"name": "a", "label": "a", "value": "1.458", "sigma": "0.00001", "units": "au"},
                    {"name": "e", "label": "e", "value": "0.223", "sigma": None, "units": ""},
                    {"name": "i", "label": "i", "value": "10.8", "sigma": "0.001", "units": "deg"},
                ],
            },
        },
    }
    bundle = normalize_sbdb(response, datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert bundle["objects"][1]["object_id"] == "jpl.spk.2000433"
    assert bundle["objects"][1]["object_type"] == "small_solar_system_body"
    assert bundle["measurements"][0]["quantity"] == "semi_major_axis"
    assert bundle["measurements"][0]["reference_frame_id"] == bundle["reference_frames"][0]["reference_frame_id"]
    assert bundle["relationships"][0]["object_object_id"] == "sol"
    assert bundle["measurements"][0]["epoch"] == "2460000.5"
    assert bundle["measurements"][0]["uncertainty"]["upper"] == 0.00001
    assert bundle["measurements"][1]["uncertainty_status"] == "not_reported"
    assert bundle["measurements"][1]["unit"] == "1"
    assert validate_bundle(bundle, SCHEMAS) == []


def test_sbdb_classifies_comets_separately():
    response = {
        "url": "https://ssd-api.jpl.nasa.gov/sbdb.api?sstr=Halley",
        "payload": {
            "object": {"spkid": "1000012", "fullname": "1P/Halley", "des": "1P", "kind": "cn"},
            "orbit": {"epoch": 2450000.5, "elements": []},
        },
    }
    bundle = normalize_sbdb(response)
    assert bundle["objects"][1]["object_type"] == "comet"
    assert validate_bundle(bundle, SCHEMAS) == []
