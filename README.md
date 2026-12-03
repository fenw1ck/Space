# Space

**Status:** In progress

Space is the whole project: modern knowledge about space, gathered in one place, with how we know it and how sure we are. The website is the part built so far, an evidence-led interactive model for anyone curious; it shows only pieces of that whole and always will.
**Live site:** https://fenw1ck.github.io/Space/

## Overview

### Goals
- Show real motion: the Sun, planets, moons, spacecraft and nearby stars, moving from real tracking data.
- Make abstract methods concrete: how parallax measures distance, and how the color and spectrum of light reveal a star's temperature, size and ingredients.
- Follow our instruments: where Hubble, James Webb and other missions are, what part of the universe each can record, and what they found.
- Be honest about certainty: every claim carries a confidence label, and ideas that were tested and rejected stay on the record with the evidence that retired them.
- Never: invent measurements, trajectories or imagery; present a schematic as a photograph; give unsupported claims equal standing with well-supported science.

### Confidence scale
Every claim on the site carries one of these labels.

| Label | Meaning | Example |
| --- | --- | --- |
| Known | Measured directly and repeatedly | The distance to the Moon |
| Confident | Strongly supported by several independent lines of indirect evidence | The age of the universe |
| Ruled out | Tested and contradicted by evidence | A flat Earth |
| Open, but knowable | Not yet answered; future observations could settle it | The nature of dark matter |
| Unknowable in principle | Beyond what any observation can reach | What lies outside the observable universe |

### Rules
Claude follows these on every task in this project.

1. **The Road Map comes first.** Step one of any task is writing it into the Road Map below, before any work starts. The last step is ticking it, moving it to Completed with the date (newest first) and taking it off the Road Map.
2. **Always say what's next.** At the end of every piece of work, and as the last thing said whenever we work on this project, name the next step of the Road Map: the next unticked items from the top, about one session's worth.
3. **Accuracy, not opinion.** State what the sources and the tests show. Where a judgement can't be avoided, say it is one and give the reason. Never fill a gap from memory: look it up or ask.
4. **Research with experts.** Before building anything that rests on facts (a subject, a standard, a method), find who the experts are and what they say: primary texts, standards bodies, peer-reviewed work, recognised practitioners. Prefer the sources listed under References; add any new expert source there.
5. **Cite every reference.** Every outside fact, quote, image, data set or method is listed under References below, and the site has a **References** tab that shows the same list to its users.
6. **Delivery.** Work arrives as a **pull request on GitHub**. Documents are **Markdown (.md)**; pages and tools are **HTML (.html)**, one self-contained page where possible. Small steps: one task per pull request, stacked when one builds on another.
7. **Pending means outside help.** A task that needs something only a person or another party can give (a real device, an account, a permission, a decision, a file) goes under **Pending**, saying exactly what is needed.
8. **Ask when it saves rework.** Questions come together at the start, with choices where possible, when an answer would save rebuilding something. Otherwise take the likeliest reading, say which, and carry on.
9. **Testing is always last.** Every task ends with a check (open it, run it, look at it), and the Road Map always ends with Testing. Say what was checked and how.
10. **The notes are the memory.** Claude keeps no memory between sessions: lasting decisions go in this README (or `tools/README.md`, `data/README.md`, `model/README.md` for pipeline detail), so nothing is worked out twice.
11. **New version, new stamp.** When code changes, change the `?v=` stamp on `app.js` and `styles.css` in `index.html`, so browsers fetch the new copy.
12. **NOW.md is the quick read.** One screen: the goal, this project's own rules and the top three Road Map items. Read it first; update its Next up whenever the top of the Road Map changes.

**Science rules for this project**

