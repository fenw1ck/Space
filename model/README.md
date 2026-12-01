# Astronomical Data Model

Version: 0.1.0  
Status: foundational schema; not yet a populated scientific catalog.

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

The initial example records only the identities and structural relationships of the Sun, Earth, and Moon. It intentionally does not seed unsourced physical measurements. The next stage is to add sourced measurements and reference-frame definitions from authoritative catalogs and ephemerides, then validate them in Python.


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
