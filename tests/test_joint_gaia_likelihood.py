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


def test_combined_sufficient_statistics_match_single_stacked_gaussian():
    from tools.joint_gaia_likelihood import (
        gaussian_nuisance_sufficient_statistics,
        combine_nuisance_sufficient_statistics,
        marginalize_nuisance_sufficient_statistics,
    )
    rng = np.random.default_rng(61061)
    x1 = rng.normal(size=(4, 3))
    x2 = rng.normal(size=(5, 3))
    y1, y2 = rng.normal(size=4), rng.normal(size=5)
    c1, c2 = np.diag([1., 2., 3., 4.]), np.diag([2., 3., 4., 5., 6.])
    b1 = gaussian_nuisance_sufficient_statistics(y1, x1, c1)
    b2 = gaussian_nuisance_sufficient_statistics(y2, x2, c2)
    combined = combine_nuisance_sufficient_statistics(b1, b2)
    result = marginalize_nuisance_sufficient_statistics(combined)
    stacked = marginalize_linear_nuisance(
        np.concatenate([y1, y2]), np.vstack([x1, x2]),
        np.block([[c1, np.zeros((4, 5))], [np.zeros((5, 4)), c2]])
    )
    assert result["nuisance_mle"] == pytest.approx(stacked["nuisance_mle"])
    assert result["chi_square"] == pytest.approx(stacked["chi_square"])
    assert result["log_likelihood"] == pytest.approx(stacked["log_likelihood"])


def test_relative_astrometry_excludes_exactly_one_j2016_duplicate():
    from tools.joint_gaia_likelihood import relative_astrometry_nuisance_statistics
    stats = relative_astrometry_nuisance_statistics(
        epochs=np.array([2010.0, 2016.0, 2020.0]),
        model_separation_au=np.array([8.0, 9.0, 10.0]),
        model_position_angle_rad=np.array([0.1, 0.2, 0.3]),
        observed_separation_arcsec=np.array([1.0, 1.1, 1.2]),
        separation_error_arcsec=np.array([0.01, 0.01, 0.02]),
        observed_position_angle_rad=np.array([0.11, 0.21, 0.31]),
        position_angle_error_rad=np.array([0.001, 0.001, 0.002]),
        separation_pa_correlation=np.array([0.1, 0.2, -0.1]),
    )
    assert stats["excluded_row_index"] == 1
    assert stats["retained_rows"] == 2
    assert stats["n_observations"] == 4
    assert stats["logdet_covariance"] == pytest.approx(
        np.log((1-.1**2)*.01**2*.001**2) +
        np.log((1-(-.1)**2)*.02**2*.002**2)
    )
    assert np.linalg.eigvalsh(stats["information"]).min() == pytest.approx(0.0, abs=1e-10)


def test_relative_astrometry_duplicate_exclusion_fails_closed():
    from tools.joint_gaia_likelihood import relative_astrometry_nuisance_statistics
    kwargs = dict(
        epochs=np.array([2010.0, 2020.0]),
        model_separation_au=np.array([8.0, 10.0]),
        model_position_angle_rad=np.array([0.1, 0.3]),
        observed_separation_arcsec=np.array([1.0, 1.2]),
        separation_error_arcsec=np.array([0.01, 0.02]),
        observed_position_angle_rad=np.array([0.11, 0.31]),
        position_angle_error_rad=np.array([0.001, 0.002]),
    )
    with pytest.raises(ValueError, match="exactly one"):
        relative_astrometry_nuisance_statistics(**kwargs)


def test_orvara_public_model_adapter_uses_north_through_east_pa_and_j2016_row():
    from tools.joint_gaia_likelihood import extract_orvara_joint_model_coefficients

    class Model:
        pmra_G_B, pmdec_G_B = 0.3, -0.4
        pmra_G, pmdec_G = -0.1, 0.2
        pmra_H, pmdec_H = 0.01, 0.02
        pmra_HG, pmdec_HG = -0.03, 0.04

        def return_relsep(self):
            return np.array([8.0, 9.0, 10.0])

        def return_PAs(self):
            return np.array([0.1, np.pi/2, 0.3])

    result = extract_orvara_joint_model_coefficients(
        Model(), np.array([2010.0, 2016.0, 2020.0])
    )
    assert result["gaia_position_row_index"] == 1
    assert result["relative_east_au"] == pytest.approx(9.0)
    assert result["relative_north_au"] == pytest.approx(0.0, abs=1e-12)
    assert result["gaia_pm_a_au_per_year"] == pytest.approx([0.3, -0.4])
    assert result["gaia_pm_b_au_per_year"] == pytest.approx([-0.1, 0.2])