13. **Evidence before assertion.** Important claims connect to observations, methods and traceable sources, and carry a confidence label.
14. **Uncertainty is data.** Preserve measurement errors, model uncertainty, assumptions and method limitations.
15. **No false balance.** Unsupported claims do not receive equal status with well-supported science.
16. **Reference frames matter.** Every position and motion identifies its coordinate frame and epoch.
17. **Scale must be honest.** Disclose schematic views, projection changes and symbolic marker sizes.
18. **Provenance is required.** Retain source identifiers, version, units, uncertainty, method, epoch, and license/attribution where applicable. Real images only, with credit.
19. **Build once, reuse artifacts.** Scientific models are built and validated outside the browser as versioned data files. Rebuild only when source data, methods, model definitions or coverage change. Playback, zoom, pan, camera movement and layer toggles never rebuild the model.
20. **No unsupported extrapolation.** Runtime interpolation stays inside validated data coverage and is never presented as a new observation.
21. **Precision proportional to purpose.** Pursue a correction only when it would change something a visitor can see or a claim the site makes. Research-grade refinements below display resolution are out of scope.
22. **Plain words first.** Lead every view with what it shows in everyday language; put frames, time scales and units behind a "technical details" fold.

### Wishlist
Wanted, but not a priority yet.
- Origins and evolution of the universe: expansion, the cosmic microwave background, the first elements, structure formation, dark matter, dark energy (the Big Bang as expansion everywhere, not an explosion from a point).
- Phenomena, topic by topic: black holes, neutron stars, pulsars, supernovae, gravitational waves, nebulae, stellar life cycles, galaxies, exoplanets; each separating direct detections, inferences, predictions and open questions.
- Larger scales: clusters, the Milky Way and beyond, with every change of scale disclosed.
- A longer Solar System date range (for example 1950–2100) so missions like Voyager can share the view.

### Files
What each part of the repository holds. Links open the folder or file on GitHub.

**The website** (static, no build step; served by GitHub Pages from `main`)

| File | What it is |
|---|---|
| [`index.html`](index.html) | The page: Solar System explorer, nearby-stars view, goals, confidence scale and roadmap tabs |
| [`app.js`](app.js) | All browser behaviour: loads the two playback files, draws the views, playback, selection, roadmap tabs |
| [`styles.css`](styles.css) | All styling, including the phone layout |

**Project notes**

| File | What it is |
|---|---|
| [`README.md`](README.md) | This file: overview, rules, road map, completed, references |
| [`NOW.md`](NOW.md) | The quick read: goal, rules, the top three Road Map items |
| [`CLAUDE.md`](CLAUDE.md) | Points Claude to `NOW.md` |

**[`src/space_model/`](src/space_model)**: the Python package that fetches, checks and combines scientific data. Installed with `pip install -e .`, which also adds the `space-data` command.

| File | What it does |
|---|---|
| `cli.py` | The `space-data` command: validate, import and merge data bundles |
| `validation.py` | Checks a bundle against the schemas in `model/` and checks that its records agree with each other |
| `ingest.py` | Merges new data into existing bundles without overwriting older measurements |
| `dynamics.py` | Works out Sun-centred and planet-centred positions from the Solar System barycentre positions |
| `trajectory.py` | Interpolates smoothly between sampled positions, only inside the sampled time range |
| `sources/jpl_horizons.py` | Fetches positions and velocities of Solar System bodies from NASA JPL Horizons |
| `sources/jpl_sbdb.py` | Fetches asteroid and comet records from the JPL Small-Body Database |
| `sources/gaia_dr3.py` | Looks up stars in SIMBAD, then fetches their positions, distances and motions from ESA Gaia DR3 |

**[`tools/`](tools)**: one-off scripts that build or review the data files the site uses. Usage is in [`tools/README.md`](tools/README.md).

| Script | What it does |
|---|---|
| `build-web-trajectories.py` | Shrinks the full Horizons data into `data/trajectory-playback.json` for the browser |
| `build-stellar-playback.py` | Builds `data/stellar-playback.json`: each star's position, motion and uncertainty over time |
| `validate-stellar-references.py` | Checks the star data against independent catalogues (Hipparcos, spectroscopy) |
| `fetch-gaia-nss.py` | Fetches Gaia's double-star and orbit tables for the ten stars |
| `review-stellar-nss.py` | Reviews those tables (no orbits were found for these stars) |
| `fetch-61cyg-rv.py` | Fetches published 61 Cygni radial velocities used by the review below |
| `review-stellar-dynamics.py` | Records why the stars are drawn moving in straight lines and what that leaves out |

