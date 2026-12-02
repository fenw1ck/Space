"""Joint Gaia A/B astrometric covariance and Gaussian likelihood primitives."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class CovarianceScenario:
    name: str
    standardized_cross_source: np.ndarray


def _spd(matrix, name):
    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError(f"{name} must be square")
    if not np.all(np.isfinite(matrix)) or not np.allclose(matrix, matrix.T, atol=1e-12):
        raise ValueError(f"{name} must be finite and symmetric")
    if np.linalg.eigvalsh(matrix).min() <= 0:
        raise ValueError(f"{name} must be positive definite")
    return matrix


def build_joint_source_covariance(cov_a, cov_b, standardized_cross_source=None):
    """Build 10x10 covariance with cross block L_A K L_B.T.

    Source parameter order is (alpha*, delta, parallax, pmra, pmdec).
    K is an explicit dimensionless sensitivity parameter, not a measured
    Gaia cross-source covariance. Spectral norm(K)<1 guarantees SPD.
    """
    a, b = _spd(cov_a, "cov_a"), _spd(cov_b, "cov_b")
    if a.shape != (5, 5) or b.shape != (5, 5):
        raise ValueError("Each Gaia source covariance must be 5x5")
    k = np.zeros((5, 5)) if standardized_cross_source is None else np.asarray(standardized_cross_source, dtype=float)
    if k.shape != (5, 5) or not np.all(np.isfinite(k)):
        raise ValueError("standardized_cross_source must be finite 5x5")
    if np.linalg.svd(k, compute_uv=False)[0] >= 1:
        raise ValueError("Cross-source sensitivity matrix must have spectral norm < 1")
    la, lb = np.linalg.cholesky(a), np.linalg.cholesky(b)
    cross = la @ k @ lb.T
    return _spd(np.block([[a, cross], [cross.T, b]]), "joint covariance")


def observable_transform():
    """Map both Gaia 5-parameter solutions to eight joint observables.

    Input order: A(alpha*, delta, parallax, pmra, pmdec), then B in
    the same order. Output order: A-B east, A-B north, parallax_A,
    parallax_B, pmra_A, pmdec_A, pmra_B, pmdec_B.

    Gaia's RA astrometric coordinate and covariance are in the local
    tangent-plane alpha*cos(delta) convention. The close angular spacing
    of the pair makes the A/B tangent-plane scale difference negligible
    at the precision represented by this linearized catalogue covariance.
    """
    j = np.zeros((8, 10))
    j[0, 0], j[0, 5] = 1., -1.
    j[1, 1], j[1, 6] = 1., -1.
    j[2, 2], j[3, 7] = 1., 1.
    j[4, 3], j[5, 4], j[6, 8], j[7, 9] = 1., 1., 1., 1.
    return j


def transform_joint_covariance(source_covariance):
    """Propagate the full 10-parameter source covariance to 8 observables."""
    source = _spd(source_covariance, "source_covariance")
    if source.shape != (10, 10):
        raise ValueError("source_covariance must be 10x10")
    j = observable_transform()
    return _spd(j @ source @ j.T, "observable covariance")


def build_orbit_nuisance_design(
    relative_east_au, relative_north_au,
    pm_a_east_au_per_year, pm_a_north_au_per_year,
    pm_b_east_au_per_year, pm_b_north_au_per_year,
):
    """Build the 8x3 design for shared parallax and barycentric proper motion.

    The nuisance vector is (parallax_mas, barycentric_pmra_mas_per_year,
    barycentric_pmdec_mas_per_year). Orbit inputs must be signed consistently
    with the observed A-minus-B tangent-plane position and the absolute
    orbital motions of A and B. This function does not infer those signs.
    """
    values = np.asarray([
        relative_east_au, relative_north_au,
        pm_a_east_au_per_year, pm_a_north_au_per_year,
        pm_b_east_au_per_year, pm_b_north_au_per_year,
    ], dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError("All orbital coefficients must be finite")
    east, north, a_e, a_n, b_e, b_n = values
    design = np.array([
        [east, 0., 0.],
        [north, 0., 0.],
        [1., 0., 0.],
        [1., 0., 0.],
        [a_e, 1., 0.],
        [a_n, 0., 1.],
        [b_e, 1., 0.],
        [b_n, 0., 1.],
    ])
    return design


def marginalize_linear_nuisance(residual, design, covariance):
    """Analytically marginalize linear nuisance parameters with flat priors.

    The model is residual = design @ beta + Gaussian noise. Returns the
    marginalized log likelihood, beta maximum-likelihood estimate, residual
    chi-square, and log determinant of the nuisance information matrix.
    The design must have full column rank. The flat-prior normalization is
    conventional; comparisons require the same parameterization and units.
    """
    r = np.asarray(residual, dtype=float)
    x = np.asarray(design, dtype=float)
    c = _spd(covariance, "covariance")
    if r.ndim != 1 or r.shape != (c.shape[0],) or not np.all(np.isfinite(r)):
        raise ValueError("residual must be finite and match covariance")
    if x.ndim != 2 or x.shape[0] != len(r) or x.shape[1] == 0 or not np.all(np.isfinite(x)):
        raise ValueError("design must be a finite 2D matrix with matching rows")
    if x.shape[1] >= x.shape[0]:
        raise ValueError("design must have fewer columns than observations")
    cinv_x = np.linalg.solve(c, x)
    cinv_r = np.linalg.solve(c, r)
    information = x.T @ cinv_x
    information = _spd(information, "nuisance information matrix")
    beta = np.linalg.solve(information, x.T @ cinv_r)
    residual_fit = r - x @ beta
    chi2 = float(residual_fit @ np.linalg.solve(c, residual_fit))
    logdet_c = float(np.linalg.slogdet(c)[1])
    logdet_information = float(np.linalg.slogdet(information)[1])
    dof = len(r) - x.shape[1]
    log_likelihood = -0.5 * (chi2 + logdet_c + logdet_information + dof*np.log(2*np.pi))
    return {
        "log_likelihood": float(log_likelihood),
        "nuisance_mle": beta,
        "chi_square": chi2,
        "logdet_nuisance_information": logdet_information,
        "degrees_of_freedom": dof,
    }


def inflate_covariance_once(covariance, factor, already_inflated=False):
    """Errors scale by factor; covariance therefore scales by factor squared."""
    c = _spd(covariance, "covariance")
    if not np.isfinite(factor) or factor < 1:
        raise ValueError("inflation factor must be finite and >= 1")
    if already_inflated:
        raise ValueError("Refusing to apply covariance inflation twice")
    return c * factor**2


def gaussian_log_likelihood(residual, covariance):
    r, c = np.asarray(residual, dtype=float), _spd(covariance, "covariance")
    if r.shape != (c.shape[0],) or not np.all(np.isfinite(r)):
        raise ValueError("residual must be finite and match covariance")
    sign, logdet = np.linalg.slogdet(c)
    if sign <= 0:
        raise ValueError("covariance determinant must be positive")
    return float(-0.5 * (r @ np.linalg.solve(c, r) + logdet + len(r)*np.log(2*np.pi)))


def scenario_set():
    return (
        CovarianceScenario("baseline_independent_sources", np.zeros((5, 5))),
        CovarianceScenario("hypothetical_positive_0p25", np.eye(5)*0.25),
        CovarianceScenario("hypothetical_negative_0p25", -np.eye(5)*0.25),
    )



def extract_orvara_gaia_component_observables(
    primary_b_dra_samples, primary_b_ddec_samples,
    companion_a_dra_samples, companion_a_ddec_samples,
    mission_duration_years,
):
    """Extract A-minus-B Gaia-epoch position and mission-mean PMs.

    This matches ORVARA's 5/7-parameter no-epoch-astrometry sample layout:
    RA indices 0,1,2 at (-T/2,0,+T/2), Dec indices 3,4,5 at the same
    epochs. In calc_offsets, dRA_G/dDec_G are the primary (B) orbit offsets;
    dRA_G_B/dDec_G_B are the resolved companion (A) offsets. Therefore
    A-minus-B position is companion minus primary at the central sample,
    while each component PM is its own endpoint difference divided by T.

    Returned orbital quantities are in AU and AU/year. They must be multiplied
    by the shared parallax in mas to obtain mas and mas/year. The arrays must
    be the raw ORVARA model offset arrays, not observed catalogue coordinates.
    """
    arrays = [
        np.asarray(primary_b_dra_samples, dtype=float),
        np.asarray(primary_b_ddec_samples, dtype=float),
        np.asarray(companion_a_dra_samples, dtype=float),
        np.asarray(companion_a_ddec_samples, dtype=float),
    ]
    if any(a.shape != (6,) or not np.all(np.isfinite(a)) for a in arrays):
        raise ValueError("Each ORVARA 5/7-parameter offset array must contain six finite samples")
    if not np.isfinite(mission_duration_years) or mission_duration_years <= 0:
        raise ValueError("mission_duration_years must be finite and positive")
    b_ra, b_dec, a_ra, a_dec = arrays
    duration = float(mission_duration_years)
    return {
        "relative_east_a_minus_b_au": float(a_ra[1] - b_ra[1]),
        "relative_north_a_minus_b_au": float(a_dec[4] - b_dec[4]),
        "pm_a_east_au_per_year": float((a_ra[2] - a_ra[0]) / duration),
        "pm_a_north_au_per_year": float((a_dec[5] - a_dec[3]) / duration),
        "pm_b_east_au_per_year": float((b_ra[2] - b_ra[0]) / duration),
        "pm_b_north_au_per_year": float((b_dec[5] - b_dec[3]) / duration),
    }


def gaussian_nuisance_sufficient_statistics(observed, design, covariance):
    """Return additive sufficient statistics for y = design @ beta + noise.

    The shared nuisance vector is (parallax, barycentric PMRA, barycentric
    PMDec), in units consistent with the supplied design, observations, and
    covariance. The result can be combined with independent Gaussian blocks
    before marginalizing beta once.
    """
    y = np.asarray(observed, dtype=float)
    x = np.asarray(design, dtype=float)
    c = _spd(covariance, "covariance")
    if y.ndim != 1 or y.shape != (c.shape[0],) or not np.all(np.isfinite(y)):
        raise ValueError("observed must be finite and match covariance")
    if x.shape != (len(y), 3) or not np.all(np.isfinite(x)):
        raise ValueError("design must be finite with shape (n_observations, 3)")
    cinv_x = np.linalg.solve(c, x)
    cinv_y = np.linalg.solve(c, y)
    sign, logdet = np.linalg.slogdet(c)
    if sign <= 0:
        raise ValueError("covariance determinant must be positive")
    return {
        "information": x.T @ cinv_x,
        "rhs": x.T @ cinv_y,
        "quadratic": float(y @ cinv_y),
        "logdet_covariance": float(logdet),
        "n_observations": int(len(y)),
    }


def relative_astrometry_nuisance_statistics(
    epochs, model_separation_au, model_position_angle_rad,
    observed_separation_arcsec, separation_error_arcsec,
    observed_position_angle_rad, position_angle_error_rad,
    separation_pa_correlation=None, duplicate_epoch_year=2016.0,
    epoch_tolerance_years=1e-5, exclude_duplicate=True,
):
    """Build parallax-only sufficient statistics for ORVARA rho/PA data.

    By default exactly one row at the duplicate Gaia relative-position epoch
    is required and excluded. Set exclude_duplicate=False only for a native
    ORVARA reference calculation, where all rows including J2016.0 are retained.
    All angular quantities are in arcsec/radians, so the shared parallax
    nuisance parameter is in arcsec.
    """
    arrays = [np.asarray(v, dtype=float) for v in (
        epochs, model_separation_au, model_position_angle_rad,
        observed_separation_arcsec, separation_error_arcsec,
        observed_position_angle_rad, position_angle_error_rad,
    )]
    if any(a.ndim != 1 for a in arrays) or len({len(a) for a in arrays}) != 1:
        raise ValueError("relative-astrometry inputs must be equal-length vectors")
    if not arrays[0].size or any(not np.all(np.isfinite(a)) for a in arrays):
        raise ValueError("relative-astrometry inputs must be nonempty and finite")
    ep, sep_model, pa_model, sep_obs, sep_err, pa_obs, pa_err = arrays
    if np.any(sep_err <= 0) or np.any(pa_err <= 0) or np.any(sep_model <= 0):
        raise ValueError("separation and position-angle uncertainties and model separations must be positive")
    corr = (np.zeros(len(ep)) if separation_pa_correlation is None
            else np.asarray(separation_pa_correlation, dtype=float))
    if corr.shape != ep.shape or not np.all(np.isfinite(corr)) or np.any(np.abs(corr) >= 1):
        raise ValueError("separation_pa_correlation must be finite and strictly between -1 and 1")
    epoch_years = np.where(ep > 3000, 2000.0 + (ep - 2451544.5) / 365.25, ep)
    duplicate = np.abs(epoch_years - duplicate_epoch_year) <= epoch_tolerance_years
    if exclude_duplicate:
        if int(np.count_nonzero(duplicate)) != 1:
            raise ValueError("exactly one duplicated J2016.0 relative-astrometry row must be identified")
        keep = ~duplicate
        excluded_index = int(np.flatnonzero(duplicate)[0])
    else:
        keep = np.ones(len(ep), dtype=bool)
        excluded_index = None
    if not np.any(keep):
        raise ValueError("no independent relative-astrometry rows remain after J2016.0 exclusion")
    info = np.zeros((3, 3))
    rhs = np.zeros(3)
    quadratic = 0.0
    logdet_covariance = 0.0
    for i in np.flatnonzero(keep):
        rho = corr[i]
        denom = 1.0 - rho*rho
        dpa = (pa_model[i] - pa_obs[i] + np.pi) % (2*np.pi) - np.pi
        se, pe = sep_err[i], pa_err[i]
        m = sep_model[i]
        y = sep_obs[i]
        # Expand the correlated separation/PA chi-square as a quadratic
        # in parallax, preserving ORVARA's sign convention.
        info[0, 0] += m*m / (denom*se*se)
        rhs[0] += m*y / (denom*se*se) + rho*m*dpa/(denom*se*pe)
        quadratic += y*y/(denom*se*se) + dpa*dpa/(denom*pe*pe) + 2*rho*y*dpa/(denom*se*pe)
        logdet_covariance += np.log(denom*se*se*pe*pe)
    return {
        "information": info, "rhs": rhs, "quadratic": float(quadratic),
        "logdet_covariance": float(logdet_covariance), "n_observations": int(2*np.count_nonzero(keep)),
        "excluded_epoch_year": float(duplicate_epoch_year),
        "excluded_row_index": excluded_index,
        "retained_rows": int(np.count_nonzero(keep)),
    }


def combine_nuisance_sufficient_statistics(*blocks):
    """Add independent Gaussian/quadratic blocks sharing the same nuisance vector."""
    if not blocks:
        raise ValueError("at least one sufficient-statistics block is required")
    information = np.zeros((3, 3))
    rhs = np.zeros(3)
    quadratic = logdet = 0.0
    n_observations = 0
    for block in blocks:
        m = np.asarray(block["information"], dtype=float)
        if (m.shape != (3, 3) or not np.all(np.isfinite(m)) or
                not np.allclose(m, m.T, atol=1e-12) or
                np.linalg.eigvalsh(m).min() < -1e-10):
            raise ValueError("each block information matrix must be finite, symmetric, and positive semidefinite")
        b = np.asarray(block["rhs"], dtype=float)
        if b.shape != (3,) or not np.all(np.isfinite(b)):
            raise ValueError("each rhs must be a finite length-3 vector")
        c = float(block["quadratic"])
        ld = float(block.get("logdet_covariance", 0.0))
        n = int(block.get("n_observations", 0))
        if not np.isfinite(c) or not np.isfinite(ld) or n < 0:
            raise ValueError("invalid quadratic block normalization")
        information += m
        rhs += b
        quadratic += c
        logdet += ld
        n_observations += n
    _spd(information, "combined nuisance information")
    return {
        "information": information, "rhs": rhs, "quadratic": quadratic,
        "logdet_covariance": logdet, "n_observations": n_observations,
    }


def marginalize_nuisance_sufficient_statistics(statistics):
    """Marginalize the shared three-vector exactly once after all blocks combine."""
    information = _spd(statistics["information"], "combined nuisance information")
    if information.shape != (3, 3):
        raise ValueError("combined nuisance information must be 3x3")
    rhs = np.asarray(statistics["rhs"], dtype=float)
    if rhs.shape != (3,) or not np.all(np.isfinite(rhs)):
        raise ValueError("combined rhs must be a finite length-3 vector")
    beta = np.linalg.solve(information, rhs)
    chi2 = float(statistics["quadratic"] - rhs @ beta)
    sign, logdet_information = np.linalg.slogdet(information)
    if sign <= 0:
        raise ValueError("combined nuisance information determinant must be positive")
    n = int(statistics["n_observations"])
    dof = n - 3
    loglike = -0.5 * (
        chi2 + float(statistics["logdet_covariance"]) +
        float(logdet_information) + dof*np.log(2*np.pi)
    )
    return {
        "log_likelihood": float(loglike), "nuisance_mle": beta,
        "chi_square": chi2, "logdet_nuisance_information": float(logdet_information),
        "degrees_of_freedom": dof,
    }


def build_joint_gaia_observables_from_audit(source_a, source_b, standardized_cross_source=None):
    """Create the eight Gaia observables and covariance from two audit records.

    Positions are A-minus-B in the local tangent plane at B. Values and
    covariance use mas and mas/year. The input covariance_5x5 arrays must
    follow (ra*, dec, parallax, pmra, pmdec).
    """
    required = ("ra", "dec", "parallax", "pmra", "pmdec", "covariance_5x5")
    for label, source in (("source_a", source_a), ("source_b", source_b)):
        if any(key not in source for key in required):
            raise ValueError(f"{label} is missing a required Gaia audit field")
    dec_b = np.deg2rad(float(source_b["dec"]))
    dra_deg = (float(source_a["ra"]) - float(source_b["ra"]) + 180.0) % 360.0 - 180.0
    east_mas = dra_deg * np.cos(dec_b) * 3.6e6
    north_mas = (float(source_a["dec"]) - float(source_b["dec"])) * 3.6e6
    observed = np.asarray([
        east_mas, north_mas,
        source_a["parallax"], source_b["parallax"],
        source_a["pmra"], source_a["pmdec"],
        source_b["pmra"], source_b["pmdec"],
    ], dtype=float)
    source_cov = build_joint_source_covariance(
        source_a["covariance_5x5"], source_b["covariance_5x5"],
        standardized_cross_source,
    )
    return observed, transform_joint_covariance(source_cov)


def extract_orvara_joint_model_coefficients(model, relative_astrometry_epochs,
                                            duplicate_epoch_year=2016.0,
                                            epoch_tolerance_years=1e-5):
    """Read orbital coefficients through ORVARA's public model API.

    The Gaia relative position is taken from the unique J2016.0 row in the
    relative-astrometry model arrays. That row is used for the Gaia position
    prediction but is separately excluded from the relative-astrometry
    likelihood. ORVARA defines PA from north through east.
    """
    sep = np.asarray(model.return_relsep(), dtype=float)
    pa = np.asarray(model.return_PAs(), dtype=float)
    epochs = np.asarray(relative_astrometry_epochs, dtype=float)
    if (sep.ndim != 1 or pa.shape != sep.shape or epochs.shape != sep.shape or
            not np.all(np.isfinite(sep)) or not np.all(np.isfinite(pa)) or
            not np.all(np.isfinite(epochs))):
        raise ValueError("ORVARA relative astrometry arrays and epochs are invalid")
    if np.any(sep <= 0):
        raise ValueError("ORVARA relative separations must be positive")
    epoch_years = np.where(epochs > 3000, 2000.0 + (epochs - 2451544.5) / 365.25, epochs)
    duplicate = np.abs(epoch_years - duplicate_epoch_year) <= epoch_tolerance_years
    if np.count_nonzero(duplicate) != 1:
        raise ValueError("exactly one J2016.0 row is required for the Gaia position prediction")
    i = int(np.flatnonzero(duplicate)[0])
    values = np.asarray([
        float(model.pmra_G_B), float(model.pmdec_G_B),
        float(model.pmra_G), float(model.pmdec_G),
        float(model.pmra_H), float(model.pmdec_H),
        float(model.pmra_HG), float(model.pmdec_HG),
    ])
    if not np.all(np.isfinite(values)):
        raise ValueError("ORVARA public proper-motion predictions are nonfinite")
    return {
        "relative_east_au": float(sep[i] * np.sin(pa[i])),
        "relative_north_au": float(sep[i] * np.cos(pa[i])),
        "gaia_position_row_index": i,
        "gaia_pm_a_au_per_year": values[:2],
        "gaia_pm_b_au_per_year": values[2:4],
        "hip_pm_au_per_year": values[4:6],
        "hg_pm_au_per_year": values[6:8],
        "relative_astrometry_model_separation_au": sep,
        "relative_astrometry_model_position_angle_rad": pa,
    }

def proper_motion_nuisance_statistics(observed_mas_per_year, orbital_au_per_year,
                                      covariance_mas2_per_year2):
    """Sufficient statistics for one two-coordinate PM block.

    Inputs are in mas/year and mas^2/year^2. The shared nuisance parameters
    are parallax in mas and barycentric PMRA/PMDec in mas/year.
    """
    observed = np.asarray(observed_mas_per_year, dtype=float)
    orbital = np.asarray(orbital_au_per_year, dtype=float)
    covariance = _spd(covariance_mas2_per_year2, "proper-motion covariance")
    if observed.shape != (2,) or orbital.shape != (2,) or covariance.shape != (2, 2):
        raise ValueError("proper-motion block must contain two coordinates")
    design = np.array([[orbital[0], 1., 0.], [orbital[1], 0., 1.]])
    return gaussian_nuisance_sufficient_statistics(observed, design, covariance)


def assemble_orvara_joint_astrometric_statistics(
    gaia_observed, gaia_covariance, model_coefficients,
    hip_observed_mas_per_year, hip_covariance_mas2_per_year2,
    hg_observed_mas_per_year, hg_covariance_mas2_per_year2,
    relative_astrometry,
):
    """Assemble Gaia, Hipparcos, HGCA, and relative-astrometry blocks once.

    Gaia observations/covariance use mas and mas/year. Hipparcos and HGCA
    PM inputs must be converted to mas/year before calling. Relative
    astrometry retains its native arcsec/radian input units; its model
    separation coefficient is divided by 1000 so the common parallax
    nuisance remains in mas. The duplicate J2016.0 row is excluded by the
    relative-astrometry helper. RV and relative-RV likelihoods are deliberately
    outside this function because they do not share the astrometric nuisance.
    """
    gaia_design = build_orbit_nuisance_design(
        model_coefficients["relative_east_au"],
        model_coefficients["relative_north_au"],
        *model_coefficients["gaia_pm_a_au_per_year"],
        *model_coefficients["gaia_pm_b_au_per_year"],
    )
    gaia = gaussian_nuisance_sufficient_statistics(
        gaia_observed, gaia_design, gaia_covariance
    )
    hip = proper_motion_nuisance_statistics(
        hip_observed_mas_per_year,
        model_coefficients["hip_pm_au_per_year"],
        hip_covariance_mas2_per_year2,
    )
    hg = proper_motion_nuisance_statistics(
        hg_observed_mas_per_year,
        model_coefficients["hg_pm_au_per_year"],
        hg_covariance_mas2_per_year2,
    )
    relative = relative_astrometry_nuisance_statistics(
        **{
            **relative_astrometry,
            "model_separation_au": np.asarray(relative_astrometry["model_separation_au"], dtype=float) / 1000.0,
        }
    )
    combined = combine_nuisance_sufficient_statistics(gaia, hip, hg, relative)
    return {
        "blocks": {"gaia_joint": gaia, "hipparcos_pm": hip,
                   "hgca_pm": hg, "relative_astrometry": relative},
        "combined": combined,
        "marginalized": marginalize_nuisance_sufficient_statistics(combined),
    }


def covariance_from_hgca_row(row, component):
    """Reconstruct an ORVARA HGCA 2x2 PM covariance from a FITS row.

    component is 'hip', 'hg', or 'gaia'. Returned covariance is in mas^2/year^2,
    suitable for the shared astrometric assembly after ORVARA PM values
    are converted from arcsec/year to mas/year.
    """
    if component not in ("hip", "hg", "gaia"):
        raise ValueError("component must be 'hip' or 'hg'")
    e_ra = float(row[f"pmra_{component}_error"])
    e_dec = float(row[f"pmdec_{component}_error"])
    rho = float(row[f"pmra_pmdec_{component}"])
    if not np.all(np.isfinite([e_ra, e_dec, rho])) or e_ra <= 0 or e_dec <= 0 or abs(rho) >= 1:
        raise ValueError("HGCA PM errors/correlation are invalid")
    return np.array([
        [e_ra*e_ra, rho*e_ra*e_dec],
        [rho*e_ra*e_dec, e_dec*e_dec],
    ])


def orvara_rv_minus2loglike(
    observed_rv, error_rv, model_rv, instrument_index, jitter_variance,
    observed_relative_rv=None, error_relative_rv=None, model_relative_rv=None,
    preserve_pinned_relative_rv_behavior=True,
):
    """Reproduce the pinned ORVARA RV and relative-RV contribution.

    RV zero points are analytically marginalized independently by instrument.
    jitter_variance is the linear variance (10**the corresponding ORVARA
    log-variance parameter). ORVARA's pinned calcL assigns, rather than adds,
    chisq_relRV inside its loop; the default preserves that exact behavior for
    native-equivalence work. Set preserve_pinned_relative_rv_behavior=False
    only for an explicitly separate corrected-likelihood experiment.
    """
    y = np.asarray(observed_rv, dtype=float)
    e = np.asarray(error_rv, dtype=float)
    m = np.asarray(model_rv, dtype=float)
    inst = np.asarray(instrument_index, dtype=int)
    jit = np.asarray(jitter_variance, dtype=float)
    if y.ndim != 1 or e.shape != y.shape or m.shape != y.shape or inst.shape != y.shape:
        raise ValueError("RV arrays must be equal-length vectors")
    if not len(y) or not np.all(np.isfinite(y)) or not np.all(np.isfinite(e)) or not np.all(np.isfinite(m)):
        raise ValueError("RV arrays must be nonempty and finite")
    if np.any(e <= 0) or jit.ndim != 1 or not len(jit) or not np.all(np.isfinite(jit)) or np.any(jit <= 0):
        raise ValueError("RV errors and jitter variances must be positive and finite")
    if np.any(inst < 0) or np.any(inst >= len(jit)):
        raise ValueError("RV instrument index is outside the jitter vector")
    variance = e*e + jit[inst]
    residual = y - m
    value = float(np.sum(np.log(variance)))
    for k in range(len(jit)):
        mask = inst == k
        if not np.any(mask):
            continue
        ivar = 1.0 / variance[mask]
        a = float(np.sum(ivar))
        b = float(np.sum(-2.0 * residual[mask] * ivar))
        c = float(np.sum(residual[mask]**2 * ivar))
        value += c - b*b/(4.0*a) + np.log(a)
    if observed_relative_rv is not None:
        yr = np.asarray(observed_relative_rv, dtype=float)
        er = np.asarray(error_relative_rv, dtype=float)
        mr = np.asarray(model_relative_rv, dtype=float)
        if yr.ndim != 1 or er.shape != yr.shape or mr.shape != yr.shape or not len(yr):
            raise ValueError("relative-RV arrays must be equal-length nonempty vectors")
        if not np.all(np.isfinite(yr)) or not np.all(np.isfinite(er)) or not np.all(np.isfinite(mr)) or np.any(er <= 0):
            raise ValueError("relative-RV inputs must be finite with positive errors")
        terms = ((yr - mr) / er)**2
        value += float(terms[-1] if preserve_pinned_relative_rv_behavior else np.sum(terms))
    return value


def joint_gaia_pm_sufficient_statistics(source_a, source_b, model_coefficients,
                                        standardized_cross_source=None):
    """Build the Gaia PM-only block, preserving the 5x5 source covariance.

    This PM-only projection is used for a like-for-like check against native
    ORVARA's two independent 2x2 Gaia PM blocks. It intentionally omits the
    position and parallax rows, which are tested as the new joint replacement.
    """
    source_cov = build_joint_source_covariance(
        source_a["covariance_5x5"], source_b["covariance_5x5"],
        standardized_cross_source,
    )
    pm_indices = [3, 4, 8, 9]
    covariance = source_cov[np.ix_(pm_indices, pm_indices)]
    observed = np.asarray([
        source_a["pmra"], source_a["pmdec"],
        source_b["pmra"], source_b["pmdec"],
    ], dtype=float)
    a = np.asarray(model_coefficients["gaia_pm_a_au_per_year"], dtype=float)
    b = np.asarray(model_coefficients["gaia_pm_b_au_per_year"], dtype=float)
    if observed.shape != (4,) or a.shape != (2,) or b.shape != (2,):
        raise ValueError("Gaia PM-only inputs must contain two coordinates per source")
    design = np.array([
        [a[0], 1., 0.], [a[1], 0., 1.],
        [b[0], 1., 0.], [b[1], 0., 1.],
    ])
    return gaussian_nuisance_sufficient_statistics(observed, design, covariance)


def native_orvara_gaia_pm_reference_statistics(source_a, source_b, model_coefficients,
                                                covariance_a_pm, covariance_b_pm):
    """Independent two-block reference matching native ORVARA's Gaia PM form."""
    a = proper_motion_nuisance_statistics(
        [source_a["pmra"], source_a["pmdec"]],
        model_coefficients["gaia_pm_a_au_per_year"], covariance_a_pm,
    )
    b = proper_motion_nuisance_statistics(
        [source_b["pmra"], source_b["pmdec"]],
        model_coefficients["gaia_pm_b_au_per_year"], covariance_b_pm,
    )
    return combine_nuisance_sufficient_statistics(a, b)


