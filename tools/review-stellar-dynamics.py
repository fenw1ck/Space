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
    "ra_error", "dec_error", "parallax_error", "pmra_error", "pmdec_error",
    "radial_velocity_error", "ruwe", "astrometric_excess_noise", "astrometric_excess_noise_sig",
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

def reflex_semimajor_axis_mas(mass_mjup: float, semi_major_axis_au: float, stellar_mass_solar: float, distance_pc: float) -> float:
    return (mass_mjup/1047.3486/stellar_mass_solar)*semi_major_axis_au/distance_pc*1000


def reflex_window_scale(mass_mjup: float, semi_major_axis_au: float, stellar_mass_solar: float, distance_pc: float, baseline_years: float=2.84) -> dict[str, float]:
    alpha=reflex_semimajor_axis_mas(mass_mjup,semi_major_axis_au,stellar_mass_solar,distance_pc)
    period=math.sqrt(semi_major_axis_au**3/stellar_mass_solar)
    half_window_phase=math.pi*baseline_years/period
    return {
        "reflex_semimajor_axis_mas":alpha,
        "kepler_period_years":period,
        "gaia_dr3_baseline_years":baseline_years,
        "max_departure_from_midpoint_tangent_at_window_edge_mas":alpha*(1-math.cos(half_window_phase)),
    }


def proxima_bound() -> dict[str, Any]:
    # Akeson et al. (2021): a=8.2 kAU, e=0.497, P=511 kyr.
    # The current orbit is near apastron; periapsis is retained as a conservative bound.
    a, e, period_kyr, mass, distance_pc = 8200.0, 0.497, 511.0, 1.988, 1/0.768
    periastron_in_future_kyr = 278.0
    mean = -2*math.pi*periastron_in_future_kyr/period_kyr
    mean = (mean+math.pi)%(2*math.pi)-math.pi
    eccentric = mean
    for _ in range(40):
        step=(eccentric-e*math.sin(eccentric)-mean)/(1-e*math.cos(eccentric))
        eccentric-=step
        if abs(step)<1e-13:
            break
    current_separation = a*(1-e*math.cos(eccentric))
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
            "a_kau": 8.2, "e": e, "period_kyr": period_kyr,
            "periastron_epoch_kyr_from_2016": periastron_in_future_kyr,
            "separation_at_2016_au": current_separation,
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
            "Alpha_Cen_AB_mass_source": "Akeson et al. 2021, AJ 162, 14, Table 8; M_A=1.0788 M_sun and M_B=0.9092 M_sun",
            "Proxima_distance_pc": distance_pc,
            "method": "constant-acceleration bound at periapsis and apoapsis; not a three-body ephemeris",
        },
        "current_orbit_phase_estimate": at(current_separation),
        "worst_case_periastron_bound": at(a*(1-e)),
        "decision": "negligible_for_parsec_scale_playback",
        "note": "At the inferred 2016 orbital phase near apastron, the estimated absolute angular departure is about 0.1 mas by 2038 from the J2016 tangent state, with about 0.08 mas curvature accumulated across 2026-2038. The deliberately conservative periapsis bound remains below 0.9 mas. The corresponding 3D displacement is about 0.00013 AU (6e-10 pc), negligible for parsec-scale spatial playback but not a substitute for precision astrometric modelling.",
    }


