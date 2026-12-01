"""Build independent validation diagnostics for the committed ten-star Gaia artifact.

This report never changes Gaia measurements or posterior samples. It records
independent Hipparcos/spectroscopic residuals and explicitly labelled
sensitivity scenarios so disagreements remain visible.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PLAYBACK = ROOT / "data" / "stellar-playback.json"
REFERENCES = ROOT / "data" / "stellar-reference-checks.json"
OUTPUT = ROOT / "data" / "stellar-validation.json"
KM_S_TO_PC_YR = 1.0227121650537077e-6
RAD_TO_ARCSEC = 206264.80624709636


def _direction(position: np.ndarray) -> tuple[float, float]:
    x, y, z = (float(value) for value in position)
    ra = math.degrees(math.atan2(y, x)) % 360.0
    dec = math.degrees(math.atan2(z, math.hypot(x, y)))
    return ra, dec


def _angular_separation_arcsec(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    a1, d1, a2, d2 = map(math.radians, (ra1, dec1, ra2, dec2))
    u = np.array([math.cos(d1) * math.cos(a1), math.cos(d1) * math.sin(a1), math.sin(d1)])
    v = np.array([math.cos(d2) * math.cos(a2), math.cos(d2) * math.sin(a2), math.sin(d2)])
    return float(math.atan2(np.linalg.norm(np.cross(u, v)), np.clip(np.dot(u, v), -1.0, 1.0)) * RAD_TO_ARCSEC)


def _quality_metrics(star: dict[str, Any]) -> dict[str, float | int | None]:
    measurements = star.get("astrometric_measurements", [])
    ra_row = next((row for row in measurements if row.get("measurement_id", "").endswith(".ra")), {})
    note = ra_row.get("quality_note", "") or ""
    parsed: dict[str, float | int | None] = {}
    for key, value in re.findall(r"(RUWE|astrometric_excess_noise|visibility_periods_used)=([0-9.eE+-]+)", note):
        number = float(value)
        parsed[key] = int(number) if key == "visibility_periods_used" else number
    return {
        "ruwe": parsed.get("RUWE"),
        "astrometric_excess_noise_mas": parsed.get("astrometric_excess_noise"),
        "visibility_periods_used": parsed.get("visibility_periods_used"),
    }


def build_validation_report(playback: dict[str, Any], references: dict[str, Any]) -> dict[str, Any]:
    stars = {star["gaia_dr3_source_id"]: star for star in playback["stars"]}
    scenarios = references["sensitivity_scenarios"]
    parallax_floor = float(scenarios["common_mode_parallax_systematic_floor_mas"])
    pm_floor = float(scenarios["common_mode_proper_motion_systematic_floor_mas_yr"])
    zpt_sigma = float(scenarios["parallax_zero_point_uncertainty_mas"])
    hip_results = []

    for reference in references["hipparcos_references"]:
        star = stars[reference["gaia_dr3_source_id"]]
        samples = np.asarray(star["state_samples_pc_pcyr"], dtype=float)
        dt = float(reference["epoch_julian_year"]) - 2016.0
        propagated = samples[:, :3] + samples[:, 3:] * dt
        median_position = np.median(propagated, axis=0)
        predicted_ra, predicted_dec = _direction(median_position)
        separation = _angular_separation_arcsec(
            predicted_ra, predicted_dec, reference["ra_icrs_deg"], reference["dec_icrs_deg"]
        )

        gaia_parallax = 1000.0 / float(star["distance_posterior"]["median_pc"])
        gaia_parallax_error = float(star["parallax_error_mas"])
        parallax_residual = gaia_parallax - float(reference["parallax_mas"])
        combined_parallax_sigma = math.sqrt(
            float(reference["parallax_error_mas"]) ** 2 + gaia_parallax_error**2 + parallax_floor**2
        )
        parallax_z = parallax_residual / combined_parallax_sigma

        pm = star["proper_motion"]
        pmra_delta = float(pm["mu_alpha_cos_delta_mas_yr"]) - float(reference["pmra_cosdec_mas_yr"])
        pmdec_delta = float(pm["mu_delta_mas_yr"]) - float(reference["pmdec_mas_yr"])
        quality = _quality_metrics(star)
        ruwe = quality["ruwe"]
        ruwe_status = (
            "high_astrometric_residual_review"
            if ruwe is not None and ruwe >= float(scenarios["ruwe_high_review_threshold"])
            else "astrometric_residual_review"
            if ruwe is not None and ruwe >= float(scenarios["ruwe_review_threshold"])
            else "no_ruwe_trigger"
        )
        zpt = float(star["corrected_parallax_mas"])
        low_distance = 1000.0 / (zpt + zpt_sigma)
        high_distance = 1000.0 / (zpt - zpt_sigma)
        hip_results.append({
            "name": reference["name"],
            "hip_id": reference["hip_id"],
            "gaia_dr3_source_id": reference["gaia_dr3_source_id"],
            "reference_epoch": "J1991.25",
            "predicted_gaia_direction_icrs_deg": [predicted_ra, predicted_dec],
            "hipparcos_direction_icrs_deg": [reference["ra_icrs_deg"], reference["dec_icrs_deg"]],
            "angular_separation_arcsec": separation,
            "parallax_gaia_posterior_median_mas": gaia_parallax,
            "parallax_hipparcos_mas": reference["parallax_mas"],
            "parallax_residual_gaia_minus_hipparcos_mas": parallax_residual,
            "parallax_combined_sigma_with_illustrative_floor_mas": combined_parallax_sigma,
            "parallax_residual_in_combined_sigma": parallax_z,
            "proper_motion_residual_gaia_minus_hipparcos_mas_yr": {
                "mu_alpha_cos_delta": pmra_delta,
                "mu_delta": pmdec_delta,
            },
            "gaia_quality": quality,
            "astrometric_quality_review": ruwe_status,
            "zero_point_sensitivity": {
                "assumed_zero_point_model_sigma_mas": zpt_sigma,
                "distance_interval_from_zero_point_scenario_pc": [low_distance, high_distance],
                "maximum_distance_shift_pc": max(
                    abs(float(star["distance_posterior"]["median_pc"]) - low_distance),
                    abs(high_distance - float(star["distance_posterior"]["median_pc"])),
                ),
            },
            "multiplicity_note": reference.get("multiplicity_note"),
            "interpretation": "Residual is retained as a diagnostic; no Gaia value is adjusted to force agreement.",
        })

    rv_results = []
    for reference in references["radial_velocity_references"]:
        star = stars[reference["gaia_dr3_source_id"]]
        gaia_rv = star["radial_velocity"]
        if gaia_rv.get("status") != "measured":
            rv_results.append({
                "name": reference["name"],
                "status": "no_valid_gaia_dr3_radial_velocity",
                "reference_value_km_s": reference["value_km_s"],
                "reference_uri": reference["uri"],
            })
            continue
        residual = float(gaia_rv["value_km_s"]) - float(reference["value_km_s"])
        reference_sigma = reference.get("uncertainty_km_s")
        if reference_sigma is None:
            combined_sigma = None
            normalized = None
            status = "residual_only_reference_uncertainty_unavailable"
        else:
            combined_sigma = math.hypot(float(gaia_rv["uncertainty_km_s"]), float(reference_sigma))
            normalized = residual / combined_sigma
            status = "within_3_combined_sigma" if abs(normalized) <= 3.0 else "review_radial_velocity_residual"
        rv_results.append({
            "name": reference["name"],
            "status": status,
            "gaia_dr3_value_km_s": float(gaia_rv["value_km_s"]),
            "gaia_dr3_formal_uncertainty_km_s": float(gaia_rv["uncertainty_km_s"]),
            "independent_spectroscopic_value_km_s": float(reference["value_km_s"]),
            "independent_spectroscopic_uncertainty_km_s": reference_sigma,
            "residual_gaia_minus_reference_km_s": residual,
            "combined_formal_uncertainty_km_s": combined_sigma,
            "residual_in_combined_formal_sigma": normalized,
            "reference": reference["reference"],
            "bibcode": reference["bibcode"],
            "reference_uri": reference["uri"],
            "method": reference["method"],
            "epoch_note": reference["epoch_note"],
        })

    missing_rv = []
    for star in playback["stars"]:
        rv = star["radial_velocity"]
        if rv.get("status") != "measured":
            distance = float(star["distance_posterior"]["median_pc"])
            max_displacement = max(
                abs(float(speed) * KM_S_TO_PC_YR * float(epoch))
                for speed in scenarios["missing_radial_velocity_scenarios_km_s"]
                for epoch in scenarios["epoch_offsets_years"]
            )
            missing_rv.append({
                "name": star["display_name"],
                "gaia_dr3_source_id": star["gaia_dr3_source_id"],
                "status": "radial_velocity_unmeasured",
                "assumed_velocity_scenarios_km_s": scenarios["missing_radial_velocity_scenarios_km_s"],
                "epoch_offsets_years": scenarios["epoch_offsets_years"],
                "maximum_absolute_line_of_sight_displacement_pc": max_displacement,
                "maximum_fraction_of_current_distance": max_displacement / distance,
                "interpretation": "Scenario envelope only; no probability distribution is assigned to the unknown radial velocity.",
            })

    binary_diagnostics = []
    for star in playback["stars"]:
        quality = _quality_metrics(star)
        ruwe = quality["ruwe"]
        if ruwe is None:
            status = "quality_metric_unavailable"
            multiplier = None
        elif ruwe >= float(scenarios["ruwe_high_review_threshold"]):
            status = "high_ruwe_review"
            multiplier = float(ruwe)
        elif ruwe >= float(scenarios["ruwe_review_threshold"]):
            status = "ruwe_review"
            multiplier = float(ruwe)
        else:
            status = "no_ruwe_trigger_unknown_binaries_not_excluded"
            multiplier = max(1.0, float(ruwe))
        measurements = star.get("astrometric_measurements", [])
        parallax_row = next((row for row in measurements if row.get("measurement_id", "").endswith(".parallax")), {})
        pmra_row = next((row for row in measurements if row.get("measurement_id", "").endswith(".pmra")), {})
        pmdec_row = next((row for row in measurements if row.get("measurement_id", "").endswith(".pmdec")), {})
        formal_pi = float(parallax_row.get("uncertainty", {}).get("upper") or 0.0)
        formal_pmra = float(pmra_row.get("uncertainty", {}).get("upper") or 0.0)
        formal_pmdec = float(pmdec_row.get("uncertainty", {}).get("upper") or 0.0)
        binary_diagnostics.append({
            "name": star["display_name"],
            "gaia_dr3_source_id": star["gaia_dr3_source_id"],
            **quality,
            "review_status": status,
            "illustrative_ruwe_error_multiplier_not_applied": multiplier,
            "parallax_formal_sigma_mas": formal_pi,
            "parallax_sigma_with_common_mode_floor_mas": math.hypot(formal_pi, parallax_floor),
            "pmra_formal_sigma_mas_yr": formal_pmra,
            "pmra_sigma_with_common_mode_floor_mas_yr": math.hypot(formal_pmra, pm_floor),
            "pmdec_formal_sigma_mas_yr": formal_pmdec,
            "pmdec_sigma_with_common_mode_floor_mas_yr": math.hypot(formal_pmdec, pm_floor),
            "interpretation": "RUWE and astrometric excess noise are review indicators, not binary classifications. Multiplying formal errors by RUWE is shown only as a sensitivity scenario and is not applied to the posterior.",
        })

    hip_ids = {item["gaia_dr3_source_id"] for item in references["hipparcos_references"]}
    no_hip = [
        {"name": star["display_name"], "gaia_dr3_source_id": star["gaia_dr3_source_id"],
         "status": "no_Hipparcos_I_239_reference_record"}
        for star in playback["stars"] if star["gaia_dr3_source_id"] not in hip_ids
    ]
    return {
        "schema_version": "1.0.0",
        "artifact": "independent-ten-star-validation-report",
        "gaia_playback_source_bundle_sha256": playback["source_bundle_sha256"],
        "reference_fixture_schema_version": references["schema_version"],
        "coverage": {
            "gaia_star_count": len(playback["stars"]),
            "hipparcos_comparisons": len(hip_results),
            "stars_without_hipparcos_I_239_record": no_hip,
            "independent_radial_velocity_comparisons": len(rv_results),
            "stars_with_missing_gaia_radial_velocity": len(missing_rv),
        },
        "astrometry": hip_results,
        "radial_velocities": rv_results,
        "missing_radial_velocity_sensitivity": missing_rv,
        "binary_and_astrometric_quality_diagnostics": binary_diagnostics,
        "systematic_sensitivity": {
            "parallax_zero_point_model_sigma_mas": zpt_sigma,
            "common_mode_parallax_floor_mas": parallax_floor,
            "common_mode_proper_motion_floor_mas_yr": pm_floor,
            "missing_radial_velocity_scenarios_km_s": scenarios["missing_radial_velocity_scenarios_km_s"],
            "epoch_offsets_years": scenarios["epoch_offsets_years"],
            "ruwe_review_threshold": scenarios["ruwe_review_threshold"],
            "ruwe_high_review_threshold": scenarios["ruwe_high_review_threshold"],
            "limitations": [
                "The 0.02 mas parallax floor is an illustrative sensitivity scenario, not a universal Gaia DR3 error model.",
                "Gaia between-source spatial correlations are not represented as independent per-star random errors.",
                "Zero-point model uncertainty is varied as a scenario and is not included in the stellar posterior samples.",
                "Unknown radial velocities are not assigned a Gaussian prior; the report shows deterministic velocity/epoch envelopes only.",
                "RUWE and astrometric excess noise cannot identify all unresolved binaries. A dedicated Gaia DR3 non-single-star catalog cross-match and orbital solutions are not included in this validation chunk.",
                "Rectilinear motion does not model binary orbits, Galactic acceleration, or perspective acceleration beyond the straight Cartesian velocity propagation.",
            ],
        },
        "conclusion": "Independent residuals and model sensitivities are recorded for review. A comparison outside a formal threshold is not silently corrected or excluded.",
    }


def main() -> None:
    playback = json.loads(PLAYBACK.read_text(encoding="utf-8"))
    references = json.loads(REFERENCES.read_text(encoding="utf-8"))
    report = build_validation_report(playback, references)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "Wrote stellar validation report: "
        f"{report['coverage']['hipparcos_comparisons']} Hipparcos comparisons, "
        f"{report['coverage']['independent_radial_velocity_comparisons']} independent RV comparisons, "
        f"{report['coverage']['stars_with_missing_gaia_radial_velocity']} missing Gaia RVs."
    )


if __name__ == "__main__":
    main()
