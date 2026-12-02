"""Deterministic bounded maximum-likelihood optimization for 61 Cygni B.

No sampler is used. Orbital parameters are optimized with deterministic
multi-start L-BFGS-B. RV zero points and jitters are profiled exactly as
nuisance parameters; ORVARA marginalizes parallax and barycentric proper motion.
"""
from __future__ import annotations
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.optimize import minimize, minimize_scalar
from tools.validate_61cyg_orvara_preflight import PUBLISHED


def optimize(config_path: Path, output_dir: Path, n_starts: int = 12, maxiter: int = 2500, seed: int = 61061, companion_error_scale: float = 1.0, companion_systematic_floor_mas: float = 0.0, companion_corr_override: float | None = None, rel_astrometry_corr_override: float | None = None) -> dict:
    from orvara import orbit
    from orvara.config import load_config
    from orvara.main import (
        get_gaia_catalog_companion, get_priors, initialize_data, lnprob,
    )

    config = load_config(str(config_path), require_fit=True, strict=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    companion = get_gaia_catalog_companion(config)
    if companion_error_scale <= 0 or companion_systematic_floor_mas < 0:
        raise ValueError("Companion error scale must be positive and systematic floor nonnegative")
    companion["e_pmra"] = math.sqrt((companion_error_scale * companion["e_pmra"])**2 + companion_systematic_floor_mas**2)
    companion["e_pmdec"] = math.sqrt((companion_error_scale * companion["e_pmdec"])**2 + companion_systematic_floor_mas**2)
    if companion_corr_override is not None:
        if not -0.999 < companion_corr_override < 0.999:
            raise ValueError("Companion RA/Dec correlation must be between -0.999 and 0.999")
        companion["corr_pmra_pmdec"] = companion_corr_override
    if rel_astrometry_corr_override is not None:
        if not -0.999 < rel_astrometry_corr_override < 0.999:
            raise ValueError("Relative-astrometry correlation must be between -0.999 and 0.999")
        astrometry_path = Path(config.get("data_paths", "AstrometryFile"))
        astrometry = np.loadtxt(astrometry_path, comments="#", ndmin=2)
        if astrometry.shape[1] < 6:
            raise ValueError("Relative-astrometry input has no rho/PA correlation column")
        astrometry[:, 5] = rel_astrometry_corr_override
        override_path = output_dir / "relative_astrometry_covariance_override.txt"
        np.savetxt(override_path, astrometry, fmt="%.12g")
        config.set("data_paths", "AstrometryFile", str(override_path))
    data, h1f, h2f, gf = initialize_data(config, companion)
    if config.getboolean("mcmc_settings", "use_epoch_astrometry", fallback=False):
        raise NotImplementedError("Optimizer currently supports no-epoch-astrometry mode.")

    jit_per_inst = config.getboolean("mcmc_settings", "jit_per_inst", fallback=False)
    njitters = data.nInst if jit_per_inst else 1
    minjit = max(config.getfloat("priors_settings", "minjitter", fallback=1e-5), 1e-10)
    maxjit = config.getfloat("priors_settings", "maxjitter", fallback=50.0)
    logjit_bounds = (math.log10(minjit), math.log10(maxjit))
    rv_path = Path(config.get("data_paths", "RVFile"))
    rv = np.loadtxt(rv_path, comments="#", ndmin=2)
    observed, sigma, instrument = rv[:, 1], rv[:, 2], rv[:, 3].astype(int)
    masks = [instrument == i for i in range(data.nInst)]
    if len(rv) != data.nRV:
        raise ValueError(f"RV file has {len(rv)} rows but ORVARA loaded {data.nRV}")

    e0 = PUBLISHED["eccentricity"]
    w0 = math.radians(PUBLISHED["argument_periastron_deg"])
    base = np.array([
        PUBLISHED["mass_B_msun"], PUBLISHED["mass_A_msun"],
        PUBLISHED["semimajor_axis_au"], e0, w0,
        math.radians(PUBLISHED["inclination_deg"]),
        math.radians(PUBLISHED["ascending_node_deg"]),
        math.radians(PUBLISHED["mean_longitude_deg_at_jd_2455197_5"]),
    ], dtype=float)
    bounds = [
        (0.2, 1.5), (0.2, 1.5), (40.0, 150.0), (0.01, 0.95),
        (0.0, 2*math.pi), (0.01, math.pi-0.01),
        (0.0, 2*math.pi), (0.0, 2*math.pi),
    ]

    def to_theta(x, jitters):
        theta = np.zeros(8 + njitters, dtype=float)
        theta[:3] = x[:3]
        root_e = math.sqrt(float(x[3]))
        theta[3] = root_e * math.sin(float(x[4]))
        theta[4] = root_e * math.cos(float(x[4]))
        theta[5:8] = x[5:8]
        theta[8:] = 2.0 * np.log10(np.asarray(jitters, dtype=float))
        return theta

    def profile_rv_jitters(x):
        theta_unit_jitter = to_theta(x, [1.0] * njitters)
        model = orbit.Model(data)
        params = orbit.Params(theta_unit_jitter, 0, 1, data.nInst, njitters)
        orbit.calc_EA_RPP(data, params, model)
        orbit.calc_RV(data, params, model)
        model_rv = np.asarray(model.return_RVs(), dtype=float)
        params.free()
        model.free()
        if len(model_rv) != len(rv):
            raise ValueError("ORVARA RV model and source RV file have different row counts")
        residual = observed - model_rv

        def profile(mask, log10_jitter):
            jitter = 10.0 ** float(log10_jitter)
            variance = sigma[mask]**2 + jitter**2
            weights = 1.0 / variance
            offset = float(np.sum(weights*residual[mask]) / np.sum(weights))
            chi2 = float(np.sum(weights*(residual[mask]-offset)**2))
            # This is the exact RV portion of ORVARA's marginalized-offset
            # objective, up to a factor of two and additive constants.
            objective = chi2 + math.log(float(np.sum(weights))) + float(np.sum(np.log(variance)))
            return objective, offset, chi2

        if njitters == 1:
            def shared(logjit):
                return sum(profile(mask, logjit)[0] for mask in masks if np.any(mask))
            result = minimize_scalar(shared, bounds=logjit_bounds, method="bounded",
                                      options={"xatol": 1e-5, "maxiter": 100})
            jitters = [10.0**float(result.x)]
        else:
            jitters = []
            for mask in masks:
                if not np.any(mask):
                    jitters.append(minjit)
                    continue
                result = minimize_scalar(lambda z, m=mask: profile(m, z)[0],
                                         bounds=logjit_bounds, method="bounded",
                                         options={"xatol": 1e-5, "maxiter": 100})
                jitters.append(10.0**float(result.x))
        return jitters

    evaluations = 0
    def objective(x):
        nonlocal evaluations
        evaluations += 1
        if not np.all(np.isfinite(x)) or not (0 <= x[3] < 1):
            return 1e100
        jitters = profile_rv_jitters(x)
        theta = to_theta(x, jitters)
        model = orbit.Model(data)
        params = orbit.Params(theta, 0, 1, data.nInst, njitters)
        orbit.calc_EA_RPP(data, params, model)
        orbit.calc_RV(data, params, model)
        if data.n_rel_RV:
            orbit.calc_relRV(data, params, model, 0)
        orbit.calc_offsets(data, params, model, 0)
        orbit.calc_PMs_no_epoch_astrometry(data, model)
        # calcL returns ln(L)/2; no orbital priors are applied here.
        return -2.0 * float(orbit.calcL(data, params, model))

    starts = [base.copy()]
    branch = base.copy()
    branch[4] = (branch[4] + math.pi) % (2*math.pi)
    branch[5] = math.pi - branch[5]
    branch[6] = (branch[6] + math.pi) % (2*math.pi)
    starts.append(branch)
    rng = np.random.default_rng(seed)
    for _ in range(max(0, n_starts - len(starts))):
        x = base.copy()
        x[:3] *= rng.lognormal(0, 0.12, 3)
        x[3] = np.clip(x[3] + rng.normal(0, 0.08), 0.02, 0.9)
        x[4:8] = (x[4:8] + rng.normal(0, [0.25, 0.12, 0.25, 0.25])) % (2*math.pi)
        starts.append(x)

    results = []
    for k, x0 in enumerate(starts):
        res = minimize(
            objective, x0, method="L-BFGS-B", jac="3-point", bounds=bounds,
            options={"maxiter": maxiter, "ftol": 1e-10, "gtol": 1e-6,
                     "maxls": 40, "finite_diff_rel_step": 1e-5},
        )
        jitters = profile_rv_jitters(res.x)
        results.append({
            "start": k, "success": bool(res.success), "message": str(res.message),
            "minus_2_log_likelihood_up_to_constants": float(res.fun),
            "iterations": int(res.nit), "evaluations": int(res.nfev),
            "coordinates": res.x.tolist(),
            "orvara_theta": to_theta(res.x, jitters).tolist(),
            "profiled_rv_jitters_m_s": list(map(float, jitters)),
        })

    winner = min(results, key=lambda r: r["minus_2_log_likelihood_up_to_constants"])
    x = np.asarray(winner["coordinates"], dtype=float)
    jitters = winner["profiled_rv_jitters_m_s"]
    theta_best = to_theta(x, jitters)
    labels = ["mass_B_primary_msun", "mass_A_companion_msun", "semimajor_axis_au",
              "eccentricity", "argument_periastron_deg", "inclination_deg",
              "ascending_node_deg", "mean_longitude_at_jd_2455197_5_deg"]
    vals = [*x[:4], math.degrees(x[4]), math.degrees(x[5]),
            math.degrees(x[6]), math.degrees(x[7])]
    bound_hits = [{"coordinate": i, "bound": list(bounds[i]), "value": float(x[i])}
                  for i in range(len(bounds))
                  if min(abs(x[i]-bounds[i][0]), abs(x[i]-bounds[i][1])) < 1e-4*max(1, abs(bounds[i][0]), abs(bounds[i][1]))]

    priors = get_priors(config)
    info, _ = lnprob(
        theta_best, returninfo=True, RVoffsets=True, use_epoch_astrometry=False,
        data=data, nplanets=1, H1f=h1f, H2f=h2f, Gf=gf,
        priors=priors, njitters=njitters,
    )
    gaia_model = orbit.Model(data)
    gaia_params = orbit.Params(theta_best, 0, 1, data.nInst, njitters)
    orbit.calc_EA_RPP(data, gaia_params, gaia_model)
    orbit.calc_RV(data, gaia_params, gaia_model)
    orbit.calc_offsets(data, gaia_params, gaia_model, 0)
    orbit.calc_PMs_no_epoch_astrometry(data, gaia_model)

    def pm_chi2(resid_arcsec_yr, era_mas_yr, edec_mas_yr, corr):
        era, edec = float(era_mas_yr)*1e-3, float(edec_mas_yr)*1e-3
        cov = np.array([[era*era, corr*era*edec], [corr*era*edec, edec*edec]])
        resid = np.asarray(resid_arcsec_yr, dtype=float)
        return float(resid @ np.linalg.inv(cov) @ resid)

    primary_resid = np.array([
        float(info.plx_best)*float(gaia_model.pmra_G)-float(data.pmra_G)+float(info.pmra_best),
        float(info.plx_best)*float(gaia_model.pmdec_G)-float(data.pmdec_G)+float(info.pmdec_best),
    ])
    companion_resid = np.array([
        float(info.plx_best)*float(gaia_model.pmra_G_B)-float(data.pmra_G_B)+float(info.pmra_best),
        float(info.plx_best)*float(gaia_model.pmdec_G_B)-float(data.pmdec_G_B)+float(info.pmdec_best),
    ])
    companion_chi2 = pm_chi2(
        companion_resid, companion["e_pmra"], companion["e_pmdec"],
        companion["corr_pmra_pmdec"])
    from astropy.io import fits
    with fits.open(config.get("data_paths", "HGCAFile"), memmap=False) as hdus:
        bfit = hdus[1].data[hdus[1].data["hip_id"] == 104217][0]
        primary_chi2 = pm_chi2(
            primary_resid, float(bfit["pmra_gaia_error"]),
            float(bfit["pmdec_gaia_error"]), float(bfit["pmra_pmdec_gaia"]))
    gaia_comparison = {
        "primary_B": {
            "residual_east_mas_per_year": float(primary_resid[0]*1000),
            "residual_north_mas_per_year": float(primary_resid[1]*1000),
            "chi_square": primary_chi2,
        },
        "resolved_companion_A": {
            "residual_east_mas_per_year": float(companion_resid[0]*1000),
            "residual_north_mas_per_year": float(companion_resid[1]*1000),
            "chi_square": companion_chi2,
        },
        "sum_component_chi_square": primary_chi2 + companion_chi2,
        "orvara_total_gaia_chi_square": float(info.chisq_G),
        "cross_source_A_B_covariance_available": False,
    }
    gaia_model.free()
    gaia_params.free()
    likelihood_components = {
        "relative_astrometry_separation": float(info.chisq_sep),
        "relative_astrometry_position_angle": float(info.chisq_PA),
        "hipparcos": float(info.chisq_H),
        "hipparcos_gaia": float(info.chisq_HG),
        "gaia_including_companion": float(info.chisq_G),
        "parallax": float(((float(data.plx)-float(info.plx_best))/float(data.plx_err))**2),
        "relative_radial_velocity": float(info.chisq_relRV),
    }

    report = {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-deterministic-orvara-likelihood-optimization",
        "sampler_invoked": False,
        "sensitivity_assumptions": {
            "companion_pm_error_scale": float(companion_error_scale),
            "additional_companion_pm_systematic_floor_mas_per_year": float(companion_systematic_floor_mas),
            "companion_pm_ra_dec_correlation": float(companion["corr_pmra_pmdec"]),
            "relative_astrometry_rho_pa_correlation_override": rel_astrometry_corr_override,
            "note": "Overrides are sensitivity experiments, not replacements for the published error model. The baseline Table 5 0.075 mas/yr uncertainties already include the paper 1.37 inflation."
        },
        "method": "SciPy L-BFGS-B deterministic multi-start; three-point finite differences",
        "objective": "negative two times pinned ORVARA calcL; no orbital priors; RV zero points and jitters profiled, parallax and barycentric proper motions marginalized by ORVARA",
        "parameterization": "M_B, M_A, a, e, omega, inclination, ascending node, mean longitude at JD 2455197.5",
        "bounds": {str(i): list(v) for i, v in enumerate(bounds)},
        "best_parameters": dict(zip(labels, map(float, vals))),
        "best_rv_jitters_m_s": list(map(float, jitters)),
        "best_orvara_theta": theta_best.tolist(),
        "best_minus_2_log_likelihood_up_to_constants": winner["minus_2_log_likelihood_up_to_constants"],
        "best_fit_likelihood_components": likelihood_components,
        "best_fit_gaia_component_comparison": gaia_comparison,
        "bound_hits": bound_hits,
        "boundary_solution_warning": bool(bound_hits),
        "function_evaluations_total": evaluations,
        "starts": results,
        "interpretation": "Bounded likelihood optimum, not posterior median or published joint solution. Local-optimum agreement, boundary hits, explicit bounds, and covariance limitations must be considered before interpreting it scientifically.",
    }
    (output_dir / "deterministic-likelihood-optimization.json").write_text(
        json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("build/orvara_61cyg"))
    parser.add_argument("--starts", type=int, default=12)
    parser.add_argument("--maxiter", type=int, default=2500)
    parser.add_argument("--seed", type=int, default=61061)
    parser.add_argument("--companion-error-scale", type=float, default=1.0)
    parser.add_argument("--companion-systematic-floor-mas", type=float, default=0.0)
    parser.add_argument("--companion-correlation", type=float, default=None)
    parser.add_argument("--relative-astrometry-correlation", type=float, default=None)
    args = parser.parse_args()
    print(json.dumps(optimize(args.config, args.output_dir, args.starts, args.maxiter, args.seed,
                              args.companion_error_scale, args.companion_systematic_floor_mas,
                              args.companion_correlation, args.relative_astrometry_correlation),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
