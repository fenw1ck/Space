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

The canonical bundle validator also performs semantic checks on Cartesian state vectors, beyond JSON Schema shape and reference integrity. A state vector must contain exactly one each of position X/Y/Z and velocity X/Y/Z for an object, reference frame, and epoch. Components require both a frame and epoch; TDB epochs must be finite Julian Dates.

For JPL Horizons geometric vectors, validation additionally checks the documented ICRF/TDB frame, AU and AU/day units, and the source URI and retrieval timestamp. Duplicate components, incomplete vectors, frame mismatches, and unit mismatches stop the import before the catalog is written.

These checks validate internal consistency and traceability; they do not independently verify the accuracy of a JPL ephemeris or replace scientific review. Changed values under an existing measurement ID remain merge conflicts and require review rather than silent replacement.
