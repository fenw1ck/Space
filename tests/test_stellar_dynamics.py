import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "review-stellar-dynamics.py"
SPEC = importlib.util.spec_from_file_location("review_stellar_dynamics", SCRIPT)
DYNAMICS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DYNAMICS)


def test_bright_star_cstar_is_descriptive_not_an_applicable_nss_gate():
    epsilon = DYNAMICS.cstar({
        "phot_g_mean_mag": "3.465752",
        "bp_rp": "1.1402977",
        "phot_bp_rp_excess_factor": "1.198171",
    })
    tau = DYNAMICS.cstar({
        "phot_g_mean_mag": "3.3003998",
        "bp_rp": "1.0512211",
        "phot_bp_rp_excess_factor": "1.1578794",
    })
    assert epsilon["sigma_gate_applicable"] is False
    assert tau["sigma_gate_applicable"] is False
    assert epsilon["gate_result"] == "not_applicable_G_le_4_saturation_limit"
    assert tau["gate_result"] == "not_applicable_G_le_4_saturation_limit"
    assert abs(epsilon["C_star"] - (-0.0322338)) < 1e-6
    assert abs(tau["C_star"] - (-0.0637764)) < 1e-6


def test_proxima_wide_orbit_curvature_is_negligible_and_bounded():
    report = DYNAMICS.proxima_bound()
    assert report["decision"] == "negligible_for_parsec_scale_playback"
    assert report["worst_case_periastron_bound"]["angular_departure_at_2038_mas"] < 1.0
    assert report["current_orbit_phase_estimate"]["angular_departure_at_2038_mas"] < report["worst_case_periastron_bound"]["angular_departure_at_2038_mas"]
    assert report["current_orbit_phase_estimate"]["curvature_accumulated_during_2026_2038_au"] < 0.001
    assert report["assumptions"]["Alpha_Cen_AB_mass_solar"] == 1.988

def test_61_cyg_orbit_matches_gaia_dr3_position_and_proper_motion():
    a = {
        "ra": "316.7484792940004", "dec": "38.76386244649797",
        "parallax": "285.99494829578117", "phot_g_mean_mag": "4.766713", "pmra": "4164.2086922846665",
        "pmdec": "3249.613883848584", "pmra_error": "0.055289943", "pmdec_error": "0.055022996",
    }
    b = {
        "ra": "316.753662752556", "dec": "38.75607277205679",
        "parallax": "286.0053518616485", "phot_g_mean_mag": "5.4506445", "pmra": "4105.976428209489",
        "pmdec": "3155.9416398273515", "pmra_error": "0.025807729", "pmdec_error": "0.026797226",
    }
    review = DYNAMICS.orbit_61_cyg_review(a, b)
    gaia = review["gaia_dr3_j2016_validation"]
    assert abs(gaia["separation_residual_mas"]) < 1
    assert abs(gaia["position_angle_residual_deg"]) < 0.01
    assert abs(gaia["delta_pmra_residual_mas_yr"]) < 2.0
    assert abs(gaia["delta_pmdec_residual_mas_yr"]) < 0.2
    assert abs(gaia["delta_pmra_residual_in_gaia_formal_sigma"]) > 20
    assert gaia["periastron_epoch_marginal_1sigma_phase_sensitivity_years"] > 3.0
    assert gaia["gaia_G_magnitude_A"] < 6.0
    assert gaia["gaia_G_magnitude_B"] < 6.0
    assert "bright Gaia sources" in gaia["bright_source_astrometry_caveat"]
    assert review["status"].startswith("2025_relative_position_and_RV_validated")


def test_61_cyg_orbital_curvature_is_material_for_component_astrometry():
    a = {
        "ra": "316.7484792940004", "dec": "38.76386244649797",
        "parallax": "285.99494829578117", "phot_g_mean_mag": "4.766713", "pmra": "4164.2086922846665",
        "pmdec": "3249.613883848584", "pmra_error": "0.055289943", "pmdec_error": "0.055022996",
    }
    b = {
        "ra": "316.753662752556", "dec": "38.75607277205679",
        "parallax": "286.0053518616485", "phot_g_mean_mag": "5.4506445", "pmra": "4105.976428209489",
        "pmdec": "3155.9416398273515", "pmra_error": "0.025807729", "pmdec_error": "0.026797226",
    }
    review = DYNAMICS.orbit_61_cyg_review(a, b)
    for mass_case in review["component_curvature_sensitivity"]["mass_ratio_cases"].values():
        for component in ("A", "B"):
            assert mass_case["component_departure_from_J2016_tangent"]["2038"][component]["departure_sky_mas"] > 50


def test_61_cyg_epoch_matched_b_radial_velocities_reproduce_orbit():
    report = DYNAMICS.epoch_spectroscopy_review()
    assert report["status"] == "epoch_matched_spectroscopy_reviewed"
    assert report["source_rows"]["61_Cyg_B"] >= 150
    residual = report["B_component_epoch_residual"]
    assert residual["sign_assessment"] == "add_RVZP_to_published_RVel"
    assert residual["plus_to_minus_rms_ratio"] < 0.01
    assert abs(residual["plus_sign"]["weighted_mean"]) < 20.0
    assert residual["plus_sign"]["rms_about_zero"] < 10.0
    gaia = report["gaia_mean_absolute_rv_crosscheck"]
    assert abs(gaia["B_mean_minus_orbit_prediction_m_s"]) < 50.0


def test_epsilon_and_tau_planet_scenarios_have_mas_scale_reflex_motion():
    epsilon = DYNAMICS.reflex_window_scale(
        0.78, 3.48, 0.847, 1000.0 / 310.5
    )
    tau_low = DYNAMICS.reflex_window_scale(
        1.0, 5.0, 0.900, 1000.0 / 273.81
    )
    tau_high = DYNAMICS.reflex_window_scale(
        2.0, 5.0, 0.900, 1000.0 / 273.81
    )
    assert 0.8 < epsilon["reflex_semimajor_axis_mas"] < 1.1
    assert 0.5 < epsilon["max_departure_from_midpoint_tangent_at_window_edge_mas"] < 0.8
    assert 1.3 < tau_low["reflex_semimajor_axis_mas"] < 1.7
    assert 2.6 < tau_high["reflex_semimajor_axis_mas"] < 3.2
    assert tau_high["max_departure_from_midpoint_tangent_at_window_edge_mas"] > tau_low["max_departure_from_midpoint_tangent_at_window_edge_mas"]
