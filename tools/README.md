# Data tools

Install the project and development dependencies from the repository root:

```bash
python -m pip install -e ".[dev]"
```

Validate a bundle:

```bash
space-data validate model/examples/solar-system-structure.json
```

Merge another canonical JSON bundle without overwriting existing records:

```bash
space-data merge-json incoming.json --into data/catalog.json
```

The merge command validates the complete merged bundle before writing it. A record with an existing ID and different content is rejected rather than silently overwritten.

The validator checks JSON Schema constraints, duplicate IDs, and references between objects, measurements, relationships, sources, and reference frames. It does not determine whether a scientific claim is true; that requires source review.


Fetch one named asteroid or comet from the NASA/JPL Small-Body Database (SBDB):

```bash
space-data fetch-sbdb Eros --into data/catalog.json
```

The adapter imports the SBDB object identity and available osculating orbital elements. It preserves JPL's SPK-ID, designation, orbit epoch, reported units, and 1-sigma element uncertainties. Missing uncertainties remain explicitly marked as not reported. Each retrieval is retained as a distinct source snapshot. Re-importing identical numerical records adds provenance without duplicating measurements; if a value changes under the same object, epoch, and component ID, the merge stops and requires review.

This adapter is intentionally limited to small bodies in SBDB. It is not the planetary ephemeris importer. Planetary and spacecraft positions will use JPL Horizons through a separate adapter, with coordinate center, reference plane, time scale, epoch, and vector units explicitly configured.

Upstream API documentation:
- JPL SBDB API: https://ssd-api.jpl.nasa.gov/doc/sbdb.html
- JPL SBDB Query API: https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html
- JPL Horizons API: https://ssd-api.jpl.nasa.gov/doc/horizons.html


The bundle merger treats provenance as additive for object, measurement, relationship, and reference-frame records. It never silently replaces a scientific value. Source snapshots receive retrieval-specific IDs so later catalog or ephemeris revisions remain traceable.

## Time-dependent Solar System trajectories

Import the complete starter Solar System hierarchy (Sun, planets, Pluto, and 20 major moons) as barycentric JPL Horizons vectors, then derive heliocentric and parent-planet-relative state vectors at matching TDB epochs:

```bash
space-data fetch-system-dynamics --start 2026-12-01 --stop 2026-12-08 --step "1 d" --into data/catalog.json
```

The raw state vectors use the Solar System barycenter (Horizons center `500@0`), ICRF axes, TDB epochs, AU and AU/day, and geometric vectors (`VEC_CORR=NONE`). Derived positions and velocities are calculated independently at each shared epoch:

```text
planet/Sun state = planet/SSB state - Sun/SSB state
moon/parent state = moon/SSB state - parent/SSB state
```

The Sun's SSB-relative state is kept as the source layer rather than being artificially fixed at the origin. Parent-relative records identify both input measurement IDs and the derivation model/version. Missing components or mismatched epochs stop the import before the catalog is written.

Daily samples are suitable for the initial planetary path and broad system context, but they do not resolve short-period moon orbits such as Phobos. Import an additional hourly sample for the faster inner moon systems:

```bash
space-data fetch-moon-dynamics --start 2026-12-01 --stop 2026-12-04 --step "1 h" --into data/moon-dynamics-hourly.json
```

This high-cadence sample includes Earth and its Moon; Mars, Phobos, and Deimos; Jupiter and the Galilean moons; and Saturn and seven major moons. Parent planets and the Sun are queried at the same hourly epochs as their moons so the subtraction is time-consistent. The broader daily catalog retains Uranus, Neptune, Pluto, and their major moons.

The repository workflows `.github/workflows/horizons-import.yml` and `.github/workflows/moon-dynamics-import.yml` perform and inspect the initial live imports, then commit the validated datasets. JPL Horizons documentation: https://ssd-api.jpl.nasa.gov/doc/horizons.html


## Scientific state-vector validation

The canonical bundle validator also performs semantic checks on Cartesian state vectors, beyond JSON Schema shape and reference integrity. A state vector must contain exactly one each of position X/Y/Z and velocity X/Y/Z for an object, reference frame, and epoch. Components require both a frame and epoch; TDB epochs must be finite Julian Dates. Gaia DR3 astrometry is also checked as a complete five-parameter group per star, with the J2016.0 TCB ICRS frame, component units, formal uncertainty units, and Gaia dataset provenance enforced.

For JPL Horizons geometric vectors, validation additionally checks the documented ICRF/TDB frame, AU and AU/day units, and the source URI and retrieval timestamp. Duplicate components, incomplete vectors, frame mismatches, and unit mismatches stop the import before the catalog is written.

These checks validate internal consistency and traceability; they do not independently verify the accuracy of a JPL ephemeris or replace scientific review. Changed values under an existing measurement ID remain merge conflicts and require review rather than silent replacement.

## Curated stellar astrometry from Gaia DR3

Import the initial named nearby-star sample into a separate, independently validated bundle:

```bash
space-data fetch-gaia-stars --into data/stellar-catalog.json
```

Override the sample when needed:

```bash
space-data fetch-gaia-stars --names "Proxima Centauri" "Barnard's Star" "Wolf 359" --into data/stellar-catalog.json
space-data validate data/stellar-catalog.json
```

