"""Build a conservative scientific review of the ten-star Gaia DR3 NSS cross-match."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "stellar-nss-crossmatch.json"
OUTPUT = ROOT / "data" / "stellar-nss-review.json"
TABLES = (
    "nss_acceleration_astro",
    "nss_two_body_orbit",
    "nss_non_linear_spectro",
    "nss_vim_fl",
)
PROXIMA = "5853498713190525696"
CYG_A = "1872046609345556480"
CYG_B = "1872046574983497216"
EPSILON_ERI = "5164707970261890560"
TAU_CETI = "2452378776434477184"


def number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def angular_separation_arcsec(a: dict[str, Any], b: dict[str, Any]) -> float:
    ra1, dec1, ra2, dec2 = map(
        math.radians,
        (float(a["ra"]), float(a["dec"]), float(b["ra"]), float(b["dec"])),
    )
    dra = ra2 - ra1
    ddec = dec2 - dec1
    hav = math.sin(ddec / 2) ** 2 + math.cos(dec1) * math.cos(dec2) * math.sin(dra / 2) ** 2
    return math.degrees(2 * math.asin(math.sqrt(hav))) * 3600


def build_review(snapshot: dict[str, Any]) -> dict[str, Any]:
    if snapshot.get("source_id_count") != 10:
        raise ValueError("NSS review requires the fixed ten-star sample")
    identity = snapshot.get("gaia_source_identity_check", {})
    if identity.get("query_status") != "complete" or identity.get("matched_source_count") != 10:
        raise ValueError("All ten Gaia source identities must be verified before NSS review")
    if set(snapshot.get("tables", {})) != set(TABLES):
        raise ValueError("Expected all four Gaia DR3 NSS tables")
    if any(snapshot["tables"][name].get("query_status") != "complete" for name in TABLES):
        raise ValueError("Cannot interpret incomplete NSS table queries")

    source_rows = identity["rows_by_source_id"]
    object_rows = {obj["object_id"]: obj for obj in snapshot["objects"]}
    objects = []
    for obj in snapshot["objects"]:
        sid = obj["gaia_dr3_source_id"]
        if sid not in source_rows:
            raise ValueError(f"NSS object has no verified Gaia source row: {sid}")
        source = source_rows[sid]
        counts = {table: len(obj["tables"][table]) for table in TABLES}
        ruwe = number(source.get("ruwe"))
        excess_sig = number(source.get("astrometric_excess_noise_sig"))
        objects.append({
            "name": obj["name"],
            "object_id": obj["object_id"],
            "gaia_dr3_source_id": sid,
            "nss_solution_count_by_table": counts,
            "total_nss_solutions": sum(counts.values()),
            "gaia_astrometric_quality": {
                key: source.get(key) for key in (
                    "ruwe", "astrometric_excess_noise", "astrometric_excess_noise_sig",
                    "visibility_periods_used", "duplicated_source", "phot_variable_flag",
                    "phot_g_mean_mag", "bp_rp", "phot_bp_rp_excess_factor",
                    "ipd_frac_multi_peak", "ipd_gof_harmonic_amplitude",
                    "astrometric_params_solved",
                )
            },
            "review_flags": {
                "high_ruwe_gt_1_4": ruwe is not None and ruwe > 1.4,
                "excess_noise_significant_gt_2": excess_sig is not None and excess_sig > 2,
                "nss_solution_present": sum(counts.values()) > 0,
            },
            "propagation_decision": "retain_rectilinear_no_Gaia_DR3_NSS_solution",
        })

    by_id = {row["gaia_dr3_source_id"]: row for row in objects}
    a = source_rows[CYG_A]
    b = source_rows[CYG_B]
    dpmra = float(b["pmra"]) - float(a["pmra"])
    dpmdec = float(b["pmdec"]) - float(a["pmdec"])
    relative_pm = math.hypot(dpmra, dpmdec)
    mean_parallax = (float(a["parallax"]) + float(b["parallax"])) / 2
    approximate_distance_pc = 1000 / mean_parallax
    relative_tangential_speed = 4.74047 * (relative_pm / 1000) * approximate_distance_pc

    return {
        "schema_version": "1.0.0",
        "artifact": "gaia-dr3-nss-scientific-review",
        "retrieved_at_utc": snapshot["retrieved_at_utc"],
        "sample_size": 10,
        "sample_expansion_permitted": False,
        "identity_verification": {
            "table": "gaiadr3.gaia_source",
            "verified_source_count": identity["matched_source_count"],
            "status": "all_ten_exact_source_ids_resolved",
        },
        "nss_table_results": {
            table: {
                "query_status": snapshot["tables"][table]["query_status"],
                "row_count": snapshot["tables"][table]["row_count"],
                "matched_source_count": snapshot["tables"][table]["matched_source_count"],
            }
            for table in TABLES
        },
        "objects": objects,
        "targeted_reviews": {
            "epsilon_eridani": {
                "gaia_dr3_source_id": EPSILON_ERI,
                "ruwe": number(source_rows[EPSILON_ERI].get("ruwe")),
                "astrometric_excess_noise_mas": number(source_rows[EPSILON_ERI].get("astrometric_excess_noise")),
                "astrometric_excess_noise_significance": number(source_rows[EPSILON_ERI].get("astrometric_excess_noise_sig")),
                "visibility_periods_used": int(source_rows[EPSILON_ERI]["visibility_periods_used"]),
                "ipd_frac_multi_peak": int(source_rows[EPSILON_ERI]["ipd_frac_multi_peak"]),
                "ipd_gof_harmonic_amplitude": number(source_rows[EPSILON_ERI]["ipd_gof_harmonic_amplitude"]),
                "astrometric_binary_prefilter_review": {
                    "g_magnitude_below_19": number(source_rows[EPSILON_ERI].get("phot_g_mean_mag")) < 19,
                    "ruwe_above_1_4": number(source_rows[EPSILON_ERI].get("ruwe")) > 1.4,
                    "ipd_frac_multi_peak_at_most_2": int(source_rows[EPSILON_ERI]["ipd_frac_multi_peak"]) <= 2,
                    "ipd_gof_harmonic_amplitude_below_0_1": number(source_rows[EPSILON_ERI]["ipd_gof_harmonic_amplitude"]) < 0.1,
                    "visibility_periods_above_11": int(source_rows[EPSILON_ERI]["visibility_periods_used"]) > 11,
                    "corrected_flux_excess_Cstar_gate": "not_evaluated",
                    "interpretation": "Several published astrometric-binary input preconditions are met; the corrected BP/RP flux-excess gate and downstream NSS acceptance are not established by this cross-match.",
                },
                "nss_solution_count": by_id[EPSILON_ERI]["total_nss_solutions"],
                "assessment": "Strongly elevated single-source astrometric residual diagnostics, but no source-matched Gaia DR3 NSS solution. RUWE/excess noise do not identify the cause; do not infer a companion or apply an orbit correction.",
            },
            "tau_ceti": {
                "gaia_dr3_source_id": TAU_CETI,
                "ruwe": number(source_rows[TAU_CETI].get("ruwe")),
                "astrometric_excess_noise_mas": number(source_rows[TAU_CETI].get("astrometric_excess_noise")),
                "astrometric_excess_noise_significance": number(source_rows[TAU_CETI].get("astrometric_excess_noise_sig")),
                "visibility_periods_used": int(source_rows[TAU_CETI]["visibility_periods_used"]),
                "ipd_frac_multi_peak": int(source_rows[TAU_CETI]["ipd_frac_multi_peak"]),
                "ipd_gof_harmonic_amplitude": number(source_rows[TAU_CETI]["ipd_gof_harmonic_amplitude"]),
                "astrometric_binary_prefilter_review": {
                    "g_magnitude_below_19": number(source_rows[TAU_CETI].get("phot_g_mean_mag")) < 19,
                    "ruwe_above_1_4": number(source_rows[TAU_CETI].get("ruwe")) > 1.4,
                    "ipd_frac_multi_peak_at_most_2": int(source_rows[TAU_CETI]["ipd_frac_multi_peak"]) <= 2,
                    "ipd_gof_harmonic_amplitude_below_0_1": number(source_rows[TAU_CETI]["ipd_gof_harmonic_amplitude"]) < 0.1,
                    "visibility_periods_above_11": int(source_rows[TAU_CETI]["visibility_periods_used"]) > 11,
                    "corrected_flux_excess_Cstar_gate": "not_evaluated",
                    "interpretation": "Several published astrometric-binary input preconditions are met; the corrected BP/RP flux-excess gate and downstream NSS acceptance are not established by this cross-match.",
                },
                "nss_solution_count": by_id[TAU_CETI]["total_nss_solutions"],
                "assessment": "Strongly elevated single-source astrometric residual diagnostics, but no source-matched Gaia DR3 NSS solution. RUWE/excess noise do not identify the cause; do not infer a companion or apply an orbit correction.",
            },
            "proxima_centauri": {
                "gaia_dr3_source_id": PROXIMA,
                "nss_solution_count": by_id[PROXIMA]["total_nss_solutions"],
                "external_system_context": {
                    "system": "Alpha Centauri AB + Proxima Centauri",
                    "published_orbital_period_kyr": 511,
                    "published_semimajor_axis_kau": 8.2,
                    "published_eccentricity": 0.497,
                    "source": "https://doi.org/10.3847/1538-3881/abfaff",
                },
                "assessment": "The bound wide-triple orbit is established in external literature, but Alpha Centauri AB is not part of this ten-star sample and no Gaia DR3 NSS solution is source-matched to Proxima. Keep the current Gaia-based rectilinear state; do not add a partial three-body correction.",
            },
            "61_cygni_pair": {
                "component_source_ids": {"A": CYG_A, "B": CYG_B},
                "nss_solution_count_A": by_id[CYG_A]["total_nss_solutions"],
                "nss_solution_count_B": by_id[CYG_B]["total_nss_solutions"],
                "gaia_dr3_angular_separation_arcsec": angular_separation_arcsec(a, b),
                "relative_proper_motion_B_minus_A_mas_per_year": {
                    "pmra": dpmra,
                    "pmdec": dpmdec,
                    "magnitude": relative_pm,
                },
                "mean_parallax_mas": mean_parallax,
                "approximate_distance_pc": approximate_distance_pc,
                "projected_relative_tangential_speed_km_per_s": relative_tangential_speed,
                "external_orbit_context": {
                    "period_description": "just under 700 years",
                    "source": "https://www.cosmos.esa.int/web/gaia/iow_20250115",
                    "recent_orbit_study": "https://doi.org/10.1002/asna.20230004",
                },
                "assessment": "A real visual binary with orbital motion. Gaia's own DR3-era review states that the A/B proper-motion difference agrees with the orbital motion near 2015. The Gaia DR3 NSS tables contain no source-matched solution for either component. The external orbit is a candidate for a separately validated two-component model, but its complete adopted elements, covariance, reference epoch, and component mass split must be ingested before changing propagation.",
            },
        },
        "global_decision": {
            "gaia_dr3_nss_supports_non_rectilinear_propagation": False,
            "orbital_or_acceleration_corrections_applied": False,
            "current_model": "retain existing rectilinear Gaia DR3 state propagation for all ten stars",
            "limitations": [
                "Gaia DR3 NSS is not a complete census of binaries; zero NSS rows do not prove a star is single.",
                "RUWE and astrometric excess noise are residual-quality diagnostics, not binary classifications.",
                "Epsilon Eridani and Tau Ceti require further investigation of non-NSS causes and full astrometric/photometric diagnostics.",
                "The external 61 Cygni orbit should be evaluated as a separate paired-component model, not fabricated from the absence of NSS rows.",
                "Proxima's wide orbit is a three-star system context; Alpha Centauri AB is outside the fixed ten-star sample.",
            ],
        },
        "sources": [
            "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/",
            "https://gea.esac.esa.int/archive/documentation/GDR3/Data_analysis/chap_cu4nss/sec_cu4nss_intro/ssec_cu4nss_intro_inputfiltering.html",
            "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html",
            "https://www.cosmos.esa.int/web/gaia/iow_20250115",
            "https://doi.org/10.1002/asna.20230004",
            "https://doi.org/10.3847/1538-3881/abfaff",
        ],
    }


def main() -> None:
    snapshot = json.loads(INPUT.read_text(encoding="utf-8"))
    report = build_review(snapshot)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Reviewed ten verified Gaia DR3 sources across all four NSS tables.")
    print("NSS-supported non-rectilinear propagation: no; existing propagation unchanged.")


if __name__ == "__main__":
    main()
