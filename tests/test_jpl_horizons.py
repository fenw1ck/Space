from datetime import datetime, timezone
from pathlib import Path

import pytest

from space_model.sources.jpl_horizons import HorizonsError, normalize_vectors, parse_vector_rows
from space_model.validation import validate_bundle

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "model" / "schema"

SAMPLE = """header text
$$SOE
2461133.052083333, A.D. 2026-Apr-02 13:15:00.0000, -1.35E+00, -6.58E+00, -3.55E+00, 9.39E-01, 5.24E-02, 3.42E-02,
2461134.052083333, A.D. 2026-Apr-03 13:15:00.0000, -1.25E+00, -6.48E+00, -3.45E+00, 9.49E-01, 5.34E-02, 3.52E-02,
$$EOE
footer text
"""


def test_parse_horizons_vector_rows():
    rows = parse_vector_rows(SAMPLE)
    assert len(rows) == 2
    assert rows[0]["jd_tdb"] == 2461133.052083333
    assert rows[0]["components"]["x"] == -1.35
    assert rows[0]["components"]["vz"] == 0.0342


def test_horizons_rows_require_markers_and_numeric_columns():
    with pytest.raises(HorizonsError, match="markers"):
        parse_vector_rows("no table")
    with pytest.raises(HorizonsError, match="Invalid numeric"):
        marker = chr(36) * 2
        parse_vector_rows(f"{marker}SOE\nbad, date, x, y, z, vx, vy, vz\n{marker}EOE")


def test_horizons_normalization_records_frame_source_and_measurements():
    response = {
        "url": "https://ssd.jpl.nasa.gov/api/horizons.api?COMMAND=399",
        "request": {
            "command": "399",
            "center": "500@0",
            "start_time": "2026-04-02",
            "stop_time": "2026-04-03",
            "step_size": "1 d",
        },
        "payload": {
            "signature": {"source": "NASA/JPL Horizons API", "version": "1.0"},
            "result": SAMPLE,
        },
    }
    bundle = normalize_vectors(
        response, "solar.earth", "Earth", "planet",
        datetime(2026, 4, 4, tzinfo=timezone.utc),
    )
    assert len(bundle["measurements"]) == 12
    assert bundle["measurements"][0]["quantity"] == "position_x"
    assert bundle["measurements"][3]["quantity"] == "velocity_x"
    assert bundle["measurements"][0]["unit"] == "AU"
    assert bundle["measurements"][3]["unit"] == "AU/d"
    assert bundle["measurements"][0]["epoch"] == "2461133.052083333"
    assert bundle["reference_frames"][0]["coordinate_system"] == "ICRF"
    assert bundle["relationships"][0]["object_object_id"] == "solar-system-barycenter"
    assert validate_bundle(bundle, SCHEMAS) == []