**[`data/`](data)**: the versioned scientific data. The browser reads only the two playback files. Rules for adding data are in [`data/README.md`](data/README.md).

| File | What it holds |
|---|---|
| `trajectory-playback.json` | Solar System paths the browser loads |
| `stellar-playback.json` | Nearby-star positions and uncertainties the browser loads |
| `catalog.json` | Full Solar System bundle from JPL Horizons, with sources |
| `barycentric-cycle.json` | Longer-baseline monthly positions around the Solar System barycentre |
| `moon-dynamics-hourly.json` | Hourly moon positions for the Earth, Mars, Jupiter and Saturn systems |
| `stellar-catalog.json` | The ten stars' Gaia DR3 measurements, with sources |
| `stellar-validation.json`, `stellar-reference-checks.json` | Results of the independent star checks |
| `stellar-nss-crossmatch.json`, `stellar-nss-review.json`, `stellar-dynamics-review.json`, `61-cygni-rv-epoch.json` | Gaia double-star check and the motion review |

**[`model/`](model)**: the shape every data record must follow. See [`model/README.md`](model/README.md).

| Folder | What it holds |
|---|---|
| `schema/` | JSON schemas for objects, measurements, relationships, sources and reference frames |
| `examples/` | A small worked example of the Solar System's structure |

**[`tests/`](tests)**: automatic checks, run with `python -m pytest`. They cover the data model and validation (`test_model.py`, `test_scientific_validation.py`), each data source (`test_jpl_horizons.py`, `test_jpl_sbdb.py`, `test_sbdb_epoch_identity.py`, `test_gaia_dr3.py`), the Solar System calculations (`test_dynamics.py`, `test_web_trajectories.py`) and the star data (`test_stellar_playback.py`, `test_stellar_nss.py`, `test_stellar_dynamics.py`, `test_61_cyg_rv_ingestion.py`).

**[`.github/workflows/`](.github/workflows)**: jobs GitHub runs automatically or on request.

| Workflow | What it does |
|---|---|
| `python-tests.yml` | Runs the tests on every push and pull request |
| `horizons-import.yml`, `barycentric-cycle-import.yml`, `moon-dynamics-import.yml` | Re-fetch Solar System data from JPL Horizons |
| `browser-data.yml` | Rebuilds `trajectory-playback.json` when the Solar System data changes |
| `stellar-catalog.yml` | Re-fetches the ten stars from Gaia DR3 |
| `stellar-browser-data.yml` | Rebuilds `stellar-playback.json` and the star checks when the star data changes |

## Road Map
New tasks go here before work starts (Rule 1). Top to bottom is the order of work; each step ships something a visitor can see. The site's **Development roadmap** tabs show the same order.

### Pending
*Tasks that need outside help (Rule 7).*
- [ ] None right now.

