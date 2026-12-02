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
    from orvara.main import get_gaia_catalog_companion, initialize_data
    from tools.joint_gaia_likelihood import orvara_runtime_joint_likelihood
    from astropy.io import fits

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

    # Resolve and validate every scientific input before the first objective call.
    root = Path(__file__).resolve().parents[1]
    gaia_audit_path = root / "data" / "61-cygni-gaia-dr3-astrometric-covariance.json"
    if not gaia_audit_path.is_file():
        raise FileNotFoundError(f"Required Gaia covariance audit is missing: {gaia_audit_path}")
    gaia_audit = json.loads(gaia_audit_path.read_text(encoding="utf-8"))
    expected_ids = {"A": 1872046609345556480, "B": 1872046574983497216}
    for component, expected_id in expected_ids.items():
        actual_id = int(gaia_audit["sources"][component]["source_id"])
        if actual_id != expected_id:
            raise ValueError(f"Gaia source identity mismatch for component {component}: {actual_id}")
    hgca_path = Path(config.get("data_paths", "HGCAFile"))
    rv_path = Path(config.get("data_paths", "RVFile"))
    astrometry_path = Path(config.get("data_paths", "AstrometryFile"))
    for required_path in (hgca_path, rv_path, astrometry_path):
        if not required_path.is_file():
            raise FileNotFoundError(f"Required ORVARA input is missing: {required_path}")
    with fits.open(hgca_path, memmap=False) as hdus:
        if len(hdus) < 2 or hdus[1].data is None or "hip_id" not in hdus[1].data.names:
            raise ValueError("HGCA FITS does not contain the expected binary table and hip_id column")
        selected = hdus[1].data[hdus[1].data["hip_id"] == 104217]
        if len(selected) != 1:
            raise ValueError(f"Expected exactly one HIP 104217 HGCA row, found {len(selected)}")
        hgca_row = {name: selected[0][name] for name in hdus[1].data.names}
    relative_astrometry_data = np.loadtxt(astrometry_path, comments="#", ndmin=2)
    if relative_astrometry_data.shape[1] < 6:
        raise ValueError("Relative-astrometry input must include rho/PA correlation")
    epoch_years = np.where(
        relative_astrometry_data[:, 0] > 3000,
        2000.0 + (relative_astrometry_data[:, 0] - 2451544.5) / 365.25,
        relative_astrometry_data[:, 0],
    )
    if int(np.count_nonzero(np.abs(epoch_years - 2016.0) <= 1e-5)) != 1:
        raise ValueError("Relative-astrometry input must contain exactly one J2016.0 Gaia duplicate")
    relative_rv_data = None
    relrv_setting = config.get("data_paths", "relRVFile", fallback="None")
    if relrv_setting and relrv_setting.lower() != "none":
        relative_rv_path = Path(relrv_setting)
        if not relative_rv_path.is_file():
            raise FileNotFoundError(f"Configured relative-RV input is missing: {relative_rv_path}")
        relative_rv_data = np.loadtxt(relative_rv_path, comments="#", ndmin=2)
    jit_per_inst = config.getboolean("mcmc_settings", "jit_per_inst", fallback=False)
    njitters = data.nInst if jit_per_inst else 1
    minjit = max(config.getfloat("priors_settings", "minjitter", fallback=1e-5), 1e-10)
    maxjit = config.getfloat("priors_settings", "maxjitter", fallback=50.0)
    logjit_bounds = (math.log10(minjit), math.log10(maxjit))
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

    def evaluate_joint_likelihood(x, jitters, include_residual_diagnostics=False):
        theta = to_theta(x, jitters)
        model = orbit.Model(data)
        params = orbit.Params(theta, 0, 1, data.nInst, njitters)
        try:
            orbit.calc_EA_RPP(data, params, model)
            orbit.calc_RV(data, params, model)
            if data.n_rel_RV:
                orbit.calc_relRV(data, params, model, 0)
            orbit.calc_offsets(data, params, model, 0)
            orbit.calc_PMs_no_epoch_astrometry(data, model)
            return orvara_runtime_joint_likelihood(
                data=data, model=model, params=params, hgca_row=hgca_row,
                gaia_audit=gaia_audit,
                relative_astrometry_data=relative_astrometry_data,
                rv_data=rv, relative_rv_data=relative_rv_data,
                standardized_cross_source=np.zeros((5, 5)),
                include_residual_diagnostics=include_residual_diagnostics,
                companion_pm_covariance_scale=companion_error_scale,
            )
        finally:
            params.free()
            model.free()

    evaluations = 0
    def objective(x):
        nonlocal evaluations
        evaluations += 1
        if not np.all(np.isfinite(x)) or not (0 <= x[3] < 1):
            return 1e100
        jitters = profile_rv_jitters(x)
        result = evaluate_joint_likelihood(x, jitters)
        return float(result["minus_2_log_likelihood_up_to_constants"])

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

    best_joint = evaluate_joint_likelihood(x, jitters, include_residual_diagnostics=True)
    # The adapter's RV objective is the authoritative normalized contribution.
    # Per-instrument residual chi-square is independently reconstructed using
    # the same profiled jitters and zero-point convention for interpretability.
    model = orbit.Model(data)
    params = orbit.Params(theta_best, 0, 1, data.nInst, njitters)
    try:
        orbit.calc_EA_RPP(data, params, model)
        orbit.calc_RV(data, params, model)
        model_rv = np.asarray(model.return_RVs(), dtype=float)
    finally:
        params.free()
        model.free()
    residual = observed - model_rv
    rv_instruments = {}
    for i, mask in enumerate(masks):
        if not np.any(mask):
            continue
        jitter = float(jitters[0] if njitters == 1 else jitters[i])
        variance = sigma[mask]**2 + jitter**2
        weights = 1.0 / variance
        offset = float(np.sum(weights * residual[mask]) / np.sum(weights))
        chi2 = float(np.sum(weights * (residual[mask] - offset)**2))
        minus2_contribution = float(
            chi2 + math.log(float(np.sum(weights))) + np.sum(np.log(variance))
        )
        rv_instruments[str(i)] = {
            "n": int(mask.sum()),
            "profiled_zero_point_m_s": offset,
            "profiled_jitter_m_s": jitter,
            "chi_square_after_zero_point_marginalization": chi2,
            "minus2_log_likelihood_up_to_constants": minus2_contribution,
            "degrees_of_freedom": max(int(mask.sum()) - 1, 0),
        }
    astrometric_blocks = best_joint["astrometric_block_diagnostics_at_shared_mle"]
    likelihood_components = {
        "joint_astrometric_minus2_log_likelihood_up_to_constants": float(
            best_joint["astrometric_minus_2_log_likelihood_up_to_constants"]),
        "rv_minus2_log_likelihood_up_to_constants": float(
            best_joint["rv_minus_2_log_likelihood_up_to_constants"]),
        "astrometric_block_diagnostics_at_shared_nuisance_mle": {
            key: {
                "chi_square": float(value["chi_square_at_shared_nuisance_mle"]),
                "logdet_covariance": float(value["logdet_covariance"]),
                "n_observations": int(value["n_observations"]),
            } for key, value in astrometric_blocks.items()
        },
        "rv_instrument_diagnostics_after_profiled_zero_points_and_jitters": {
            key: {
                "chi_square": float(value["chi_square_after_zero_point_marginalization"]),
                "minus2_log_likelihood_up_to_constants": float(value["minus2_log_likelihood_up_to_constants"]),
                "profiled_zero_point_m_s": float(value["profiled_zero_point_m_s"]),
                "profiled_jitter_m_s": float(value["profiled_jitter_m_s"]),
                "n": int(value["n"]),
            } for key, value in rv_instruments.items()
        },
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
            "note": "The joint Gaia likelihood uses the retrieved formal Gaia DR3 within-source covariance at scale 1.0 by default. The published Table 5 companion-A PM inflation of 1.37 is evaluated as a separate covariance scenario by scaling both A PM standard deviations and their covariances with the other astrometric parameters; the separate 1.37 run reoptimizes the orbit."
        },
        "method": "SciPy L-BFGS-B deterministic multi-start; three-point finite differences",
        "objective": "negative two times the tested joint Gaia runtime adapter; K=0 cross-source baseline; no orbital priors; RV zero points and jitters profiled, shared parallax and barycentric proper motions marginalized jointly across Gaia, Hipparcos, HGCA, and independent relative astrometry",
        "parameterization": "M_B, M_A, a, e, omega, inclination, ascending node, mean longitude at JD 2455197.5",
        "bounds": {str(i): list(v) for i, v in enumerate(bounds)},
        "best_parameters": dict(zip(labels, map(float, vals))),
        "best_rv_jitters_m_s": list(map(float, jitters)),
        "best_orvara_theta": theta_best.tolist(),
        "best_minus_2_log_likelihood_up_to_constants": winner["minus_2_log_likelihood_up_to_constants"],
        "best_fit_likelihood_components": likelihood_components,
        "best_fit_astrometric_block_observation_counts": best_joint["block_observation_counts"],
        "best_fit_joint_nuisance_mle": np.asarray(best_joint["nuisance_mle"], dtype=float).tolist(),
        "best_fit_gaia_per_observable_diagnostics": best_joint["gaia_per_observable_diagnostics"],
        "best_fit_relative_astrometry_residual_diagnostics": best_joint["relative_astrometry_residual_diagnostics"],
        "best_fit_gaia_position_row_index": int(best_joint["gaia_position_row_index"]),
        "excluded_relative_astrometry_row_index": int(best_joint["excluded_relative_astrometry_row_index"]),
        "rv_instruments": rv_instruments,
        "gaia_cross_source_covariance": "K=0; independent source blocks assumed, not measured",
        "fit_inputs": {
            "config": str(config_path),
            "hgca_fits": str(hgca_path),
            "relative_astrometry": str(astrometry_path),
            "rv": str(rv_path),
            "gaia_covariance_audit": str(gaia_audit_path),
            "relative_rv": str(relrv_setting),
        },
        "bound_hits": bound_hits,
        "boundary_solution_warning": bool(bound_hits),
        "function_evaluations_total": evaluations,
        "starts": results,
        "interpretation": "Bounded joint-likelihood optimum, not posterior median or published joint solution. Local-optimum agreement, boundary hits, explicit bounds, the K=0 cross-source covariance assumption, and known input limitations must be considered before interpreting it scientifically.",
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
