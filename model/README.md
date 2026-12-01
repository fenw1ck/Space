# Astronomical Data Model

Version: 0.1.0  
Status: foundational schema with an initial live JPL Horizons catalog; coverage is intentionally limited and not a complete ephemeris database.

## Purpose

This model stores astronomical entities separately from measurements, relationships, coordinate definitions, and source records. It is designed to support the Space learning environment without confusing a displayed value with the evidence and method behind that value.

The model is renderer-independent. A browser visualization, a Python analysis pipeline, and an evidence panel should all consume the same records.

## Core entities

- **Object** — an astronomical or mission entity with a stable project ID and optional external catalog identifiers.
- **Measurement** — a sourced estimate or observation of a quantity, including method, units, uncertainty, epoch, and applicable frame.
- **Relationship** — a typed, directional or symmetric connection between two objects.
- **Reference frame** — the coordinate or motion frame in which a measurement is expressed.
- **Source** — a paper, catalog, dataset, mission product, or institutional resource from which a claim or measurement is derived.

## Design rules

1. A project's `object_id` is stable and never reused, even if an object's preferred name changes.
2. External catalog identifiers are namespaced by catalog; identifiers from different catalogs must not be treated as interchangeable.
3. Measurements are append-only observations or estimates. A new result does not silently overwrite an older one.
4. A measurement must identify its quantity, unit, method, source, and applicable uncertainty status.
5. Unknown, not measured, not applicable, and withheld are distinct states. Do not encode them all as zero or an empty string.
6. Positions and motions require a reference frame. Time-dependent values require an epoch or interval.
7. Relationships are explicit records, not inferred from display hierarchy.
8. Derived values must identify their inputs, method or model, software/version where relevant, and provenance.
9. Display values are generated from canonical records; do not maintain independent hand-edited copies in the UI.
10. Schema validity does not establish scientific validity. Domain review and source evaluation remain necessary.

## Files

- `schema/object.schema.json`
- `schema/measurement.schema.json`
- `schema/relationship.schema.json`
- `schema/source.schema.json`
- `examples/solar-system-structure.json`

## Measurement approach

Do not make one universal distance field authoritative on an object. An object can have multiple distance estimates, obtained by different methods, at different epochs, with different uncertainties and assumptions. Store those as separate measurement records and let the application select or compare them transparently.

Likewise, do not label every astronomical distance as “triangulated.” Record the actual method (for example, radar ranging, trigonometric parallax, a calibrated standard candle, or a redshift-based cosmological estimate).

## Units and numeric precision

Use machine-readable numeric values and explicit units. Prefer standard unit identifiers such as `m`, `km`, `AU`, `pc`, `kpc`, `Mpc`, `deg`, `rad`, `m/s`, and `km/s`. The application should normalize values for calculations while preserving the reported value and unit from the source.

Do not imply precision beyond the source. Preserve asymmetric uncertainty when supplied. If a source reports a confidence interval or a statistical distribution rather than a simple plus/minus error, extend the uncertainty representation rather than flattening it without explanation.

## First implementation boundary

`examples/solar-system-structure.json` remains a structural example with no numerical measurements. The live catalog in `data/catalog.json` now contains JPL Horizons state vectors for the Sun, planets, Pluto, and a starter set of major moons, plus derived heliocentric and parent-planet-relative states. A separate `data/moon-dynamics-hourly.json` dataset is being populated for hourly motion in the Earth, Mars, Jupiter, and Saturn systems. These datasets are an initial sample, not a complete satellite catalog or a replacement for JPL's full ephemerides.


## First source adapter: NASA/JPL SBDB

`src/space_model/sources/jpl_sbdb.py` imports small-body identities and available osculating orbital elements from the NASA/JPL Small-Body Database API. The importer retains the JPL SPK-ID and designations, the source request URL and retrieval time, each element's reported unit and value, its orbit epoch, and any reported 1-sigma uncertainty.

The imported elements are attached to an explicit heliocentric ecliptic reference-frame record and an `orbits` relationship to the Sun. If the API response does not report an equinox, the record says `not-reported`; the importer does not silently assume one.

This adapter is limited to asteroids and comets represented in SBDB. It does not provide planetary or spacecraft state vectors. Those will be ingested separately from JPL Horizons, where the requested center, frame, time scale, and vector correction must be explicit.


## Cultural sky patterns and constellation membership

Constellations and asterisms are named cultural/observational patterns, not physical systems. Model them as their own entities (object_type: constellation or asterism) and connect stars to the specific named pattern through a relationship explicitly classified as cultural or apparent-sky-pattern membership. Never infer gravitational association from a constellation membership link.

