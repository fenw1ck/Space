"""Prepare reproducible 61 Cygni B-primary inputs for orvara.

Following Giovinazzi et al. (2025), 61 Cyg B is the accelerating primary used
for the orbit fit. 61 Cyg A RVs are retained as a held-out predictive check,
not combined with B's independently zero-pointed RV series.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "build" / "orvara_61cyg"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def convert_position_angle_to_companion_relative_primary(pa_deg: float) -> float:
    """Return the Table 2 angle unchanged: A relative to primary B.

    The 2016.000 Table 2 measurement (theta=332.5743 deg) agrees with the
    published Table 6 orbit prediction for A relative to B (332.5716 deg).
    The paper's Figure 9 caption identifies the 61 Cyg orbit as A around B;
    ORVARA models the imaged companion relative to the primary. Although the
    paper gives a generic fainter-companion PA definition, this system-specific
    source check establishes the Table 2 direction. The Star field is a
    target label, not a vector origin.
    """
    return float(pa_deg) % 360.0


def prepare_inputs(
    data_dir: Path = DATA,
    output_dir: Path = OUT,
    hgca_path: Path = ROOT / "HGCA_vEDR3.fits",
) -> dict:
    from astropy.io import fits

    relative = json.loads((data_dir / "61-cygni-relative-astrometry.json").read_text())
    rv = json.loads((data_dir / "61-cygni-rv-full.json").read_text())
    if not hgca_path.is_file():
        raise FileNotFoundError(hgca_path)

    b_rows = rv["rows_by_component"]["61 Cyg B"]
    a_rows = rv["rows_by_component"]["61 Cyg A"]
    relative_rows = relative["rows"]
    if not b_rows or not a_rows or not relative_rows:
        raise ValueError("Required 61 Cyg A/B RV and relative-astrometry inputs must be nonempty")
    if any(row["target_label"] != "61CygniB" for row in relative_rows):
        raise ValueError("Expected Table 2 rows to belong to the 61 Cygni B target; Star is a target label, not the relative-vector origin")

    output_dir.mkdir(parents=True, exist_ok=True)
    instruments = sorted({row["instrument"] for row in b_rows})
    instrument_ids = {name: index for index, name in enumerate(instruments)}

    rv_path = output_dir / "rv_primary_B.txt"
    with rv_path.open("w", encoding="utf-8") as stream:
        stream.write("# JD_as_published RV_m_s sigma_m_s instrument_id\n")
        for row in sorted(b_rows, key=lambda item: (item["jd"], item["instrument"])):
            stream.write(
                f'{row["jd"]:.6f} {row["rv_m_s_as_published"]:.9g} '
                f'{row["rv_error_m_s"]:.9g} {instrument_ids[row["instrument"]]}\n'
            )

    ast_path = output_dir / "relative_astrometry_A_relative_to_B.txt"
    with ast_path.open("w", encoding="utf-8") as stream:
        stream.write(
            "# decimal_year rho_arcsec sigma_rho_arcsec PA_A_from_B_deg "
            "sigma_PA_deg assumed_rho_PA_correlation companion_id\n"
        )
        for row in sorted(relative_rows, key=lambda item: item["epoch_decimal_year"]):
            pa = convert_position_angle_to_companion_relative_primary(
                row["position_angle_deg_east_of_north"]
            )
            # Table 2 publishes marginal errors only. Zero is an explicit
            # working likelihood assumption, not a measured correlation.
            stream.write(
                f'{row["epoch_decimal_year"]:.6f} '
                f'{row["separation_arcsec"]:.9g} '
                f'{row["separation_error_arcsec"]:.9g} '
                f'{pa:.9g} {row["position_angle_error_deg"]:.9g} 0 0\n'
            )

    # Apply the published 1.28 parallax-error inflation to the B primary only.
    # Keep the downloaded official FITS immutable and write a fit-specific copy.
    hgca_fit_path = output_dir / "HGCA_vEDR3_61cyg_B_fit.fits"
    with fits.open(hgca_path, memmap=False) as hdus:
        table = hdus[1].data
        mask = table["hip_id"] == 104217
        if int(mask.sum()) != 1:
            raise ValueError("Expected exactly one HIP 104217 row in official HGCA FITS")
        raw_parallax_error = float(table["parallax_gaia_error"][mask][0])
        table["parallax_gaia_error"][mask] = raw_parallax_error * 1.28
        hdus.writeto(hgca_fit_path, overwrite=True)
    inflated_parallax_error = raw_parallax_error * 1.28

    start_path = output_dir / "start_61cyg_B.dat"
    # Published Table 6 values initialize walkers only; they are not priors.
    e = 0.4424
    omega = math.radians(150.61)
    start_values = [
        (1.0, 0.5),             # shared jitter, m/s, lognormal
        (0.6289, 0.12),         # primary mass B, Msun, lognormal
        (0.6771, 0.12),         # companion mass A, Msun, lognormal
        (86.76, 0.12),          # relative semimajor axis, AU, lognormal
        (math.sqrt(e) * math.sin(omega), 0.12),
        (math.sqrt(e) * math.cos(omega), 0.12),
        (math.radians(52.99), 0.10),
        (math.radians(355.73), 0.08),
        (math.radians(313.66), 0.10),
    ]
    comments = [
        "shared jitter (m/s, lognormal)",
        "primary mass B (Msun, lognormal)",
        "companion mass A (Msun, lognormal)",
        "semimajor axis (AU, lognormal)",
        "sqrt(ecc)*sin(omega)",
        "sqrt(ecc)*cos(omega)",
        "inclination (radians)",
        "longitude ascending node (radians)",
        "mean longitude at JD 2455197.5 (radians)",
    ]
    with start_path.open("w", encoding="utf-8") as stream:
        stream.write("# Published 2025 solution used only to initialize walkers.\n")
        stream.write("# Each row: mean sigma; companion is A relative to primary B.\n")
        for (mean, sigma), comment in zip(start_values, comments):
            stream.write(f"{mean:.12g} {sigma:.12g} # {comment}\n")

    # Published Table 5 priors: primary B, parallax, and resolved companion A PM.
    # The printed PM errors (0.075 mas/yr) are retained as tabulated; the table
    # note states that the 1.37 resolved-companion inflation is included.
    config_path = output_dir / "61cyg_B.ini"
    config = f"""[data_paths]
