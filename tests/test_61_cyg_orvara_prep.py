import importlib.util
from pathlib import Path

module_path = Path(__file__).resolve().parents[1] / "tools" / "prepare_61cyg_orvara_inputs.py"
spec = importlib.util.spec_from_file_location("prepare_61cyg_orvara_inputs", module_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

convert_position_angle_to_companion_relative_primary = module.convert_position_angle_to_companion_relative_primary


def test_table2_position_angle_is_passed_through_for_companion_a_from_primary_b():
    assert convert_position_angle_to_companion_relative_primary(332.5743) == 332.5743
    assert convert_position_angle_to_companion_relative_primary(152.5) == 152.5
    assert convert_position_angle_to_companion_relative_primary(360.0) == 0.0

def test_published_orbit_geometry_matches_gaia_epoch_reference():
    import math

    eccentricity = 0.4424
    omega = math.radians(150.61)
    params = (
        0.6289,
        0.6771,
        86.76,
        math.sqrt(eccentricity) * math.sin(omega),
        math.sqrt(eccentricity) * math.cos(omega),
        math.radians(52.99),
        math.radians(355.73),
        math.radians(313.66),
    )
    analysis_path = Path(__file__).resolve().parents[1] / "tools" / "analyze_61cyg_orvara_chain.py"
    analysis_spec = importlib.util.spec_from_file_location("analyze_61cyg_orvara_chain", analysis_path)
    analysis_module = importlib.util.module_from_spec(analysis_spec)
    analysis_spec.loader.exec_module(analysis_module)
    separation, position_angle = analysis_module.relative_position(
        params, 2457389.0, 286.006
    )
    assert abs(float(separation) - 31.5950645) < 0.0001
    assert abs(float(position_angle) - 332.5716293) < 0.0001


def test_orbital_velocity_uses_au_per_year_to_m_s_conversion():
    analysis_path = Path(__file__).resolve().parents[1] / "tools" / "analyze_61cyg_orvara_chain.py"
    analysis_spec = importlib.util.spec_from_file_location("analyze_61cyg_orvara_chain_velocity", analysis_path)
    analysis_module = importlib.util.module_from_spec(analysis_spec)
    analysis_spec.loader.exec_module(analysis_module)

    # Equal masses, 1 AU relative semimajor axis, circular edge-on orbit:
    # each component has a 0.5 AU barycentric semimajor axis.
    params = (1.0, 1.0, 1.0, 0.0, 0.0, 1.5707963267948966, 0.0, 0.0)
    velocity = analysis_module.predict_radial_velocity_component(params, 2455197.5, "B")
    period_years = (1.0 / 2.0) ** 0.5
    expected = 2.0 * 3.141592653589793 * 0.5 / period_years * analysis_module.AU_PER_YEAR_TO_M_S
    assert abs(float(velocity) - expected) < 1e-8


def test_julian_epoch_converts_to_julian_date_at_j2016():
    analysis_path = Path(__file__).resolve().parents[1] / "tools" / "analyze_61cyg_orvara_chain.py"
    analysis_spec = importlib.util.spec_from_file_location("analyze_61cyg_orvara_chain_epoch", analysis_path)
    analysis_module = importlib.util.module_from_spec(analysis_spec)
    analysis_spec.loader.exec_module(analysis_module)
    assert float(analysis_module.decimal_jyear_to_jd(2016.0)) == 2457389.0

def test_published_orbit_matches_2016_table2_astrometry_and_gaia_relative_pm():
    import json
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    validator_path = root / "tools" / "validate_61cyg_orvara_preflight.py"
    validator_spec = importlib.util.spec_from_file_location("validate_61cyg_orvara_preflight", validator_path)
    validator = importlib.util.module_from_spec(validator_spec)
    validator_spec.loader.exec_module(validator)

    report = validator.validate_geometry(root / "data")
    assert abs(report["relative_astrometry"]["position_angle_residual_deg"]) < 0.01
    assert abs(report["relative_astrometry"]["separation_residual_arcsec"]) < 0.005
    assert abs(report["relative_proper_motion"]["east_residual_mas_per_year"]) < 3.0
    assert abs(report["relative_proper_motion"]["north_residual_mas_per_year"]) < 3.0
