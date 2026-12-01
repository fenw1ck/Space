import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "tools" / "build-web-trajectories.py"
SPEC = importlib.util.spec_from_file_location("build_web_trajectories", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
build_playback_catalog = MODULE.build_playback_catalog


def _bundle(objects, frames):
    measurements = []
    for object_id, frame_id, epochs, offset in frames:
        for epoch in epochs:
            for quantity, delta, unit in (
                ("position_x", 0.0, "AU"), ("position_y", 1.0, "AU"),
                ("position_z", 2.0, "AU"), ("velocity_x", 3.0, "AU/day"),
                ("velocity_y", 4.0, "AU/day"), ("velocity_z", 5.0, "AU/day"),
            ):
                measurements.append({
                    "subject_object_id": object_id,
                    "reference_frame_id": frame_id,
                    "epoch": str(epoch),
                    "quantity": quantity,
                    "value": offset + delta,
                })
    return {
        "objects": [{"object_id": k, "canonical_name": v, "object_type": "other"} for k, v in objects.items()],
        "measurements": measurements,
        "sources": [],
    }


def test_browser_catalog_contains_all_three_reference_frame_views_and_prefers_hourly_moons():
    raw = "jpl-horizons-ssb-icrf-tdb"
    prefix = "jpl-horizons-relative-icrf-tdb"
    daily = _bundle(
        {"sol": "Sun", "earth": "Earth", "moon": "Moon", "jupiter": "Jupiter", "io": "Io"},
        [
            ("sol", raw, [2461000, 2461001], 0),
            ("earth", raw, [2461000, 2461001], 10),
            ("moon", raw, [2461000, 2461001], 11),
            ("jupiter", raw, [2461000, 2461001], 20),
            ("io", raw, [2461000, 2461001], 21),
            ("earth", f"{prefix}-heliocentric", [2461000, 2461001], 10),
            ("jupiter", f"{prefix}-heliocentric", [2461000, 2461001], 20),
            ("moon", f"{prefix}-earth", [2461000, 2461001], 1),
            ("io", f"{prefix}-jupiter", [2461000, 2461001], 1),
        ],
    )
    hourly = _bundle(
        {"earth": "Earth", "moon": "Moon", "jupiter": "Jupiter", "io": "Io"},
        [
            ("moon", f"{prefix}-earth", [2461000, 2461000.04], 2),
            ("io", f"{prefix}-jupiter", [2461000, 2461000.04], 3),
        ],
    )
    result = build_playback_catalog(daily, hourly)
    assert result["views"]["ssb"]["reference_frame_id"] == raw
    assert result["views"]["heliocentric"]["origin_id"] == "sol"
    assert result["views"]["planet_centered"]["earth"]["sample_interval"] == "1 h"
    moon = next(x for x in result["views"]["planet_centered"]["earth"]["bodies"] if x["id"] == "moon")
    assert moon["sample_interval"] == "1 h"
    assert moon["states"][0][1] == 2.0


def test_long_baseline_cycle_replaces_short_barycentric_window():
    raw = "jpl-horizons-ssb-icrf-tdb"
    daily = _bundle(
        {"sol": "Sun", "earth": "Earth", "moon": "Moon"},
        [
            ("sol", raw, [2461000, 2461001], 0),
            ("earth", raw, [2461000, 2461001], 10),
            ("moon", raw, [2461000, 2461001], 11),
            ("earth", "jpl-horizons-relative-icrf-tdb-heliocentric", [2461000, 2461001], 10),
        ],
    )
    hourly = _bundle(
        {"earth": "Earth", "moon": "Moon"},
        [("moon", "jpl-horizons-relative-icrf-tdb-earth", [2461000, 2461000.04], 1)],
    )
    cycle = _bundle(
        {"sol": "Sun", "earth": "Earth", "jupiter": "Jupiter"},
        [
            ("sol", raw, [2461000, 2461030, 2461060], 0),
            ("earth", raw, [2461000, 2461030, 2461060], 10),
            ("jupiter", raw, [2461000, 2461030, 2461060], 20),
        ],
    )
    result = build_playback_catalog(daily, hourly, cycle)
    barycentric = result["views"]["ssb"]
    assert barycentric["sample_interval"] == "30 d"
    assert all(len(body["states"]) == 3 for body in barycentric["bodies"])
    assert {body["id"] for body in barycentric["bodies"]} == {"sol", "earth", "jupiter"}
    heliocentric = result["views"]["heliocentric"]
    assert heliocentric["sample_interval"] == "30 d"
    jupiter = next(body for body in heliocentric["bodies"] if body["id"] == "jupiter")
    assert len(jupiter["states"]) == 3
    assert jupiter["states"][0][1] == 20.0


def test_committed_browser_playback_catalog_is_complete_and_provenanced():
    import json

    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "data" / "trajectory-playback.json").read_text(encoding="utf-8"))
    sources = {item["source_id"] for item in data["sources"]}
    views = data["views"]
    assert data["time_standard"] == "TDB"
    assert data["coordinate_axes"] == "ICRF"
    assert views["ssb"]["sample_interval"] == "30 d"
    assert views["heliocentric"]["sample_interval"] == "30 d"
    assert len(views["ssb"]["bodies"]) == 10
    assert len(views["heliocentric"]["bodies"]) == 10
    assert len(views["ssb"]["bodies"][0]["states"]) == 147
    assert set(views["planet_centered"]) == {"earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"}
    for view in (views["ssb"], views["heliocentric"], *views["planet_centered"].values()):
        for body in view["bodies"]:
            assert body["states"]
            assert all(len(row) == 7 for row in body["states"])
            assert body["states"] == sorted(body["states"], key=lambda row: row[0])
            assert set(body["source_ids"]).issubset(sources)