def assert_sufficient_statistics_equivalent(left, right, rtol=1e-10, atol=1e-10):
    """Raise with a specific diagnostic if two nuisance blocks disagree."""
    for key in ("information", "rhs"):
        if not np.allclose(left[key], right[key], rtol=rtol, atol=atol):
            raise AssertionError(f"matched nuisance {key} differs")
    for key in ("quadratic", "logdet_covariance"):
        if not np.isclose(left[key], right[key], rtol=rtol, atol=atol):
            raise AssertionError(f"matched nuisance {key} differs")
    if int(left["n_observations"]) != int(right["n_observations"]):
        raise AssertionError("matched nuisance observation counts differ")
    return True


def symmetric_whitened_residual_contributions(residual, covariance):
    """Return covariance-aware coordinate contributions using symmetric whitening.

    The squared whitened components sum exactly to r.T C^-1 r. Symmetric
    whitening avoids the observation-order dependence of a Cholesky factor.
    Marginal standardized residuals are also returned, but do not add to chi2.
    """
    r = np.asarray(residual, dtype=float)
    c = _spd(covariance, "diagnostic covariance")
    if r.shape != (c.shape[0],) or not np.all(np.isfinite(r)):
        raise ValueError("diagnostic residual must be finite and match covariance")
    eigenvalues, eigenvectors = np.linalg.eigh(c)
    inverse_sqrt = (eigenvectors * (1.0 / np.sqrt(eigenvalues))) @ eigenvectors.T
    whitened = inverse_sqrt @ r
    marginal = r / np.sqrt(np.diag(c))
    return {
        "residual": r.tolist(),
        "marginal_standardized_residual": marginal.tolist(),
        "symmetric_whitened_residual": whitened.tolist(),
        "whitened_squared_contribution": (whitened * whitened).tolist(),
        "chi_square": float(whitened @ whitened),
    }


