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

The adapter imports the SBDB object identity and available osculating orbital elements. It preserves JPL's SPK-ID, designation, orbit epoch, reported units, and 1-sigma element uncertainties. Missing uncertainties remain explicitly marked as not reported. Re-running the same import is idempotent; a changed record with the same stable ID is rejected for manual review.

This adapter is intentionally limited to small bodies in SBDB. It is not the planetary ephemeris importer. Planetary and spacecraft positions will use JPL Horizons through a separate adapter, with coordinate center, reference plane, time scale, epoch, and vector units explicitly configured.

Upstream API documentation:
- JPL SBDB API: https://ssd-api.jpl.nasa.gov/doc/sbdb.html
- JPL SBDB Query API: https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html
- JPL Horizons API: https://ssd-api.jpl.nasa.gov/doc/horizons.html
