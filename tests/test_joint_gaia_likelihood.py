import numpy as np
import pytest
from tools.joint_gaia_likelihood import (
    build_joint_source_covariance, transform_joint_covariance,
    inflate_covariance_once, gaussian_log_likelihood,
    marginalize_linear_nuisance, scenario_set,
)


def cov(scales):
    return np.diag(np.asarray(scales, dtype=float)**2)


def test_zero_cross_source_transform_includes_both_parallaxes():
    a, b = cov([1,2,3,4,5]), cov([2,3,4,5,6])
    result = transform_joint_covariance(build_joint_source_covariance(a,b))
    assert result.shape == (8, 8)
    assert np.allclose(result, np.diag([5,13,9,16,16,25,25,36]))


@pytest.mark.parametrize("scenario", scenario_set(), ids=lambda x: x.name)
def test_scenarios_are_positive_definite(scenario):
    a, b = cov([1,2,3,4,5]), cov([2,3,4,5,6])
    joint = build_joint_source_covariance(a,b,scenario.standardized_cross_source)
    transformed = transform_joint_covariance(joint)
    assert np.linalg.eigvalsh(joint).min() > 0
    assert np.linalg.eigvalsh(transformed).min() > 0


def test_rejects_invalid_cross_source_matrix():
    a = cov([1,2,3,4,5])
    with pytest.raises(ValueError, match="spectral norm"):
        build_joint_source_covariance(a,a,np.eye(5))


def test_inflation_is_once_and_scales_variance():
    c = cov([1,2,3,4,5])
    inflated = inflate_covariance_once(c,1.37)
    assert np.allclose(inflated,c*1.37**2)
    with pytest.raises(ValueError,match="twice"):
        inflate_covariance_once(inflated,1.37,already_inflated=True)


def test_normalized_gaussian_likelihood():
    c = cov([1,2,3])
    value = gaussian_log_likelihood(np.zeros(3),c)
    expected = -0.5*(np.linalg.slogdet(c)[1]+3*np.log(2*np.pi))
    assert value == pytest.approx(expected)



def test_orbit_nuisance_design_encodes_shared_parallax_and_barycentric_pm():
    from tools.joint_gaia_likelihood import build_orbit_nuisance_design
    design = build_orbit_nuisance_design(10., -20., 0.3, -0.4, -0.1, 0.2)
    assert design.shape == (8, 3)
    assert design[:, 0] == pytest.approx([10., -20., 1., 1., 0.3, -0.4, -0.1, 0.2])
    assert design[:, 1] == pytest.approx([0., 0., 0., 0., 1., 0., 1., 0.])
    assert design[:, 2] == pytest.approx([0., 0., 0., 0., 0., 1., 0., 1.])


def test_orbit_nuisance_design_rejects_nonfinite_coefficients():
    from tools.joint_gaia_likelihood import build_orbit_nuisance_design
    with pytest.raises(ValueError, match="finite"):
        build_orbit_nuisance_design(np.nan, 0., 0., 0., 0., 0.)

def test_linear_nuisance_marginalization_matches_analytic_projection():
    c = np.diag([1.0, 2.0, 3.0, 4.0])
    x = np.array([[1.,0.], [1.,1.], [1.,2.], [1.,3.]])
    beta_true = np.array([2.0, -0.5])
    residual = x @ beta_true + np.array([0.1,-0.2,0.05,0.15])
    result = marginalize_linear_nuisance(residual, x, c)
    beta = result["nuisance_mle"]
    assert beta == pytest.approx(np.linalg.solve(x.T @ np.linalg.solve(c,x),
                                                   x.T @ np.linalg.solve(c,residual)))
    fitted = residual - x @ beta
    assert result["chi_square"] == pytest.approx(fitted @ np.linalg.solve(c,fitted))
    assert result["degrees_of_freedom"] == 2
    assert np.isfinite(result["log_likelihood"])


def test_linear_nuisance_rejects_rank_deficient_design():
    x = np.ones((4,2))
    with pytest.raises(ValueError, match="positive definite"):
        marginalize_linear_nuisance(np.ones(4), x, np.eye(4))


