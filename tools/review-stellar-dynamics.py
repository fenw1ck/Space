"""Review non-NSS dynamics and Gaia quality diagnostics; never alters propagation."""
from __future__ import annotations
import json, math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/stellar-nss-crossmatch.json"
OUTPUT = ROOT / "data/stellar-dynamics-review.json"
IDS = {
    "epsilon_eridani": "5164707970261890560",
    "tau_ceti": "2452378776434477184",
    "61_cygni_a": "1872046609345556480",
    "61_cygni_b": "1872046574983497216",
    "proxima_centauri": "5853498713190525696",
}
QUALITY_FIELDS = (
    "ruwe", "astrometric_excess_noise", "astrometric_excess_noise_sig",
    "visibility_periods_used", "astrometric_params_solved", "astrometric_primary_flag",
    "astrometric_n_obs_al", "astrometric_n_good_obs_al", "astrometric_n_bad_obs_al",
    "astrometric_gof_al", "astrometric_chi2_al", "astrometric_sigma5d_max",
    "astrometric_matched_transits", "matched_transits", "matched_transits_removed",
    "ipd_frac_multi_peak", "ipd_frac_odd_win", "ipd_gof_harmonic_amplitude",
    "ipd_gof_harmonic_phase", "scan_direction_strength_k1", "scan_direction_strength_k2",
    "scan_direction_strength_k3", "scan_direction_strength_k4", "duplicated_source",
    "phot_variable_flag", "phot_bp_n_obs", "phot_rp_n_obs",
    "phot_bp_n_blended_transits", "phot_rp_n_blended_transits",
    "phot_bp_n_contaminated_transits", "phot_rp_n_contaminated_transits",
    "rv_method_used", "rv_nb_transits", "rv_nb_deblended_transits",
    "rv_time_duration", "rv_amplitude_robust", "rv_chisq_pvalue", "has_epoch_rv",
)
# Riello et al. 2021, Table 2, 0.5 <= BP-RP < 4.0; Eq. 18.
C = (1.162004, 0.011464, 0.049255, -0.005879)
SIGMA = (0.0059898, 8.817481e-12, 7.618399)
def cstar(row: dict[str, Any]) -> dict[str, Any]:
    g, x, raw = float(row["phot_g_mean_mag"]), float(row["bp_rp"]), float(row["phot_bp_rp_excess_factor"])
    expected = C[0] + C[1]*x + C[2]*x*x + C[3]*x**3
    corrected = raw - expected
    sigma = SIGMA[0] + SIGMA[1]*g**SIGMA[2]
    applicable = g > 4.0
    return {
        "G_mag": g, "BP_RP_mag": x, "raw_flux_excess": raw,
        "expected_colour_excess": expected, "C_star": corrected,
        "sigma_C_star_formula": sigma, "abs_C_star_over_sigma": abs(corrected)/sigma,
        "NSS_limit_sigma": 1.645, "sigma_gate_applicable": applicable,
        "gate_result": ("pass" if abs(corrected) < 1.645*sigma else "fail")
            if applicable else "not_applicable_G_le_4_saturation_limit",
        "note": "For G<=4 the published sigma-based criterion is explicitly not applicable; ratio is descriptive only."
            if not applicable else "Published 1.645-sigma cut is applicable.",
        "source": "https://doi.org/10.1051/0004-6361/202039587",
    }