def test_joint_gaia_audit_builder_preserves_zero_cross_source_covariance():
    from tools.joint_gaia_likelihood import build_joint_gaia_observables_from_audit
    a = {
        "ra": 10.0001, "dec": 20.0002, "parallax": 100.1,
        "pmra": 1.2, "pmdec": -2.3, "covariance_5x5": np.diag([1.,2.,3.,4.,5.]),
    }
    b = {
        "ra": 10.0, "dec": 20.0, "parallax": 99.9,
        "pmra": -1.1, "pmdec": 2.2, "covariance_5x5": np.diag([2.,3.,4.,5.,6.]),
    }
    observed, covariance = build_joint_gaia_observables_from_audit(a, b)
    assert observed.shape == (8,)
    assert observed[0] == pytest.approx(0.0001 * np.cos(np.deg2rad(20.0)) * 3.6e6)
    assert observed[1] == pytest.approx(0.0002 * 3.6e6)
    assert observed[2:4] == pytest.approx([100.1, 99.9])
    assert covariance.shape == (8, 8)
    assert np.linalg.eigvalsh(covariance).min() > 0


def test_hgca_covariance_and_rv_adapter_match_pinned_orvara_formula():
    from tools.joint_gaia_likelihood import covariance_from_hgca_row, orvara_rv_minus2loglike
    row = {
        "pmra_hip_error": 2.0, "pmdec_hip_error": 3.0,
        "pmra_pmdec_hip": -0.25,
    }
    assert covariance_from_hgca_row(row, "hip") == pytest.approx(
        np.array([[4.0, -1.5], [-1.5, 9.0]])
    )
    observed = np.array([10.0, 12.0, 9.0, 14.0])
    error = np.array([1.0, 2.0, 1.5, 1.0])
    model = np.array([9.0, 11.0, 10.0, 13.0])
    inst = np.array([0, 0, 1, 1])
    jitter_var = np.array([0.25, 1.0])
    got = orvara_rv_minus2loglike(observed, error, model, inst, jitter_var)
    expected = np.sum(np.log(error**2 + jitter_var[inst]))
    for k in range(2):
        mask = inst == k
        ivar = 1 / (error[mask]**2 + jitter_var[k])
        residual = observed[mask] - model[mask]
        a = np.sum(ivar)
        b = np.sum(-2 * residual * ivar)
        c = np.sum(residual**2 * ivar)
        expected += c - b*b/(4*a) + np.log(a)
    assert got == pytest.approx(expected)


def test_joint_astrometric_adapter_combines_gaia_hip_hg_and_excludes_j2016():
    from tools.joint_gaia_likelihood import assemble_orvara_joint_astrometric_statistics
    coeff = {
        "relative_east_au": 8.0,
        "relative_north_au": -3.0,
        "gaia_pm_a_au_per_year": np.array([0.2, -0.1]),
        "gaia_pm_b_au_per_year": np.array([-0.05, 0.03]),
        "hip_pm_au_per_year": np.array([0.01, -0.02]),
        "hg_pm_au_per_year": np.array([-0.03, 0.04]),
    }
    rel = {
        "epochs": np.array([2010.0, 2016.0, 2020.0]),
        "model_separation_au": np.array([8.0, 9.0, 10.0]),
        "model_position_angle_rad": np.array([0.1, 0.2, 0.3]),
        "observed_separation_arcsec": np.array([1.0, 1.1, 1.2]),
        "separation_error_arcsec": np.array([0.01, 0.01, 0.02]),
        "observed_position_angle_rad": np.array([0.11, 0.21, 0.31]),
        "position_angle_error_rad": np.array([0.001, 0.001, 0.002]),
        "separation_pa_correlation": np.array([0.1, 0.2, -0.1]),
    }
    result = assemble_orvara_joint_astrometric_statistics(
        gaia_observed=np.array([2., -1., 285., 286., 4., 3., 4.1, 3.1]),
        gaia_covariance=np.eye(8),
        model_coefficients=coeff,
        hip_observed_mas_per_year=np.array([4.0, 3.0]),
        hip_covariance_mas2_per_year2=np.eye(2)*2,
        hg_observed_mas_per_year=np.array([4.1, 3.1]),
        hg_covariance_mas2_per_year2=np.eye(2)*3,
        relative_astrometry=rel,
    )
    assert result["blocks"]["relative_astrometry"]["excluded_row_index"] == 1
    assert result["blocks"]["relative_astrometry"]["n_observations"] == 4
    assert result["combined"]["n_observations"] == 16
    assert np.isfinite(result["marginalized"]["log_likelihood"])


