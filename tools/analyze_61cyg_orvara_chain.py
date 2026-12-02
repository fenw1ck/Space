"""Summarize a completed 61 Cygni B-primary orvara chain and predictive checks."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
CHAIN_DIR = ROOT / "build/orvara_61cyg/output"
OUT = CHAIN_DIR / "posterior-comparison.json"
REF_JD = 2455197.5
GAIA_J2016_JD = 2457389.0  # Julian epoch J2016.0 (2016-01-01 12:00 TT)
PARALLAX_PRIOR_MAS = 286.0054
AU_PER_YEAR_TO_M_S = 149597870700.0 / (365.25 * 86400.0)
BURNIN_RAW_STEPS = 2000
THIN = 10

PUBLISHED = {
    "mass_B_msun": (0.6289, 0.0094, 0.0092),
    "mass_A_msun": (0.6771, 0.0052, 0.0051),
    "semimajor_axis_au": (86.76, 0.16, 0.15),
    "eccentricity": (0.4424, 0.0056, 0.0057),
    "inclination_deg": (52.99, 0.12, 0.12),
    "ascending_node_deg": (355.73, 0.30, 0.30),
    "argument_periastron_deg": (150.61, 0.68, 0.67),
    "period_years": (707.1, 4.5, 4.4),
    "periastron_jd": (2596496.0, 1255.0, 1233.0),
    "mean_longitude_deg": (313.66, 0.33, 0.33),
}


def decimal_jyear_to_jd(epoch):
    """Convert a Julian epoch (e.g. J2016.0) to JD."""
    return 2451545.0 + (np.asarray(epoch, dtype=float) - 2000.0) * 365.25


def wrap180(angle):
    return (np.asarray(angle) + 180.0) % 360.0 - 180.0


def circular_summary_deg(values, reference):
    delta = wrap180(values - reference)
    q = np.quantile(delta, [0.16, 0.50, 0.84]) + reference
    return [float(x % 360.0) for x in q]


def quantile_summary(values):
    q16, q50, q84 = np.quantile(np.asarray(values), [0.16, 0.50, 0.84])
    return {"median": float(q50), "minus_1sigma": float(q50-q16), "plus_1sigma": float(q84-q50)}


def kepler_eccentric_anomaly(mean_anomaly, eccentricity):
    M = np.asarray(mean_anomaly) % (2.0 * np.pi)
    e = np.asarray(eccentricity)
    E = M.copy()
    for _ in range(20):
        E -= (E - e*np.sin(E) - M) / (1.0 - e*np.cos(E))
    return E


def relative_position(params, jd, parallax_mas):
    """Return companion A relative to primary B separation (arcsec) and PA (deg)."""
    mpri, msec, a, esino, ecoso, inc, asc, lam = params
    ecc = esino*esino + ecoso*ecoso
    omega = np.arctan2(esino, ecoso) % (2.0*np.pi)
    period = np.sqrt(a**3 / (mpri + msec))
    M0 = lam - omega
    M = M0 + 2.0*np.pi*(np.asarray(jd)-REF_JD)/(period*365.25)
    E = kepler_eccentric_anomaly(M, ecc)
    X = np.cos(E) - ecc
    Y = np.sqrt(1.0-ecc*ecc)*np.sin(E)
    co, so = np.cos(omega), np.sin(omega)
    cO, sO = np.cos(asc), np.sin(asc)
    ci = np.cos(inc)
    A = co*cO - so*sO*ci
    B = co*sO + so*cO*ci
    F = -so*cO - co*sO*ci
    G = -so*sO + co*cO*ci
    east = a*(B*X + G*Y)
    north = a*(A*X + F*Y)
    sep = np.hypot(east, north) * np.asarray(parallax_mas)/1000.0
    pa_A_from_B = np.degrees(np.arctan2(east, north)) % 360.0
    # CDS Table 2 reports B relative to A; invert the model vector.
    pa_B_from_A = (pa_A_from_B + 180.0) % 360.0
    return sep, pa_B_from_A


def split_rhat(chain):
    """Split-Rhat across cold-chain walkers; diagnostic, not a proof of convergence."""
    nwalkers, nsteps = chain.shape
    half = nsteps // 2
    if half < 20:
        return None
    split = np.concatenate([chain[:, :half], chain[:, -half:]], axis=0)
    n = split.shape[1]
    within = np.mean(np.var(split, axis=1, ddof=1))
    between = n * np.var(np.mean(split, axis=1), ddof=1)
    if within <= 0:
        return None
    var_hat = (n-1)/n*within + between/n
    return float(np.sqrt(var_hat/within))


def normalize_chain(values, nwalkers_hint=None):
    arr = np.asarray(values, dtype=float)
    if arr.ndim == 3:
        # orvara saves only the cold chain in its FITS table; tolerate an
        # explicit temperature axis if a future release includes one.
        arr = arr[0]
    if arr.ndim == 1:
        if nwalkers_hint and arr.size % nwalkers_hint == 0:
            arr = arr.reshape(nwalkers_hint, -1)
        else:
            arr = arr.reshape(1, -1)
    if arr.ndim != 2:
        raise ValueError(f"Unsupported chain array shape: {arr.shape}")
    return arr


def predict_radial_velocity_component(params, jd, component):
    """Orbital RV only, in m/s; component is 'A' or 'B'."""
    mpri, msec, a, esino, ecoso, inc, asc, lam = params
    ecc = esino*esino + ecoso*ecoso
    omega = np.arctan2(esino, ecoso)
    period = np.sqrt(a**3 / (mpri+msec))
    M = lam - omega + 2.0*np.pi*(np.asarray(jd)-REF_JD)/(period*365.25)
    E = kepler_eccentric_anomaly(M, ecc)
    cos_nu = (np.cos(E)-ecc)/(1.0-ecc*np.cos(E))
    sin_nu = np.sqrt(1.0-ecc*ecc)*np.sin(E)/(1.0-ecc*np.cos(E))
    nu = np.arctan2(sin_nu, cos_nu)
    factor = np.cos(nu+omega) + ecc*np.cos(omega)
    # orvara's primary-B amplitude uses m_companion/(M_total).
    # A's barycentric velocity is opposite and mass-weighted.
    a_component = a * (msec/(mpri+msec) if component == "B" else mpri/(mpri+msec))
    # a_component is in AU and period is in Julian years. Convert AU/year
    # to m/s (not AU/day); the previous factor was too large by 365.25.
    K = (2.0*np.pi*a_component*np.sin(inc) /
         (period*np.sqrt(1.0-ecc*ecc))) * AU_PER_YEAR_TO_M_S
    return K*factor if component == "B" else -K*factor


def main(chain_path: Path | None = None):
    if chain_path is None:
        matches = sorted(CHAIN_DIR.glob("61CygniB_chain*.fits"))
        if not matches:
            matches = sorted(CHAIN_DIR.glob("*_chain*.fits"))
        if not matches:
            raise FileNotFoundError(f"No orvara chain FITS in {CHAIN_DIR}")
        chain_path = matches[-1]

    with fits.open(chain_path, memmap=False) as hdus:
        table = next((hdu.data for hdu in hdus if hdu.data is not None and
                      getattr(hdu.data, "names", None) and "mpri" in hdu.data.names), None)
        if table is None:
            raise ValueError("No posterior table with mpri column in chain FITS")
        names = list(table.names)
        raw = {name: normalize_chain(table[name]) for name in names
               if name in {"mpri", "msec0", "sau0", "esino0", "ecoso0", "inc0", "asc0", "lam0", "lnp", "plx_ML"}}
    required = {"mpri", "msec0", "sau0", "esino0", "ecoso0", "inc0", "asc0", "lam0"}
    if not required.issubset(raw):
        raise ValueError(f"Chain missing {sorted(required - set(raw))}")
    shapes = {v.shape for v in raw.values()}
    if len(shapes) != 1:
        raise ValueError(f"Posterior columns have inconsistent shapes: {shapes}")

    burnin_saved = BURNIN_RAW_STEPS // THIN
    arrays = {}
    for name, arr in raw.items():
        if arr.shape[1] <= burnin_saved + 10:
            raise ValueError(f"Chain too short after burn-in: {name} {arr.shape}")
        arrays[name] = arr[:, burnin_saved:]
    nwalkers, nsteps = arrays["mpri"].shape
    sample_count = nwalkers*nsteps

    med = {name: float(np.median(arr)) for name, arr in arrays.items() if name != "lnp"}
    med_params = tuple(med[k] for k in ("mpri","msec0","sau0","esino0","ecoso0","inc0","asc0","lam0"))
    samples = {k: v.reshape(-1) for k, v in arrays.items() if k != "lnp"}
    mpri, msec, a = samples["mpri"], samples["msec0"], samples["sau0"]
    esino, ecoso = samples["esino0"], samples["ecoso0"]
    inc, asc, lam = samples["inc0"], samples["asc0"], samples["lam0"]
    ecc = esino**2 + ecoso**2
    omega = np.arctan2(esino, ecoso) % (2*np.pi)
    period = np.sqrt(a**3/(mpri+msec))
    mean_longitude = lam % (2*np.pi)
    M0 = (lam-omega) % (2*np.pi)
    tp_base = REF_JD - M0/(2*np.pi)*period*365.25
    tp = tp_base + np.round((PUBLISHED["periastron_jd"][0]-tp_base)/(period*365.25))*period*365.25

    derived = {
        "mass_B_msun": mpri,
        "mass_A_msun": msec,
        "semimajor_axis_au": a,
        "eccentricity": ecc,
        "inclination_deg": np.degrees(inc),
        "ascending_node_deg": np.degrees(asc) % 360.0,
        "argument_periastron_deg": np.degrees(omega),
        "period_years": period,
        "periastron_jd": tp,
        "mean_longitude_deg": np.degrees(mean_longitude) % 360.0,
    }
    posterior = {}
    for key, vals in derived.items():
        if key in ("ascending_node_deg", "argument_periastron_deg", "mean_longitude_deg"):
            q = circular_summary_deg(vals, PUBLISHED[key][0])
            posterior[key] = {"q16": q[0], "median": q[1], "q84": q[2]}
        else:
            posterior[key] = quantile_summary(vals)

    # Independently recompute the published Table 6 orbit at J2016.0 as a
    # geometry/convention check before comparing the posterior predictions.
    pub_e = PUBLISHED["eccentricity"][0]
    pub_omega = math.radians(PUBLISHED["argument_periastron_deg"][0])
    published_params = (
        PUBLISHED["mass_B_msun"][0],
        PUBLISHED["mass_A_msun"][0],
        PUBLISHED["semimajor_axis_au"][0],
        math.sqrt(pub_e)*math.sin(pub_omega),
        math.sqrt(pub_e)*math.cos(pub_omega),
        math.radians(PUBLISHED["inclination_deg"][0]),
        math.radians(PUBLISHED["ascending_node_deg"][0]),
        math.radians(PUBLISHED["mean_longitude_deg"][0]),
    )
    pub_sep_2016, pub_pa_2016 = relative_position(
        published_params, GAIA_J2016_JD, 286.006
    )

    # Posterior predictive relative position at J2016.0.
    take = np.linspace(0, sample_count-1, min(5000, sample_count), dtype=int)
    p_samples = [samples[k][take] for k in ("mpri","msec0","sau0","esino0","ecoso0","inc0","asc0","lam0")]
    parallax_samples_mas = (
        samples["plx_ML"][take] * 1000.0
        if "plx_ML" in samples
        else np.full(len(take), PARALLAX_PRIOR_MAS)
    )
    parallax_median_mas = float(np.median(parallax_samples_mas))
    pred_sep, pred_pa = relative_position(p_samples, GAIA_J2016_JD, parallax_samples_mas)
    pos_summary = {
        "separation_arcsec": quantile_summary(pred_sep),
        "position_angle_A_relative_to_B_deg": {
            "q16": circular_summary_deg(pred_pa, 152.5697)[0],
            "median": circular_summary_deg(pred_pa, 152.5697)[1],
            "q84": circular_summary_deg(pred_pa, 152.5697)[2],
        },
        "published_2025_model_recomputed_from_table6": {
            "separation_arcsec": float(pub_sep_2016),
            "position_angle_deg": float(pub_pa_2016),
            "reference_values_from_existing_review": {
                "separation_arcsec": 31.59378,
                "position_angle_deg": 152.5697,
            },
        },
    }

    # Posterior-median orbit against the complete published relative-astrometry table.
    rel = json.loads((ROOT/"data/61-cygni-relative-astrometry.json").read_text())["rows"]
    epochs = decimal_jyear_to_jd([r["epoch_decimal_year"] for r in rel])
    obs_sep = np.array([r["separation_arcsec"] for r in rel])
    obs_pa = np.array([r["position_angle_deg_east_of_north"] for r in rel])
    sig_sep = np.array([r["separation_error_arcsec"] for r in rel])
    sig_pa = np.array([r["position_angle_error_deg"] for r in rel])
    fit_sep, fit_pa = relative_position(med_params, epochs, parallax_median_mas)
    r_sep = (obs_sep-fit_sep)*1000.0
    r_pa = wrap180(obs_pa-fit_pa)
    chi2 = np.sum((r_sep/(sig_sep*1000.0))**2 + (r_pa/sig_pa)**2)
    rel_check = {
        "rows": len(rel),
        "median_absolute_separation_residual_mas": float(np.median(np.abs(r_sep))),
        "rms_separation_residual_mas": float(np.sqrt(np.mean(r_sep**2))),
        "median_absolute_position_angle_residual_deg": float(np.median(np.abs(r_pa))),
        "rms_position_angle_residual_deg": float(np.sqrt(np.mean(r_pa**2))),
        "chi_square_per_two_coordinates": float(chi2/(2*len(rel))),
        "assumption": "Independent separation/PA errors with zero rho-PA correlation, as explicitly recorded in the input manifest.",
    }

    # Held-out A RV check: fit a separate constant zero point for each A instrument.
    rv = json.loads((ROOT/"data/61-cygni-rv-full.json").read_text())["rows_by_component"]["61 Cyg A"]
    rv_jd = np.array([r["jd"] for r in rv])
    rv_obs = np.array([r["rv_m_s_as_published"] for r in rv])
    rv_err = np.array([r["rv_error_m_s"] for r in rv])
    rv_inst = np.array([r["instrument"] for r in rv])
    rv_pred = predict_radial_velocity_component(med_params, rv_jd, "A")
    a_rv_summary = {}
    for instrument in sorted(set(rv_inst)):
        mask = rv_inst == instrument
        weights = 1.0/rv_err[mask]**2
        offset = float(np.sum(weights*(rv_obs[mask]-rv_pred[mask]))/np.sum(weights))
        residual = rv_obs[mask]-(rv_pred[mask]+offset)
        a_rv_summary[instrument] = {
            "n": int(mask.sum()),
            "fitted_constant_offset_m_s": offset,
            "rms_residual_m_s": float(np.sqrt(np.mean(residual**2))),
            "median_absolute_residual_m_s": float(np.median(np.abs(residual))),
        }

    # Quantitative cold-chain convergence diagnostics across walkers.
    convergence = {}
    for name in ("mpri","msec0","sau0","esino0","ecoso0","inc0","asc0","lam0"):
        convergence[name] = {"split_rhat": split_rhat(arrays[name])}
    try:
        import emcee
        chain3d = np.stack([arrays[name].T for name in ("mpri","msec0","sau0","esino0","ecoso0","inc0","asc0","lam0")], axis=-1)
        tau = emcee.autocorr.integrated_time(chain3d, tol=0, quiet=True)
        for i, name in enumerate(("mpri","msec0","sau0","esino0","ecoso0","inc0","asc0","lam0")):
            convergence[name]["integrated_autocorrelation_time_steps"] = float(tau[i])
            convergence[name]["approx_effective_samples"] = float(sample_count/tau[i])
    except Exception as exc:
        convergence["autocorrelation_note"] = f"Integrated autocorrelation estimate unavailable: {type(exc).__name__}: {exc}"

    rhat_values = [v["split_rhat"] for v in convergence.values()
                   if isinstance(v, dict) and v.get("split_rhat") is not None]
    converged = bool(rhat_values) and max(rhat_values) < 1.01
    report = {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-orvara-posterior-comparison",
        "chain_file": chain_path.name,
        "chain_sha256": __import__("hashlib").sha256(chain_path.read_bytes()).hexdigest(),
        "source_provenance": {
            "fit_source_sha": os.environ.get("FIT_SOURCE_SHA"),
            "analysis_source_sha": os.environ.get("ANALYSIS_SOURCE_SHA"),
        },
        "chain_shape_walkers_by_thinned_steps": [nwalkers, nsteps+burnin_saved],
        "burnin_raw_steps": BURNIN_RAW_STEPS,
        "thin": THIN,
        "retained_samples": sample_count,
        "posterior_parameters": posterior,
        "published_2025_table6_marginals": {
            key: {"median": v[0], "minus_1sigma": v[1], "plus_1sigma": v[2]}
            for key, v in PUBLISHED.items()
        },
        "posterior_parallax_mas_median": parallax_median_mas,
        "j2016_relative_position_posterior_predictive": pos_summary,
        "relative_astrometry_residual_check": rel_check,
        "held_out_61_cyg_A_rv_predictive_check": {
            "rows": len(rv),
            "per_instrument": a_rv_summary,
            "note": "A RVs were not included in the fit likelihood; each A instrument has a separately fitted constant offset for this predictive check. Stellar activity remains in the residuals."
        },
        "convergence": {
            "split_rhat_by_parameter": convergence,
            "max_split_rhat": max(rhat_values) if rhat_values else None,
            "split_rhat_below_1_01": converged,
            "assessment": "Rhat is an additional cold-chain diagnostic. Do not claim convergence from successful sampling alone; inspect trace plots and ESS as well."
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    main(path)