def orbit_61_cyg_review(a_row: dict[str, Any], b_row: dict[str, Any]) -> dict[str, Any]:
    # Giovinazzi et al. (2025), Table 6: joint RV + relative astrometry solution.
    # For 61 Cyg, the fitted primary is B and secondary is A.
    elements = {
        "mass_61_cyg_B_solar": {"value":0.6289,"minus":0.0094,"plus":0.0092},
        "mass_61_cyg_A_solar": {"value":0.6771,"minus":0.0052,"plus":0.0051},
        "mass_ratio_A_over_B": {"value":1.077,"minus":0.016,"plus":0.016},
        "semimajor_axis_au": {"value":86.76,"minus":0.16,"plus":0.15},
        "semimajor_axis_mas": {"value":24814,"minus":45,"plus":43},
        "eccentricity": {"value":0.4424,"minus":0.0056,"plus":0.0057},
        "inclination_deg": {"value":52.99,"uncertainty":0.12},
        "longitude_ascending_node_deg": {"value":355.73,"uncertainty":0.30},
        "argument_periastron_deg": {"value":150.61,"minus":0.68,"plus":0.67},
        "period_years": {"value":707.1,"minus":4.5,"plus":4.4},
        "periastron_epoch_jd": {"value":2596496,"minus":1255,"plus":1233},
        "mean_longitude_deg_at_jd_2455197_5": {"value":313.66,"uncertainty":0.33},
        "parallax_mas": {"value":286.006,"uncertainty":0.0290},
        "reference_epoch_jd":2455197.5,
    }
    aa, period, ecc = 86.76, 707.1, 0.4424
    inc, argp, node = map(math.radians,(52.99,150.61,355.73))
    tp_jd = 2596496.0
    parallax = (float(a_row["parallax"])+float(b_row["parallax"]))/2.0
    gmag_a=float(a_row["phot_g_mean_mag"])
    gmag_b=float(b_row["phot_g_mean_mag"])

    def state(year: float) -> tuple[list[float],list[float]]:
        jd = 2451545.0+(year-2000.0)*365.25
        mean = 2*math.pi*(jd-tp_jd)/(period*365.25)
        mean = (mean+math.pi)%(2*math.pi)-math.pi
        eccentric = mean
        for _ in range(40):
            step=(eccentric-ecc*math.sin(eccentric)-mean)/(1-ecc*math.cos(eccentric))
            eccentric-=step
            if abs(step)<1e-13:
                break
        n=2*math.pi/period
        dE=n/(1-ecc*math.cos(eccentric))
        x0=aa*(math.cos(eccentric)-ecc)
        y0=aa*math.sqrt(1-ecc**2)*math.sin(eccentric)
        vx0=-aa*math.sin(eccentric)*dE
        vy0=aa*math.sqrt(1-ecc**2)*math.cos(eccentric)*dE
        cw,sw,co,so,ci,si=math.cos(argp),math.sin(argp),math.cos(node),math.sin(node),math.cos(inc),math.sin(inc)
        xp,yp=x0*cw-y0*sw,x0*sw+y0*cw
        vxp,vyp=vx0*cw-vy0*sw,vx0*sw+vy0*cw
        north=xp*co-yp*so*ci
        east=xp*so+yp*co*ci
        los=yp*si
        vn=vxp*co-vyp*so*ci
        ve=vxp*so+vyp*co*ci
        vlos=vyp*si
        # The tabulated orbit's relative vector is A-B; reverse to B-A.
        return [-east,-north,-los],[-ve,-vn,-vlos]

    pos16,vel16=state(2016.0)
    ra_a,dec_a=float(a_row["ra"]),float(a_row["dec"])
    ra_b,dec_b=float(b_row["ra"]),float(b_row["dec"])
    mean_dec=math.radians((dec_a+dec_b)/2)
    east_obs=(ra_b-ra_a)*math.cos(mean_dec)*3600
    north_obs=(dec_b-dec_a)*3600
    sep_obs=math.hypot(east_obs,north_obs)
    pa_obs=math.degrees(math.atan2(east_obs,north_obs))%360
    sep_pred=math.hypot(pos16[0],pos16[1])*parallax/1000
    pa_pred=math.degrees(math.atan2(pos16[0],pos16[1]))%360
    pmra_obs=float(b_row["pmra"])-float(a_row["pmra"])
    pmdec_obs=float(b_row["pmdec"])-float(a_row["pmdec"])
    pmra_pred=vel16[0]*parallax
    pmdec_pred=vel16[1]*parallax
    pmra_error=math.hypot(float(a_row["pmra_error"]),float(b_row["pmra_error"]))
    pmdec_error=math.hypot(float(a_row["pmdec_error"]),float(b_row["pmdec_error"]))
    tp_sigma_years=1244.0/365.25
    tp_phase_pmra=sorted((state(2016.0-tp_sigma_years)[1][0]*parallax,
                          state(2016.0+tp_sigma_years)[1][0]*parallax))
    tp_phase_pmdec=sorted((state(2016.0-tp_sigma_years)[1][1]*parallax,
                           state(2016.0+tp_sigma_years)[1][1]*parallax))

    q_cases = {
        "2025_joint_dynamical": (1/1.077,0.016/(1.077**2)),
        "photometric": (0.93,0.11),
        "older_astrometric": (0.758,0.049),
    }
    curvature={}
    for label,(q,qerr) in q_cases.items():
        by_year={}
        for year in (2026.0,2038.0):
            pos,_=state(year)
            dt=year-2016.0
            tangent=[pos16[k]+vel16[k]*dt for k in range(3)]
            relerr=[pos[k]-tangent[k] for k in range(3)]
            by_year[str(int(year))]={}
            for component,factor in (("A",-q/(1+q)),("B",1/(1+q))):
                err=[factor*x for x in relerr]
                sky=math.hypot(err[0],err[1])
                by_year[str(int(year))][component]={
                    "departure_3d_au":math.sqrt(sum(x*x for x in err)),
                    "departure_sky_au":sky,
                    "departure_sky_mas":sky*parallax,
                }
        curvature[label]={
            "mass_ratio_B_over_A":q,
            "mass_ratio_uncertainty":qerr,
            "component_departure_from_J2016_tangent":by_year,
        }

    return {
        "primary_solution":"Giovinazzi et al. 2025, The NEID Earth Twin Survey II, AJ 170, 52, Table 6",
        "doi":"https://doi.org/10.3847/1538-3881/add922",
        "cds_rv_data":"https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52",
        "element_convention":"Table 6 primary=61 Cyg B, secondary=61 Cyg A; q=M_A/M_B. Mean longitude is at JD 2455197.5.",
        "elements_with_marginal_posterior_intervals":elements,
        "uncertainty_limitation":"Table 6 publishes marginal posterior intervals, and Figure A2 shows a corner plot for selected mass/orbit parameters (Mpri, Msec, a, e, i), but no numeric full joint covariance or posterior samples. The CDS machine-readable release exposes the target list, relative astrometry, and RV time series, not the fitted orvara chain. The public binary_mc repository is a separate static-Gaia Monte Carlo diagnostic, not the 2025 fit posterior. Do not infer a full covariance from marginal intervals or the qualitative corner plot.",
        "gaia_dr3_j2016_validation":{
            "frame":"ICRS","parallax_used_mas":parallax,
            "gaia_G_magnitude_A":gmag_a,"gaia_G_magnitude_B":gmag_b,
            "bright_source_astrometry_caveat":"Both components are bright Gaia sources (G=4.77 and 5.45). Kervella et al. 2021 note Gaia EDR3 astrometry degrades rapidly for G≲6 and may bias the inferred 61 Cyg mass ratio; the 24-sigma formal RA proper-motion residual is therefore not a valid stand-alone rejection statistic.",
            "bright_source_astrometry_caveat_source":"https://doi.org/10.1051/0004-6361/202141344",
            "observed_relative_separation_arcsec":sep_obs,
            "predicted_relative_separation_arcsec":sep_pred,
            "separation_residual_mas":(sep_pred-sep_obs)*1000,
            "observed_position_angle_deg":pa_obs,
            "predicted_position_angle_deg":pa_pred,
            "position_angle_residual_deg":(pa_pred-pa_obs+180)%360-180,
            "observed_delta_pmra_B_minus_A_mas_yr":pmra_obs,
            "predicted_delta_pmra_B_minus_A_mas_yr":pmra_pred,
            "delta_pmra_residual_mas_yr":pmra_pred-pmra_obs,
            "combined_gaia_pmra_formal_error_mas_yr":pmra_error,
            "delta_pmra_residual_in_gaia_formal_sigma":(pmra_pred-pmra_obs)/pmra_error,
            "observed_delta_pmdec_B_minus_A_mas_yr":pmdec_obs,
            "predicted_delta_pmdec_B_minus_A_mas_yr":pmdec_pred,
            "delta_pmdec_residual_mas_yr":pmdec_pred-pmdec_obs,
            "combined_gaia_pmdec_formal_error_mas_yr":pmdec_error,
            "delta_pmdec_residual_in_gaia_formal_sigma":(pmdec_pred-pmdec_obs)/pmdec_error,
            "periastron_epoch_marginal_1sigma_phase_sensitivity_years":tp_sigma_years,
            "pmra_range_from_Tp_marginal_only_mas_yr":tp_phase_pmra,
            "pmdec_range_from_Tp_marginal_only_mas_yr":tp_phase_pmdec,
            "validation":"The 2025 orbit reproduces Gaia DR3 J2016 relative separation to <1 mas and position angle to <0.01 deg. Its nominal relative-PM RA residual is 1.45 mas/yr (about 24x the formal Gaia error); a +/-3.4-year periastron-epoch marginal shift changes the predicted RA PM by about +/-1.3 mas/yr. The Dec residual is 0.14 mas/yr. Both components are bright (G=4.77/5.45), a regime where Gaia EDR3 astrometric systematics are documented. Without the joint orbit posterior and a bright-source-aware Gaia covariance, the PM residual has no valid combined significance; it is not a reason to alter propagation."
        },
        "component_curvature_sensitivity":{
            "method":"Exact nominal Kepler propagation from the 2025 posterior median orbit, subtracting each component's J2016 instantaneous tangent state. Component offsets use each published mass-ratio estimate; sensitivity only, not adopted propagation.",
            "mass_ratio_cases":curvature,
            "interpretation":"With the 2025 joint dynamical mass ratio, component departures from rectilinear propagation reach about 0.10-0.11 arcsec by 2038. This is material for component-level astrometry.",
        },
        "mass_ratio_crosscheck":{
            "2025_joint_dynamical_M_B_over_M_A":{"value":1/1.077,"uncertainty":0.016/(1.077**2)},
            "2022_photometric_M_B_over_M_A":{"value":0.93,"uncertainty":0.11,"source":"https://www.aanda.org/articles/aa/pdf/2022/01/aa42146-21.pdf"},
            "2021_astrometric_M_B_over_M_A":{"value":0.758,"uncertainty":0.049,"source":"https://doi.org/10.1051/0004-6361/202141344"},
        },
        "2021_historical_visual_orbit":{
            "semimajor_axis_au":{"value":85.9,"uncertainty":1.0},
            "period_years":{"value":704.858,"uncertainty":40.221},
            "eccentricity":{"value":0.435,"uncertainty":0.044},
            "source":"https://arar.sci.am/Content/374176/2021.2.pdf",
        },
        "2025_study_caveat":"The authors report that the Hipparcos acceleration solution for 61 Cyg A is corrupted; the joint analysis is centered on 61 Cyg B's observed acceleration, with 61 Cyg A RVs and relative astrometry used to constrain the system.",
        "status":"2025_relative_position_and_RV_validated;_proper_motion_posterior_crosscheck_pending",
    }