def orvara_runtime_joint_likelihood(
    data, model, params, hgca_row, gaia_audit, relative_astrometry_data,
    rv_data, relative_rv_data=None, standardized_cross_source=None,
    include_residual_diagnostics=False, companion_pm_covariance_scale=1.0,
):
    """Evaluate the replacement likelihood from live pinned-ORVARA objects.

    Call after ORVARA's calc_EA_RPP, calc_RV, calc_relRV (when present),
    calc_offsets, and calc_PMs_no_epoch_astrometry. This function does not
    free or mutate the supplied Data, Model, or Params objects.

    Returns the objective -2 ln L up to constants independent of orbital
    parameters. Native Gaia PM/parallax terms are not added: the joint
    eight-observable Gaia block replaces them. Hipparcos PM, HGCA PM, RV,
    relative RV, and nonduplicate relative astrometry are retained.
    """
    ast = np.asarray(relative_astrometry_data, dtype=float)
    rv = np.asarray(rv_data, dtype=float)
    if ast.ndim != 2 or ast.shape[1] < 5:
        raise ValueError("relative astrometry must have at least five columns")
    if rv.ndim != 2 or rv.shape[1] < 4:
        raise ValueError("RV data must have epoch, velocity, uncertainty, and instrument columns")
    if len(ast) != int(model.nAst) or len(rv) != int(model.nRV):
        raise ValueError("runtime model counts do not match the supplied observation arrays")
    coeff = extract_orvara_joint_model_coefficients(model, ast[:, 0])
    sources = gaia_audit["sources"]
    if (not np.isfinite(companion_pm_covariance_scale)
            or companion_pm_covariance_scale <= 0):
        raise ValueError("companion_pm_covariance_scale must be finite and positive")
    source_a = dict(sources["A"])
    source_a_covariance = _spd(source_a["covariance_5x5"], "companion A Gaia covariance")
    # The published Table 5 companion-A PM uncertainty is inflated by 1.37.
    # Scale both PM standard deviations and their covariances with the other
    # astrometric parameters, preserving the published correlation coefficients.
    scale = np.diag([1.0, 1.0, 1.0,
                     companion_pm_covariance_scale, companion_pm_covariance_scale])
    source_a["covariance_5x5"] = scale @ source_a_covariance @ scale
    gaia_observed, gaia_covariance = build_joint_gaia_observables_from_audit(
        source_a, sources["B"], standardized_cross_source
    )
    rel = {
        "epochs": ast[:, 0],
        "model_separation_au": coeff["relative_astrometry_model_separation_au"],
        "model_position_angle_rad": coeff["relative_astrometry_model_position_angle_rad"],
        "observed_separation_arcsec": ast[:, 1],
        "separation_error_arcsec": ast[:, 2],
        "observed_position_angle_rad": np.deg2rad(ast[:, 3]),
        "position_angle_error_rad": np.deg2rad(ast[:, 4]),
        "separation_pa_correlation": ast[:, 5] if ast.shape[1] >= 6 else np.zeros(len(ast)),
    }
    astrometry = assemble_orvara_joint_astrometric_statistics(
        gaia_observed, gaia_covariance, coeff,
        np.array([data.pmra_H, data.pmdec_H], dtype=float)*1000.0,
        covariance_from_hgca_row(hgca_row, "hip"),
        np.array([data.pmra_HG, data.pmdec_HG], dtype=float)*1000.0,
        covariance_from_hgca_row(hgca_row, "hg"),
        rel,
    )
    marginalized = astrometry["marginalized"]
    # ORVARA expresses (parallax, barycentric PMRA, PMDec) in arcsec-based
    # units. This adapter uses mas for all three nuisance coordinates; the
    # determinant transforms by (1000^2)^3, adding 6*ln(1000).
    astrometric_minus2 = (
        marginalized["chi_square"] +
        marginalized["logdet_nuisance_information"] + 6.0*np.log(1000.0)
    )
    model_rv = np.asarray(model.return_RVs(), dtype=float)
    jitter_log10_variance = np.asarray(params.return_jitters(), dtype=float)
    jitter_variance = 10.0**jitter_log10_variance
    relative_kwargs = {}
    if relative_rv_data is not None:
        relrv = np.asarray(relative_rv_data, dtype=float)
        if relrv.ndim != 2 or relrv.shape[1] < 3 or len(relrv) != int(model.n_rel_RV):
            raise ValueError("relative-RV rows do not match the ORVARA model")
        relative_kwargs = {
            "observed_relative_rv": relrv[:, 1],
            "error_relative_rv": relrv[:, 2],
            "model_relative_rv": np.asarray(model.return_relRVs(), dtype=float),
        }
    elif int(model.n_rel_RV):
        raise ValueError("ORVARA has relative-RV data but no raw relative-RV rows were supplied")
    rv_minus2 = orvara_rv_minus2loglike(
        rv[:, 1], rv[:, 2], model_rv, rv[:, 3].astype(int),
        jitter_variance, **relative_kwargs,
    )
    beta = np.asarray(marginalized["nuisance_mle"], dtype=float)

    if include_residual_diagnostics:
        # Coordinate-level diagnostics at the same shared nuisance MLE used by
        # the objective. Correlated-coordinate contributions use symmetric
        # whitening; marginal z-scores are descriptive and are not additive.
        gaia_design = build_orbit_nuisance_design(
            coeff["relative_east_au"], coeff["relative_north_au"],
            *coeff["gaia_pm_a_au_per_year"], *coeff["gaia_pm_b_au_per_year"],
        )
        gaia_model_observed = gaia_design @ beta
        gaia_residual = gaia_observed - gaia_model_observed
        gaia_white = symmetric_whitened_residual_contributions(
            gaia_residual, gaia_covariance
        )
        gaia_labels = [
            "A_minus_B_east_position_mas", "A_minus_B_north_position_mas",
            "parallax_A_mas", "parallax_B_mas",
            "pmra_A_mas_per_year", "pmdec_A_mas_per_year",
            "pmra_B_mas_per_year", "pmdec_B_mas_per_year",
        ]
        # A common diagonal-only simplification is evaluated as a diagnostic
        # covariance alternative. It is not preferred over Gaia's published
        # within-source correlations, and the orbital coordinates are held fixed;
        # shared nuisance parameters are re-marginalized under the alternative.
        gaia_diagonal_covariance = np.diag(np.diag(gaia_covariance))
        gaia_diagonal_stats = gaussian_nuisance_sufficient_statistics(
            gaia_observed, gaia_design, gaia_diagonal_covariance
        )
        diagonal_blocks = [
            gaia_diagonal_stats,
            astrometry["blocks"]["hipparcos_pm"],
            astrometry["blocks"]["hgca_pm"],
            astrometry["blocks"]["relative_astrometry"],
        ]
        diagonal_combined = combine_nuisance_sufficient_statistics(*diagonal_blocks)
        diagonal_marginalized = marginalize_nuisance_sufficient_statistics(diagonal_combined)
        diagonal_astrometric_minus2 = (
            diagonal_marginalized["chi_square"]
            + diagonal_marginalized["logdet_nuisance_information"]
            + 6.0*np.log(1000.0)
        )
        # Source-supported alternative: apply the published 1.37 inflation
        # to companion A's Gaia PM standard deviations, preserving all
        # published within-source correlation coefficients.
        source_a_137 = dict(sources["A"])
        covariance_a_137 = _spd(source_a_137["covariance_5x5"], "companion A Gaia covariance")
        scale_137 = np.diag([1.0, 1.0, 1.0, 1.37, 1.37])
        source_a_137["covariance_5x5"] = scale_137 @ covariance_a_137 @ scale_137
        _, gaia_covariance_137 = build_joint_gaia_observables_from_audit(
            source_a_137, sources["B"], standardized_cross_source
        )
        gaia_stats_137 = gaussian_nuisance_sufficient_statistics(
            gaia_observed, gaia_design, gaia_covariance_137
        )
        combined_137 = combine_nuisance_sufficient_statistics(
            gaia_stats_137,
            astrometry["blocks"]["hipparcos_pm"],
            astrometry["blocks"]["hgca_pm"],
            astrometry["blocks"]["relative_astrometry"],
        )
        marginalized_137 = marginalize_nuisance_sufficient_statistics(combined_137)
        astrometric_minus2_137 = (
            marginalized_137["chi_square"]
            + marginalized_137["logdet_nuisance_information"]
            + 6.0*np.log(1000.0)
        )
        published_inflation_sensitivity = {
            "companion_A_pm_error_scale": 1.37,
            "companion_A_pm_sigma_before_mas_per_year": np.sqrt(
                np.diag(covariance_a_137)[3:5]
            ).tolist(),
            "companion_A_pm_sigma_after_mas_per_year": np.sqrt(
                np.diag(source_a_137["covariance_5x5"])[3:5]
            ).tolist(),
            "orbital_coordinates_held_fixed": True,
            "shared_nuisance_parameters_remarginalized": True,
            "current_scale": float(companion_pm_covariance_scale),
            "current_astrometric_minus2loglike": float(astrometric_minus2),
            "published_1p37_astrometric_minus2loglike": float(astrometric_minus2_137),
            "delta_1p37_minus_current_astrometric_minus2loglike": float(
                astrometric_minus2_137 - astrometric_minus2
            ),
            "published_1p37_nuisance_mle": marginalized_137["nuisance_mle"].tolist(),
            "interpretation": "A fixed-orbit covariance sensitivity screen. The separate optimizer run refits orbital parameters under this covariance scenario.",
        }

        gaia_covariance_alternative = {
            "comparison": "published_full_within_source_5x5_covariance_vs_diagonal_only_approximation",
            "orbital_coordinates_held_fixed": True,
            "shared_nuisance_parameters_remarginalized": True,
            "baseline_full_covariance_astrometric_minus2loglike": float(astrometric_minus2),
            "diagonal_only_astrometric_minus2loglike": float(diagonal_astrometric_minus2),
            "delta_diagonal_minus_full_astrometric_minus2loglike": float(
                diagonal_astrometric_minus2 - astrometric_minus2
            ),
            "baseline_chi_square": float(marginalized["chi_square"]),
            "diagonal_only_chi_square": float(diagonal_marginalized["chi_square"]),
            "baseline_nuisance_mle": beta.tolist(),
            "diagonal_only_nuisance_mle": diagonal_marginalized["nuisance_mle"].tolist(),
            "interpretation": "Diagnostic sensitivity at the baseline orbital solution, not a separately optimized fit. The diagonal-only approximation discards published Gaia within-source correlations and is not a preferred covariance model.",
        }

        gaia_diagnostics = {
            "coordinate_order": gaia_labels,
            "observed": gaia_observed.tolist(),
            "model_at_shared_nuisance_mle": gaia_model_observed.tolist(),
            "residual_diagnostics": {
                label: {
                    "observed": float(gaia_observed[i]),
                    "model": float(gaia_model_observed[i]),
                    "residual": float(gaia_residual[i]),
                    "marginal_standardized_residual": float(gaia_white["marginal_standardized_residual"][i]),
                    "symmetric_whitened_residual": float(gaia_white["symmetric_whitened_residual"][i]),
                    "whitened_squared_contribution": float(gaia_white["whitened_squared_contribution"][i]),
                } for i, label in enumerate(gaia_labels)
            },
            "chi_square_from_whitened_contributions": gaia_white["chi_square"],
            "covariance_diagonal_marginal_z_scores_are_not_additive": True,
            "covariance_eigenvalues": np.linalg.eigvalsh(gaia_covariance).tolist(),
            "covariance_condition_number": float(np.linalg.cond(gaia_covariance)),
        }

        rel_keep = np.ones(len(ast), dtype=bool)
        rel_keep[int(astrometry["blocks"]["relative_astrometry"]["excluded_row_index"])] = False
        rel_model_sep_arcsec = (
            coeff["relative_astrometry_model_separation_au"][rel_keep] * beta[0] / 1000.0
        )
        rel_model_pa = coeff["relative_astrometry_model_position_angle_rad"][rel_keep]
        rel_obs_sep = ast[rel_keep, 1]
        rel_obs_pa = np.deg2rad(ast[rel_keep, 3])
        rel_sep_err = ast[rel_keep, 2]
        rel_pa_err = np.deg2rad(ast[rel_keep, 4])
        rel_corr = ast[rel_keep, 5] if ast.shape[1] >= 6 else np.zeros(np.count_nonzero(rel_keep))
        rel_dsep = rel_model_sep_arcsec - rel_obs_sep
        rel_dpa = (rel_model_pa - rel_obs_pa + np.pi) % (2*np.pi) - np.pi
        rel_chi2_each = (
            rel_dsep**2 / ((1-rel_corr**2)*rel_sep_err**2)
            + rel_dpa**2 / ((1-rel_corr**2)*rel_pa_err**2)
            - 2*rel_corr*rel_dsep*rel_dpa /
              ((1-rel_corr**2)*rel_sep_err*rel_pa_err)
        )
        rel_z_sep = rel_dsep / rel_sep_err
        rel_z_pa = rel_dpa / rel_pa_err
        rel_order = np.argsort(rel_chi2_each)[::-1][:20]
        rel_epochs = ast[rel_keep, 0]
        rel_years = np.where(rel_epochs > 3000,
                             2000.0 + (rel_epochs - 2451544.5) / 365.25,
                             rel_epochs)
        relative_diagnostics = {
            "retained_rows": int(np.count_nonzero(rel_keep)),
            "excluded_j2016_row_index": int(np.flatnonzero(~rel_keep)[0]),
            "correlation_assumption": "per-row rho/PA correlation as supplied; source Table 2 supplies marginal errors only, so zero is the baseline assumption",
            "chi_square_sum": float(np.sum(rel_chi2_each)),
            "chi_square_from_block": float(
                astrometry["blocks"]["relative_astrometry"]["quadratic"]
                - 2.0*beta@astrometry["blocks"]["relative_astrometry"]["rhs"]
                + beta@astrometry["blocks"]["relative_astrometry"]["information"]@beta
            ),
            "chi_square_per_coordinate": float(np.sum(rel_chi2_each)/(2*np.count_nonzero(rel_keep))),
            "separation_residual_arcsec": {
                "median": float(np.median(rel_dsep)),
                "rms": float(np.sqrt(np.mean(rel_dsep**2))),
                "median_absolute": float(np.median(np.abs(rel_dsep))),
                "p95_absolute": float(np.percentile(np.abs(rel_dsep), 95)),
                "max_absolute": float(np.max(np.abs(rel_dsep))),
            },
            "position_angle_residual_mas": {
                "median": float(np.rad2deg(np.median(rel_dpa))*3.6e6),
                "rms": float(np.rad2deg(np.sqrt(np.mean(rel_dpa**2)))*3.6e6),
                "median_absolute": float(np.rad2deg(np.median(np.abs(rel_dpa)))*3.6e6),
                "p95_absolute": float(np.percentile(np.abs(np.rad2deg(rel_dpa)), 95)*3.6e6),
                "max_absolute": float(np.max(np.abs(np.rad2deg(rel_dpa)))*3.6e6),
            },
            "marginal_standardized_residual_summary": {
                "separation_rms": float(np.sqrt(np.mean(rel_z_sep**2))),
                "separation_p95_absolute": float(np.percentile(np.abs(rel_z_sep), 95)),
                "position_angle_rms": float(np.sqrt(np.mean(rel_z_pa**2))),
                "position_angle_p95_absolute": float(np.percentile(np.abs(rel_z_pa), 95)),
            },
            "largest_epoch_contributions": [
                {
                    "input_row_index": int(np.flatnonzero(rel_keep)[i]),
                    "epoch_decimal_year": float(rel_years[i]),
                    "separation_residual_arcsec": float(rel_dsep[i]),
                    "position_angle_residual_rad": float(rel_dpa[i]),
                    "position_angle_residual_mas": float(np.rad2deg(rel_dpa[i])*3.6e6),
                    "separation_marginal_z": float(rel_z_sep[i]),
                    "position_angle_marginal_z": float(rel_z_pa[i]),
                    "joint_epoch_chi_square": float(rel_chi2_each[i]),
                    "rho_pa_correlation": float(rel_corr[i]),
                } for i in rel_order
            ],
            "per_epoch_chi_square_is_additive": True,
        }
        relative_diagnostics["chi_square_absolute_difference_from_expanded_block"] = float(
            abs(relative_diagnostics["chi_square_sum"] -
                relative_diagnostics["chi_square_from_block"])
        )
        relative_diagnostics["chi_square_relative_difference_from_expanded_block"] = float(
            relative_diagnostics["chi_square_absolute_difference_from_expanded_block"]
            / max(1.0, abs(relative_diagnostics["chi_square_from_block"]))
        )
        if not np.isclose(relative_diagnostics["chi_square_sum"],
                          relative_diagnostics["chi_square_from_block"],
                          rtol=1e-8, atol=1e-6):
            raise AssertionError(
                "relative-astrometry diagnostic chi-square mismatch beyond "
                "floating-point cancellation tolerance: "
                f"per-row={relative_diagnostics['chi_square_sum']:.12g}, "
                f"block={relative_diagnostics['chi_square_from_block']:.12g}"
            )

    block_diagnostics = {}
    for name, block in astrometry["blocks"].items():
        m = np.asarray(block["information"], dtype=float)
        b = np.asarray(block["rhs"], dtype=float)
        block_diagnostics[name] = {
            "chi_square_at_shared_nuisance_mle": float(
                block["quadratic"] - 2.0*beta@b + beta@m@beta
            ),
            "logdet_covariance": float(block["logdet_covariance"]),
            "n_observations": int(block["n_observations"]),
        }
    return {
        "minus_2_log_likelihood_up_to_constants": float(astrometric_minus2 + rv_minus2),
        "astrometric_minus_2_log_likelihood_up_to_constants": float(astrometric_minus2),
        "rv_minus_2_log_likelihood_up_to_constants": float(rv_minus2),
        "astrometric_chi_square": float(marginalized["chi_square"]),
        "logdet_nuisance_information": float(marginalized["logdet_nuisance_information"]),
        "nuisance_mle": beta,
        "astrometric_block_diagnostics_at_shared_mle": block_diagnostics,
        "gaia_position_row_index": coeff["gaia_position_row_index"],
        "excluded_relative_astrometry_row_index": astrometry["blocks"]["relative_astrometry"]["excluded_row_index"],
        "nuisance_statistics": astrometry["combined"],
        "companion_pm_covariance_scale": float(companion_pm_covariance_scale),
        **({
            "gaia_per_observable_diagnostics": gaia_diagnostics,
            "gaia_covariance_alternative_diagnostics": gaia_covariance_alternative,
            "published_companion_pm_inflation_sensitivity": published_inflation_sensitivity,
            "unavailable_covariance_alternatives": {
                "cross_source_A_B_covariance": "No source-matched cross-source covariance is published in the retrieved Gaia catalogue; K=0 remains an explicit assumption, not an estimate.",
                "relative_astrometry_rho_pa_covariance": "The 2025 Table 2 input publishes marginal separation and PA errors but no per-epoch correlation; zero remains the declared working assumption. No unsupported correlation values are fitted.",
            },
            "relative_astrometry_residual_diagnostics": relative_diagnostics,
        } if include_residual_diagnostics else {}),
        "block_observation_counts": {name: int(block["n_observations"]) for name, block in astrometry["blocks"].items()},
    }


