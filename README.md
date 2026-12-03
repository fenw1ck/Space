# Space

An evidence-led, interactive model of the known universe for anyone curious about the current state of space science. Every view is built from real measurements, says how sure we are, and links to the evidence. The site is meant to make abstract ideas concrete: how parallax measures distance, how the color of light reveals what a star is and how big it is, and where telescopes like Hubble and James Webb are and what they can see.

Live site: https://fenw1ck.github.io/Space/

Scientific models are built and validated outside the browser as versioned data files. The browser reuses those files and changes only how they are shown.

## Roadmap

Areas are listed in build order: each one relies on the ones before it. Each step should ship something a visitor can see. The same list appears on the website under **Development roadmap**.

1. **Solar System motion** (live, being refined)
   - Plain-language captions on every view, with technical details (frames, time scales, units) folded away.
   - Make the inner planets visible at the default zoom; draw faint full orbits behind each sampled path.
   - Choose a richer default for the planet-centered view and add a scale or light-travel-time cue.
   - Nearby-stars view: deduplicate repeated source links, separate overlapping labels, mark the Sun ("You are here"), and explain or extend the epoch slider.
   - Presentation only; no scientific data rebuild.
2. **Confidence scale** (shared by every area)
   - One badge style and a short explainer for the five levels below, reused by every later area.
3. **How we know** (next)
   - Parallax made concrete: an interactive demo from "blink each eye at your thumb" to Earth's orbit as the baseline, reusing the nearby-star data.
   - Reading light: color gives temperature, spectral lines give composition, brightness plus distance gives size. Interactive, linked to real spectra.
   - Every distance and star size elsewhere on the site links back here.
4. **Hubble and James Webb**
   - Orbits from JPL Horizons: Hubble in low Earth orbit, Webb around the Sun–Earth L2 point.
   - The zone each can record: wavelength range, how far back in time that reaches, and field of view on the sky.
   - Real images only, each with mission, instrument, filter or bandpass, observation date, processing, credit, license, and source link.
5. **Constellations and the star map**
   - Constellations as seen from Earth for a given observer and date, with sourced membership and line conventions.
   - A linked 3D depth view built from Gaia astrometry showing which groupings are physical (the Pleiades) and which only line up from here (Orion).
   - Label IAU regions, cultural patterns, asterisms, and physical clusters for what they are.
   - Expand the star sample through the existing Gaia pipeline, adding small reviewed batches.
6. **Archived ideas**
   - Flat Earth, an Earth-centered universe, the steady-state universe, and others: the observations that tested each idea, what they showed, and checks a visitor can make.
   - Explain historical models fairly in their own time; label ideas contradicted by evidence as Ruled out, never as an equal alternative.
7. **Missions**
   - Trajectories for missions such as Voyager, New Horizons, and Cassini, marked as planned, reconstructed, or observed.
   - Real images and the discoveries each mission made, with confidence labels.
8. **Origins and evolution, then phenomena**
   - Expansion, the cosmic microwave background, the first elements, structure formation, dark matter, dark energy; the Big Bang as expansion everywhere, not an explosion from a point.
   - Black holes, neutron stars, pulsars, supernovae, gravitational waves, nebulae, stellar life cycles, galaxies, and exoplanets, built topic by topic, separating direct detections, inferences, predictions, and open questions.
9. **Larger scales**
   - Clusters, the Milky Way, and larger structures in deliberate stages, with every change of scale or projection disclosed.

Quality review runs throughout rather than as a final phase: specialist review of claims, data ingestion and artifact checks, accessibility, mobile behavior, and performance.

## Confidence scale

Every claim on the site carries one of these labels.

| Label | Meaning | Example |
| --- | --- | --- |
| Known | Measured directly and repeatedly | The distance to the Moon |
| Confident | Strongly supported by several independent lines of indirect evidence | The age of the universe |
| Ruled out | Tested and contradicted by evidence | A flat Earth |
| Open, but knowable | Not yet answered; future observations could settle it | The nature of dark matter |
| Unknowable in principle | Beyond what any observation can reach | What lies outside the observable universe |