def orbit_relative_rv_km_s(year: float) -> float:
    # 2025 Table 6 visual-orbit branch; positive is receding B relative to A.
    aa, period, ecc = 86.76, 707.1, 0.4424
    inc,argp = map(math.radians,(52.99,150.61))
    tp_jd=2596496.0
    jd=2451545.0+(year-2000.0)*365.25
    mean=2*math.pi*(jd-tp_jd)/(period*365.25)
    mean=(mean+math.pi)%(2*math.pi)-math.pi
    E=mean
    for _ in range(40):
        step=(E-ecc*math.sin(E)-mean)/(1-ecc*math.cos(E))
        E-=step
        if abs(step)<1e-13:
            break
    n=2*math.pi/period
    dE=n/(1-ecc*math.cos(E))
    vy0=aa*math.sqrt(1-ecc**2)*math.cos(E)*dE
    vyp=(-aa*math.sin(E)*dE)*math.sin(argp)+vy0*math.cos(argp)
    vlos_b_minus_a=-vyp*math.sin(inc)
    # Convert the orbit's line-of-sight coordinate to positive-receding RV
    # in the B-minus-A component ordering.
    return -vlos_b_minus_a*4.7404704635


def orbit_component_rv_km_s(year: float, component: str) -> float:
    # Table 6 q=M_A/M_B=1.077; positive velocities are receding.
    relative = orbit_relative_rv_km_s(year)
    q = 1.077
    if component == "B":
        return q/(1+q)*relative
    if component == "A":
        return -1/(1+q)*relative
    raise ValueError(f"Unknown 61 Cyg component: {component}")


