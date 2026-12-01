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
    assert report["near_apastron_estimate"]["angular_departure_at_2038_mas"] < report["worst_case_periastron_bound"]["angular_departure_at_2038_mas"]
    assert report["near_apastron_estimate"]["curvature_accumulated_during_2026_2038_au"] < 0.001
