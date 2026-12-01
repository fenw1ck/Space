"""Build a deterministic browser projection of the curated Gaia DR3 stars.

The source bundle remains canonical. This artifact contains a Bayesian distance
summary and ICRS Cartesian positions for visualization; it does not overwrite
or reinterpret the original Gaia measurements.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "stellar-catalog.json"
OUTPUT = ROOT / "data" / "stellar-playback.json"
PRIOR_SCALE_LENGTH_PC = 1350.0
GRID_SIZE = 24001


def _measurements(bundle: dict[str, Any], object_id: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in bundle["measurements"]:
        if row["subject_object_id"] == object_id:
            result[row["quantity"] if row["quantity"] != "angular_position" else
                   ("ra" if row["measurement_id"].endswith(".ra") else "dec")] = row
    return result


def _quantile(values: list[float], weights: list[float], fraction: float) -> float:
    total = sum(weights)
    target = total * fraction
    cumulative = 0.0
    for value, weight in zip(values, weights):
        cumulative += weight
        if cumulative >= target:
            return value
    return values[-1]


def distance_posterior(parallax_mas: float, sigma_mas: float) -> dict[str, float]:
    """Edsd posterior p(r|parallax) ∝ r² exp(-r/L) N(parallax|1000/r,sigma).

    The Gaia DR3 parallax zero point is deliberately not silently corrected:
    the source catalog lacks all inputs required for a source-specific
    correction. The uncorrected parallax and formal error remain visible.
    """
    if not math.isfinite(parallax_mas) or not math.isfinite(sigma_mas) or sigma_mas <= 0:
        raise ValueError("A finite parallax and positive formal uncertainty are required")
    if parallax_mas <= 0:
        raise ValueError("Non-positive parallaxes are not accepted by this nearby-star preview")
    estimate = 1000.0 / parallax_mas
    sigma_distance = 1000.0 * sigma_mas / (parallax_mas * parallax_mas)
    maximum = max(estimate * 2.0, estimate + 12.0 * sigma_distance, 10.0)
    minimum = max(0.001, min(estimate * 0.2, estimate - 12.0 * sigma_distance))
    count = GRID_SIZE
    step = (maximum - minimum) / (count - 1)
    distances = [minimum + i * step for i in range(count)]
    log_weights = []
    peak = -math.inf
    for distance in distances:
        residual = (parallax_mas - 1000.0 / distance) / sigma_mas
        log_weight = 2.0 * math.log(distance) - distance / PRIOR_SCALE_LENGTH_PC - 0.5 * residual * residual
        log_weights.append(log_weight)
        peak = max(peak, log_weight)
    weights = [math.exp(value - peak) for value in log_weights]
    return {
        "q16_pc": _quantile(distances, weights, 0.16),
        "median_pc": _quantile(distances, weights, 0.50),
        "q84_pc": _quantile(distances, weights, 0.84),
    }


def _value(rows: dict[str, dict[str, Any]], key: str) -> float:
    return float(rows[key]["value"])


def build_stellar_playback(bundle: dict[str, Any]) -> dict[str, Any]:
    frames = bundle.get("reference_frames", [])
    if len(frames) != 1 or frames[0]["reference_frame_id"] != "gaia-dr3-icrs-j2016-tcb":
        raise ValueError("Expected the curated Gaia DR3 ICRS/J2016.0 TCB reference frame")
    sources = {item["source_id"]: item for item in bundle.get("sources", [])}
    stars = []
    for obj in bundle.get("objects", []):
        if obj.get("object_type") != "star" or obj.get("status") != "confirmed":
            raise ValueError(f"Unconfirmed or non-stellar catalog record: {obj.get('object_id')}")
        rows = _measurements(bundle, obj["object_id"])
        required = {"ra", "dec", "parallax", "proper_motion"}
        if not required.issubset(rows):
            raise ValueError(f"Missing astrometry for {obj['object_id']}: {required - set(rows)}")
        # Gaia's PMRA and PMDEC are stored as two proper_motion rows. Identify
        # them by the stable measurement ID suffix, not by array ordering.
        pmra = next((r for r in bundle["measurements"] if r["subject_object_id"] == obj["object_id"] and r["measurement_id"].endswith(".pmra")), None)
        pmdec = next((r for r in bundle["measurements"] if r["subject_object_id"] == obj["object_id"] and r["measurement_id"].endswith(".pmdec")), None)
        if pmra is None or pmdec is None:
            raise ValueError(f"Missing proper-motion components for {obj['object_id']}")
        ra, dec = _value(rows, "ra"), _value(rows, "dec")
        parallax = _value(rows, "parallax")
        parallax_error = float(rows["parallax"]["uncertainty"]["upper"])
        distance = distance_posterior(parallax, parallax_error)
        r = distance["median_pc"]
        alpha, delta = math.radians(ra), math.radians(dec)
        cosd, sind, cosa, sina = math.cos(delta), math.sin(delta), math.cos(alpha), math.sin(alpha)
        position = [r * cosd * cosa, r * cosd * sina, r * sind]
        # Tangent-plane proper motion (mu_alpha*cos(delta), mu_delta) in mas/yr.
        # This vector is a directional cue only; no unmeasured radial motion is inferred.
        mu_a, mu_d = float(pmra["value"]), float(pmdec["value"])
        mas_to_rad = math.pi / (180.0 * 3600.0 * 1000.0)
        east = [-sina, cosa, 0.0]
        north = [-sind*cosa, -sind*sina, cosd]
        motion_1000yr = [
            r * 1000.0 * mas_to_rad * (mu_a * east[i] + mu_d * north[i])
            for i in range(3)
        ]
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
            "distance_posterior": distance,
            "position_icrs_pc": position,
            "position_radial_interval_pc": [distance["q16_pc"], distance["q84_pc"]],
            "proper_motion": {
                "mu_alpha_cos_delta_mas_yr": mu_a,
                "mu_alpha_cos_delta_error_mas_yr": float(pmra["uncertainty"]["upper"]),
                "mu_delta_mas_yr": mu_d,
                "mu_delta_error_mas_yr": float(pmdec["uncertainty"]["upper"]),
                "reference_epoch": "J2016.0",
                "time_standard": "TCB",
                "frame": "ICRS",
                "display_vector_interval_years": 1000,
                "display_vector_pc": motion_1000yr,
            },
            "astrometric_measurements": [
                row for row in bundle["measurements"] if row["subject_object_id"] == obj["object_id"]
            ],
            "source_ids": obj.get("source_ids", []),
            "sources": star_sources,
            "status": obj["status"],
            "notes": obj.get("notes", ""),
        })
    return {
        "schema_version": "1.0.0",
        "artifact": "curated-nearby-stars-browser-projection",
        "source_artifact": "data/stellar-catalog.json",
        "catalog_release": "Gaia DR3",
        "reference_frame": {
            "coordinate_system": "ICRS",
            "reference_epoch": "J2016.0",
            "time_standard": "TCB",
            "position_axes": "ICRS equatorial Cartesian",
            "position_unit": "pc",
        },
        "distance_model": {
            "method": "Exponentially decreasing space-density prior posterior",
            "prior": "p(r) proportional to r^2 exp(-r/L)",
            "prior_scale_length_pc": PRIOR_SCALE_LENGTH_PC,
            "likelihood": "Gaussian Gaia DR3 parallax likelihood using the published formal standard error",
            "parallax_zero_point": "Not corrected; source-specific correction is unavailable from the current curated input. Original parallax is retained.",
            "reported_interval": "16th, 50th, and 84th posterior percentiles",
            "limitations": "Nearby-star positions are posterior summaries, not exact distances. Formal parallax uncertainty is used; systematic calibration uncertainty is not included in the interval.",
        },
        "proper_motion_model": {
            "components": "mu_alpha*cos(delta), mu_delta",
            "unit": "mas/yr",
            "epoch": "J2016.0 TCB",
            "display": "Tangent-plane direction over a 1000-year illustrative interval; no radial motion is inferred.",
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
    OUTPUT.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built {OUTPUT.relative_to(ROOT)}: {len(artifact['stars'])} stars")


if __name__ == "__main__":
    main()
