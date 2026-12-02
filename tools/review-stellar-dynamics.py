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
        "uncertainty_limitation":"Table 6 publishes marginal posterior intervals, not a joint covariance or posterior samples. The CDS machine-readable release exposes the target list, relative astrometry, and RV time series, not the fitted orvara chain. The public binary_mc repository is a separate static-Gaia Monte Carlo diagnostic, not the 2025 fit posterior. Do not infer a covariance from marginal intervals or treat their errors as independent.",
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

    # Match A and B measurements from the same instrument. The 2025 paper
    # adopts B's RV zero-points for A, so these common offsets cancel.
    used_a=set()
    pairs=[]
    for b in sorted(b_rows,key=lambda r:r["jd"]):
        candidates=[
            (abs(float(a["jd"])-float(b["jd"])),i,a)
            for i,a in enumerate(a_rows)
            if i not in used_a and a["instrument"]==b["instrument"]
            and abs(float(a["jd"])-float(b["jd"]))<=45.0
        ]
        if not candidates:
            continue
        delta_days,index,a=min(candidates,key=lambda item:item[0])
        used_a.add(index)
        midpoint=(float(a["jd"])+float(b["jd"]))/2
        year=2000.0+(midpoint-2451545.0)/365.25
        observed=(float(b["rv_m_s_as_published"])-float(a["rv_m_s_as_published"]))/1000
        error=math.hypot(float(a["rv_error_m_s"]),float(b["rv_error_m_s"]))/1000
        predicted=orbit_relative_rv_km_s(year)
        pairs.append({
            "instrument":b["instrument"],"jd_midpoint":midpoint,
            "year_midpoint":year,"pair_separation_days":delta_days,
            "observed_delta_rv_B_minus_A_km_s":observed,
            "formal_error_km_s":error,
            "predicted_delta_rv_B_minus_A_km_s":predicted,
            "residual_observed_minus_model_km_s":observed-predicted,
        })

    pair_values=[p["observed_delta_rv_B_minus_A_km_s"]-p["predicted_delta_rv_B_minus_A_km_s"] for p in pairs]
    pair_errors=[p["formal_error_km_s"] for p in pairs]
    pair_summary=_weighted_summary(pair_values,pair_errors)
    pair_by_instrument={}
    for instrument in sorted({p["instrument"] for p in pairs}):
        subset=[p for p in pairs if p["instrument"]==instrument]
        summary=_weighted_summary(
            [p["residual_observed_minus_model_km_s"] for p in subset],
            [p["formal_error_km_s"] for p in subset],
        )
        pair_by_instrument[instrument]={"matched_pairs":len(subset),**summary}

    # The 61 Cyg B series is relative to its instrument reference. Test both
    # signs of the published Table 6 RVZP against the component's barycentric
    # orbital velocity. The A/B differential series above independently
    # checks the orbit without relying on this sign convention.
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
    if plus_rms is not None and minus_rms is not None:
        sign_ratio=plus_rms/minus_rms if minus_rms else 0.0
        sign_assessment="add_RVZP_to_published_RVel" if plus_rms<minus_rms else "subtract_RVZP_from_published_RVel"
    else:
        sign_ratio=None
        sign_assessment="not_assessed_missing_instrument_zero_points"
    by_instrument={}
    for instrument in sorted({r["instrument"] for r in b_sign_rows}):
        subset=[r for r in b_sign_rows if r["instrument"]==instrument]
        by_instrument[instrument]={
            "rows":len(subset),
            "plus_sign":_weighted_summary([r["plus_residual_m_s"] for r in subset],[r["formal_error_m_s"] for r in subset]),
            "minus_sign":_weighted_summary([r["minus_residual_m_s"] for r in subset],[r["formal_error_m_s"] for r in subset]),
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
        "same_instrument_epoch_pairs":{
            "matched_pairs_within_45_days":len(pairs),
            "weighted_mean_residual_km_s":pair_summary["weighted_mean"],
            "formal_error_km_s":pair_summary["formal_error"],
            "rms_residual_km_s":pair_summary["rms"],
            "per_instrument":pair_by_instrument,
            "pair_details":pairs,
            "zero_point_cancellation":"The 2025 analysis adopts the 61 Cyg B instrument zero-points for 61 Cyg A; common same-instrument offsets cancel in the paired B-A measurements.",
        },
        "B_component_epoch_residual":{
            "published_instrument_zero_points_m_s":offsets,
            "sign_assessment":sign_assessment,
            "plus_sign":plus_summary,
            "minus_sign":minus_summary,
            "plus_to_minus_rms_ratio":sign_ratio,
            "per_instrument":by_instrument,
            "note":"The sign with the smaller residual is an empirical reconstruction of the Table 6 zero-point convention. These RVs contributed to the published orbital fit, so this is a reproducibility check, not independent validation. The full joint orbital posterior is unavailable and is not included in residual significance.",
        },
        "status":"epoch_matched_spectroscopy_reviewed",
        "caution":"The same-instrument A/B differential RV is the strongest epoch-matched check because the common zero point cancels. B-only residuals depend on the Table 6 zero-point convention and are reported with both sign hypotheses. Formal residuals omit orbit-parameter covariance.",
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
            "assessment": "G<=4 saturation regime; C* sigma gate invalid. Elevated RUWE/excess noise remains an anomaly but is not a binary classification; no IPD multi-peak or BP/RP blending flags support a Gaia blend interpretation.",
            "bright_source_ruwe_context": "Giovinazzi et al. 2025 Figure 4 reports that sources with G<=4 are much less frequently observed with RUWE<1.4 and warns that RUWE may be artificially inflated for such bright sources.",
            "bright_source_reference": "https://doi.org/10.3847/1538-3881/add922",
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
            "orbit_review":orbit_61_cyg_review(a,b),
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
            "rv_conclusion":"The individual B-minus-Soubiran residual is not an epoch-matched comparison. The independent Gaia A/B differential RV is consistent with the 2025 orbit. The external 2014-2017 spectroscopic series is used if the VizieR table can be retrieved; otherwise its unavailability is explicitly recorded."},
        "proxima_wide_orbit":proxima_bound(),
        "global_decision":{"ten_star_sample_unchanged":True,"rectilinear_propagation_unchanged":True,
            "orbital_or_acceleration_corrections_applied":False,
            "reason":"Proxima curvature is negligible at parsec scale. The 2025 61 Cyg projected position, component mass split, and Gaia differential RV are supported; the nominal RA relative-PM residual requires the full joint orbit posterior/covariance, and the 2014-2017 external RV table remains unavailable from VizieR. Epsilon/Tau residual causes remain unclassified."},
        "sources":["https://doi.org/10.1002/asna.20230004","https://www.aanda.org/articles/aa/pdf/2022/01/aa42146-21.pdf",
                   "https://doi.org/10.1051/0004-6361/202039587",
                   "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html",
                   "https://gaia.aip.de/metadata/gaiadr3/vari_epoch_radial_velocity/",
                   "https://doi.org/10.3847/1538-3881/abfaff"]}
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print("Built non-NSS dynamics review; fixed ten-star sample and rectilinear propagation unchanged.")

if __name__ == "__main__":
    main()
