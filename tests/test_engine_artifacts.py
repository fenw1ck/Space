"""Checks that the browser engine's generated files match their sources."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_tool(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_is_current():
    manifest_tool = _load_tool("build-browser-manifest")
    assert (ROOT / "data/manifest.json").read_text(encoding="utf-8") == manifest_tool.render(ROOT), (
        "data/manifest.json is stale; run python tools/build-browser-manifest.py"
    )


def test_interpolation_parity_fixture_matches_python_reference():
    fixtures_tool = _load_tool("build-engine-fixtures")
    playback = json.loads((ROOT / "data/trajectory-playback.json").read_text(encoding="utf-8"))
    stored = json.loads((ROOT / "tests/fixtures/engine/interpolation-parity.json").read_text(encoding="utf-8"))
    assert stored == json.loads(json.dumps(fixtures_tool.interpolation_fixture(playback))), (
        "Interpolation fixture is stale; run python tools/build-engine-fixtures.py"
    )


def test_leap_second_table_is_well_formed():
    table = json.loads((ROOT / "data/time/leap-seconds.json").read_text(encoding="utf-8"))
    entries = table["entries"]
    assert entries[0] == {"year": 1972, "month": 1, "tai_minus_utc_s": 10.0}
    starts = [(e["year"], e["month"]) for e in entries]
    assert starts == sorted(set(starts))
    assert all(e["month"] in (1, 7) for e in entries[1:])
    values = [e["tai_minus_utc_s"] for e in entries]
    assert all(b - a == 1.0 for a, b in zip(values, values[1:]))
    assert table["valid_until_utc"] >= "2017-01-01"