The relationship record therefore supports an optional relationship_domain classification. Use cultural for a named tradition or pattern, apparent_sky_pattern for the observer-projected grouping, and physical for actual physical associations. Predicate values identify the specific relation (for example, appears_in_constellation or part_of_asterism); the target object identifies which named constellation or asterism, rather than a generic “constellation” category.

Keep these concepts separate:
- IAU constellation regions and their standardized boundaries.
- Culturally specific constellation figures and star-membership traditions.
- Asterisms, which may be parts of constellations or span multiple regions.
- Physical star clusters and associations.
- Observer-dependent sky projections, including epoch and coordinate frame.

The Pleiades (M45) is an open star cluster located within Taurus, not one of the 88 IAU constellations. Its cluster membership is a physical association; its named sky pattern also has cultural histories. It is therefore a useful contrast case, not an example of unrelated stars that only appear close together. For the latter concept, use a constellation pattern such as Orion and compare its apparent sky view with the stars' measured three-dimensional distances.

The dedicated Constellations tab should render a hemispheric sky view with stars as points and documented pattern lines. Hover highlights a pattern and its member stars; selection opens its name origin, tradition, membership convention, source references, and notable facts. The Interactive Universe should link that view to a three-dimensional representation, clearly distinguishing angular proximity from physical proximity.

## Time-dependent Solar System states

The source state vectors are geometric Cartesian vectors from JPL Horizons with:

- Center: Solar System barycenter (Horizons `500@0`).
- Axes: ICRF.
- Time scale: TDB.
- Position and velocity units: AU and AU/day.
- Vector correction: `VEC_CORR=NONE` (no light-time or stellar-aberration correction).

The raw barycentric series is retained for every imported body. The Sun's motion relative to the SSB is therefore visible and is not suppressed by choosing a heliocentric origin for the entire model.

For planets and moons, parent-relative states are derived at each exact shared epoch:

```text
r_planet/Sun = r_planet/SSB - r_Sun/SSB
v_planet/Sun = v_planet/SSB - v_Sun/SSB

r_moon/planet = r_moon/SSB - r_planet/SSB
v_moon/planet = v_moon/SSB - v_planet/SSB
```

Each derived measurement records both input measurement IDs, its formula, method, model version, units, epoch, reference frame, and source IDs. The importer does not interpolate during derivation. It rejects missing parent components or mismatched epochs and validates the entire merged bundle before writing.

The daily catalog provides the broad planetary trajectory. Daily samples do not resolve rapid moon motion, so the separate hourly dataset samples the Earth, Mars, Jupiter, and Saturn systems at one-hour intervals over a three-day window. The parent planets and Sun are queried at those same epochs.

For display between sampled epochs, `src/space_model/trajectory.py` implements cubic-Hermite interpolation from position and velocity at adjacent epochs. It returns exact source states at sampled epochs, refuses extrapolation, and labels interpolated results as display-only values. It does not create or overwrite scientific source measurements.

The corresponding commands are documented in [Data tools](../tools/README.md). The source API settings are documented by [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html).

## Stellar astrometry: Gaia DR3

The initial stellar adapter in `src/space_model/sources/gaia_dr3.py` resolves named objects through SIMBAD cross-identifications, then retrieves exact Gaia DR3 source IDs from the ESA archive. SIMBAD is identity provenance only; the astrometric measurements come from Gaia. Ambiguous or missing cross-identifications are rejected rather than replaced by a nearest-neighbour guess.

Gaia DR3 positions, parallax, and proper motion are stored at reference epoch J2016.0 (TCB) in ICRS. The right-ascension parameter is the local tangent-plane component alpha*cos(dec); its formal error is therefore stored in milliarcseconds with its definition made explicit. Parallax and proper-motion errors retain their native units. Gaia's ten pairwise astrometric correlation coefficients are preserved across the five astrometric measurements.

The measurement uncertainty object therefore supports an optional `unit` independent of the measurement's value unit, and an optional `correlations` map of dimensionless coefficients in [-1, 1]. This is necessary for measurements such as right ascension in degrees with a formal alpha*cos(dec) error in milliarcseconds, and for preserving the joint covariance information of a Gaia astrometric solution.

The published Gaia DR3 parallax zero point is documented but not automatically corrected. A distance is not produced by blindly calculating 1/parallax; a later distance inference must explicitly model parallax uncertainty, zero-point treatment, and any prior assumptions. Optional radial velocity is included only when Gaia DR3 publishes it.

The Gaia validator requires a complete five-parameter astrometric group for each star, the documented ICRS/J2016.0/TCB frame, component-specific units, formal uncertainty units, and traceable Gaia dataset provenance. These checks establish structural consistency, not independent scientific validation of the Gaia solution.