def _weighted_summary(values: list[float], errors: list[float]) -> dict[str, float | None]:
    if not values:
        return {"weighted_mean":None,"formal_error":None,"rms":None}
    weights=[1/max(error**2,1e-12) for error in errors]
    mean=sum(w*v for w,v in zip(weights,values))/sum(weights)
    return {
        "weighted_mean":mean,
        "formal_error":math.sqrt(1/sum(weights)),
        "rms":math.sqrt(sum((v-mean)**2 for v in values)/len(values)),
        "rms_about_zero":math.sqrt(sum(w*v*v for w,v in zip(weights,values))/sum(weights)),
    }


def epoch_spectroscopy_review() -> dict[str, Any]:
    path=ROOT/"data"/"61-cygni-rv-epoch.json"
    if not path.exists():
        raise FileNotFoundError("Epoch-tagged 61 Cyg spectroscopy artifact is required")
    data=json.loads(path.read_text())
    b_rows=data.get("rows_by_star",{}).get("61 Cyg B",[])
    a_rows=data.get("rows_by_star",{}).get("61 Cyg A",[])
    if data.get("query_status")!="complete" or not b_rows:
        return {
            "source":data.get("source"),"catalogue":data.get("catalogue"),
            "epoch_window_jd":data.get("epoch_window_jd"),
            "source_rows":{"61_Cyg_A":len(a_rows),"61_Cyg_B":len(b_rows)},
            "status":"external_epoch_spectroscopy_unavailable",
            "retrieval_errors":data.get("mirror_errors",[]),
            "caution":"The 2025 catalogue table could not be retrieved or did not contain the target B rows. No epoch-matched RV residual is reported.",
        }

    # Table 6 RVZP values are the fitted instrument offsets for the B target.
    # The published Table 3 velocities are relative; compare B+RVZP directly
    # with B's barycentric orbital velocity. Test both signs rather than
    # silently assuming the offset convention.
    offsets=data.get("published_instrument_zero_points_m_s",{})
    b_sign_rows=[]
    for row in b_rows:
        year=2000.0+(float(row["jd"])-2451545.0)/365.25
        instrument=row["instrument"]
        offset=offsets.get(instrument)
        if offset is None:
            continue
        observed=float(row["rv_m_s_as_published"])
        error=float(row["rv_error_m_s"])
        predicted=1000*orbit_component_rv_km_s(year,"B")
        b_sign_rows.append({
            "instrument":instrument,"year":year,"jd":float(row["jd"]),
            "plus_residual_m_s":observed+float(offset)-predicted,
            "minus_residual_m_s":observed-float(offset)-predicted,
            "formal_error_m_s":error,
        })
    plus_summary=_weighted_summary(
        [r["plus_residual_m_s"] for r in b_sign_rows],
        [r["formal_error_m_s"] for r in b_sign_rows],
    )
    minus_summary=_weighted_summary(
        [r["minus_residual_m_s"] for r in b_sign_rows],
        [r["formal_error_m_s"] for r in b_sign_rows],
    )
    plus_rms=plus_summary["rms_about_zero"]
    minus_rms=minus_summary["rms_about_zero"]
    sign_ratio=plus_rms/minus_rms if minus_rms else None
    sign_assessment="add_RVZP_to_published_RVel" if plus_rms<minus_rms else "subtract_RVZP_from_published_RVel"

    by_instrument={}
    for instrument in sorted({r["instrument"] for r in b_sign_rows}):
        subset=[r for r in b_sign_rows if r["instrument"]==instrument]
        by_instrument[instrument]={
            "rows":len(subset),
            "plus_sign":_weighted_summary([r["plus_residual_m_s"] for r in subset],[r["formal_error_m_s"] for r in subset]),
            "minus_sign":_weighted_summary([r["minus_residual_m_s"] for r in subset],[r["formal_error_m_s"] for r in subset]),
        }

    # Gaia DR3's A/B means provide an epoch-averaged absolute-RV cross-check.
    # Their mass-weighted mean estimates the system barycentric velocity;
    # J2016 orbital components then predict each absolute component velocity.
    snap=json.loads(INPUT.read_text())
    gaia_rows=snap["gaia_source_identity_check"]["rows_by_source_id"]
    gaia_a=gaia_rows[IDS["61_cygni_a"]]
    gaia_b=gaia_rows[IDS["61_cygni_b"]]
    rv_a=float(gaia_a["radial_velocity"])
    rv_b=float(gaia_b["radial_velocity"])
    q=1.077
    gamma=(q*rv_a+rv_b)/(1+q)
    delta_j2016=orbit_relative_rv_km_s(2016.0)
    pred_b=gamma+q/(1+q)*delta_j2016
    pred_a=gamma-1/(1+q)*delta_j2016
    gaia_absolute={
        "reference_epoch_year":2016.0,
        "systemic_velocity_from_mass_weighted_Gaia_means_km_s":gamma,
        "predicted_B_absolute_rv_km_s":pred_b,
        "Gaia_B_mean_rv_km_s":rv_b,
        "B_mean_minus_orbit_prediction_m_s":1000*(rv_b-pred_b),
        "predicted_A_absolute_rv_km_s":pred_a,
        "Gaia_A_mean_rv_km_s":rv_a,
        "A_mean_minus_orbit_prediction_m_s":1000*(rv_a-pred_a),
        "Gaia_mean_epoch_spans_days":{
            "A":float(gaia_a["rv_time_duration"]),
            "B":float(gaia_b["rv_time_duration"]),
        },
        "caution":"The two Gaia DR3 RVS means span 918.8 and 894.1 days, so the mass-weighted systemic velocity and component residuals are J2016 approximations, not simultaneous instantaneous measurements. The A/B differential RV comparison remains the clean formal Gaia check.",
    }
    return {
        "source":data.get("source"),"source_used":data.get("source_used"),
        "catalogue":data.get("catalogue"),"epoch_window_jd":data.get("epoch_window_jd"),
        "source_rows":{"61_Cyg_A":len(a_rows),"61_Cyg_B":len(b_rows)},
        "rows_by_instrument":{
            name:sum(1 for row in b_rows if row["instrument"]==name)
            for name in sorted({row["instrument"] for row in b_rows})
        },
        "first_jd":min(float(r["jd"]) for r in b_rows),
        "last_jd":max(float(r["jd"]) for r in b_rows),
        "B_component_epoch_residual":{
            "published_instrument_zero_points_m_s":offsets,
            "sign_assessment":sign_assessment,
            "plus_sign":plus_summary,
            "minus_sign":minus_summary,
            "plus_to_minus_rms_ratio":sign_ratio,
            "per_instrument":by_instrument,
            "note":"The B-only 2014-2017 series is compared at its individual epochs with the 2025 orbit's B barycentric velocity. The published Table 6 RVZP is added to the raw relative RVel; the opposite sign leaves a ~1.4 km/s mismatch. The data contributed to the published orbital fit, so this is a reproducibility check, not independent validation. Orbit-parameter covariance is not included in residual significance.",
        },
        "gaia_mean_absolute_rv_crosscheck":gaia_absolute,
        "A_series_handling":"The catalogue also supplies 246 61 Cyg A rows, but its relative-RV series has a separate target reference level. Raw A-B subtraction therefore does not recover the absolute component differential velocity; no pairwise A/B residual is reported without the A-specific zero point.",
        "status":"epoch_matched_spectroscopy_reviewed",
        "caution":"The 61 Cyg B epoch-resolved series and Table 6 instrument offsets reproduce the orbit at the Gaia DR3 epoch to a few m/s. The same B series was part of the orbit fit, so it is not independent validation. The older Soubiran standard-star velocity remains unusable as an orbital residual because its observation epoch is absent.",
    }