def test_zero_cross_source_gaia_pm_normal_equations_match_native_two_block_reference():
    from tools.joint_gaia_likelihood import (
        joint_gaia_pm_sufficient_statistics,
        native_orvara_gaia_pm_reference_statistics,
        assert_sufficient_statistics_equivalent,
    )
    cov_a = np.diag([0.04, 0.05, 0.03, 0.08, 0.09])
    cov_a[3, 4] = cov_a[4, 3] = 0.018
    cov_b = np.diag([0.06, 0.07, 0.04, 0.05, 0.06])
    cov_b[3, 4] = cov_b[4, 3] = -0.012
    source_a = {"pmra": 12.3, "pmdec": -4.5, "covariance_5x5": cov_a}
    source_b = {"pmra": -2.1, "pmdec": 8.7, "covariance_5x5": cov_b}
    coeff = {
        "gaia_pm_a_au_per_year": np.array([0.013, -0.021]),
        "gaia_pm_b_au_per_year": np.array([-0.004, 0.009]),
    }
    joint = joint_gaia_pm_sufficient_statistics(source_a, source_b, coeff)
    native = native_orvara_gaia_pm_reference_statistics(
        source_a, source_b, coeff, cov_a[3:5, 3:5], cov_b[3:5, 3:5]
    )
    assert_sufficient_statistics_equivalent(joint, native)
    assert np.linalg.norm(joint["information"] - native["information"]) < 1e-12


def test_joint_gaia_replacement_has_position_and_two_parallax_rows():
    from tools.joint_gaia_likelihood import (
        build_orbit_nuisance_design, gaussian_nuisance_sufficient_statistics,
    )
    observed = np.array([31_590., 4_200., 285.99, 286.01, 4_164., 3_250., 4_106., 3_156.])
    design = build_orbit_nuisance_design(
        31.59, 4.20, 0.013, -0.021, -0.004, 0.009
    )
    stats = gaussian_nuisance_sufficient_statistics(observed, design, np.eye(8))
    assert stats["n_observations"] == 8
    assert design[:4, 0] == pytest.approx([31.59, 4.20, 1.0, 1.0])
    assert observed[2:4] == pytest.approx([285.99, 286.01])
    assert design[0, 1:].tolist() == [0.0, 0.0]
    assert design[1, 1:].tolist() == [0.0, 0.0]


def test_zero_cross_source_combined_overlap_matches_native_component_blocks():
    from tools.joint_gaia_likelihood import (
        joint_gaia_pm_sufficient_statistics,
        native_orvara_gaia_pm_reference_statistics,
        gaussian_nuisance_sufficient_statistics,
        relative_astrometry_nuisance_statistics,
        combine_nuisance_sufficient_statistics,
        assert_sufficient_statistics_equivalent,
    )
    ca = np.diag([0.04, 0.05, 0.06, 0.08, 0.09])
    cb = np.diag([0.03, 0.04, 0.05, 0.05, 0.06])
    ca[3, 4] = ca[4, 3] = 0.018
    cb[3, 4] = cb[4, 3] = -0.012
    a = {"pmra": 12.3, "pmdec": -4.5, "covariance_5x5": ca}
    b = {"pmra": -2.1, "pmdec": 8.7, "covariance_5x5": cb}
    coeff = {
        "gaia_pm_a_au_per_year": np.array([0.013, -0.021]),
        "gaia_pm_b_au_per_year": np.array([-0.004, 0.009]),
    }
    hip = gaussian_nuisance_sufficient_statistics(
        [2.0, 3.0], [[0.01, 1., 0.], [-0.02, 0., 1.]], np.eye(2)*2
    )
    hg = gaussian_nuisance_sufficient_statistics(
        [2.2, 3.1], [[-0.03, 1., 0.], [0.04, 0., 1.]], np.eye(2)*3
    )
    rel_args = dict(
        epochs=np.array([2010., 2016., 2020.]),
        model_separation_au=np.array([8., 9., 10.]),
        model_position_angle_rad=np.array([0.1, 0.2, 0.3]),
        observed_separation_arcsec=np.array([1., 1.1, 1.2]),
        separation_error_arcsec=np.array([.01, .01, .02]),
        observed_position_angle_rad=np.array([.11, .21, .31]),
        position_angle_error_rad=np.array([.001, .001, .002]),
        separation_pa_correlation=np.array([.1, .2, -.1]),
    )
    relative = relative_astrometry_nuisance_statistics(**rel_args)
    joint_pm = joint_gaia_pm_sufficient_statistics(a, b, coeff)
    native_pm = native_orvara_gaia_pm_reference_statistics(
        a, b, coeff, ca[3:5, 3:5], cb[3:5, 3:5]
    )
    joint_overlap = combine_nuisance_sufficient_statistics(joint_pm, hip, hg, relative)
    native_overlap = combine_nuisance_sufficient_statistics(native_pm, hip, hg, relative)
    assert_sufficient_statistics_equivalent(joint_overlap, native_overlap)