def companion_gaia_pm_covariance(companion_gaia):
    """Return the native ORVARA resolved-companion PM covariance in mas^2/yr^2."""
    e_ra = float(companion_gaia["e_pmra"])
    e_dec = float(companion_gaia["e_pmdec"])
    rho = float(companion_gaia["corr_pmra_pmdec"])
    if not np.all(np.isfinite([e_ra, e_dec, rho])) or e_ra <= 0 or e_dec <= 0 or abs(rho) >= 1:
        raise ValueError("companion Gaia PM errors/correlation are invalid")
    return np.array([[e_ra*e_ra, rho*e_ra*e_dec],
                     [rho*e_ra*e_dec, e_dec*e_dec]])


def native_orvara_astrometric_reference_statistics(
    data, model, hgca_row, companion_gaia, relative_astrometry_data,
):
    """Reconstruct pinned calcL's astrometric normal equations from live objects.

    This reference deliberately retains native ORVARA's single HGCA parallax
    prior and all relative-astrometry rows, including J2016.0. It is used only
    for matched-input equivalence checks, not as the replacement likelihood.
    """
    ast = np.asarray(relative_astrometry_data, dtype=float)
    if ast.ndim != 2 or ast.shape[1] < 5 or len(ast) != int(model.nAst):
        raise ValueError("native reference relative-astrometry rows do not match ORVARA")
    coeff = extract_orvara_joint_model_coefficients(model, ast[:, 0])
    gaia_a = proper_motion_nuisance_statistics(
        [data.pmra_G_B*1000.0, data.pmdec_G_B*1000.0],
        coeff["gaia_pm_a_au_per_year"],
        companion_gaia_pm_covariance(companion_gaia),
    )
    gaia_b = proper_motion_nuisance_statistics(
        [data.pmra_G*1000.0, data.pmdec_G*1000.0],
        coeff["gaia_pm_b_au_per_year"],
        covariance_from_hgca_row(hgca_row, "gaia"),
    )
    hip = proper_motion_nuisance_statistics(
        [data.pmra_H*1000.0, data.pmdec_H*1000.0],
        coeff["hip_pm_au_per_year"],
        covariance_from_hgca_row(hgca_row, "hip"),
    )
    hg = proper_motion_nuisance_statistics(
        [data.pmra_HG*1000.0, data.pmdec_HG*1000.0],
        coeff["hg_pm_au_per_year"],
        covariance_from_hgca_row(hgca_row, "hg"),
    )
    relative = relative_astrometry_nuisance_statistics(
        epochs=ast[:, 0],
        model_separation_au=coeff["relative_astrometry_model_separation_au"]/1000.0,
        model_position_angle_rad=coeff["relative_astrometry_model_position_angle_rad"],
        observed_separation_arcsec=ast[:, 1],
        separation_error_arcsec=ast[:, 2],
        observed_position_angle_rad=np.deg2rad(ast[:, 3]),
        position_angle_error_rad=np.deg2rad(ast[:, 4]),
        separation_pa_correlation=ast[:, 5] if ast.shape[1] >= 6 else np.zeros(len(ast)),
        exclude_duplicate=False,
    )
    parallax = gaussian_nuisance_sufficient_statistics(
        [float(data.plx)*1000.0],
        np.array([[1.0, 0.0, 0.0]]),
        np.array([[(float(data.plx_err)*1000.0)**2]]),
    )
    blocks = {
        "gaia_companion_a_pm": gaia_a, "gaia_primary_b_pm": gaia_b,
        "hipparcos_pm": hip, "hgca_pm": hg,
        "relative_astrometry": relative, "hgca_parallax_prior": parallax,
    }
    combined = combine_nuisance_sufficient_statistics(*blocks.values())
    return {
        "blocks": blocks, "combined": combined,
        "marginalized": marginalize_nuisance_sufficient_statistics(combined),
        "model_coefficients": coeff,
        "logdet_nuisance_information_orvara_arcsec_units": float(
            marginalize_nuisance_sufficient_statistics(combined)["logdet_nuisance_information"]
            + 6.0*np.log(1000.0)
        ),
    }
