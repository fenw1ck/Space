"""Build a deterministic, uncertainty-aware Gaia DR3 stellar motion artifact.

The Gaia catalog is the immutable measurement input. This build derives
source-specific parallax calibration, Bayesian distance posteriors, correlated
astrometric samples, Cartesian state samples, and epoch-independent motion
vectors. Browser controls only transform these committed samples.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from zero_point import zpt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "stellar-catalog.json"
OUTPUT = ROOT / "data" / "stellar-playback.json"
PRIOR_SCALE_LENGTH_PC = 1350.0
GRID_SIZE = 60001
STATE_SAMPLE_COUNT = 1024
REFERENCE_EPOCH = 2016.0
MAS_TO_RAD = math.pi / (180.0 * 3600.0 * 1000.0)
KM_S_TO_PC_YR = 1.0227121650537077e-6
OBLIQUITY_DEG = 23.439291111
_ZPT_TABLES_LOADED = False
PARAMETERS = ("ra", "dec", "parallax", "pmra", "pmdec")
CONDITIONAL_INDICES = (0, 1, 3, 4)


def _quantile(values: np.ndarray, weights: np.ndarray, fraction: float) -> float:
    order = np.argsort(values)
    ordered_values = values[order]
    cumulative = np.cumsum(weights[order])
    return float(np.interp(fraction * cumulative[-1], cumulative, ordered_values))


def _distance_grid(parallax_mas: float, sigma_mas: float) -> tuple[np.ndarray, np.ndarray]:
    if not math.isfinite(parallax_mas) or not math.isfinite(sigma_mas) or sigma_mas <= 0:
        raise ValueError("A finite parallax and positive formal uncertainty are required")
    if parallax_mas <= 0:
        raise ValueError("The nearby-star distance posterior requires positive corrected parallax")
    estimate = 1000.0 / parallax_mas
    sigma_distance = 1000.0 * sigma_mas / (parallax_mas * parallax_mas)
    low = max(0.001, estimate - 12.0 * sigma_distance)
    high = max(estimate + 12.0 * sigma_distance, estimate * 1.001)
    distances = np.linspace(low, high, GRID_SIZE)
    residual = (parallax_mas - 1000.0 / distances) / sigma_mas
    log_weight = 2.0 * np.log(distances) - distances / PRIOR_SCALE_LENGTH_PC - 0.5 * residual**2
    weights = np.exp(log_weight - np.max(log_weight))
    # Grid integration is uniform in distance. Normalize for inverse-CDF draws.
    weights /= np.sum(weights)
    return distances, weights


def distance_posterior(parallax_mas: float, sigma_mas: float) -> dict[str, float]:
    """EDSD posterior p(r|parallax) ∝ r² exp(-r/L) N(parallax|1000/r,sigma)."""
    distances, weights = _distance_grid(parallax_mas, sigma_mas)
    return {
        "q16_pc": _quantile(distances, weights, 0.16),
        "median_pc": _quantile(distances, weights, 0.50),
        "q84_pc": _quantile(distances, weights, 0.84),
    }


def _rows_for_star(bundle: dict[str, Any], object_id: str) -> dict[str, dict[str, Any]]:
    result = {}
    for row in bundle["measurements"]:
        if row["subject_object_id"] != object_id:
            continue
        suffix = row["measurement_id"].rsplit(".", 1)[-1]
        if suffix in {"ra", "dec", "parallax", "pmra", "pmdec", "radial_velocity"}:
            result[suffix] = row
    missing = set(PARAMETERS) - set(result)
    if missing:
        raise ValueError(f"Missing Gaia astrometry for {object_id}: {sorted(missing)}")
    return result


def _source_metadata(obj: dict[str, Any], sources: dict[str, dict[str, Any]]) -> dict[str, Any]:
    for source_id in obj.get("source_ids", []):
        source = sources.get(source_id, {})
        if source.get("source_type") == "dataset" and source.get("dataset_version") == "Gaia DR3":
            return source.get("metadata", {})
    return {}


def _ecliptic_latitude_deg(ra_deg: float, dec_deg: float) -> float:
    alpha, delta = math.radians(ra_deg), math.radians(dec_deg)
    epsilon = math.radians(OBLIQUITY_DEG)
    sin_beta = math.sin(delta) * math.cos(epsilon) - math.cos(delta) * math.sin(epsilon) * math.sin(alpha)
    return math.degrees(math.asin(max(-1.0, min(1.0, sin_beta))))


def source_parallax_zero_point(
    metadata: dict[str, Any], ra_deg: float, dec_deg: float
) -> dict[str, Any]:
    """Evaluate the published Lindegren Gaia EDR3/DR3 recipe only in its valid domain."""
    inputs = {
        "phot_g_mean_mag": metadata.get("phot_g_mean_mag"),
        "nu_eff_used_in_astrometry": metadata.get("nu_eff_used_in_astrometry"),
        "pseudocolour": metadata.get("pseudocolour"),
        "ecl_lat": metadata.get("ecl_lat") if metadata.get("ecl_lat") is not None else _ecliptic_latitude_deg(ra_deg, dec_deg),
        "astrometric_params_solved": metadata.get("astrometric_params_solved"),
    }
    solution = inputs["astrometric_params_solved"]
    color_value = inputs["nu_eff_used_in_astrometry"] if solution == 31 else inputs["pseudocolour"]
    if (solution not in (31, 95) or inputs["phot_g_mean_mag"] is None or color_value is None):
        return {
            "status": "not_applied_missing_calibration_inputs",
            "zero_point_mas": None,
            "corrected_parallax_formula": "parallax_corrected = parallax_observed - zero_point",
            "inputs": inputs,
        }
    global _ZPT_TABLES_LOADED
    if not _ZPT_TABLES_LOADED:
        zpt.load_tables()
        _ZPT_TABLES_LOADED = True
    value = zpt.get_zpt(
        inputs["phot_g_mean_mag"],
        inputs["nu_eff_used_in_astrometry"],
        inputs["pseudocolour"],
        inputs["ecl_lat"],
        solution,
        _warnings=False,
    )
    zero_point = float(value)
    if not math.isfinite(zero_point):
        return {
            "status": "not_applied_outside_calibration_domain",
            "zero_point_mas": None,
            "corrected_parallax_formula": "parallax_corrected = parallax_observed - zero_point",
            "inputs": inputs,
            "notes": "The calibration implementation returned no valid value; no extrapolation was substituted.",
        }
    return {
        "status": "applied",
        "zero_point_mas": zero_point,
        "corrected_parallax_formula": "parallax_corrected = parallax_observed - zero_point",
        "model": "Lindegren et al. Gaia EDR3/DR3 source-dependent parallax zero-point recipe",
        "software": "gaiadr3-zeropoint",
        "inputs": inputs,
        "notes": "The recipe is approximate and its validity limits and bright-star caveats remain applicable.",
    }


def _astrometric_covariance(rows: dict[str, dict[str, Any]]) -> tuple[np.ndarray, np.ndarray]:
    """Return observed parameter vector and 5x5 covariance in Gaia's native units.

    Parameter order is (alpha*cos(dec) [mas], delta [mas], parallax [mas],
    mu_alpha*cos(dec) [mas/yr], mu_delta [mas/yr]).
    """
    sigmas = np.array([float(rows[p]["uncertainty"]["upper"]) for p in PARAMETERS], dtype=float)
    values = np.array([0.0, 0.0, float(rows["parallax"]["value"]),
                       float(rows["pmra"]["value"]), float(rows["pmdec"]["value"])], dtype=float)
    if np.any(~np.isfinite(sigmas)) or np.any(sigmas <= 0):
        raise ValueError("All five Gaia astrometric standard errors must be finite and positive")
    covariance = np.diag(sigmas**2)
    for i, parameter in enumerate(PARAMETERS):
        correlations = rows[parameter]["uncertainty"].get("correlations", {})
        for j in range(i + 1, len(PARAMETERS)):
            other = PARAMETERS[j]
            rho = correlations.get(other)
            if rho is None:
                rho = rows[other]["uncertainty"].get("correlations", {}).get(parameter)
            if rho is None:
                raise ValueError(f"Missing Gaia correlation coefficient for {parameter}/{other}")
            if not -1.0 <= float(rho) <= 1.0:
                raise ValueError(f"Invalid correlation coefficient for {parameter}/{other}")
            covariance[i, j] = covariance[j, i] = float(rho) * sigmas[i] * sigmas[j]
    # This is a source-level 5x5 approximation; Gaia documents that
    # between-source correlations are not included in these archive values.
    np.linalg.cholesky(covariance)
    return values, covariance


def _position_velocity(
    ra_deg: np.ndarray, dec_deg: np.ndarray, distance_pc: np.ndarray,
    pmra: np.ndarray, pmdec: np.ndarray, radial_velocity_kms: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    alpha = np.deg2rad(ra_deg)
    delta = np.deg2rad(dec_deg)
    cosd, sind = np.cos(delta), np.sin(delta)
    cosa, sina = np.cos(alpha), np.sin(alpha)
    radial = np.column_stack((cosd*cosa, cosd*sina, sind))
    east = np.column_stack((-sina, cosa, np.zeros_like(alpha)))
    north = np.column_stack((-sind*cosa, -sind*sina, cosd))
    position = distance_pc[:, None] * radial
    velocity = distance_pc[:, None] * MAS_TO_RAD * (
        pmra[:, None] * east + pmdec[:, None] * north
    ) + radial_velocity_kms[:, None] * KM_S_TO_PC_YR * radial
    return position, velocity


def _sample_state(
    obj: dict[str, Any], rows: dict[str, dict[str, Any]], corrected_parallax: float,
    parallax_sigma: float, radial_velocity: dict[str, Any] | None,
) -> tuple[np.ndarray, dict[str, Any]]:
    observed, covariance = _astrometric_covariance(rows)
    # The zero-point correction changes the parallax likelihood location, not
    # the reported Gaia covariance or the astrometric correlation coefficients.
    observed[2] = corrected_parallax
    distances, weights = _distance_grid(corrected_parallax, parallax_sigma)
    seed = int(obj["catalog_identifiers"][-1]["identifier"]) % (2**32)
    rng = np.random.default_rng(seed)
    distance_draws = rng.choice(distances, size=STATE_SAMPLE_COUNT, p=weights)
    true_parallax = 1000.0 / distance_draws

    # Conditional multivariate Gaussian for (alpha*, delta, pmra, pmdec)
    # given each latent parallax. This preserves all published within-source
    # astrometric correlations without double-counting parallax uncertainty.
    other = np.array(CONDITIONAL_INDICES)
    cross = covariance[other, 2]
    conditional_mean = observed[other][None, :] + (
        (true_parallax - corrected_parallax)[:, None] * cross[None, :] / covariance[2, 2]
    )
    conditional_covariance = covariance[np.ix_(other, other)] - np.outer(cross, cross) / covariance[2, 2]
    conditional_cholesky = np.linalg.cholesky(conditional_covariance)
    draws = conditional_mean + rng.standard_normal((STATE_SAMPLE_COUNT, 4)) @ conditional_cholesky.T

    ra = float(rows["ra"]["value"]) + draws[:, 0] / max(math.cos(math.radians(float(rows["dec"]["value"]))), 1e-8) / 3_600_000.0
    dec = float(rows["dec"]["value"]) + draws[:, 1] / 3_600_000.0
    # Conditional draws for proper motion are absolute parameter samples;
    # only the position components above are offsets from their catalog values.
    pmra = draws[:, 2]
    pmdec = draws[:, 3]

    if radial_velocity is None:
        rv_draws = np.zeros(STATE_SAMPLE_COUNT)
        rv_model = {
            "status": "unavailable",
            "value_km_s": None,
            "uncertainty_km_s": None,
            "propagation_assumption": "Zero radial component used only as a clearly labelled visualization convention; radial motion and its uncertainty are unknown and excluded.",
        }
    else:
        rv_value = float(radial_velocity["value"])
        rv_sigma = float(radial_velocity["uncertainty"]["upper"])
        rv_draws = rng.normal(rv_value, rv_sigma, STATE_SAMPLE_COUNT)
        rv_model = {
            "status": "measured",
            "value_km_s": rv_value,
            "uncertainty_km_s": rv_sigma,
            "method": radial_velocity.get("method"),
            "source_ids": radial_velocity.get("source_ids", []),
            "propagation_assumption": "Measured Gaia DR3 barycentric radial velocity sampled with its reported formal uncertainty.",
        }
    positions, velocities = _position_velocity(ra, dec, distance_draws, pmra, pmdec, rv_draws)
    states = np.column_stack((positions, velocities))
    covariance_position = np.cov(positions, rowvar=False, ddof=1)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance_position)
    order = np.argsort(eigenvalues)[::-1]
    eigenvalues, eigenvectors = eigenvalues[order], eigenvectors[:, order]
    uncertainty = {
        "method": "Deterministic-seed Monte Carlo posterior samples from the Gaia five-parameter joint Gaussian likelihood and EDSD distance prior",
        "sample_count": STATE_SAMPLE_COUNT,
        "position_covariance_pc2": covariance_position.tolist(),
        "position_standard_deviation_pc": np.sqrt(np.diag(covariance_position)).tolist(),
        "position_cartesian_16_50_84_pc": np.quantile(positions, [0.16, 0.50, 0.84], axis=0).T.tolist(),
        "principal_axis_variances_pc2": eigenvalues.tolist(),
        "principal_axis_directions_icrs": eigenvectors.tolist(),
        "scope": "Within-source Gaia formal covariance and parallax posterior. Does not include between-source spatially correlated systematics or uncertainty in the zero-point calibration model.",
    }
    return states, {"radial_velocity": rv_model, "position_uncertainty_3d": uncertainty}


def build_stellar_playback(bundle: dict[str, Any]) -> dict[str, Any]:
    frames = bundle.get("reference_frames", [])
    if len(frames) != 1 or frames[0]["reference_frame_id"] != "gaia-dr3-icrs-j2016-tcb":
        raise ValueError("Expected the curated Gaia DR3 ICRS/J2016.0 TCB reference frame")
    sources = {item["source_id"]: item for item in bundle.get("sources", [])}
    stars = []
    for obj in bundle.get("objects", []):
        if obj.get("object_type") != "star" or obj.get("status") != "confirmed":
            raise ValueError(f"Unconfirmed or non-stellar catalog record: {obj.get('object_id')}")
        rows = _rows_for_star(bundle, obj["object_id"])
        ra, dec = float(rows["ra"]["value"]), float(rows["dec"]["value"])
        metadata = _source_metadata(obj, sources)
        zero_point = source_parallax_zero_point(metadata, ra, dec)
        parallax = float(rows["parallax"]["value"])
        parallax_error = float(rows["parallax"]["uncertainty"]["upper"])
        corrected_parallax = parallax - zero_point["zero_point_mas"] if zero_point["status"] == "applied" else parallax
        distance = distance_posterior(corrected_parallax, parallax_error)
        rv_row = rows.get("radial_velocity")
        rv_valid = (
            rv_row is not None
            and rv_row.get("uncertainty_status") == "reported"
            and rv_row.get("uncertainty", {}).get("upper") is not None
            and float(rv_row["uncertainty"]["upper"]) > 0
        )
        rv = rv_row if rv_valid else None
        states, state_meta = _sample_state(obj, rows, corrected_parallax, parallax_error, rv)
        positions = states[:, :3]
        median_position = np.median(positions, axis=0)
        identifiers = {item["catalog"]: item["identifier"] for item in obj.get("catalog_identifiers", [])}
        star_sources = [sources[sid] for sid in obj.get("source_ids", []) if sid in sources]
        stars.append({
            "id": obj["object_id"],
            "display_name": (obj.get("alternate_names") or [obj["canonical_name"]])[0],
            "canonical_name": obj["canonical_name"],
            "alternate_names": obj.get("alternate_names", []),
            "simbad_oid": identifiers.get("SIMBAD OID"),
            "gaia_dr3_source_id": identifiers.get("Gaia DR3 source_id"),
            "ra_deg": ra,
            "dec_deg": dec,
            "parallax_mas": parallax,
            "parallax_error_mas": parallax_error,
            "parallax_zero_point": zero_point,
            "corrected_parallax_mas": corrected_parallax,
            "distance_posterior": distance,
            "position_icrs_pc": median_position.tolist(),
            "position_uncertainty_3d": state_meta["position_uncertainty_3d"],
            "radial_velocity": state_meta["radial_velocity"],
            "state_samples_pc_pcyr": states.tolist(),
            "proper_motion": {
                "mu_alpha_cos_delta_mas_yr": float(rows["pmra"]["value"]),
                "mu_alpha_cos_delta_error_mas_yr": float(rows["pmra"]["uncertainty"]["upper"]),
                "mu_delta_mas_yr": float(rows["pmdec"]["value"]),
                "mu_delta_error_mas_yr": float(rows["pmdec"]["uncertainty"]["upper"]),
                "reference_epoch": "J2016.0",
                "time_standard": "TCB",
                "frame": "ICRS",
                "units": "mas/yr",
            },
            "astrometric_measurements": [
                row for row in bundle["measurements"] if row["subject_object_id"] == obj["object_id"]
            ],
            "source_ids": obj.get("source_ids", []),
            "sources": star_sources,
            "status": obj["status"],
            "notes": obj.get("notes", ""),
        })
    source_fingerprint = hashlib.sha256(
        json.dumps(bundle, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "schema_version": "2.0.0",
        "source_bundle_sha256": source_fingerprint,
        "artifact": "curated-nearby-stars-epoch-motion-posterior",
        "source_artifact": "data/stellar-catalog.json",
        "catalog_release": "Gaia DR3",
        "reference_frame": {
            "coordinate_system": "ICRS",
            "reference_epoch": "J2016.0",
            "reference_epoch_julian_year": REFERENCE_EPOCH,
            "time_standard": "TCB",
            "position_axes": "ICRS equatorial Cartesian",
            "position_unit": "pc",
            "velocity_unit": "pc/Julian year",
        },
        "distance_model": {
            "method": "Exponentially decreasing space-density prior posterior",
            "prior": "p(r) proportional to r^2 exp(-r/L)",
            "prior_scale_length_pc": PRIOR_SCALE_LENGTH_PC,
            "likelihood": "Gaussian Gaia DR3 parallax likelihood using the formal standard error and corrected parallax when the source-specific recipe is valid",
            "reported_interval": "16th, 50th, and 84th posterior percentiles",
        },
        "uncertainty_model": {
            "astrometric_parameter_order": list(PARAMETERS),
            "covariance_units": ["mas", "mas", "mas", "mas/yr", "mas/yr"],
            "correlations": "All ten Gaia DR3 within-source pairwise correlation coefficients are used. RA uncertainty is Gaia's alpha*cos(dec) uncertainty.",
            "gaia_source_model_reference": "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html",
            "gaia_correlation_reference": "https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_quality/ssec_cu3ast_quality_corr.html",
            "method": "Conditional multivariate Gaussian sampling given latent parallax, combined with posterior distance sampling.",
            "sample_count": STATE_SAMPLE_COUNT,
            "limitations": "Formal source-level covariance only; Gaia between-source spatially correlated systematics and zero-point model uncertainty are not included.",
        },
        "parallax_zero_point_model": {
            "implementation": "gaiadr3-zeropoint",
            "reference": "Lindegren et al. Gaia EDR3/DR3 source-dependent recipe",
            "inputs": ["phot_g_mean_mag", "nu_eff_used_in_astrometry", "pseudocolour", "ecliptic latitude", "astrometric_params_solved"],
            "sign_convention": "Corrected parallax = observed parallax - zero point.",
            "validity": "The implementation's published calibration domain is enforced; out-of-range or incomplete inputs are not extrapolated.",
            "caveat": "The correction is an approximate calibration recipe, not a direct per-star measurement; its model uncertainty is not included in the formal Gaia error.",
            "reference_uri": "https://doi.org/10.1051/0004-6361/202140862",
            "implementation_uri": "https://gitlab.com/icc-ub/public/gaiadr3_zeropoint",
        },
        "epoch_motion_model": {
            "type": "Rectilinear barycentric space motion in ICRS Cartesian coordinates",
            "reference_epoch": "J2016.0 TCB",
            "epoch_control_range_julian_year": [1800, 2200],
            "method": "Position at epoch t = sampled reference position + sampled constant space velocity × (t - 2016.0).",
            "radial_velocity": "Use a measured Gaia DR3 radial velocity and its uncertainty when present; otherwise radial velocity is explicitly unavailable and omitted, so radial-perspective effects are not modelled.",
            "limitations": "No Galactic gravitational acceleration, binary orbital motion, or light-time correction. Interpret long-baseline paths as a local linear kinematic model, not an orbit or exact ephemeris.",
            "reference_uri": "https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_intro/ssec_cu3ast_intro_tansforms.html",
        },
        "sources": sorted({s["source_id"]: {
            "source_id": s["source_id"], "title": s.get("title", ""),
            "uri": s.get("uri"), "responsible_institution": s.get("responsible_institution", ""),
            "accessed_at": s.get("accessed_at"),
        } for star in stars for s in star["sources"]}.values(), key=lambda x: x["source_id"]),
        "stars": stars,
    }


def main() -> None:
    bundle = json.loads(SOURCE.read_text(encoding="utf-8"))
    artifact = build_stellar_playback(bundle)
    # Keep the committed static artifact compact while retaining 1,024 posterior states per star.
    for star in artifact["stars"]:
        star["state_samples_pc_pcyr"] = np.round(np.asarray(star["state_samples_pc_pcyr"]), 10).tolist()
    OUTPUT.write_text(json.dumps(artifact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Built {OUTPUT.relative_to(ROOT)}: {len(artifact['stars'])} stars, {STATE_SAMPLE_COUNT} posterior state samples each")


if __name__ == "__main__":
    main()