def test_relative_astrometry_quadratic_matches_pinned_orvara_correlated_residual_sign():
    from tools.joint_gaia_likelihood import relative_astrometry_nuisance_statistics
    epochs = np.array([2010.0, 2020.0])
    model_sep = np.array([8.0, 10.0])
    model_pa = np.array([0.12, 0.35])
    observed_sep = np.array([1.05, 1.18])
    sep_err = np.array([0.02, 0.03])
    observed_pa = np.array([0.10, 0.31])
    pa_err = np.array([0.003, 0.004])
    rho = np.array([0.35, -0.22])
    stats = relative_astrometry_nuisance_statistics(
        epochs, model_sep/1000.0, model_pa, observed_sep, sep_err,
        observed_pa, pa_err, rho, exclude_duplicate=False,
    )
    parallax_arcsec = 0.286
    dpa = (model_pa - observed_pa + np.pi) % (2*np.pi) - np.pi
    residual = model_sep*parallax_arcsec - observed_sep
    direct = np.sum(
        residual**2/((1-rho**2)*sep_err**2)
        + dpa**2/((1-rho**2)*pa_err**2)
        - 2*rho*residual*dpa/((1-rho**2)*sep_err*pa_err)
    )
    # The helper's nuisance parallax is in mas and its separation coefficient
    # is AU/1000, so use 286 mas for the same physical parallax.
    expanded = (
        stats["quadratic"] - 2*286.0*stats["rhs"][0]
        + 286.0**2*stats["information"][0, 0]
    )
    assert expanded == pytest.approx(direct, rel=1e-12, abs=1e-12)


def test_symmetric_whitening_contributions_sum_to_correlated_chi_square():
    from tools.joint_gaia_likelihood import symmetric_whitened_residual_contributions
    covariance = np.array([
        [4.0, 1.2, -0.3],
        [1.2, 2.0, 0.4],
        [-0.3, 0.4, 1.5],
    ])
    residual = np.array([2.1, -0.7, 1.3])
    result = symmetric_whitened_residual_contributions(residual, covariance)
    expected = residual @ np.linalg.solve(covariance, residual)
    assert result["chi_square"] == pytest.approx(expected, rel=1e-12)
    assert sum(result["whitened_squared_contribution"]) == pytest.approx(expected, rel=1e-12)
    assert result["marginal_standardized_residual"] != pytest.approx(
        result["symmetric_whitened_residual"]
    )


def test_gaia_eight_observable_covariance_transform_matches_explicit_jacobian():
    from tools.joint_gaia_likelihood import (
        build_joint_source_covariance, observable_transform,
        transform_joint_covariance,
    )
    rng = np.random.default_rng(61102)
    raw_a, raw_b = rng.normal(size=(5, 5)), rng.normal(size=(5, 5))
    cov_a = raw_a @ raw_a.T + np.eye(5)
    cov_b = raw_b @ raw_b.T + np.eye(5)
    cross = np.eye(5) * 0.12
    source = build_joint_source_covariance(cov_a, cov_b, cross)
    jacobian = observable_transform()
    got = transform_joint_covariance(source)
    expected = jacobian @ source @ jacobian.T
    assert got == pytest.approx(expected, rel=1e-12, abs=1e-12)
    assert np.linalg.eigvalsh(got).min() > 0


def test_diagonal_gaia_covariance_is_only_a_distinct_approximation():
    from tools.joint_gaia_likelihood import (
        build_joint_gaia_observables_from_audit,
    )
    a = {
        "ra": 10.0001, "dec": 20.0002, "parallax": 100.1,
        "pmra": 1.2, "pmdec": -2.3,
        "covariance_5x5": np.array([
            [1., .2, .1, .3, 0.], [.2, 2., .2, 0., .2],
            [.1, .2, 3., .3, .1], [.3, 0., .3, 4., .5],
            [0., .2, .1, .5, 5.],
        ]),
    }
    b = {
        "ra": 10., "dec": 20., "parallax": 99.9,
        "pmra": -1.1, "pmdec": 2.2,
        "covariance_5x5": np.diag([2., 3., 4., 5., 6.]),
    }
    _, full = build_joint_gaia_observables_from_audit(a, b)
    diagonal_sources = []
    for source in (a, b):
        copied = dict(source)
        copied["covariance_5x5"] = np.diag(np.diag(source["covariance_5x5"]))
        diagonal_sources.append(copied)
    _, diagonal = build_joint_gaia_observables_from_audit(*diagonal_sources)
    assert np.allclose(np.diag(full), np.diag(diagonal))
    assert not np.allclose(full, diagonal)
