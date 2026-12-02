import numpy as np
import pytest

from tools.joint_gaia_likelihood import (
    native_orvara_astrometric_reference_statistics,
    orvara_rv_minus2loglike,
    orvara_runtime_joint_likelihood,
)


def _runtime_inputs(tmp_path):
    from astropy.table import Table

    hgca = {
        "hip_id": 104217, "gaia_npar": 5,
        "parallax_gaia": 286.0, "parallax_gaia_error": 0.04,
        "pmra_hip": 4100.0, "pmdec_hip": 3150.0,
        "pmra_hg": 4102.0, "pmdec_hg": 3152.0,
        "pmra_gaia": 4105.0, "pmdec_gaia": 3156.0,
        "epoch_ra_hip": 1991.25, "epoch_dec_hip": 1991.25,
        "epoch_ra_gaia": 2016.0, "epoch_dec_gaia": 2016.0,
        "pmra_hip_error": 0.10, "pmdec_hip_error": 0.11,
        "pmra_pmdec_hip": 0.12,
        "pmra_hg_error": 0.08, "pmdec_hg_error": 0.09,
        "pmra_pmdec_hg": -0.08,
        "pmra_gaia_error": 0.05, "pmdec_gaia_error": 0.06,
        "pmra_pmdec_gaia": -0.15,
    }
    hgca_path = tmp_path / "hgca.fits"
    Table({key: [value] for key, value in hgca.items()}).write(
        hgca_path, format="fits", overwrite=True
    )
    rv = np.array([
        [2455000.0, 120.0, 2.0, 0],
        [2456000.0, 121.5, 2.5, 0],
        [2457000.0, 119.0, 2.2, 0],
    ])
    rv_path = tmp_path / "rv.txt"
    np.savetxt(rv_path, rv)
    ast = np.array([
        [2010.0, 31.60, 0.02, 332.5, 0.08, 0.10],
        [2016.0, 31.59, 0.01, 332.6, 0.05, -0.05],
        [2020.0, 31.58, 0.02, 332.7, 0.07, 0.12],
    ])
    ast_path = tmp_path / "astrometry.txt"
    np.savetxt(ast_path, ast)
    companion = {
        "ID": 0, "pmra": 4164.2, "pmdec": 3249.6,
        "e_pmra": 0.055, "e_pmdec": 0.060,
        "corr_pmra_pmdec": 0.05,
    }
    audit = {"sources": {
        "A": {
            "ra": 316.748479294, "dec": 38.763862446,
            "parallax": 285.995, "pmra": companion["pmra"],
            "pmdec": companion["pmdec"],
        },
        "B": {
            "ra": 316.753662753, "dec": 38.756072772,
            "parallax": 286.005, "pmra": hgca["pmra_gaia"],
            "pmdec": hgca["pmdec_gaia"],
        },
    }}
    cov_a = np.diag([0.04, 0.05, 0.06, 1.0, 1.0])
    cov_a[3:5, 3:5] = [
        [companion["e_pmra"]**2,
         companion["corr_pmra_pmdec"]*companion["e_pmra"]*companion["e_pmdec"]],
        [companion["corr_pmra_pmdec"]*companion["e_pmra"]*companion["e_pmdec"],
         companion["e_pmdec"]**2],
    ]
    cov_b = np.diag([0.03, 0.04, 0.05, 1.0, 1.0])
    cov_b[3:5, 3:5] = [
        [hgca["pmra_gaia_error"]**2,
         hgca["pmra_pmdec_gaia"]*hgca["pmra_gaia_error"]*hgca["pmdec_gaia_error"]],
        [hgca["pmra_pmdec_gaia"]*hgca["pmra_gaia_error"]*hgca["pmdec_gaia_error"],
         hgca["pmdec_gaia_error"]**2],
    ]
    audit["sources"]["A"]["covariance_5x5"] = cov_a.tolist()
    audit["sources"]["B"]["covariance_5x5"] = cov_b.tolist()
    return hgca, hgca_path, rv, rv_path, ast, ast_path, companion, audit


def _new_orvara_state(tmp_path, inputs):
    pytest.importorskip("orvara")
    from orvara import orbit

    hgca, hgca_path, rv, rv_path, ast, ast_path, companion, audit = inputs
    data = orbit.Data(
        104217, str(hgca_path), str(rv_path), str(ast_path),
        companion_gaia=companion, verbose=False,
    )
    theta = np.array([
        0.69, 0.40, 70.0,
        np.sqrt(0.45)*np.sin(0.4), np.sqrt(0.45)*np.cos(0.4),
        1.1, 0.7, 1.2, 0.0,
    ])
    params = orbit.Params(theta, 0, 1, data.nInst, 1)
    model = orbit.Model(data)
    orbit.calc_EA_RPP(data, params, model)
    orbit.calc_RV(data, params, model)
    orbit.calc_offsets(data, params, model, 0)
    orbit.calc_PMs_no_epoch_astrometry(data, model)
    return orbit, data, params, model, hgca, rv, ast, companion, audit


