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
