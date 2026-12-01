import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "build-stellar-playback.py"
SPEC = importlib.util.spec_from_file_location("build_stellar_playback", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_distance_posterior_uses_parallax_likelihood_and_returns_ordered_interval():
    result = MODULE.distance_posterior(100.0, 0.1)
    assert result["q16_pc"] < result["median_pc"] < result["q84_pc"]
    assert 9.9 < result["median_pc"] < 10.1


def test_committed_stellar_playback_is_separate_and_provenanced():
    source = json.loads((ROOT / "data" / "stellar-catalog.json").read_text(encoding="utf-8"))
    artifact = MODULE.build_stellar_playback(source)
    assert len(artifact["stars"]) == 10
    assert artifact["source_artifact"] == "data/stellar-catalog.json"
    assert artifact["reference_frame"]["reference_epoch"] == "J2016.0"
    assert artifact["reference_frame"]["time_standard"] == "TCB"
    assert artifact["distance_model"]["parallax_zero_point"].startswith("Not corrected")
    assert all(star["gaia_dr3_source_id"] for star in artifact["stars"])
    assert all(len(star["position_icrs_pc"]) == 3 for star in artifact["stars"])
    assert all(star["distance_posterior"]["q16_pc"] < star["distance_posterior"]["median_pc"] < star["distance_posterior"]["q84_pc"] for star in artifact["stars"])
    assert all(star["proper_motion"]["reference_epoch"] == "J2016.0" for star in artifact["stars"])
    assert all(star["sources"] for star in artifact["stars"])


def test_builder_output_is_deterministic():
    source = json.loads((ROOT / "data" / "stellar-catalog.json").read_text(encoding="utf-8"))
    first = MODULE.build_stellar_playback(source)
    second = MODULE.build_stellar_playback(source)
    assert first == second