def test_native_reference_reproduces_pinned_calcL_and_runtime_adapter_excludes_duplicate(tmp_path):
    inputs = _runtime_inputs(tmp_path)
    orbit, data, params, model, hgca, rv, ast, companion, audit = _new_orvara_state(tmp_path, inputs)

    native = native_orvara_astrometric_reference_statistics(
        data, model, hgca, companion, ast
    )
    native_rv = orvara_rv_minus2loglike(
        rv[:, 1], rv[:, 2], model.return_RVs(), rv[:, 3].astype(int),
        10.0**np.asarray(params.return_jitters(), dtype=float),
    )
    native_astrometry = (
        native["marginalized"]["chi_square"]
        + native["logdet_nuisance_information_orvara_arcsec_units"]
    )
    native_minus2 = -2.0 * float(orbit.calcL(data, params, model))
    assert native_minus2 == pytest.approx(native_astrometry + native_rv, rel=2e-8, abs=2e-8)

    orbit, data, params, model, hgca, rv, ast, companion, audit = _new_orvara_state(tmp_path, inputs)
    replacement = orvara_runtime_joint_likelihood(
        data, model, params, hgca, audit, ast, rv,
        standardized_cross_source=np.zeros((5, 5)),
        include_residual_diagnostics=True,
    )
    assert np.isfinite(replacement["minus_2_log_likelihood_up_to_constants"])
    assert replacement["gaia_position_row_index"] == 1
    assert replacement["excluded_relative_astrometry_row_index"] == 1
    assert replacement["block_observation_counts"]["gaia_joint"] == 8
    assert replacement["block_observation_counts"]["relative_astrometry"] == 4
    assert replacement["block_observation_counts"]["hipparcos_pm"] == 2
    assert replacement["block_observation_counts"]["hgca_pm"] == 2
    gaia_diag = replacement["gaia_per_observable_diagnostics"]
    assert len(gaia_diag["coordinate_order"]) == 8
    assert gaia_diag["chi_square_from_whitened_contributions"] == pytest.approx(
        replacement["astrometric_block_diagnostics_at_shared_mle"]["gaia_joint"]["chi_square_at_shared_nuisance_mle"],
        rel=1e-9, abs=1e-8,
    )
    inflated = orvara_runtime_joint_likelihood(
        data, model, params, hgca, audit, ast, rv,
        standardized_cross_source=np.zeros((5, 5)),
        companion_pm_covariance_scale=1.37,
    )
    assert inflated["companion_pm_covariance_scale"] == pytest.approx(1.37)
    assert inflated["minus_2_log_likelihood_up_to_constants"] != pytest.approx(
        replacement["minus_2_log_likelihood_up_to_constants"]
    )
    published_inflation = replacement["published_companion_pm_inflation_sensitivity"]
    assert published_inflation["companion_A_pm_error_scale"] == pytest.approx(1.37)
    assert published_inflation["companion_A_pm_sigma_after_mas_per_year"] == pytest.approx(
        np.array(published_inflation["companion_A_pm_sigma_before_mas_per_year"]) * 1.37
    )
    assert np.isfinite(published_inflation["delta_1p37_minus_current_astrometric_minus2loglike"])
    covariance_alt = replacement["gaia_covariance_alternative_diagnostics"]
    assert covariance_alt["orbital_coordinates_held_fixed"] is True
    assert covariance_alt["shared_nuisance_parameters_remarginalized"] is True
    assert np.isfinite(covariance_alt["delta_diagonal_minus_full_astrometric_minus2loglike"])
    assert "not a preferred covariance model" in covariance_alt["interpretation"]
    assert "not an estimate" in replacement["unavailable_covariance_alternatives"]["cross_source_A_B_covariance"]
    rel_diag = replacement["relative_astrometry_residual_diagnostics"]
    assert rel_diag["retained_rows"] == 2
    assert rel_diag["excluded_j2016_row_index"] == 1
    assert rel_diag["chi_square_sum"] == pytest.approx(rel_diag["chi_square_from_block"])
    assert len(rel_diag["largest_epoch_contributions"]) == 2
    worst = rel_diag["largest_epoch_contributions"][0]
    assert worst["position_angle_residual_mas"] == pytest.approx(
        np.rad2deg(worst["position_angle_residual_rad"]) * 3.6e6
    )
    params.free()
    model.free()