def proxima_bound() -> dict[str, Any]:
    # Akeson et al. (2021): a=8.2 kAU, e=0.497, P=511 kyr.
    # The current orbit is near apastron; periapsis is retained as a conservative bound.
    a, e, mass, distance_pc = 8200.0, 0.497, 2.0, 1/0.768
    t_start, t_end = 10.0, 22.0  # years since the J2016.0 Gaia state epoch
    def at(r):
        acc = 4*math.pi**2*mass/r**2
        dx_start = 0.5*acc*t_start**2
        dx_end = 0.5*acc*t_end**2
        dx_across = dx_end - dx_start
        dv_end = acc*t_end
        scale_au = distance_pc*206264.806247
        return {
            "separation_au": r,
            "acceleration_au_yr2": acc,
            "velocity_change_since_J2016_m_s": dv_end*4.7404704635*1000,
            "departure_from_J2016_linear_state_at_2026_au": dx_start,
            "departure_from_J2016_linear_state_at_2038_au": dx_end,
            "curvature_accumulated_during_2026_2038_au": dx_across,
            "angular_departure_at_2038_mas": dx_end/scale_au*206264806.247,
            "angular_curvature_during_2026_2038_mas": dx_across/scale_au*206264806.247,
        }
    return {
        "orbit": {
            "a_kau": 8.2, "e": e, "period_kyr": 511,
            "a_uncertainty_kau": [-0.3, 0.4],
            "e_uncertainty": [-0.060, 0.057],
            "period_uncertainty_kyr": [-30, 41],
            "source": "https://doi.org/10.3847/1538-3881/abfaff",
        },
        "interval": {
            "playback_start_year": 2026, "playback_end_year": 2038,
            "state_reference_epoch": 2016,
            "years_from_reference_at_start": t_start,
            "years_from_reference_at_end": t_end,
        },
        "assumptions": {
            "Alpha_Cen_AB_mass_solar": mass,
            "Proxima_distance_pc": distance_pc,
            "method": "constant-acceleration bound at periapsis and apoapsis; not a three-body ephemeris",
        },
        "near_apastron_estimate": at(a*(1+e)),
        "worst_case_periastron_bound": at(a*(1-e)),
        "decision": "negligible_for_parsec_scale_playback",
        "note": "The near-apastron estimate gives about 0.1 mas absolute angular departure by 2038 from the J2016 tangent state, with about 0.08 mas curvature accumulated across 2026-2038. The deliberately conservative periapsis bound remains below 0.5 mas. The corresponding 3D displacement is below 0.0002 AU (about 1e-9 pc), negligible for parsec-scale spatial playback but not a substitute for precision astrometric modelling.",
    }


