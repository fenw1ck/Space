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
