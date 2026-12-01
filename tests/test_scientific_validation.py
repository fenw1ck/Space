from space_model.validation import _state_vector_errors


def _fixture():
    frame = {
        "reference_frame_id": "jpl-horizons-ssb-icrf-tdb",
        "coordinate_system": "ICRF",
        "time_standard": "TDB",
        "units": {"position": "AU", "velocity": "AU/d"},
    }
    source = {
        "source_id": "horizons-source",
        "uri": "https://ssd.jpl.nasa.gov/api/horizons.api?fixture=1",
        "accessed_at": "2026-12-01T12:00:00+00:00",
    }
    components = (
        ("position_x", "AU"), ("position_y", "AU"), ("position_z", "AU"),
        ("velocity_x", "AU/d"), ("velocity_y", "AU/d"), ("velocity_z", "AU/d"),
    )
    records = [
        {
            "measurement_id": f"earth.{quantity}",
            "subject_object_id": "earth",
            "quantity": quantity,
            "value": 1.0,
            "unit": unit,
            "method": "JPL Horizons geometric state vector",
            "reference_frame_id": frame["reference_frame_id"],
            "epoch": "2461375.5",
            "source_ids": ["horizons-source"],
        }
        for quantity, unit in components
    ]
    return records, {frame["reference_frame_id"]: frame}, {"horizons-source": source}


def test_complete_horizons_state_vector_passes_semantic_validation():
    records, frames, sources = _fixture()
    assert _state_vector_errors(records, frames, sources) == []


def test_incomplete_state_vector_is_rejected():
    records, frames, sources = _fixture()
    records.pop()
    errors = _state_vector_errors(records, frames, sources)
    assert any("missing components velocity_z" in error for error in errors)


def test_horizons_component_unit_must_match_component_dimension():
    records, frames, sources = _fixture()
    records[0]["unit"] = "km"
    errors = _state_vector_errors(records, frames, sources)
    assert any("position_x must use AU" in error for error in errors)


def test_tdb_state_vector_epoch_must_be_finite_julian_date():
    records, frames, sources = _fixture()
    records[0]["epoch"] = "nan"
    errors = _state_vector_errors(records, frames, sources)
    assert any("finite Julian Date" in error for error in errors)


def test_duplicate_component_at_same_epoch_is_rejected():
    records, frames, sources = _fixture()
    records.append(dict(records[0], measurement_id="earth.position_x.duplicate"))
    errors = _state_vector_errors(records, frames, sources)
    assert any("duplicate position_x component" in error for error in errors)


def test_horizons_source_must_retain_uri_and_retrieval_time():
    records, frames, sources = _fixture()
    sources["horizons-source"].pop("uri")
    errors = _state_vector_errors(records, frames, sources)
    assert any("must retain its URI and retrieval timestamp" in error for error in errors)