### Next
- [ ] **Solar System polish** (presentation only, no data rebuild): inner planets visible at the default zoom; faint full orbits behind each sampled path; plain-language captions with technical details folded away; a richer planet-centered default (Jupiter) with labelled distances; a scale or light-travel-time cue. Nearby stars: deduplicate the source links (each is repeated 7 times in `data/stellar-playback.json`), separate the 61 Cygni A/B labels, mark the Sun ("You are here"), and explain or extend the epoch slider.
- [ ] **Confidence scale component**: one badge style and a short explainer that every later area reuses.
- [ ] **References tab** on the site listing every source (Rule 5).
- [ ] **How we know**: a parallax demo (from blinking at your thumb to Earth's orbit as the baseline, using the nearby-star data), then reading light (color gives temperature, spectral lines give composition, brightness plus distance gives size) with real spectra. Every distance and star size on the site links here.
- [ ] **Hubble and James Webb**: orbits from JPL Horizons (Hubble in low Earth orbit, Webb around Sun–Earth L2); the zone each can record (wavelength range, how far back in time, field of view); real images with mission, instrument, filter, date, credit and source.
- [ ] **Constellations and the star map**: constellations as seen from Earth for a chosen place and date, with sourced membership and line conventions; a linked 3D view from Gaia showing physical groupings (the Pleiades) against chance alignments (Orion); IAU regions, cultural patterns, asterisms and clusters each labelled; the star sample expanded in small reviewed batches.
- [ ] **Archived ideas**: flat Earth, an Earth-centered universe, the steady-state universe and others, each with the observations that tested it, what they showed, and checks a visitor can make. Historical models explained fairly in their own time; contradicted ideas labelled Ruled out.
- [ ] **Missions**: Voyager, New Horizons, Cassini and others from navigation data, marked planned, reconstructed or observed, with their real images and discoveries.
- [ ] **Testing** (always last): every view checked on a computer and a simulated phone, accessibility and performance checked, bugs fixed, unused code removed; then the status becomes **Ready for Testing**.

## Completed
Newest first. Each entry: the date, what changed, and how it was checked.

### December 2026
- [x] 3 Dec 2026: Paused and archived the 61 Cygni A/B orbit research (orvara reproduction, HGCA and Gaia covariance audits, likelihood optimization) and the Epsilon Eridani / Tau Ceti companion reviews. The effects are around a milliarcsecond, far below what the site can show (Rule 21). Everything is preserved on the [`archive/61-cygni-orbit-research`](https://github.com/fenw1ck/Space/tree/archive/61-cygni-orbit-research) branch with its full history and notes. Removed from `main`: six workflows, seven tools, two test files, seven data files. The stellar browser pipeline is unchanged. README fitted to the shared README template; `NOW.md` added. Checked: 65 Python tests pass; stellar workflow inputs all present.
- [x] 3 Dec 2026: Site goals, confidence scale card and nine roadmap tabs in build order, each marked Live, Next or Planned ([#1](https://github.com/fenw1ck/Space/pull/1)). Checked in Chromium at 1400 px and 390 px: no page errors, no horizontal scroll, tabs switch.
- [x] 1–2 Dec 2026: Nearby-star layer: ten curated stars (Proxima Centauri, Barnard's Star, Wolf 359, Lalande 21185, Ross 128, Epsilon Eridani, Tau Ceti, 61 Cygni A and B, Teegarden's Star) from Gaia DR3 with full within-source covariance, sampled distance posteriors, source-specific parallax zero points, and straight-line motion from J2016.0. Cross-checked against Hipparcos and independent spectroscopy; Gaia DR3 non-single-star tables checked (no solutions for these stars). Built from `data/stellar-playback.json`.
- [x] 1 Dec 2026: Solar System explorer: barycentric, heliocentric and planet-centered views of the Sun, planets, Pluto and major moons from JPL Horizons state vectors (ICRF axes, TDB, 2026–2038; hourly samples for inner moon systems), with playback, date selection, zoom, rotation, object inspection and source links. Bounded cubic-Hermite interpolation; extrapolation refused.
- [x] 1 Dec 2026: Foundations: data schemas for objects, measurements, relationships, sources and reference frames; the `space-data` CLI with validation and conflict-safe merging; adapters for JPL Horizons, the JPL Small-Body Database, SIMBAD and Gaia DR3; GitHub Actions for tests, data imports, browser data builds and Pages deployment.

## References
Every outside source this project uses (Rule 5).

| Source | What it is used for | Link |
|---|---|---|
| NASA JPL Horizons | Solar System state vectors | https://ssd-api.jpl.nasa.gov/doc/horizons.html |
| NASA JPL Small-Body Database API | Small-body identifiers and orbital elements | https://ssd-api.jpl.nasa.gov/doc/sbdb.html |
| ESA Gaia DR3 | Nearby-star positions, parallaxes, motions and uncertainties | https://gea.esac.esa.int/archive/documentation/GDR3/ |
| SIMBAD | Star identities and cross-identification | https://simbad.cfa.harvard.edu/ |
| Kervella et al. 2019, A&A | Hipparcos–Gaia proper-motion anomalies (stellar dynamics review) | https://doi.org/10.1051/0004-6361/201834371 |
| Giovinazzi et al. 2025, AJ 170, 52 | Published 61 Cygni A/B orbit and radial velocities | https://doi.org/10.3847/1538-3881/add922 |