The adapter uses SIMBAD only to resolve a requested name to a SIMBAD object and an explicit Gaia DR3 cross-identification. It then fetches the exact Gaia DR3 source_id. It does not guess a nearest neighbour. Missing or multiple Gaia cross-identifications, missing five-/six-parameter astrometry, unexpected reference epochs, or missing required astrometric values stop the import.

Each star retains its SIMBAD OID and Gaia DR3 designation/source_id. The Gaia source_id is release-specific; the project object ID is based on the SIMBAD OID so a later Gaia release can be added as a new set of measurements rather than silently replacing DR3.

Imported astrometry includes ICRS right ascension and declination, parallax, and the two proper-motion components at J2016.0 (TCB). Formal 1-sigma errors and Gaia's published pairwise astrometric correlation coefficients are preserved. The right-ascension error is Gaia's alpha*cos(dec) uncertainty, not an unqualified raw-alpha error. Optional Gaia radial velocity is stored only when published. RUWE, astrometric excess noise, and visibility-period count are retained as quality notes; they are not used as automatic rejection thresholds.

No distance is calculated by blindly inverting parallax. Negative or low-significance parallaxes and the Gaia parallax zero point require explicit statistical treatment before a distance estimate is added. The imported parallax remains the observed catalog quantity.

SIMBAD is a name-resolution and cross-identification service, not the numerical astrometry source. The adapter currently uses the Harvard SIMBAD TAP mirror because the primary CDS service has reported degraded availability. Gaia astrometry is fetched from the ESA Gaia Archive.

References:
- Gaia DR3 documentation: https://gea.esac.esa.int/archive/documentation/GDR3/
- Gaia DR3 gaia_source data model: https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html
- SIMBAD: https://simbad.cfa.harvard.edu/
- SIMBAD TAP mirror: https://simbad.cfa.harvard.edu/simbad/sim-tap/


## 61 Cygni A/B orbit-input acquisition and orbit reproduction

Acquire the published relative astrometry, both component RV series, and exact HGCA EDR3 source rows:

```bash
python tools/fetch-61cyg-orbit-inputs.py
```

The acquisition preserves complete VizieR columns, source row identifiers or retrieval row indices, retrieval URLs/timestamps, and exact HIP-to-Gaia identity checks. It keeps A and B RV series separate and does not apply published instrument zero points.

Validate the official HGCA EDR3 FITS distribution:

```bash
python -m pip install "astropy>=6,<8"
python tools/validate-61cyg-hgca-fits.py HGCA_vEDR3.fits
```

The corresponding workflow downloads a pinned distribution copy from the `orvara` repository, inspects the HDUs and all table columns, validates HIP 104214/104217 against Gaia DR3 source IDs 1872046609345556480/1872046574983497216, records a SHA-256 hash, and uploads the FITS plus validation report as an artifact. The official binary is not committed to the repository.

Prepare the B-primary `orvara` inputs after placing `HGCA_vEDR3.fits` in the repository root:

```bash
python tools/prepare_61cyg_orvara_inputs.py
orvara-config --check build/orvara_61cyg/61cyg_B.ini
python tools/validate_61cyg_orvara_preflight.py --config build/orvara_61cyg/61cyg_B.ini --output-dir build/orvara_61cyg
# The fit workflow additionally passes --require-likelihood-pass before sampling.
fit_orbit --output-dir build/orvara_61cyg/output build/orvara_61cyg/61cyg_B.ini
```

The prepared model uses 61 Cyg B as the primary (HIP 104217), A as the resolved Gaia companion, B's 601 RV rows as the likelihood RV series, and the 1,358 relative-astrometry rows passed through unchanged. The J2016.000 Table 2 angle (332.5743°) matches the published Table 6 prediction for A relative to B (332.5716°); the Table 2 `Star` field is a target label, not a vector origin. Table 5's 0.075 mas/yr companion-PM uncertainties already include the published 1.37 resolved-companion inflation; do not apply it a second time. A's 933 RV rows remain held out for predictive checking. The 2025 Table 6 orbit supplies walker initialization only. B's instrument zero points are marginalized independently and jitter is fit per instrument. The fit-specific HGCA copy applies the published 1.28 parallax-error inflation without modifying the original FITS.

The relative-astrometry table does not provide a rho/PA correlation; the generated input explicitly sets it to zero as a working likelihood assumption. The HGCA provides within-source RA/Dec proper-motion correlations for Gaia, Hipparcos-Gaia, and Hipparcos, but not cross-source A/B covariance or orbit/Gaia posterior covariance. The separate A/B RV series are not concatenated. `orvara`'s `relRVFile` lacks a differential instrument-zero-point parameter for these data, and the pinned upstream likelihood currently overwrites rather than accumulates its relative-RV chi-square. Do not use that input until the issue is corrected and regression-tested.

Once the chain is available, summarize it and compare posterior predictions with the published orbit:

```bash
python tools/analyze_61cyg_orvara_chain.py
```

The analysis reports posterior medians and intervals, split-Rhat and autocorrelation diagnostics, the J2016.0 predicted relative position, residuals against the complete relative-astrometry table, and held-out A RV checks. A successful sampler exit alone is not a convergence claim.

Sources:
- Giovinazzi et al. 2025, CDS J/AJ/170/52: https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52
- Brandt 2021, CDS J/ApJS/254/42: https://cdsarc.cds.unistra.fr/viz-bin/cat/J/ApJS/254/42
- `orvara` input and HGCA documentation: https://github.com/t-brandt/orvara