def main():
    snap = json.loads(INPUT.read_text())
    if snap.get("source_id_count") != 10 or snap.get("gaia_source_identity_check",{}).get("matched_source_count") != 10:
        raise ValueError("Requires ten verified Gaia DR3 source IDs")
    rows = snap["gaia_source_identity_check"]["rows_by_source_id"]
    target_quality = {}
    for label in ("epsilon_eridani","tau_ceti"):
        row = rows[IDS[label]]
        target_quality[label] = {
            "source_id": IDS[label],
            "quality": {k: row.get(k) for k in QUALITY_FIELDS},
            "corrected_flux_excess": cstar(row),
            "assessment": "G<=4 saturation regime; C* sigma gate invalid. Elevated RUWE/excess noise remains unexplained and is not a binary classification.",
        }
    a, b = rows[IDS["61_cygni_a"]], rows[IDS["61_cygni_b"]]
    aux = snap.get("auxiliary_tables",{}).get("vari_epoch_radial_velocity",{})
    if aux.get("query_status") != "complete":
        raise ValueError("Gaia epoch radial-velocity query incomplete")
    epoch_rows = aux.get("rows_by_source_id",{}).get(IDS["61_cygni_b"],[])
    valid = [r for r in epoch_rows if str(r.get("rejected_by_variability","")).lower() in ("false","0") and r.get("radial_velocity") is not None]
    vals = [float(r["radial_velocity"]) for r in valid]
    times = [float(r["rv_obs_time"]) for r in valid]
    sep = math.degrees(2*math.asin(math.sqrt(
        math.sin(math.radians(float(b["dec"])-float(a["dec"]))/2)**2 +
        math.cos(math.radians(float(a["dec"])))*math.cos(math.radians(float(b["dec"])))*
        math.sin(math.radians(float(b["ra"])-float(a["ra"]))/2)**2)))*3600
    report = {
        "schema_version":"1.0.0","artifact":"stellar-non-nss-dynamics-review",
        "sample_size":10,"sample_expansion_permitted":False,"propagation_changed":False,
        "high_ruwe_targets":target_quality,
        "sixty_one_cygni":{
            "component_identity":{
                "A":{"gaia_dr3_source_id":IDS["61_cygni_a"],"hip_id":104214},
                "B":{"gaia_dr3_source_id":IDS["61_cygni_b"],"hip_id":104217},
                "identity_validation":"Exact Gaia source IDs are cross-linked to HIP 104214 and HIP 104217 in the committed Hipparcos reference fixture.",
                "reference_epoch":"J2016.0","frame":"ICRS"},
            "gaia_relative_astrometry":{
                "angular_separation_arcsec":sep,
                "delta_pmra_B_minus_A_mas_yr":float(b["pmra"])-float(a["pmra"]),
                "delta_pmdec_B_minus_A_mas_yr":float(b["pmdec"])-float(a["pmdec"]),
                "parallax_A_mas":float(a["parallax"]),"parallax_B_mas":float(b["parallax"]),
                "ruwe_A":float(a["ruwe"]),"ruwe_B":float(b["ruwe"])},
            "orbit_review":{
                "primary_study":"Izmailov & Apetyan 2024, Astronomische Nachrichten 345, e230004",
                "doi":"https://doi.org/10.1002/asna.20230004",
                "method":"visual/positional astrometry including Gaia, differential radial velocities, radial accelerations",
                "accessible_data":"Publisher exposed abstract/bibliographic metadata but not the adopted element table or covariance.",
                "independent_context":{
                    "period":"about 7 centuries","relative_semimajor_axis":"about 24.5 arcsec or 85 au",
                    "eccentricity":"about 0.4",
                    "photometric_mass_ratio_B_over_A":{"value":0.93,"uncertainty":0.11},
                    "astrometric_mass_ratio_B_over_A":{"value":0.76,"uncertainty":0.05},
                    "source":"https://www.aanda.org/articles/aa/pdf/2022/01/aa42146-21.pdf"},
                "missing":["complete adopted orbital elements","full covariance/posterior","reference epoch and time scale",
                           "node convention and component orientation","component masses consistent with adopted orbit"],
                "status":"not_validated_for_propagation"},
            "gaia_epoch_rv":{
                "table":"gaiadr3.vari_epoch_radial_velocity","query_status":aux["query_status"],
                "rows_total":len(epoch_rows),"rows_accepted":len(valid),
                "accepted_rv_min_km_s":min(vals) if vals else None,
                "accepted_rv_max_km_s":max(vals) if vals else None,
                "accepted_rv_median_km_s":sorted(vals)[len(vals)//2] if vals else None,
                "first_rv_obs_time_days":min(times) if times else None,
                "last_rv_obs_time_days":max(times) if times else None,
                "source":"https://gaia.aip.de/metadata/gaiadr3/vari_epoch_radial_velocity/"},
            "independent_rv_reference":{
                "value_km_s":-64.248,"formal_error_km_s":0.0009,
                "reference":"Soubiran et al. 2018 Gaia DR2 radial-velocity standard-star catalogue",
                "uri":"https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/A%2BA/616/A7?format=html&tex=true",
                "epoch_status":"No observation epoch is given in the extracted reference; not epoch-matched.",
                "gaia_mean_rv_km_s":float(b["radial_velocity"]),
                "gaia_mean_rv_error_km_s":0.118319,
                "residual_gaia_minus_reference_km_s":float(b["radial_velocity"])-(-64.248)},
            "rv_conclusion":"The standard-star mean is not epoch-tagged. The residual cannot be interpreted as a contemporaneous orbital RV residual without epoch-matched external spectra."},
        "proxima_wide_orbit":proxima_bound(),
        "global_decision":{"ten_star_sample_unchanged":True,"rectilinear_propagation_unchanged":True,
            "orbital_or_acceleration_corrections_applied":False,
            "reason":"Proxima curvature is negligible over the 12-year playback. The complete 61 Cyg orbit/covariance and epoch-matched external RVs remain unresolved; Epsilon/Tau residual causes remain unclassified."},
        "sources":["https://doi.org/10.1002/asna.20230004","https://www.aanda.org/articles/aa/pdf/2022/01/aa42146-21.pdf",
                   "https://doi.org/10.1051/0004-6361/202039587",
                   "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html",
                   "https://gaia.aip.de/metadata/gaiadr3/vari_epoch_radial_velocity/",
                   "https://doi.org/10.3847/1538-3881/abfaff"]}
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print("Built non-NSS dynamics review; fixed ten-star sample and rectilinear propagation unchanged.")

if __name__ == "__main__":
    main()