def test_retrieved_61_cygni_source_covariances_preserve_full_correlations():
    # Gaia DR3 covariance_5x5 values from the committed source audit.
    a = np.array([
        [0.0015023693833681002,-0.00014683268574644466,-0.0003616657526295286,0.0002721128595670834,-0.0001683111778449904],
        [-0.00014683268574644466,0.0023518761768533156,0.0006268387939503249,-0.0005056528711783077,-0.0009050278132979757],
        [-0.0003616657526295286,0.0006268387939503249,0.0035876841513983997,-0.0011708823535462713,0.0001376988196006466],
        [0.0002721128595670834,-0.0005056528711783077,-0.0011708823535462713,0.003056977796943249,9.274387492618753e-06],
        [-0.0001683111778449904,-0.0009050278132979757,0.0001376988196006466,9.274387492618753e-06,0.003027530088816016],
    ])
    b = np.array([
        [0.00035997366651278407,-9.174601693753936e-05,-4.034989961581976e-05,3.761003524535352e-06,3.309721692809727e-05],
        [-9.174601693753936e-05,0.000536630985098209,0.0001365822577561713,1.0334510458184161e-05,-0.00015570540014238628],
        [-4.034989961581976e-05,0.0001365822577561713,0.000837537838540516,-0.00014131589005404637,-3.7543733356972665e-05],
        [3.761003524535352e-06,1.0334510458184161e-05,-0.00014131589005404637,0.0006660388761374411,-0.00011292912068387503],
        [3.309721692809727e-05,-0.00015570540014238628,-3.7543733356972665e-05,-0.00011292912068387503,0.0007180913212950761],
    ])
    joint = build_joint_source_covariance(a, b)
    result = transform_joint_covariance(joint)
    assert result.shape == (8, 8)
    assert np.linalg.eigvalsh(result).min() > 0
    # Both source parallax/position/proper-motion correlations survive.
    assert result[0, 4] != 0
    assert result[1, 5] != 0
    assert result[2, 4] != 0
    assert result[3, 6] != 0


def test_orvara_component_signs_and_mission_mean_pm_match_source_layout():
    from tools.joint_gaia_likelihood import extract_orvara_gaia_component_observables

    # Synthetic ORVARA arrays: B is the primary; A is its opposite,
    # mass-ratio-scaled reflex orbit. RA and Dec use distinct values so
    # index swaps and sign reversals cannot pass accidentally.
    b_ra = np.array([-2., 1., 4., 0., 0., 0.])
    b_dec = np.array([0., 0., 0., -6., 3., 12.])
    mass_ratio = 0.4
    a_ra = -mass_ratio * b_ra
    a_dec = -mass_ratio * b_dec
    obs = extract_orvara_gaia_component_observables(
        b_ra, b_dec, a_ra, a_dec, mission_duration_years=6.0
    )
    assert obs["relative_east_a_minus_b_au"] == pytest.approx(-1.4)
    assert obs["relative_north_a_minus_b_au"] == pytest.approx(-4.2)
    assert obs["pm_a_east_au_per_year"] == pytest.approx(-0.4)
    assert obs["pm_a_north_au_per_year"] == pytest.approx(-1.2)
    assert obs["pm_b_east_au_per_year"] == pytest.approx(1.0)
    assert obs["pm_b_north_au_per_year"] == pytest.approx(3.0)


def test_orvara_component_extraction_rejects_wrong_sample_layout():
    from tools.joint_gaia_likelihood import extract_orvara_gaia_component_observables
    with pytest.raises(ValueError, match="six finite samples"):
        extract_orvara_gaia_component_observables(
            np.zeros(5), np.zeros(6), np.zeros(6), np.zeros(6), 5.0
        )
    with pytest.raises(ValueError, match="positive"):
        extract_orvara_gaia_component_observables(
            np.zeros(6), np.zeros(6), np.zeros(6), np.zeros(6), 0.0
        )
