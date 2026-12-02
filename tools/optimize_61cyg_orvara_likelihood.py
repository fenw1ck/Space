"""Deterministic bounded maximum-likelihood optimization for 61 Cygni B.

No sampler is used. ORVARA calcL is maximized from deterministic multi-starts;
RV zero points and absolute-astrometry parallax/proper motions are marginalized
by ORVARA, while configured RV jitters are optimized as nuisance parameters.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.optimize import minimize
from tools.validate_61cyg_orvara_preflight import PUBLISHED


def optimize(config_path: Path, output_dir: Path, n_starts: int = 5) -> dict:
    from orvara import orbit
    from orvara.config import load_config
    from orvara.main import get_gaia_catalog_companion, get_priors, initialize_data, lnprob

    config = load_config(str(config_path), require_fit=True, strict=True)
    companion = get_gaia_catalog_companion(config)
    data, h1f, h2f, gf = initialize_data(config, companion)
    if config.getboolean("mcmc_settings", "use_epoch_astrometry", fallback=False):
        raise NotImplementedError("Optimizer currently supports the configured no-epoch-astrometry likelihood.")
    jit_per_inst = config.getboolean("mcmc_settings", "jit_per_inst", fallback=False)
    njitters = data.nInst if jit_per_inst else 1
    minjit = max(config.getfloat("priors_settings", "minjitter", fallback=1e-5), 1e-10)
    maxjit = config.getfloat("priors_settings", "maxjitter", fallback=50.0)

    e = PUBLISHED["eccentricity"]
    omega = math.radians(PUBLISHED["argument_periastron_deg"])
    base = np.array([
        PUBLISHED["mass_B_msun"], PUBLISHED["mass_A_msun"],
        PUBLISHED["semimajor_axis_au"], e, omega,
        math.radians(PUBLISHED["inclination_deg"]),
        math.radians(PUBLISHED["ascending_node_deg"]),
        math.radians(PUBLISHED["mean_longitude_deg_at_jd_2455197_5"]),
        *([0.0] * njitters),
    ], dtype=float)
    bounds = [
        (0.2, 1.5), (0.2, 1.5), (40.0, 150.0), (0.01, 0.95),
        (0.0, 2*math.pi), (0.01, math.pi-0.01),
        (0.0, 2*math.pi), (0.0, 2*math.pi),
        *([(math.log10(minjit), math.log10(maxjit))] * njitters),
    ]

    def to_theta(x):
        theta = np.zeros(8 + njitters, dtype=float)
        theta[:3] = x[:3]
        root_e = math.sqrt(float(x[3]))
        theta[3] = root_e * math.sin(float(x[4]))
        theta[4] = root_e * math.cos(float(x[4]))
        theta[5:8] = x[5:8]
        theta[8:] = 2.0 * x[8:]  # ORVARA stores log10(jitter variance).
        return theta

    calls = 0
    def objective(x):
        nonlocal calls
        calls += 1
        if not np.all(np.isfinite(x)) or not (0 <= x[3] < 1):
            return 1e100
        model = orbit.Model(data)
        params = orbit.Params(to_theta(x), 0, 1, data.nInst, njitters)
        orbit.calc_EA_RPP(data, params, model)
        orbit.calc_RV(data, params, model)
        if data.n_rel_RV:
            orbit.calc_relRV(data, params, model, 0)
        orbit.calc_offsets(data, params, model, 0)
        orbit.calc_PMs_no_epoch_astrometry(data, model)
        # calcL returns ln(L)/2; it profiles RV zero points and marginalizes
        # parallax and barycentric proper motion, but applies no orbital priors.
        return -2.0 * float(orbit.calcL(data, params, model))

    starts = [base.copy()]
    equivalent = base.copy()
    equivalent[4] = (equivalent[4] + math.pi) % (2*math.pi)
    equivalent[5] = math.pi - equivalent[5]
    equivalent[6] = (equivalent[6] + math.pi) % (2*math.pi)
    starts.append(equivalent)
    rng = np.random.default_rng(61061)
    for _ in range(max(0, n_starts - len(starts))):
        x = base.copy()
        x[:3] *= rng.lognormal(0, 0.12, 3)
        x[3] = np.clip(x[3] + rng.normal(0, 0.08), 0.02, 0.9)
        x[4:8] = (x[4:8] + rng.normal(0, [0.25, 0.12, 0.25, 0.25])) % (2*math.pi)
        x[8:] = rng.uniform(-0.3, 0.5, njitters)
        starts.append(x)

    results = []
    for k, x0 in enumerate(starts):
        res = minimize(objective, x0, method="L-BFGS-B", bounds=bounds,
                       options={"maxiter": 2500, "ftol": 1e-10, "gtol": 1e-6, "maxls": 40})
        results.append({
            "start": k, "success": bool(res.success), "message": str(res.message),
            "minus_2_log_likelihood_up_to_constants": float(res.fun),
            "iterations": int(res.nit), "evaluations": int(res.nfev),
            "coordinates": res.x.tolist(), "orvara_theta": to_theta(res.x).tolist(),
        })
    winner = min(results, key=lambda r: r["minus_2_log_likelihood_up_to_constants"])
    x = np.asarray(winner["coordinates"])
    labels = ["mass_B_primary_msun", "mass_A_companion_msun", "semimajor_axis_au",
              "eccentricity", "argument_periastron_deg", "inclination_deg",
              "ascending_node_deg", "mean_longitude_at_jd_2455197_5_deg"]
    vals = [*x[:4], math.degrees(x[4]), math.degrees(x[5]),
            math.degrees(x[6]), math.degrees(x[7])]
    bound_hits = [{"coordinate": i, "bound": list(bounds[i]), "value": float(x[i])}
                  for i in range(len(bounds))
                  if min(abs(x[i]-bounds[i][0]), abs(x[i]-bounds[i][1])) < 1e-4*max(1, abs(bounds[i][0]), abs(bounds[i][1]))]

    # Re-evaluate the winning vector through ORVARA's reporting path, then
    # split Gaia proper-motion residuals into primary and companion terms.
    theta_best = to_theta(x)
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
        "method": "SciPy L-BFGS-B deterministic multi-start",
        "objective": "negative two times pinned ORVARA calcL; no orbital priors; RV zero points profiled and parallax/barycentric proper motions marginalized by ORVARA",
        "parameterization": "M_B, M_A, a, e, omega, inclination, ascending node, mean longitude at JD 2455197.5, plus log10 RV jitter per configured jitter group",
        "bounds": {str(i): list(v) for i, v in enumerate(bounds)},
        "best_parameters": dict(zip(labels, map(float, vals))),
        "best_rv_jitters_m_s": list(map(float, 10**x[8:])),
        "best_orvara_theta": winner["orvara_theta"],
        "best_minus_2_log_likelihood_up_to_constants": winner["minus_2_log_likelihood_up_to_constants"],
        "best_fit_likelihood_components": likelihood_components,
        "best_fit_gaia_component_comparison": gaia_comparison,
        "bound_hits": bound_hits, "boundary_solution_warning": bool(bound_hits),
        "function_evaluations_total": calls, "starts": results,
        "interpretation": "Bounded likelihood optimum, not posterior median or published joint solution. Boundary hits, differing local optima, and the explicit bounds must be considered before interpreting it scientifically.",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "deterministic-likelihood-optimization.json").write_text(
        json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, default=Path("build/orvara_61cyg"))
    p.add_argument("--starts", type=int, default=12)
    a = p.parse_args()
    print(json.dumps(optimize(a.config, a.output_dir, a.starts), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
