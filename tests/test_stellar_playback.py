import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "build-stellar-playback.py"
SPEC = importlib.util.spec_from_file_location("build_stellar_playback", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

VALIDATOR_PATH = ROOT / "tools" / "validate-stellar-references.py"
VALIDATOR_SPEC = importlib.util.spec_from_file_location("validate_stellar_references", VALIDATOR_PATH)
VALIDATOR = importlib.util.module_from_spec(VALIDATOR_SPEC)
VALIDATOR_SPEC.loader.exec_module(VALIDATOR)


def source_bundle():
    return json.loads((ROOT / "data" / "stellar-catalog.json").read_text(encoding="utf-8"))


def test_distance_posterior_uses_parallax_likelihood_and_returns_ordered_interval():
    result = MODULE.distance_posterior(100.0, 0.1)
    assert result["q16_pc"] < result["median_pc"] < result["q84_pc"]
    assert 9.9 < result["median_pc"] < 10.1


def test_joint_gaia_covariance_uses_all_correlations_and_is_positive_definite():
    bundle = source_bundle()
    star = bundle["objects"][0]
    rows = MODULE._rows_for_star(bundle, star["object_id"])
    _, covariance = MODULE._astrometric_covariance(rows)
    assert covariance.shape == (5, 5)
    assert np.allclose(covariance, covariance.T)
    assert np.linalg.eigvalsh(covariance).min() > 0
    assert covariance[0, 1] != 0
    assert covariance[2, 3] != 0


def test_missing_zero_point_inputs_are_not_filled_with_global_constant():
    result = MODULE.source_parallax_zero_point({}, 10.0, 20.0)
    assert result["status"] == "not_applied_missing_calibration_inputs"
    assert result["zero_point_mas"] is None


def test_committed_stellar_playback_has_3d_posterior_state_samples():
    artifact = MODULE.build_stellar_playback(source_bundle())
    assert len(artifact["stars"]) == 10
    assert artifact["schema_version"] == "2.0.0"
    assert artifact["reference_frame"]["reference_epoch"] == "J2016.0"
    assert artifact["reference_frame"]["time_standard"] == "TCB"
    assert artifact["uncertainty_model"]["sample_count"] == MODULE.STATE_SAMPLE_COUNT
    for star in artifact["stars"]:
        assert star["gaia_dr3_source_id"]
        assert len(star["position_icrs_pc"]) == 3
        assert len(star["position_uncertainty_3d"]["position_covariance_pc2"]) == 3
        assert len(star["position_uncertainty_3d"]["principal_axis_variances_pc2"]) == 3
        assert len(star["state_samples_pc_pcyr"]) == MODULE.STATE_SAMPLE_COUNT
        assert all(len(sample) == 6 for sample in star["state_samples_pc_pcyr"])
        assert star["distance_posterior"]["q16_pc"] < star["distance_posterior"]["median_pc"] < star["distance_posterior"]["q84_pc"]
        assert star["proper_motion"]["reference_epoch"] == "J2016.0"
        assert star["sources"]


def test_epoch_propagation_uses_3d_velocity_samples_and_radial_velocity_status():
    artifact = MODULE.build_stellar_playback(source_bundle())
    star = artifact["stars"][0]
    states = np.asarray(star["state_samples_pc_pcyr"])
    position_2016 = states[:, :3]
    position_2116 = states[:, :3] + states[:, 3:] * 100.0
    assert not np.allclose(position_2016.mean(axis=0), position_2116.mean(axis=0))
    # A 0 +/- 0 placeholder is not treated as a measured zero radial velocity.
    wolf = next(item for item in artifact["stars"] if item["display_name"] == "Wolf 359")
    assert wolf["radial_velocity"]["status"] == "unavailable"


def test_artifact_records_exact_canonical_source_bundle_fingerprint():
    bundle = source_bundle()
    artifact = MODULE.build_stellar_playback(bundle)
    expected = hashlib.sha256(
        json.dumps(bundle, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    assert artifact["source_bundle_sha256"] == expected


def test_builder_output_is_deterministic():
    bundle = source_bundle()
    first = MODULE.build_stellar_playback(bundle)
    second = MODULE.build_stellar_playback(bundle)
    assert first == second

def test_epoch_propagation_matches_independent_hipparcos_reference_positions():
    artifact = MODULE.build_stellar_playback(source_bundle())
    references = json.loads((ROOT / "data" / "stellar-reference-checks.json").read_text(encoding="utf-8"))
    stars_by_gaia = {star["gaia_dr3_source_id"]: star for star in artifact["stars"]}
    angular_limit = references["comparison_method"]["tolerances"]["angular_separation_arcsec"]
    parallax_limit = references["comparison_method"]["tolerances"]["parallax_difference_mas"]
    for reference in references["references"]:
        star = stars_by_gaia[reference["gaia_dr3_source_id"]]
        states = np.asarray(star["state_samples_pc_pcyr"])
        dt = reference["epoch_julian_year"] - MODULE.REFERENCE_EPOCH
        positions = states[:, :3] + states[:, 3:] * dt
        median_position = np.median(positions, axis=0)
        ra = np.degrees(np.arctan2(median_position[1], median_position[0])) % 360.0
        dec = np.degrees(np.arctan2(median_position[2], np.hypot(median_position[0], median_position[1])))
        ra1, dec1 = np.radians(ra), np.radians(dec)
        ra2, dec2 = np.radians(reference["ra_icrs_deg"]), np.radians(reference["dec_icrs_deg"])
        cosine = np.sin(dec1)*np.sin(dec2) + np.cos(dec1)*np.cos(dec2)*np.cos(ra1-ra2)
        separation_arcsec = np.degrees(np.arccos(np.clip(cosine,-1.0,1.0))) * 3600.0
        assert separation_arcsec <= angular_limit, (reference["name"], separation_arcsec, ra, dec, reference["ra_icrs_deg"], reference["dec_icrs_deg"])
        assert abs(star["corrected_parallax_mas"]-reference["parallax_mas"]) <= parallax_limit, reference["name"]

def test_gaia_source_specific_zero_point_recipe_runs_inside_valid_domain():
    five_parameter = MODULE.source_parallax_zero_point({
        "astrometric_params_solved": 31,
        "phot_g_mean_mag": 12.0,
        "nu_eff_used_in_astrometry": 1.5,
        "pseudocolour": None,
    }, 120.0, -25.0)
    assert five_parameter["status"] == "applied"
    assert np.isfinite(five_parameter["zero_point_mas"])
    six_parameter = MODULE.source_parallax_zero_point({
        "astrometric_params_solved": 95,
        "phot_g_mean_mag": 12.0,
        "nu_eff_used_in_astrometry": None,
        "pseudocolour": 1.5,
    }, 120.0, -25.0)
    assert six_parameter["status"] == "applied"
    assert np.isfinite(six_parameter["zero_point_mas"])


def test_independent_hipparcos_validation_covers_every_available_reference():
    playback = MODULE.build_stellar_playback(source_bundle())
    references = json.loads((ROOT / "data" / "stellar-reference-checks.json").read_text(encoding="utf-8"))
    report = VALIDATOR.build_validation_report(playback, references)
    assert report["coverage"]["gaia_star_count"] == 10
    assert report["coverage"]["hipparcos_comparisons"] == 8
    assert {item["name"] for item in report["astrometry"]} == {
        "Proxima Centauri", "Barnard's Star", "Lalande 21185", "Ross 128",
        "Epsilon Eridani", "Tau Ceti", "61 Cygni A", "61 Cygni B",
    }
    assert {item["name"] for item in report["coverage"]["stars_without_hipparcos_I_239_record"]} == {
        "Wolf 359", "Teegarden's Star",
    }
    assert all(np.isfinite(item["angular_separation_arcsec"]) for item in report["astrometry"])
    assert all(np.isfinite(item["parallax_residual_in_combined_sigma"]) for item in report["astrometry"])


def test_independent_spectroscopic_validation_covers_all_valid_gaia_rvs():
    playback = MODULE.build_stellar_playback(source_bundle())
    references = json.loads((ROOT / "data" / "stellar-reference-checks.json").read_text(encoding="utf-8"))
    report = VALIDATOR.build_validation_report(playback, references)
    assert report["coverage"]["independent_radial_velocity_comparisons"] == 5
    assert report["coverage"]["stars_with_missing_gaia_radial_velocity"] == 5
    assert {item["name"] for item in report["radial_velocities"]} == {
        "Proxima Centauri", "Barnard's Star", "Lalande 21185", "61 Cygni A", "61 Cygni B",
    }
    lalande = next(item for item in report["radial_velocities"] if item["name"] == "Lalande 21185")
    assert lalande["residual_in_combined_formal_sigma"] is None
    assert lalande["status"] == "residual_only_reference_uncertainty_unavailable"


def test_validation_quantifies_systematic_missing_rv_and_binary_sensitivity_without_rewriting_measurements():
    playback = MODULE.build_stellar_playback(source_bundle())
    references = json.loads((ROOT / "data" / "stellar-reference-checks.json").read_text(encoding="utf-8"))
    report = VALIDATOR.build_validation_report(playback, references)
    assert report["systematic_sensitivity"]["parallax_zero_point_model_sigma_mas"] == 0.02
    assert all(item["maximum_absolute_line_of_sight_displacement_pc"] > 0 for item in report["missing_radial_velocity_sensitivity"])
    high_ruwe = {item["name"] for item in report["binary_and_astrometric_quality_diagnostics"] if item["review_status"] == "high_ruwe_review"}
    assert high_ruwe == {"Epsilon Eridani", "Tau Ceti"}
    assert all("not applied" in item["interpretation"].lower() for item in report["binary_and_astrometric_quality_diagnostics"])