## Project rules

- **Accuracy over spectacle:** never invent astronomical measurements, trajectories, or observational imagery.
- **Evidence before assertion:** important claims must connect to observations, methods, and traceable sources.
- **Relevant expertise:** evaluate sources by demonstrated expertise in the domain of the claim and by the quality of their evidence.
- **Uncertainty is data:** preserve measurement errors, model uncertainty, assumptions, and method limitations.
- **No false balance:** unsupported claims do not receive equal status with well-supported science.
- **Reference frames matter:** every position and motion must identify its coordinate frame and epoch.
- **Scale must be honest:** disclose schematic views, projection changes, and symbolic marker sizes.
- **Provenance is required:** retain source identifiers, version, units, uncertainty, method, epoch, and license/attribution where applicable.
- **Build once, reuse artifacts:** build and validate scientific models outside the browser. Rebuild only when relevant source data, construction methods, model definitions, or supported coverage change. Playback, zoom, pan, camera movement, and layer toggles must not rebuild the scientific model.
- **No unsupported extrapolation:** runtime interpolation may operate only within validated artifact coverage and must not be presented as a new observation.
- **Precision proportional to purpose:** pursue a correction only when it would change something a visitor can see or a claim the site makes. Research-grade refinements below display resolution are out of scope.
- **Ship visible steps:** each chunk of work advances a roadmap step above and ends by updating this README with what changed, what was validated, and known limitations.

## What is built

- **Data model and tooling:** JSON schemas for objects, measurements, relationships, sources, and reference frames; the `space-data` CLI with validation, conflict-safe merging, and consistency checks; adapters for JPL Horizons, the JPL Small-Body Database, SIMBAD, and Gaia DR3.
- **Solar System data:** geometric state vectors from JPL Horizons (ICRF axes, TDB, AU and AU/day) for the Sun, planets, Pluto, and major moons, 2026–2038; derived heliocentric and parent-relative states; hourly series for inner moon systems; bounded cubic-Hermite interpolation with extrapolation refused.
- **Solar System explorer:** barycentric, heliocentric, and planet-centered views with playback, date selection, zoom, rotation, object inspection, and source links. Built from `data/trajectory-playback.json`.
- **Nearby stars:** ten curated stars (Proxima Centauri, Barnard's Star, Wolf 359, Lalande 21185, Ross 128, Epsilon Eridani, Tau Ceti, 61 Cygni A and B, Teegarden's Star) from Gaia DR3 with full within-source covariance, sampled distance posteriors, source-specific parallax zero points, and rectilinear epoch motion from J2016.0. Cross-checked against Hipparcos and independent spectroscopy; Gaia DR3 non-single-star tables checked (no solutions for this sample). Built from `data/stellar-playback.json`.
- **Automation:** GitHub Actions for Python tests, Horizons and moon imports, browser data builds, the Gaia stellar catalog, and GitHub Pages deployment.
- **Website roadmap:** goals, confidence scale, and the roadmap above, shown as tabs on the homepage.

## Archived research

Detailed work on the 61 Cygni A/B binary orbit (an attempted independent orvara reproduction, HGCA and Gaia covariance audits, likelihood optimization) and on possible companions to Epsilon Eridani and Tau Ceti was paused on 2026-12-03. The effects involved are around a milliarcsecond, far below what the site can display. That work is preserved in full on the [`archive/61-cygni-orbit-research`](https://github.com/fenw1ck/Space/tree/archive/61-cygni-orbit-research) branch, including its README with the complete history and handoff notes. The nearby-star layer keeps rectilinear motion; the stellar dynamics review (`data/stellar-dynamics-review.json`) remains in place as context.

## Project entry points

- Website: `index.html`, `app.js`, `styles.css` (static, no build step).
- Data files read by the browser: `data/trajectory-playback.json`, `data/stellar-playback.json`.
- Data pipeline: `src/space_model/` (package and CLI), `tools/` (build and review scripts; see `tools/README.md`), `model/` (schemas; see `model/README.md`), `data/` (see `data/README.md`).
- Tests: `python -m pytest`.
