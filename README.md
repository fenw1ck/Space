# Space — Project Notes

## Live Solar System explorer

The repository now includes a [browser-based Solar System trajectory explorer](https://fenw1ck.github.io/Space/). It reads the compact `data/trajectory-playback.json` projection generated from the full JPL Horizons source bundles.

The explorer has three explicitly named reference-frame modes:

- **Barycentric:** Sun and planets relative to the Solar System barycenter, using 147 monthly epochs across twelve years (December 2026–December 2038). This long baseline makes the Sun's barycentric motion visible without exaggerating it.
- **Heliocentric:** planets relative to the Sun, derived from simultaneous monthly barycentric states over the same twelve-year interval. The Sun is the translating origin in this frame; its motion relative to the barycenter is shown in barycentric mode.
- **Planet-centered:** the Moon, Phobos/Deimos, Galilean moons, and selected Saturnian, Uranian, Neptunian, and Plutonian moons relative to their parent planets.

Playback supports play/pause, stepping, date selection, a timeline, playback speed, and camera magnification. Magnification changes the camera zoom only; it does not alter the relative distances in the model. The renderer uses an oblique 2D projection of the 3D ICRF coordinates and keeps the full X/Y/Z state available in the object inspector. Marker sizes are symbolic, not physical.

The browser downloads a compact trajectory file rather than parsing the full multi-megabyte scientific bundles. Build it with:

```bash
python tools/build-web-trajectories.py
```

The builder uses the twelve-year monthly barycentric series for the broad SSB view, the same twelve-year barycentric states for monthly heliocentric planet trajectories, and prefers hourly parent-relative states for moon systems where available. It preserves the source bundles unchanged. `.github/workflows/browser-data.yml` rebuilds and commits the compact file whenever either source catalog or the builder changes.

The browser data file is approximately 590 KB. The long-baseline Horizons import has 147 monthly epochs and 11 JPL source records; the compact playback file links 60 source records across its three trajectory layers. The sampled maximum Sun-to-SSB distance is about 0.00775 AU in this interval. The browser interpolates between source epochs with cubic-Hermite position/velocity interpolation. It refuses extrapolation. Exact source epochs and interpolated display samples are distinguished in the inspector. Interpolated positions are not additional Horizons measurements.

## Project purpose

Build an evidence-led, interactive learning environment in which learners can explore the known universe and understand **why scientists think it works the way it does**.

This is not a science-fiction universe simulator, a speculative alien-life forum, or a collection of attractive but ungrounded space images. Its purpose is to connect scientific models to observations, measurements, physical laws, assumptions, uncertainties, and the history of how explanations have changed.

The guiding question for each subject:

> What do we observe, how do we measure it, what model explains it, what assumptions does that model use, and what evidence could challenge or refine it?

## Website structure

The proposed site has five main learning tabs.

### 1. Interactive universe

A navigable, layered map of astronomical objects and structures. Learners should move between scales, from Earth and the Moon through the Solar System, nearby stars, the Milky Way, and larger observable-universe structures.

Core interactions:

- Zoom and pan between explicitly identified scales.
- Select an object to open a factual panel: name, object type, distance, size, motion, relevant observations, and source links.
- Toggle independently sourced data and imagery layers.
- Compare an apparent view with a scale-aware or coordinate-based representation.
- Follow the trajectory of a real imaging or survey spacecraft where suitable orbit and ephemeris data are available.
- Inspect a spacecraft path over a selectable time interval, with the reference frame stated.
- Move between the map and explanatory material without losing the selected object or current scale.

Astronomical distances span too many orders of magnitude for one literal, screen-sized scale to show the Solar System and observable universe usefully at once. A zoom transition may change scale or projection, but must not imply that a schematic layout is a literal photograph or a uniform-scale rendering.

### 2. Historical and superseded models

Explain how people have described the heavens, what observations those models addressed, and why later evidence led to revision.

Initial topics:

- Geocentric models, including the Ptolemaic system.
- Heliocentric models and the historical transition to them.
- The development of modern astronomy through telescopic observation, mechanics, spectroscopy, relativity, and cosmology.
- Flat-Earth claims, treated accurately as claims that conflict with extensive measurements—not presented as an equivalent scientific model competing with modern astronomy.

For each historical model, explain its context, explanatory successes, limitations, and the observations or conceptual developments that displaced it. Avoid caricaturing earlier thinkers: a model can be historically sophisticated and useful within its context while still being superseded.

Use precise labels. Ptolemaic geocentrism was a historical mathematical model; contemporary flat-Earth advocacy is not a viable scientific theory supported by modern evidence. Do not imply that these have the same historical or scientific status.

### 3. Evidence and assumptions in the current model

This tab is the project's epistemic core. It should make the chain from observation to interpretation visible.

For each major claim, show:

1. **Claim:** what the current scientific model says.
2. **Observation:** what was measured or observed.
3. **Method:** how the measurement was made, including instrument and technique where known.
4. **Inference:** how the observation supports the claim.
5. **Assumptions and model dependencies:** what must be assumed to interpret the data.
6. **Uncertainty:** measurement error, model uncertainty, limitations, and open questions.
7. **Alternatives and tests:** serious competing explanations, if any, and what observations distinguish them.
8. **Sources:** traceable primary research, data, and expert institutional explanations.

Distinguish direct observation from model-dependent inference. A distance may be inferred from parallax, standard candles, redshift within a cosmological model, or another method; these are not interchangeable measurements. State the method and its limitations rather than presenting every distance as exact.

Include the difference between a well-tested physical principle, a parameter estimated from data, a simplifying assumption, an active research question, and a speculative proposal.

### 4. Origins and evolution of the universe

Introduce the evidence and models used to understand the early universe and its subsequent evolution.

Potential topics:

- Expansion of the universe and the observational history behind it.
- The cosmic microwave background.
- Primordial nucleosynthesis and the abundance of light elements.
- Structure formation and the growth of galaxies.
- Dark matter and dark energy: what observations motivate these concepts, what the standard cosmological model uses them to explain, and what remains unknown.
- The limits of what current observations can establish about the earliest moments and any proposed account of what preceded the hot Big Bang phase.

Avoid describing the Big Bang as an explosion from a central point into pre-existing empty space. In the standard cosmological account, expansion is a change in the scale of space; no observed central point of the universe is established by the model.

### 5. Black holes and other space phenomena

A modular collection of evidence-led explanations, including:

- Black holes, event horizons, accretion disks, and gravitational effects.
- Neutron stars, pulsars, and supernovae.
- Gravitational waves.
- Nebulae, star formation, and stellar evolution.
- Galaxies, galaxy interactions, and active galactic nuclei.
- Exoplanets and planetary system formation.
- Other phenomena as reliable observations and suitable sources become available.

For each topic, distinguish what has been directly detected, what is inferred from its effects, what is predicted by theory, and what remains uncertain.

## Scientific accuracy and source standards

Source quality is a core product requirement, not a final editorial check.

### Source hierarchy

Prefer sources in roughly this order, while evaluating each source for the particular claim:

1. **Primary scientific literature:** peer-reviewed research papers reporting observations, methods, analysis, and results.
2. **Systematic reviews and specialist textbooks:** useful for consensus, established methods, and context. Identify the publication date because scientific understanding can change.
3. **Authoritative mission and research institutions:** NASA, JPL, ESA, major observatories, national laboratories, space agencies, and university research groups. Prefer pages that identify underlying data, methods, instruments, or publications.
4. **Curated scientific data archives:** documented datasets and catalogs with provenance, units, coordinate systems, calibration information, and versioning.
5. **Science communication by relevant specialists:** useful for explanation, but trace important claims back to underlying research where possible.

JSTOR and other scholarly indexes can help locate academic work, but inclusion in a database alone does not make an item authoritative. Check whether a work is peer-reviewed research, a review, a historical source, an editorial, or an opinion piece. A scholarly article in history may be an excellent source for the history of astronomy but not the best source for a current astrophysical measurement.

### Evaluate expertise by relevance

Assess expertise in relation to the claim being made. Astrophysicists, astronomers, cosmologists, planetary scientists, heliophysicists, and relevant instrumentation or orbital-dynamics specialists are appropriate expert sources for their respective domains. A credential in an unrelated profession—dentistry, for example—does not establish expertise in astrophysics.

Do not use profession as a substitute for evaluating evidence. A person with an unrelated credential may accurately quote a source, but their credential should not be treated as specialist authority. Likewise, a famous scientist's opinion outside their field should not outweigh relevant research. Prefer evidence, methods, and relevant field expertise over status or confidence.

### Evidence versus opinion and speculation

- Do not present unsupported opinion, social-media claims, podcasts, or general conversation as scientific evidence.
- Do not give fringe claims equal space merely to create an appearance of balance.
- Do not present extraterrestrial civilizations as established facts. Whether life exists elsewhere remains an open question; claims about specific aliens, visits, or civilizations require verifiable evidence and are outside the core scope unless a credible scientific result makes them relevant.
- Clearly label hypotheses, speculative proposals, unresolved questions, and fictional examples.
- When a claim has no reliable evidence, say so plainly. Do not fill gaps with invented explanations.
- Do not treat scientific uncertainty as evidence that all explanations are equally likely.
- Preserve disagreement among qualified specialists when a real, documented scientific debate exists. Explain what the disagreement concerns and what evidence could resolve it.

### Provenance for every displayed scientific fact

Every substantive data item should be traceable. Store, where applicable:

- Source title and author or responsible institution.
- DOI, stable URL, dataset identifier, or catalog identifier.
- Publication or release date and access date.
- Instrument, mission, survey, or observing program.
- Measurement method and relevant assumptions.
- Units, uncertainty, coordinate frame, and epoch.
- Data version and license or reuse conditions.

Avoid unsourced numbers in labels, tooltips, animations, and narration. A citation should lead to the actual source or dataset, not merely to a generic institution homepage.

## Spatial data: distance and relationship framework

The universe is too large and its measurements too varied to build responsibly from a hand-drawn list of coordinates. The project needs a structured astronomical data model—effectively a triangulation and measurement table, supported by a graph of objects and relationships.

### Object registry

Each object should have a stable internal identifier and, where available, recognized catalog identifiers. Suggested fields:

- object_id
- canonical_name and alternate_names
- object_type
- parent_or_host_id, when meaningful
- catalog_identifiers
- right_ascension and declination
- coordinate_reference_frame and coordinate_epoch
- distance_estimate, distance_uncertainty, and distance_method
- physical_size and uncertainty
- velocity and reference frame
- proper_motion, where relevant
- observation_epoch
- source_ids, data_version, and notes_on_limitations

Do not force every object into a parent-child hierarchy. A galaxy, star cluster, gravitationally bound system, and line-of-sight association have different kinds of relationships.

### Measurement and distance table

Keep measurements separate from the object record so multiple estimates can coexist and be compared.

Suggested measurement fields:

- measurement_id
- subject_object_id
- reference_object_id or reference frame, if applicable
- quantity (distance, angular separation, parallax, redshift, velocity, etc.)
- value and unit
- uncertainty_lower and uncertainty_upper, or a documented uncertainty model
- method
- measurement_epoch and coordinate_frame
- assumptions
- source_id and quality_or_status

Distance methods may include radar ranging, spacecraft tracking, trigonometric parallax, main-sequence fitting, standard candles, redshift-based estimates, and other specialist techniques. Their applicable ranges, assumptions, and uncertainties differ. The software must preserve those distinctions.

“Triangulation” should not be used as a blanket label for all astronomical distance determination. Geometric triangulation and parallax are important methods, but many cosmic distances rely on other calibrated techniques and model-dependent inference. The data model should record the actual method.

### Relationships and coordinate frames

Represent relationships explicitly: orbiting, gravitationally bound to, member of, located within, observed by, or measured relative to. Record the frame and epoch for positions and motions. A coordinate without a frame and epoch can be misleading.

The interactive map should use established astronomical coordinate systems and vetted ephemerides rather than independently inventing trajectories. For Solar System bodies and spacecraft, use authoritative ephemeris and mission navigation sources where available. For spacecraft paths, distinguish a planned trajectory from reconstructed or observed trajectory data.

## Motion demonstrations and explanatory videos

The project should include carefully prepared, reproducible demonstrations. These may be pre-rendered videos or interactive animations driven by vetted data.

One proposed interaction is a planetary-motion demonstration with a control labeled **“The Sun moves too…”**. It should reveal that the Sun is not a fixed universal center.

The explanation must be physically precise:

- Planets and the Sun move around the Solar System barycenter, which can lie inside or outside the Sun depending on the positions of the planets.
- The Solar System travels through the Milky Way; the Sun and planets share this galactic motion.
- The Milky Way moves relative to other galaxies and the Local Group's broader environment.
- On cosmological scales, expansion is not adequately represented as the universe moving away from a central point. The standard model does not identify a spatial center of the universe.

The demonstration should name its reference frame, time span, data source, and any visual scaling or speed-up. It should not imply that the planets leave the Sun behind or that an animation is a literal view from outside the universe. Show the same motion in more than one reference frame when that helps expose the difference.

Every animation should be reproducible from documented inputs. If an animation is schematic, label it as schematic. Do not randomize orbital paths, object positions, star fields, or physical properties for visual effect.

## Imaging and visual layers

Imagery should be real, attributable, and used in context.

- Use images from documented scientific missions, observatories, and archives.
- Preserve attribution, licensing, instrument, wavelength or bandpass, observation date, and source identifiers.
- Explain that many astronomical images are composites, processed data, false-color renderings, or mappings of non-visible wavelengths into visible colors.
- Make the image layer clickable so learners can inspect the original observation, processing notes, instrument, and related objects.
- Where possible, offer multiple wavelengths or instruments for the same region.
- Do not create fictional nebulae, planets, galaxies, star fields, or randomized “deep space” backdrops and present them as observations.
- Do not imply that an artistic illustration is a photograph. If a scientific concept requires an illustration, label it clearly as an explanatory diagram and distinguish it from observational imagery.
- A map marker, icon, or UI diagram may be generated for interface purposes, but it must not masquerade as astronomical imaging.

## Build artifacts and runtime presentation

**Astronomical models are build artifacts, not runtime computations.** Rebuild them only when their source data, construction method, or model definition changes. Save and reuse the resulting artifacts. User interactions manipulate the presentation of those artifacts, not the underlying astronomical models.

This is a project-wide architectural rule. It applies to every derived astronomical model and visualization dataset, including trajectories, ephemerides, coordinate transformations that are part of a model build, spatial catalogs, and other precomputed scientific structures.

### Build-time responsibilities

- Ingest and validate versioned source data using documented, reproducible tools.
- Construct derived models and datasets from explicit model definitions, parameters, coordinate frames, epochs, units, and documented algorithms.
- Record provenance and enough build metadata to identify the source-data versions, construction method/software version, model definition, and build configuration used.
- Save the resulting artifacts in a durable, versioned form that the website and other project components can reuse.
- Rebuild an artifact when, and only when, a relevant input changes: its source data, its construction method or implementation, or its model definition/configuration. A change to an unrelated dataset or to the user interface must not invalidate it.
- Make builds deterministic where practical, and validate generated artifacts before publishing them.

### Runtime responsibilities

- Load and reuse the saved artifacts; do not repeat their scientific construction in the browser.
- Let users change playback speed, pause or step through time, select dates within the supported interval, zoom, pan, rotate the camera, change presentation projections, toggle layers, and inspect objects without rebuilding the underlying model.
- Allow presentation-only calculations, such as sampling or interpolating between states already contained in a trajectory artifact, provided they do not alter the artifact, introduce unsupported extrapolation, or present interpolated display values as new observations.
- Keep presentation state separate from scientific model data. A user's camera, playback, or display preferences must never modify the saved astronomical model.
- If a requested date or view is outside the artifact's supported coverage, report the limitation or request/build the required data through the build pipeline. Do not silently extrapolate or generate a new scientific model at runtime.

### Invalidation and rebuild rule

Treat each artifact as the output of a dependency chain. Rebuild only the artifacts whose declared inputs or definitions have changed, plus downstream artifacts that depend on them. A change to presentation controls, styling, layout, or other UI code is not a reason to rebuild scientific artifacts. A change to source measurements, a model's assumptions or parameters, its construction algorithm, or its supported coverage is a reason to rebuild the affected artifacts and validate them before deployment.

The browser should therefore behave as a consumer of prepared scientific artifacts, not as an astronomical model-building environment. This keeps scientific work reproducible, avoids repeated computation for every visitor, and ensures that users interact with the same validated model rather than independently generated versions.

## Technical direction

The first implementation can be built with HTML and Python. They serve different roles:

- **HTML** structures the website and its accessible content.
- **CSS** handles layout, responsive behavior, and visual hierarchy.
- **JavaScript** is likely necessary for browser-side interaction: zooming, panning, layer toggles, selection, and animation controls.
- **Python** can support data ingestion, validation, transformations, scientific calculations, pre-rendered animation generation, and a backend API if needed.

A practical initial architecture:

1. **Website shell and navigation:** accessible tabs or routes for the five learning areas.
2. **Interactive visualization client:** a browser renderer that supports coordinate-aware views, scale transitions, clickable layers, and object selection.
3. **Scientific data layer:** normalized object, measurement, relationship, image, and source records.
4. **Data ingestion and validation tools:** Python scripts that import documented public datasets, normalize units, validate identifiers, and retain provenance.
5. **Animation and media pipeline:** reproducible generation of demonstrations from versioned data and documented parameters.
6. **Content and citation layer:** structured explanations linked to sources and the data used in each visualization.
7. **Testing and review:** scientific review, data validation, accessibility checks, and visual checks at each supported scale.

Do not select a rendering library or database solely for novelty. Choose based on data volume, coordinate requirements, browser performance, accessibility, maintainability, and licensing. Start with a small, accurate slice of the universe before attempting a comprehensive map.

## Suggested development sequence

### Phase 1 — Scientific and data foundations

- Define the source policy and evidence labels.
- Establish object, measurement, relationship, image, and source schemas.
- Choose initial coordinate frames and supported distance methods.
- Select a small, well-documented set of Solar System objects and nearby astronomical objects.
- Build automated checks for units, missing provenance, invalid coordinates, and uncertainty handling.

### Phase 2 — First interactive Solar System

- Implement the site shell and interactive-universe tab.
- Add the Sun, planets, Moon, and selected spacecraft or missions with reliable data.
- Support zoom, pan, object selection, and a small number of genuine image layers.
- Clearly label schematic scale changes and the date or epoch of dynamic data.

### Phase 3 — Motion and reference frames

- Add a reproducible planet-motion demonstration.
- Add the “The Sun moves too…” interaction with explicit reference-frame explanations.
- Add one real spacecraft trajectory using authoritative mission data.
- Test that displayed motion, dates, units, and reference frames agree with source data.

### Phase 4 — Evidence and history

- Build the historical-model and evidence-and-assumptions tabs.
- Link each major explanation to observations and primary or authoritative sources.
- Add confidence, uncertainty, and evidence-status labels consistently.

### Phase 5 — Cosmology and phenomena

- Add the origins-of-the-universe material.
- Add black holes and other astrophysical phenomena.
- Expand the map to stars, galaxies, and larger structures only as data and visualization methods are ready.

### Phase 6 — Quality and expansion

- Add more missions, surveys, wavelengths, and object catalogs.
- Review content with specialists in the relevant subfields.
- Improve accessibility, mobile interaction, performance, and educational pathways.
- Version datasets and document changes to scientific explanations.

## Non-negotiable project principles

1. **Accuracy over spectacle.** Never invent astronomical data or imagery.
2. **Evidence before assertion.** Important claims must connect to observations, methods, and sources.
3. **Domain-relevant expertise.** Evaluate authority by demonstrated expertise in the relevant field and by the quality of the evidence.
4. **Uncertainty is data.** Preserve uncertainty, assumptions, and method limitations instead of hiding them.
5. **No false balance.** Unsupported claims do not receive equal status with well-supported science.
6. **Reference frames matter.** Positions and motions must state their coordinate frame and epoch.
7. **Scale must be honest.** Schematic views and scale transitions must be disclosed.
8. **Images need provenance.** Every scientific image must be attributable and correctly described.
9. **Reproducibility.** Animations and derived data should be regenerable from documented sources and parameters.
10. **Teach how we know.** Learners should understand not only what the current model says, but why it is accepted and where its limits remain.
11. **Build models once, reuse artifacts.** Astronomical models are constructed and validated in the build pipeline; runtime interactions change their presentation, not the underlying models. Rebuild only when relevant source data, construction methods, or model definitions change.

## Initial definition of success

A first release is successful when a learner can:

- Navigate an accurate, clearly labeled Solar System view.
- Select an object and inspect its measurements, uncertainty, and sources.
- Open a real image layer and identify the mission, instrument, and observation context.
- Follow at least one real spacecraft trajectory with its reference frame and time interval stated.
- Compare a historical model with the observations that led to its replacement.
- Trace a major claim in the current model from evidence through method to inference.
- Understand that the Sun moves, that reference frames change how motion is described, and that the universe's expansion does not establish a central point.
- Distinguish established findings from active research questions and unsupported speculation.

The project should expand only when the scientific data, provenance, and explanatory material are strong enough to support the next level of detail.


## Initial astronomical data model

The first renderer-independent data model is in [`model/`](model/README.md). It separates object identity, measurements, relationships, scientific sources, and reference frames. This keeps multiple measurements and their methods, uncertainties, epochs, and provenance intact rather than collapsing them into a single unqualified value.

The schemas are an initial foundation, not a populated or scientifically validated catalog. The Solar System example is structural only; numerical measurements and production source records will be added after the source and validation workflow is established.


## Python ingestion and validation

The Python package in `src/space_model/` provides JSON Schema validation, cross-record integrity checks, conflict-safe bundle merging, and a first live source adapter for the NASA/JPL Small-Body Database. It also checks Cartesian state-vector completeness, duplicate components, finite TDB epochs, and JPL Horizons frame/unit/provenance consistency before imported bundles can be written.

Install and validate:

```bash
python -m pip install -e ".[dev]"
pytest
space-data validate model/examples/solar-system-structure.json
```

Import a small body and its available osculating orbital elements:

```bash
space-data fetch-sbdb Eros --into data/catalog.json
```

The SBDB adapter preserves JPL identifiers, element names, units, orbit epoch, source URL, retrieval time, and reported uncertainties. It does not infer missing values. See [Data tools](tools/README.md) and the [JPL SBDB API documentation](https://ssd-api.jpl.nasa.gov/doc/sbdb.html).

Automated tests run on pushes and pull requests through [GitHub Actions](.github/workflows/python-tests.yml).


### Time-dependent Solar System dynamics

The JPL Horizons adapter stores the original geometric Cartesian state vectors for the Sun, planets, and a starter set of major moons relative to the Solar System barycenter (SSB). The common source frame is ICRF, the time scale is TDB, and the units are AU and AU/day. Each query URL, target identifier, epoch, retrieval time, and source record is retained.

The system then derives two additional, explicitly separate trajectory layers by subtracting parent and child barycentric states at identical TDB epochs:

- **Sun relative to SSB:** retained directly from Horizons. This is the Sun's motion around the Solar System barycenter.
- **Planets relative to Sun:** heliocentric positions and velocities, calculated as planet barycentric state minus Sun barycentric state.
- **Moons relative to parent planet:** planet-centred positions and velocities, calculated as moon barycentric state minus parent-planet barycentric state.

No interpolation is performed. A batch is rejected if a parent or child is missing any required state component at the exact same epoch. The raw barycentric measurements are never overwritten by derived measurements. Derived records retain the two input measurement IDs, the subtraction equation, software/model version, units, frame origin, and sources.

For playback at times between imported epochs, `src/space_model/trajectory.py` provides bounded cubic-Hermite interpolation using both position and velocity. It returns exact source states at recorded epochs, interpolates only inside the sampled interval, and refuses extrapolation. Interpolated values are explicitly marked as display samples; they are not written back as new Horizons measurements. The short-period moon systems use the separate hourly dataset so interpolation does not try to reconstruct rapid orbits from daily samples.

Run a one-week daily batch:

```bash
space-data fetch-system-dynamics --start 2026-12-01 --stop 2026-12-08 --step "1 d"
```

The initial target set includes the Sun, eight planets, Pluto, Earth's Moon, Phobos and Deimos, the four Galilean moons, seven major Saturnian moons, five major Uranian moons, Triton, and Charon. This is a starter dynamical sample, not a complete satellite catalog. `fetch-solar-system` remains available for the original 11-body barycentric-only import.

A successful import validates the entire combined catalog before writing. The first live batch is committed in `data/catalog.json`. It contains 32 objects (including the SSB), 31 JPL source snapshots, eight daily epochs, 1,488 barycentric state-component measurements, and 1,440 derived parent-relative measurements. The initial batch was inspected for Sun/SSB, Earth/Sun, Moon/Earth, and Io/Jupiter positions. See [Data tools](tools/README.md) for individual-target imports and the SBDB adapter.

Daily samples do not resolve short-period moon orbits. A separate hourly dataset, `data/moon-dynamics-hourly.json`, samples the Earth, Mars, Jupiter, and Saturn systems for three days, with the Sun and parent planets queried at matching epochs. This provides higher temporal resolution for the Moon, Phobos, Deimos, the Galilean moons, and major Saturnian moons. The workflow `.github/workflows/moon-dynamics-import.yml` imports, inspects, and commits this additional dataset.


## Constellations and cultural sky patterns

Add a dedicated **Constellations** tab. Constellations belong in the model as named cultural/observational groupings, not as physical forces or gravitational relationships. They are a useful example of how human naming systems are layered onto astronomical observations.

### Dedicated Constellations tab

The initial view should be a hemispheric celestial-sphere view centered on an explicitly stated observer location and epoch. It should show stars as points and selected constellation or asterism patterns as connecting lines. On hover, highlight the relevant stars and lines; on selection, open an explanation panel containing:

- The name, pronunciation, and alternate names where documented.
- The cultural and historical origin of the name and pattern, with the tradition identified rather than implying one universal origin.
- The official IAU constellation identity and boundary, where applicable.
- The stars included in the displayed pattern, with catalog identifiers and source provenance.
- Interesting astronomical facts about the stars and the region.
- A clear explanation of apparent angular grouping versus actual three-dimensional distance and physical association.

Do not present the familiar line drawings as universal. Constellation figures and names differ among cultures; the IAU's 88 constellations are a modern standardized system of sky regions with defined boundaries, not the only human way of interpreting the sky. The UI should identify which tradition or convention a pattern represents.

The first implementation should distinguish official constellations from asterisms and star clusters. Asterisms are recognizable patterns that may be parts of one constellation or span several. A star cluster is a physical astronomical system, not merely a visual pattern.

### How this connects to Interactive Universe

Selecting a constellation or asterism in the Interactive Universe should open two linked views:

1. **Earth-sky view:** the apparent pattern projected onto the celestial sphere from Earth, with its angular positions and connecting lines.
2. **Three-dimensional view:** the same selected stars placed at their measured distances, with uncertainty and source/method information where available.

The transition must make clear that the sky pattern is a projection from a particular viewpoint. Stars that appear close together on the sky can be at very different distances and may have no physical association. Conversely, some visually compact groupings are real physical clusters. Do not generalize one case to all constellations.

### Constellations as cultural relationships in the data model

Represent each named constellation or asterism as its own entity with a stable ID and type (constellation or asterism). Link stars to that specific named entity using a relationship whose domain is explicitly cultural or apparent_sky_pattern, not physical. Store the pattern/tradition, source, and membership context on the relationship. Do not use a generic relationship such as simply “is a constellation.”

Keep separate records for:
- The named cultural pattern and its tradition.
- The standardized IAU constellation region and boundary, when applicable.
- The stars included in a particular traditional figure or asterism.
- The physical astronomical relationships among those stars, if any.
- The observer-dependent sky projection and its epoch.

Sky positions should be derived from sourced astrometric data and transformed into the selected observer's sky frame. The line drawing is a documented cultural or educational convention, not an observed physical connection between stars.

### Pleiades as a teaching example

The Pleiades (M45) must be represented accurately as an open star cluster, not as one of the 88 IAU constellations. It lies within Taurus and is also a culturally significant named sky pattern in many traditions. Its cluster membership is a physical association; its appearance as a compact grouping is also a sky-projection phenomenon. Use it to contrast a real physical cluster with the unrelated or widely separated stars that make up many familiar constellation figures. A separate constellation example such as Orion can demonstrate how stars that appear near one another in the sky can occupy very different distances in three-dimensional space.

### Development-plan addition

Add a dedicated Constellations tab after the initial Solar System and reference-frame foundations. Start with a small, sourced set of IAU constellations and culturally documented asterisms; implement the hemispheric sky view, hover/click highlighting, and linked 3D depth comparison before expanding coverage. Include the Pleiades as a cluster-versus-constellation teaching case. Every pattern needs named sources for its cultural history, membership convention, boundary data (if applicable), and stellar astrometry.

## Stellar catalog ingestion

The stellar ingestion pipeline is configured to generate a separate, reproducible Gaia DR3 snapshot at `data/stellar-catalog.json`. Its initial target set contains ten named nearby stars: Proxima Centauri, Barnard's Star, Wolf 359, Lalande 21185, Ross 128, Epsilon Eridani, Tau Ceti, 61 Cygni A/B, and Teegarden's Star.

The ingestion adapter resolves names through SIMBAD cross-identifications and retrieves the exact Gaia DR3 source IDs from the ESA archive. SIMBAD is used for identity resolution only; numerical astrometry comes from Gaia. The importer fails closed on missing or ambiguous cross-identifications rather than selecting a nearest source by guesswork.

Each object retains a SIMBAD OID and Gaia DR3 designation. Astrometric measurements preserve ICRS right ascension, declination, parallax, proper-motion components, J2016.0 TCB epoch, formal uncertainties, and the Gaia correlation coefficients. Optional radial velocities are included only when present. The Gaia parallax zero point is documented and not silently corrected; distances are not calculated by simple parallax inversion.

Build or refresh the stellar snapshot with `space-data fetch-gaia-stars --into data/stellar-catalog.json`, then validate it with `space-data validate data/stellar-catalog.json`. The `stellar-catalog.yml` workflow is configured to perform this import and commit only the validated artifact. It does not rebuild Solar System trajectory data.

Gaia DR3 source IDs are release-specific. The project object identity is based on the SIMBAD OID, while each Gaia release's measurements remain separately versioned and traceable.