def main():
    snap = json.loads(INPUT.read_text())
    if snap.get("source_id_count") != 10 or snap.get("gaia_source_identity_check",{}).get("matched_source_count") != 10:
        raise ValueError("Requires ten verified Gaia DR3 source IDs")
    rows = snap["gaia_source_identity_check"]["rows_by_source_id"]
    target_quality = {}
    for label in ("epsilon_eridani","tau_ceti"):
        row = rows[IDS[label]]
        distance_pc=1000.0/float(row["parallax"])
        if label=="epsilon_eridani":
            planet_scale=reflex_window_scale(0.78,3.48,0.847,distance_pc)
            companion_context={
                "status":"known_substellar_companion",
                "object":"epsilon Eridani b",
                "mass_mjup":{"median":0.78,"lower_error":0.12,"upper_error":0.38},
                "semi_major_axis_au":{"value":3.48,"error":0.02},
                "eccentricity":{"value":0.07,"lower_error":0.05,"upper_error":0.06},
                "reflex_scale":planet_scale,
                "hipparcos_tangential_velocity_anomaly_m_s":{"value":7.6,"error":4.4},
                "gaia_dr2_tangential_velocity_anomaly_m_s":{"value":5.7,"error":13.1,"interpretation":"consistent with zero"},
                "source":"https://doi.org/10.1051/0004-6361/201834371",
                "interpretation":"The known planet's estimated ~0.95 mas stellar reflex semimajor axis is comparable to the ~1.00 mas Gaia DR3 excess-noise scale. It could contribute to the single-star astrometric residuals, but the orbit phase/orientation and Gaia epoch astrometry have not been jointly fitted here.",
            }
        else:
            low=reflex_window_scale(1.0,5.0,0.900,distance_pc)
            high=reflex_window_scale(2.0,5.0,0.900,distance_pc)
            companion_context={
                "status":"tentative_substellar_companion_interpretation",
                "candidate":"possible 1-2 M_Jup companion at approximately 5 AU; no adopted orbital solution",
                "candidate_mass_range_mjup":[1.0,2.0],
                "candidate_semi_major_axis_au":5.0,
                "reflex_scale_range":{
                    "reflex_semimajor_axis_mas":[low["reflex_semimajor_axis_mas"],high["reflex_semimajor_axis_mas"]],
                    "kepler_period_years":low["kepler_period_years"],
                    "max_midpoint_tangent_departure_mas":[low["max_departure_from_midpoint_tangent_at_window_edge_mas"],high["max_departure_from_midpoint_tangent_at_window_edge_mas"]],
                    "gaia_dr3_baseline_years":2.84,
                },
                "hipparcos_tangential_velocity_anomaly_m_s":{"value":11.3,"error":4.0},
                "gaia_dr2_tangential_velocity_anomaly_m_s":{"value":131.9,"error":28.2,"interpretation":"the 2019 study considered this PM vector less accurate because G~3.2 saturation degrades Gaia DR2 astrometry"},
                "wide_visual_companion_note":"The WDS companion entry is classified as optical at approximately 137 arcsec; it is not a close physical blend and cannot explain the Gaia source-level residuals.",
                "wide_visual_companion_source":"https://crf.usno.navy.mil/data_products/WDS/",
                "source":"https://doi.org/10.1051/0004-6361/201834371",
                "interpretation":"The Hipparcos anomaly is consistent with a low-mass Jupiter-analog scenario; the Gaia DR2 anomaly is likely affected by saturation. A 1-2 M_Jup scenario gives sub-mas curvature over the Gaia baseline, comparable in scale to the ~1.11 mas Gaia DR3 excess noise, but is not a confirmed orbit.",
            }
        target_quality[label] = {
            "source_id": IDS[label],
            "quality": {k: row.get(k) for k in QUALITY_FIELDS},
            "corrected_flux_excess": cstar(row),
            "external_companion_context": companion_context,
            "assessment": "G<=4 saturation regime; C* sigma gate invalid. Elevated RUWE/excess noise is not a binary classification. A known or tentative substellar reflex signal is of a similar angular scale, while no IPD multi-peak or BP/RP blending flags support a Gaia blend interpretation.",
            "bright_source_ruwe_context": "Giovinazzi et al. 2025 Figure 4 reports that sources with G<=4 are much less frequently observed with RUWE<1.4 and warns that RUWE may be artificially inflated for such bright sources.",
            "bright_source_reference": "https://doi.org/10.3847/1538-3881/add922",
        }
    a, b = rows[IDS["61_cygni_a"]], rows[IDS["61_cygni_b"]]
    candidate_mass=2.95*math.sqrt(1.30)
    candidate_period=math.sqrt(1.30**3/0.6289)
    candidate_distance_pc=1000.0/((float(a["parallax"])+float(b["parallax"]))/2)
    candidate_reflex=reflex_semimajor_axis_mas(candidate_mass,1.30,0.6289,candidate_distance_pc)
    candidate_rv_k=28.4329*candidate_mass*candidate_period**(-1/3)*0.6289**(-2/3)
    historical_pm_candidate={
        "source":"Kervella et al. 2019, Table 2, https://doi.org/10.1051/0004-6361/201834371",
        "reported_gaia_dr2_pma_m_s":{"value":89.9,"error":2.6},
        "reported_pma_position_angle_deg":{"value":330.0,"error":1.0},
        "reported_normalized_mass_mjup_per_sqrt_au":{"value":2.95,"lower_error":0.34,"upper_error":0.83},
        "reported_orbital_radius_au":1.30,
        "implied_companion_mass_mjup":candidate_mass,
        "kepler_period_years":candidate_period,
        "stellar_reflex_semimajor_axis_mas":candidate_reflex,
        "edge_on_circular_rv_semiamplitude_m_s":candidate_rv_k,
        "gaia_dr3_B_ruwe":float(b["ruwe"]),
        "gaia_dr3_B_astrometric_excess_noise_mas":float(b.get("astrometric_excess_noise") or 0.0),
        "2025_followup":{
            "astrometric_residual_search":"No significant periodic signals identified in the 61 Cyg relative-astrometry residuals.",
            "B_rv_residual_dominant_period_days":49.043,
            "B_rv_residual_interpretation":"Stellar rotation/activity; the same period appears in NEID H-alpha and Ca II H&K indicators.",
            "rv_periodogram_search_range_days":[1,10000],
            "candidate_period_within_rv_search":True,
            "source":"https://doi.org/10.3847/1538-3881/add922",
        },
        "assessment":"Historical Gaia DR2 proper-motion-anomaly candidate; not confirmed by the later 2025 astrometric and RV residual searches. Its ~1.87-year period lies inside the published RV search range, while the reported dominant B residual is activity-linked at 49.043 days. Do not apply a third-body correction.",
    }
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
            "orbit_review":orbit_61_cyg_review(a,b),
            "historical_pm_anomaly_candidate":historical_pm_candidate,
            "epoch_matched_spectroscopy":epoch_spectroscopy_review(),
            "gaia_epoch_rv":{
                "table":"gaiadr3.vari_epoch_radial_velocity","query_status":aux["query_status"],
                "rows_total":len(epoch_rows),"rows_accepted":len(valid),
                "accepted_rv_min_km_s":min(vals) if vals else None,
                "accepted_rv_max_km_s":max(vals) if vals else None,
                "accepted_rv_median_km_s":sorted(vals)[len(vals)//2] if vals else None,
                "first_rv_obs_time_days":min(times) if times else None,
                "last_rv_obs_time_days":max(times) if times else None,
                "source":"https://gaia.aip.de/metadata/gaiadr3/vari_epoch_radial_velocity/",
                "note":"No per-transit Gaia epoch-RV rows are published for 61 Cyg B."},
            "gaia_mean_relative_rv_check":{
                "A_mean_rv_km_s":float(a["radial_velocity"]),
                "A_mean_rv_error_km_s":float(a["radial_velocity_error"]),
                "A_rv_nb_transits":a.get("rv_nb_transits"),
                "A_rv_time_duration_days":a.get("rv_time_duration"),
                "B_mean_rv_km_s":float(b["radial_velocity"]),
                "B_mean_rv_error_km_s":float(b["radial_velocity_error"]),
                "B_rv_nb_transits":b.get("rv_nb_transits"),
                "B_rv_time_duration_days":b.get("rv_time_duration"),
                "observed_delta_rv_B_minus_A_km_s":float(b["radial_velocity"])-float(a["radial_velocity"]),
                "combined_formal_error_km_s":math.hypot(float(a["radial_velocity_error"]),float(b["radial_velocity_error"])),
                "orbit_prediction_at_J2016_km_s":orbit_relative_rv_km_s(2016.0),
                "observed_minus_orbit_km_s":(float(b["radial_velocity"])-float(a["radial_velocity"]))-orbit_relative_rv_km_s(2016.0),
                "interpretation":"The Gaia A/B differential matches the 2025 orbit prediction for the B-minus-A component ordering. These are multi-year Gaia DR3 RVS means, not individual epoch-tagged transits; J2016 is the reference-epoch approximation."},
            "independent_rv_reference":{
                "value_km_s":-64.248,"formal_error_km_s":0.0009,
                "reference":"Soubiran et al. 2018 Gaia DR2 radial-velocity standard-star catalogue",
                "uri":"https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/A%2BA/616/A7?format=html&tex=true",
                "epoch_status":"No observation epoch is given in the extracted reference; not epoch-matched.",
                "gaia_mean_rv_km_s":float(b["radial_velocity"]),
                "gaia_mean_rv_error_km_s":float(b["radial_velocity_error"]),
                "residual_gaia_minus_reference_km_s":float(b["radial_velocity"])-(-64.248)},
            "rv_conclusion":"The 2014-2017 epoch-resolved B RV series reproduces the 2025 orbit with a weighted mean residual of about +6 m/s after adding the published instrument zero-points. The Gaia A/B differential RV agrees with the orbit to 0.10 formal sigma. The older Soubiran B standard-star value has no observation epoch and remains unsuitable as an orbital residual."},
        "proxima_wide_orbit":proxima_bound(),
        "global_decision":{"ten_star_sample_unchanged":True,"rectilinear_propagation_unchanged":True,
            "orbital_or_acceleration_corrections_applied":False,
            "reason":"Proxima curvature is negligible at parsec scale. The historical 61 Cyg B third-body candidate is not confirmed by the 2025 astrometric/RV residual searches; the epoch-matched B RV series reproduces the long-period orbit. The nominal 61 Cyg relative-PM residual still requires the full joint posterior/covariance and a bright-source-aware Gaia error model. Epsilon/Tau show bright-source residuals at the scale of known/tentative planetary reflex motion, not evidence of stellar blends. No orbital or acceleration correction is applied."},
        "sources":["https://doi.org/10.1002/asna.20230004","https://www.aanda.org/articles/aa/pdf/2022/01/aa42146-21.pdf",
                   "https://doi.org/10.1051/0004-6361/202039587",
                   "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html",
                   "https://gaia.aip.de/metadata/gaiadr3/vari_epoch_radial_velocity/",
                   "https://doi.org/10.3847/1538-3881/abfaff"]}
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print("Built non-NSS dynamics review; fixed ten-star sample and rectilinear propagation unchanged.")

if __name__ == "__main__":
    main()
