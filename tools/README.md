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
