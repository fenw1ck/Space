"""Deterministic published-orbit preflight and ORVARA likelihood-only evaluation.

No sampler is constructed or run by this module. The geometry preflight
establishes the component direction from the published orbit and source data;
the optional likelihood evaluation calls the pinned ORVARA implementation at
the published Table 6 parameters and profiles instrument zero-points/jitters.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

PUBLISHED = {
    "mass_B_msun": 0.6289,
    "mass_A_msun": 0.6771,
    "semimajor_axis_au": 86.76,
    "eccentricity": 0.4424,
    "inclination_deg": 52.99,
    "ascending_node_deg": 355.73,
    "argument_periastron_deg": 150.61,
    "mean_longitude_deg_at_jd_2455197_5": 313.66,
    "parallax_mas": 286.00534,
}
REF_JD = 2455197.5
GAIA_J2016_JD = 2457389.0
PRIMARY_HIP = 104217
COMPANION_HIP = 104214
PRIMARY_GAIA_ID = "1872046574983497216"
COMPANION_GAIA_ID = "1872046609345556480"
POSITION_TOLERANCE_ARCSEC = 0.005
PA_TOLERANCE_DEG = 0.01
PM_TOLERANCE_MAS_YR = 3.0


def wrap180(angle: float) -> float:
    return (float(angle) + 180.0) % 360.0 - 180.0


def decimal_jyear_to_jd(epoch: float) -> float:
    return 2451545.0 + (float(epoch) - 2000.0) * 365.25


def solve_eccentric_anomaly(mean_anomaly: float, eccentricity: float) -> float:
    mean_anomaly %= 2.0 * math.pi
    eccentric_anomaly = mean_anomaly
    for _ in range(100):
        delta = (eccentric_anomaly - eccentricity * math.sin(eccentric_anomaly)
                 - mean_anomaly) / (1.0 - eccentricity * math.cos(eccentric_anomaly))
        eccentric_anomaly -= delta
        if abs(delta) < 1e-14:
            return eccentric_anomaly
    raise RuntimeError("Kepler equation did not converge")


def published_orbit_state(jd: float) -> dict:
    """Predict A relative to primary B: east/north position and sky motion."""
    a = PUBLISHED["semimajor_axis_au"]
    total_mass = PUBLISHED["mass_B_msun"] + PUBLISHED["mass_A_msun"]
    e = PUBLISHED["eccentricity"]
    inc = math.radians(PUBLISHED["inclination_deg"])
    asc = math.radians(PUBLISHED["ascending_node_deg"])
    omega = math.radians(PUBLISHED["argument_periastron_deg"])
    lam = math.radians(PUBLISHED["mean_longitude_deg_at_jd_2455197_5"])
    period_years = math.sqrt(a**3 / total_mass)
    mean_anomaly = (lam - omega
                    + 2.0 * math.pi * (float(jd) - REF_JD) / (period_years * 365.25))
    E = solve_eccentric_anomaly(mean_anomaly, e)
    X = math.cos(E) - e
    Y = math.sqrt(1.0 - e * e) * math.sin(E)

    co, so = math.cos(omega), math.sin(omega)
    cO, sO = math.cos(asc), math.sin(asc)
    ci = math.cos(inc)
    A = co * cO - so * sO * ci
    B = co * sO + so * cO * ci
    F = -so * cO - co * sO * ci
    G = -so * sO + co * cO * ci

    east_au = a * (B * X + G * Y)
    north_au = a * (A * X + F * Y)
    dE_dt_year = (2.0 * math.pi / period_years) / (1.0 - e * math.cos(E))
    dX_dt_year = -math.sin(E) * dE_dt_year
    dY_dt_year = math.sqrt(1.0 - e * e) * math.cos(E) * dE_dt_year
    east_velocity_au_yr = a * (B * dX_dt_year + G * dY_dt_year)
    north_velocity_au_yr = a * (A * dX_dt_year + F * dY_dt_year)

    parallax = PUBLISHED["parallax_mas"]
    return {
        "east_au": east_au,
        "north_au": north_au,
        "east_velocity_au_per_year": east_velocity_au_yr,
        "north_velocity_au_per_year": north_velocity_au_yr,
        "separation_arcsec": math.hypot(east_au, north_au) * parallax / 1000.0,
        "position_angle_A_relative_to_B_deg": math.degrees(math.atan2(east_au, north_au)) % 360.0,
        "relative_pm_east_mas_per_year": east_velocity_au_yr * parallax,
        "relative_pm_north_mas_per_year": north_velocity_au_yr * parallax,
        "period_years": period_years,
    }


def validate_geometry(data_dir: Path) -> dict:
    relative = json.loads((data_dir / "61-cygni-relative-astrometry.json").read_text())
    hgca = json.loads((data_dir / "61-cygni-hgca.json").read_text())
    rows = relative["rows"]
    epoch_rows = [r for r in rows if abs(float(r["epoch_decimal_year"]) - 2016.0) < 1e-6]
    if len(epoch_rows) != 1:
        raise ValueError(f"Expected one Table 2 row at epoch 2016.000, found {len(epoch_rows)}")
    source = epoch_rows[0]
    if source["raw_columns"].get("Star") != "61CygniB":
        raise ValueError("The 2016.000 Table 2 record is not labelled for the 61 Cygni B target")
    # 'Star' is the target/system label. It does not specify vector origin.
    predicted = published_orbit_state(decimal_jyear_to_jd(2016.0))
    sep_residual = float(source["separation_arcsec"]) - predicted["separation_arcsec"]
    pa_residual = wrap180(
        float(source["position_angle_deg_east_of_north"])
        - predicted["position_angle_A_relative_to_B_deg"]
    )
    reversed_pa_residual = wrap180(
        float(source["position_angle_deg_east_of_north"])
        - (predicted["position_angle_A_relative_to_B_deg"] + 180.0)
    )

    hgca_rows = {int(r["hip_id"]): r for r in hgca["rows"]}
    if PRIMARY_HIP not in hgca_rows or COMPANION_HIP not in hgca_rows:
        raise ValueError("HGCA data are missing one of the 61 Cyg A/B component records")
    a_row = hgca_rows[COMPANION_HIP]
    b_row = hgca_rows[PRIMARY_HIP]
    if a_row["gaia_edr3_source_id"] != COMPANION_GAIA_ID:
        raise ValueError("HIP 104214 does not match the expected Gaia EDR3 source ID for 61 Cyg A")
    if b_row["gaia_edr3_source_id"] != PRIMARY_GAIA_ID:
        raise ValueError("HIP 104217 does not match the expected Gaia EDR3 source ID for 61 Cyg B")
    a_pmra = float(a_row["raw_columns"]["pmRA"])
    a_pmdec = float(a_row["raw_columns"]["pmDE"])
    b_pmra = float(b_row["raw_columns"]["pmRA"])
    b_pmdec = float(b_row["raw_columns"]["pmDE"])
    observed_pm_east = a_pmra - b_pmra
    observed_pm_north = a_pmdec - b_pmdec
    pm_east_residual = observed_pm_east - predicted["relative_pm_east_mas_per_year"]
    pm_north_residual = observed_pm_north - predicted["relative_pm_north_mas_per_year"]

    checks = {
        "source_table2_direction_matches_A_from_B": abs(pa_residual) < PA_TOLERANCE_DEG,
        "source_table2_rejects_reversed_B_from_A": abs(reversed_pa_residual) > 179.0,
        "source_table2_separation_matches_published_orbit": abs(sep_residual) < POSITION_TOLERANCE_ARCSEC,
        "gaia_component_pm_direction_matches_A_minus_B": (
            abs(pm_east_residual) < PM_TOLERANCE_MAS_YR
            and abs(pm_north_residual) < PM_TOLERANCE_MAS_YR
        ),
    }
    report = {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-published-orbit-preflight",
        "no_sampler_invoked": True,
        "source_conventions": {
            "table2_star_field": "Target/system label only; not a vector-origin declaration",
            "paper_generic_position_angle_definition": "Section 2.2 gives a generic fainter-companion relative to brighter-companion definition; for this system, Figure 9 explicitly identifies the plotted orbit as 61 Cyg A around 61 Cyg B, and the 2016.000 Table 2 measurement matches that A-relative-to-B direction.",
            "table2_2016_row_index": source.get("source_row_index"),
            "table2_2016_position_angle_deg": float(source["position_angle_deg_east_of_north"]),
            "table2_direction_inferred_from_published_orbit": "A relative to B",
            "orvara_astrometryfile_direction": "imaged companion relative to primary",
            "orvara_astrometryfile_source": "t-brandt/orvara pinned commit 764dae85c90c030431ebf5c722ce32e3729b28ba; calc_offsets constructs the imaged companion relative to the primary. Giovinazzi et al. 2025 Figure 9 caption identifies the 61 Cyg plotted relative orbit as A around B.",
        },
        "published_orbit_prediction_j2016": predicted,
        "relative_astrometry": {
            "source_separation_arcsec": float(source["separation_arcsec"]),
            "predicted_separation_arcsec": predicted["separation_arcsec"],
            "separation_residual_arcsec": sep_residual,
            "source_position_angle_deg": float(source["position_angle_deg_east_of_north"]),
            "predicted_position_angle_A_relative_to_B_deg": predicted["position_angle_A_relative_to_B_deg"],
            "position_angle_residual_deg": pa_residual,
            "residual_if_reversed_direction_deg": reversed_pa_residual,
        },
        "relative_proper_motion": {
            "component_A_hip_id": COMPANION_HIP,
            "component_A_gaia_source_id": COMPANION_GAIA_ID,
            "component_A_pmra_mas_per_year": a_pmra,
            "component_A_pmdec_mas_per_year": a_pmdec,
            "component_B_hip_id": PRIMARY_HIP,
            "component_B_gaia_source_id": PRIMARY_GAIA_ID,
            "component_B_pmra_mas_per_year": b_pmra,
            "component_B_pmdec_mas_per_year": b_pmdec,
            "observed_A_minus_B_east_mas_per_year": observed_pm_east,
            "observed_A_minus_B_north_mas_per_year": observed_pm_north,
            "predicted_A_minus_B_east_mas_per_year": predicted["relative_pm_east_mas_per_year"],
            "predicted_A_minus_B_north_mas_per_year": predicted["relative_pm_north_mas_per_year"],
            "east_residual_mas_per_year": pm_east_residual,
            "north_residual_mas_per_year": pm_north_residual,
            "interpretation": "The configured secondary_gaia values are A's absolute Gaia PM; HipID=104217 supplies B's absolute HGCA PM. Their difference is A minus B.",
            "cross_source_covariance_available": False,
        },
        "tolerances": {
            "separation_arcsec": POSITION_TOLERANCE_ARCSEC,
            "position_angle_deg": PA_TOLERANCE_DEG,
            "each_relative_pm_component_mas_per_year": PM_TOLERANCE_MAS_YR,
        },
        "checks": checks,
        "passed": all(checks.values()),
    }
    if not report["passed"]:
        raise ValueError("Published-orbit geometry preflight failed: " +
                         ", ".join(k for k, v in checks.items() if not v))
    return report


def run_likelihood_only(config_path: Path, output_dir: Path) -> dict:
    """Evaluate ORVARA's exact likelihood at published elements; never samples."""
    from scipy.optimize import minimize_scalar
    from orvara import orbit
    from orvara.config import load_config
    from orvara.main import (
        get_gaia_catalog_companion, get_priors, initialize_data, lnprob,
    )

    config = load_config(str(config_path), require_fit=True, strict=True)
    companion_gaia = get_gaia_catalog_companion(config)
    data, h1f, h2f, gf = initialize_data(config, companion_gaia)
    jit_per_inst = config.getboolean("mcmc_settings", "jit_per_inst", fallback=False)
    njitters = data.nInst if jit_per_inst else 1

    e = PUBLISHED["eccentricity"]
    omega = math.radians(PUBLISHED["argument_periastron_deg"])
    orbital = [
        PUBLISHED["mass_B_msun"],
        PUBLISHED["mass_A_msun"],
        PUBLISHED["semimajor_axis_au"],
        math.sqrt(e) * math.sin(omega),
        math.sqrt(e) * math.cos(omega),
        math.radians(PUBLISHED["inclination_deg"]),
        math.radians(PUBLISHED["ascending_node_deg"]),
        math.radians(PUBLISHED["mean_longitude_deg_at_jd_2455197_5"]),
    ]
    theta = np.asarray(orbital + [0.0] * njitters, dtype=float)

    # Obtain the exact primary-B RV model from the pinned ORVARA implementation.
    model = orbit.Model(data)
    params = orbit.Params(theta, 0, 1, data.nInst, njitters)
    orbit.calc_EA_RPP(data, params, model)
    orbit.calc_RV(data, params, model)
    model_rv = np.asarray(model.return_RVs(), dtype=float)
    params.free()
    model.free()

    rv_path = Path(config.get("data_paths", "RVFile"))
    rv = np.loadtxt(rv_path, comments="#", ndmin=2)
    if len(rv) != len(model_rv):
        raise ValueError(f"ORVARA RV model has {len(model_rv)} rows but RV input has {len(rv)}")
    observed, sigma, instrument = rv[:, 1], rv[:, 2], rv[:, 3].astype(int)
    residual = observed - model_rv
    min_jitter = max(config.getfloat("priors_settings", "minjitter", fallback=1e-5), 1e-10)
    max_jitter = config.getfloat("priors_settings", "maxjitter", fallback=50.0)

    def profile(mask: np.ndarray, log10_jitter: float) -> tuple[float, float, float]:
        jitter = 10.0 ** log10_jitter
        variance = sigma[mask] ** 2 + jitter ** 2
        weights = 1.0 / variance
        offset = float(np.sum(weights * residual[mask]) / np.sum(weights))
        chi2 = float(np.sum(weights * (residual[mask] - offset) ** 2))
        # ORVARA marginalizes the constant instrument zero-point. This is its
        # chi-square plus log-normalization terms, up to additive constants.
        objective = chi2 + math.log(float(np.sum(weights))) + float(np.sum(np.log(variance)))
        return objective, offset, chi2

    lower, upper = math.log10(min_jitter), math.log10(max_jitter)
    instrument_masks = [instrument == i for i in range(data.nInst)]
    if njitters == 1:
        def shared_objective(logjit: float) -> float:
            return sum(profile(mask, logjit)[0] for mask in instrument_masks if np.any(mask))
        opt = minimize_scalar(shared_objective, bounds=(lower, upper), method="bounded")
        theta[8] = 2.0 * float(opt.x)
        jitters = [10.0 ** float(opt.x)] * data.nInst
    else:
        jitters = []
        for i, mask in enumerate(instrument_masks):
            if not np.any(mask):
                jitters.append(min_jitter)
                theta[8 + i] = 2.0 * math.log10(min_jitter)
                continue
            opt = minimize_scalar(lambda x, m=mask: profile(m, x)[0],
                                  bounds=(lower, upper), method="bounded")
            theta[8 + i] = 2.0 * float(opt.x)
            jitters.append(10.0 ** float(opt.x))

    rv_by_instrument = {}
    total_rv_chi2 = 0.0
    for i, mask in enumerate(instrument_masks):
        if not np.any(mask):
            continue
        _, offset, chi2 = profile(mask, math.log10(jitters[i]))
        dof = max(int(mask.sum()) - 1, 0)
        total_rv_chi2 += chi2
        rv_by_instrument[str(i)] = {
            "n": int(mask.sum()),
            "profiled_zero_point_m_s": offset,
            "profiled_jitter_m_s": jitters[i],
            "chi_square_after_zero_point_marginalization": chi2,
            "degrees_of_freedom": dof,
            "reduced_chi_square": chi2 / dof if dof else None,
        }

    priors = get_priors(config)
    info, _ = lnprob(
        theta, returninfo=True, RVoffsets=True,
        use_epoch_astrometry=config.getboolean("mcmc_settings", "use_epoch_astrometry", fallback=False),
        data=data, nplanets=1, H1f=h1f, H2f=h2f, Gf=gf,
        priors=priors, njitters=njitters,
    )

    # Decompose ORVARA's Gaia proper-motion chi-square into the primary B and
    # resolved companion A terms. This makes the remaining bright-source PM
    # tension visible instead of attributing it to a direction convention.
    gaia_model = orbit.Model(data)
    gaia_params = orbit.Params(theta, 0, 1, data.nInst, njitters)
    orbit.calc_EA_RPP(data, gaia_params, gaia_model)
    orbit.calc_RV(data, gaia_params, gaia_model)
    orbit.calc_offsets(data, gaia_params, gaia_model, 0)
    orbit.calc_PMs_no_epoch_astrometry(data, gaia_model)

    def covariance_chi2(residual_arcsec_per_year, err_ra_mas, err_dec_mas, corr):
        era, edec = float(err_ra_mas) * 1e-3, float(err_dec_mas) * 1e-3
        cov = np.asarray([[era * era, corr * era * edec],
                          [corr * era * edec, edec * edec]], dtype=float)
        inv = np.linalg.inv(cov)
        residual = np.asarray(residual_arcsec_per_year, dtype=float)
        return float(residual @ inv @ residual)

    primary_resid = np.asarray([
        float(info.plx_best) * float(gaia_model.pmra_G) - float(data.pmra_G) + float(info.pmra_best),
        float(info.plx_best) * float(gaia_model.pmdec_G) - float(data.pmdec_G) + float(info.pmdec_best),
    ])
    companion_resid = np.asarray([
        float(info.plx_best) * float(gaia_model.pmra_G_B) - float(data.pmra_G_B) + float(info.pmra_best),
        float(info.plx_best) * float(gaia_model.pmdec_G_B) - float(data.pmdec_G_B) + float(info.pmdec_best),
    ])
    companion_cfg = get_gaia_catalog_companion(config)
    companion_chi2 = covariance_chi2(
        companion_resid, companion_cfg["e_pmra"], companion_cfg["e_pmdec"],
        companion_cfg["corr_pmra_pmdec"],
    )
    from astropy.io import fits
    with fits.open(config.get("data_paths", "HGCAFile"), memmap=False) as hdus:
        b_fit = hdus[1].data[hdus[1].data["hip_id"] == PRIMARY_HIP][0]
        primary_chi2 = covariance_chi2(
            primary_resid, float(b_fit["pmra_gaia_error"]),
            float(b_fit["pmdec_gaia_error"]), float(b_fit["pmra_pmdec_gaia"]),
        )
    gaia_pm_report = {
        "primary_B": {
            "residual_east_mas_per_year": float(primary_resid[0] * 1000.0),
            "residual_north_mas_per_year": float(primary_resid[1] * 1000.0),
            "chi_square": primary_chi2,
        },
        "resolved_companion_A": {
            "residual_east_mas_per_year": float(companion_resid[0] * 1000.0),
            "residual_north_mas_per_year": float(companion_resid[1] * 1000.0),
            "chi_square": companion_chi2,
        },
        "sum_of_component_pm_chi_square": primary_chi2 + companion_chi2,
        "orvara_reported_gaia_chi_square": float(info.chisq_G),
        "gaia_parameter_count": int(data.gaia_npar),
        "note": "The A and B Gaia PM covariance is not available in HGCA; the two component terms are evaluated independently as ORVARA does.",
    }
    gaia_model.free()
    gaia_params.free()

    plx_chi2 = ((float(data.plx) - float(info.plx_best)) / float(data.plx_err)) ** 2
    components = {
        "relative_astrometry_separation": float(info.chisq_sep),
        "relative_astrometry_position_angle": float(info.chisq_PA),
        "hipparcos": float(info.chisq_H),
        "hipparcos_gaia": float(info.chisq_HG),
        "gaia_including_resolved_companion": float(info.chisq_G),
        "parallax": float(plx_chi2),
        "primary_B_radial_velocity": float(total_rv_chi2),
        "relative_radial_velocity": float(info.chisq_relRV),
    }
    relative_astrometry_chi2_per_coordinate = (
        (float(info.chisq_sep) + float(info.chisq_PA)) / (2.0 * data.nAst)
    )
    rv_dof = sum(item["degrees_of_freedom"] for item in rv_by_instrument.values())
    rv_reduced_chi2 = total_rv_chi2 / rv_dof if rv_dof else None
    gate_checks = {
        "gaia_chi_square_at_most_25": float(info.chisq_G) <= 25.0,
        "relative_astrometry_chi_square_per_coordinate_at_most_5": (
            relative_astrometry_chi2_per_coordinate <= 5.0
        ),
        "primary_B_rv_reduced_chi_square_at_most_2": (
            rv_reduced_chi2 is not None and rv_reduced_chi2 <= 2.0
        ),
        "hipparcos_chi_square_at_most_25": float(info.chisq_H) <= 25.0,
        "hipparcos_gaia_chi_square_at_most_25": float(info.chisq_HG) <= 25.0,
        "parallax_chi_square_at_most_9": float(plx_chi2) <= 9.0,
    }
    likelihood_gate = {
        "passed": all(gate_checks.values()),
        "checks": gate_checks,
        "relative_astrometry_chi_square_per_coordinate": relative_astrometry_chi2_per_coordinate,
        "primary_B_rv_reduced_chi_square": rv_reduced_chi2,
        "thresholds_are": "Engineering pre-sampling screens, not formal posterior acceptance criteria.",
    }
    report = {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-orvara-published-parameter-likelihood-validation",
        "no_sampler_invoked": True,
        "parameter_source": "Giovinazzi et al. 2025 Table 6 medians; not refitted",
        "rv_nuisance_policy": "Each instrument zero point is analytically profiled as in ORVARA; jitter is likelihood-profiled within configured bounds before evaluating ORVARA's likelihood components.",
        "rv_instruments": rv_by_instrument,
        "gaia_proper_motion_component_diagnostics": gaia_pm_report,
        "best_fit_parallax_arcsec": float(info.plx_best),
        "likelihood_chi_square_components": components,
        "sum_of_reported_chi_square_components": float(sum(components.values())),
        "likelihood_gate": likelihood_gate,
        "interpretation_note": "The reported terms are diagnostic chi-square contributions, not a standalone chi-square-distributed statistic. Gaia includes the resolved companion PM constraint. ORVARA's RV likelihood also contains normalization terms; the table reports its profiled residual chi-square.",
        "passed_geometry_preflight": True,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "likelihood-validation.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--config", type=Path)
    parser.add_argument("--require-likelihood-pass", action="store_true",
                        help="Exit nonzero unless the published-parameter likelihood passes the pre-sampling screen.")
    parser.add_argument("--output-dir", type=Path, default=Path("build/orvara_61cyg"))
    args = parser.parse_args()
    geometry = validate_geometry(args.data_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "published-orbit-preflight.json").write_text(
        json.dumps(geometry, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    result = {"geometry_preflight": geometry}
    if args.config:
        result["likelihood_only"] = run_likelihood_only(args.config, args.output_dir)
        if args.require_likelihood_pass and not result["likelihood_only"]["likelihood_gate"]["passed"]:
            raise SystemExit("Published-parameter likelihood gate failed; MCMC is blocked.")
    elif args.require_likelihood_pass:
        raise SystemExit("--require-likelihood-pass requires --config")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