HipID = 104217
HGCAFile = {hgca_fit_path.relative_to(ROOT).as_posix()}
RVFile = {rv_path.relative_to(ROOT).as_posix()}
relRVFile = None
AstrometryFile = {ast_path.relative_to(ROOT).as_posix()}
start_file = {start_path.relative_to(ROOT).as_posix()}

[mcmc_settings]
ntemps = 10
nwalkers = 64
nplanets = 1
nstep = 20000
thin = 10
nthreads = 1
jit_per_inst = True
use_epoch_astrometry = False

[priors_settings]
mpri_sig = inf
minjitter = 1e-5
maxjitter = 50

[secondary_gaia]
companion_ID = 0
pmra = 4164.2085
pmdec = 3249.6138
epmra = 0.075
epmdec = 0.075
corr_pmra_pmdec = 0.00304856

[plotting]
target = 61CygniB
burnin = 2000
check_convergence = True
"""
    config_path.write_text(config, encoding="utf-8")

    manifest = {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-orvara-diagnostic-pilot-inputs",
        "primary": "61 Cyg B",
        "companion": "61 Cyg A",
        "hip_id": 104217,
        "gaia_source_id_primary": "1872046574983497216",
        "gaia_source_id_companion": "1872046609345556480",
        "published_orbit_initialization_only": {
            "mass_primary_b_solar": 0.6289,
            "mass_companion_a_solar": 0.6771,
            "semimajor_axis_au": 86.76,
            "period_years": 707.1,
            "eccentricity": 0.4424,
            "inclination_deg": 52.99,
            "ascending_node_deg": 355.73,
            "argument_periastron_deg": 150.61,
            "mean_longitude_deg_at_jd_2455197_5": 313.66,
        },
        "likelihood_inputs": {
            "primary_b_rv_rows": len(b_rows),
            "primary_b_rv_instruments": instrument_ids,
            "companion_a_rv_rows_held_out": len(a_rows),
            "relative_astrometry_rows": len(relative_rows),
            "relative_astrometry_orientation": "A relative to primary B; Table 2 theta is passed through unchanged. The 2016.000 source measurement agrees with the published Table 6 A-relative-to-B orbit. The Table 2 Star field is a target label, not a vector origin.",
            "relative_astrometry_correlation": "Set to zero explicitly as a working assumption; source reports only marginal rho and PA errors",
            "relative_rv_file": None,
            "relative_rv_exclusion_reason": "The published A and B RV series have independently calibrated per-component/instrument zero points. orvara relRVFile has no relative zero-point nuisance parameter; do not difference the two series without a calibrated differential zero point.",
            "rv_epoch_convention": "JD as published in CDS Table 3; not relabelled as BJD or converted to BJD_TDB",
            "instrument_offsets": "Raw B RVs; orvara marginalizes a separate zero point for each B instrument",
            "jitter": "Separate fitted jitter per primary-B instrument",
        },
        "priors": {
            "primary_mass": "log-flat default orvara prior; no Gaussian mass prior",
            "companion_mass": "log-flat default orvara prior",
            "semimajor_axis": "log-flat default orvara prior",
            "inclination": "sin(i) default orvara prior",
            "parallax": {
                "value_mas": 286.00534,
                "raw_hgca_error_mas": raw_parallax_error,
                "inflation_factor": 1.28,
                "fit_error_mas": inflated_parallax_error,
                "source": "Giovinazzi et al. 2025 Table 5",
                "note": "A fit-specific HGCA copy inflates only HIP 104217's parallax error; the downloaded official FITS remains unchanged."
            },
            "companion_a_pm": "Gaussian prior from Table 5: pmRA=4164.209 +/- 0.075 and pmDec=3249.614 +/- 0.075 mas/yr; Table 5 states these uncertainties already include the 1.37 resolved-companion inflation, so no second inflation is applied; PM correlation retained from HGCA Gaia row",
            "jitter": "log-flat per instrument, 1e-5 to 50 m/s",
            "other_orbital_parameters": "orvara defaults: uniform",
        },
        "sampler": {
            "purpose": "Short diagnostic pilot to test the likelihood and analysis pipeline; not a convergence-qualified posterior.",
            "ntemps": 10,
            "nwalkers": 64,
            "nstep": 20000,
            "thin": 10,
            "burnin_steps": 2000,
            "nthreads": 1,
            "use_epoch_astrometry": False,
            "jit_per_inst": True,
        },
        "files": {
            path.name: {"sha256": sha256(path), "bytes": path.stat().st_size}
            for path in (rv_path, ast_path, start_path, config_path, hgca_fit_path)
        },
        "official_hgca_fit_input": {
            "source_file": hgca_path.name,
            "source_sha256": sha256(hgca_path),
            "fit_copy": hgca_fit_path.name,
            "primary_hip_id": 104217,
            "parallax_error_raw_mas": raw_parallax_error,
            "parallax_error_fit_mas": inflated_parallax_error,
            "parallax_error_inflation_factor": 1.28,
        },
        "source_artifacts": {
            "relative_astrometry": sha256(data_dir / "61-cygni-relative-astrometry.json"),
            "full_component_rv": sha256(data_dir / "61-cygni-rv-full.json"),
        },
        "limitations": [
            "The HGCA FITS contains within-source RA/Dec proper-motion correlation coefficients, but no cross-source A/B covariance.",
            "The Table 2 rho/PA correlation is not published; zero is a declared fit assumption, not an observed value.",
            "The full A RV series is held out for predictive validation; it is not combined with B's independently zero-pointed series.",
            "The published JD time convention is preserved; no unsupported BJD conversion is applied.",
            "The 2025 Table 6 posterior covariance/chain is unavailable; comparison is to published marginal intervals only.",
        ],
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print(json.dumps(prepare_inputs(), indent=2))
