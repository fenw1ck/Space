# Space

## Remaining work

The goal is an evidence-led, interactive model of the known universe. Work is ordered by dependency: finish the first scientifically defensible interactive layers before expanding the subject matter. Scientific models are built and validated as versioned artifacts; the browser reuses those artifacts and changes only their presentation.

1. **Complete independent validation of the ten-star astrometric model.**
   - Extend the Hipparcos epoch-position and parallax cross-checks beyond 61 Cygni A/B to the remaining suitable stars.
   - Compare available radial velocities with independent spectroscopic references, recording epoch, zero-point convention, and source quality.
   - Review Gaia DR3 zero-point calibration status star by star, especially bright sources outside the recipe's valid magnitude domain.
   - Quantify the effect of omitted between-source systematics, zero-point model uncertainty, unknown radial velocities, and unresolved binary motion.
   - Preserve discrepancies as review findings; do not tune the model merely to force agreement with reference catalogs.

2. **Review and expand the nearby-star spatial layer.**
   - Review all ten posterior positions and epoch paths against independent authoritative astrometry.
   - Add a small reviewed sample before expanding beyond the initial ten stars.

3. **Add real spacecraft trajectories and mission-imaging layers.**
   - Select a mission with authoritative navigation or reconstructed trajectory data.
   - Distinguish planned, reconstructed, and observed trajectory products.
   - Connect trajectory segments to real mission images and instrument metadata where available.
   - Make image records inspectable, with mission, instrument, wavelength/bandpass, observation date, processing context, attribution, license, and source links.
   - Never substitute generated or randomized astronomical imagery for observations.

4. **Build the Constellations learning area.**
   - Model constellations and asterisms as named cultural/apparent-sky patterns, not physical or gravitational relationships.
   - Build an observer- and epoch-specific celestial-sphere view with sourced star membership and documented line conventions.
   - Distinguish IAU constellation regions, culturally specific patterns, asterisms, and physical star clusters.
   - Add linked sky-projection and three-dimensional depth views, using the Pleiades as a cluster-versus-constellation teaching case.
   - Cite sources for cultural history, pattern membership, IAU boundaries, and stellar astrometry.

5. **Build the Evidence and assumptions learning area.**
   - For each major claim, connect the claim to observations, measurement methods, inference, assumptions, uncertainty, alternatives, tests, and primary or authoritative sources.
   - Distinguish direct observations from model-dependent estimates and theoretical predictions.
   - Add consistent evidence-status, confidence, and uncertainty labels.

6. **Build the Historical and superseded models learning area.**
   - Explain geocentric and heliocentric models in their historical context.
   - Show the observations and conceptual developments that changed scientific explanations.
   - Treat unsupported modern claims accurately without presenting them as equivalent scientific models.

7. **Build the Origins and evolution learning area.**
   - Cover expansion, the cosmic microwave background, primordial nucleosynthesis, structure formation, dark matter, and dark energy.
   - Explain what observations support each part of the standard cosmological model and what remains unresolved.
   - Avoid implying that the Big Bang was an explosion from a central point into pre-existing space.

8. **Build the Black holes and other phenomena learning area.**
   - Add evidence-led modules for black holes, neutron stars, pulsars, supernovae, gravitational waves, nebulae, stellar evolution, galaxies, active galactic nuclei, and exoplanets.
   - For each topic, separate direct detections, inferences, theoretical predictions, and open questions.

9. **Expand the interactive map only as validated data and suitable representations become available.**
   - Move from the Solar System and nearby stars to additional stellar populations, clusters, the Milky Way, and larger structures in deliberate stages.
   - Use coordinate-aware views and clearly disclosed scale/projection transitions.
   - Do not imply that a schematic layout is a literal photograph or a uniform-scale map.

10. **Complete cross-project quality and release review.**
    - Review scientific claims and data with specialists in the relevant subfields.
    - Test data ingestion, artifact invalidation, reproducible builds, browser behavior, accessibility, mobile interaction, and performance.
    - Confirm that a change to presentation-only code does not trigger scientific model rebuilds.
    - Version datasets and document changes to scientific explanations and model assumptions.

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
- **Every work chunk ends with a documented handoff:** the final work step of each chunk is to propose the next chunk and update this README. Record what was completed, what validation passed or failed, known limitations, and the next prioritized task. The final response for the chunk must state that next task. No chunk is complete until this handoff is committed. This is a project rule, not an optional reporting preference.

## Current handoff

**Next chunk: complete independent validation of the ten-star astrometric model.** The current independent Hipparcos I/239 comparison covers 61 Cygni A and B at J1991.25 only. Extend position/parallax comparisons to the remaining suitable stars, compare available Gaia radial velocities against independent spectroscopic references, and quantify limitations from zero-point calibration uncertainty, Gaia between-source systematics, unknown radial velocities, and unresolved binaries. Preserve mismatches as findings rather than tuning the model to force agreement.

## Completed work

1. **Project specification and scientific standards**
   - Established the evidence-led learning goal, scientific source hierarchy, provenance requirements, uncertainty handling, and the planned learning areas.
   - Defined the project-wide build-artifact rule: scientific models are constructed and validated in the build pipeline, then reused by the browser.

2. **Renderer-independent astronomical data model**
   - Added schemas for objects, measurements, relationships, sources, and reference frames.
   - Added a structural Solar System example and cross-record validation.

3. **Python ingestion and validation foundation**
   - Added the `space-data` command-line tools, JSON Schema validation, integrity checks, conflict-safe merging, and scientific consistency checks.
   - Added a NASA/JPL Small-Body Database adapter that retains identifiers, orbital-element metadata, epochs, uncertainties, and source provenance.

4. **Solar System source data and derived dynamics**
   - Imported the starter Solar System object set from JPL Horizons using geometric Cartesian state vectors with explicit ICRF axes, TDB epochs, AU, and AU/day.
   - Derived heliocentric planet states and parent-relative moon states from simultaneous barycentric states while retaining the original measurements and derivation provenance.
   - Added a separate hourly moon-dynamics dataset for short-period inner moon systems.
   - Added bounded cubic-Hermite interpolation for display between source epochs; extrapolation is refused and interpolated samples are not recorded as new measurements.

5. **Browser-based Solar System trajectory explorer**
   - Published the browser explorer with barycentric, heliocentric, and planet-centered modes.
   - Added playback, stepping, date selection, timeline, playback speed, camera magnification, and object inspection.
   - Built the compact `data/trajectory-playback.json` artifact from the full scientific source bundles. The current build contains 147 monthly epochs across December 2026–December 2038 for the long-baseline barycentric/heliocentric views, plus higher-cadence parent-relative moon trajectories.
   - Added automated browser-data rebuilding when relevant source catalogs or the trajectory builder change.

6. **Curated Gaia DR3 stellar ingestion**
   - Added SIMBAD-based identity resolution and exact Gaia DR3 source cross-identification; SIMBAD is used for identity, while Gaia supplies the astrometry.
   - Added fail-closed handling for missing or ambiguous cross-identifications, astrometric uncertainty and correlation preservation, and ICRS/J2016.0 TCB frame validation.
   - Generated and committed `data/stellar-catalog.json` containing ten curated nearby-star records, 60 measurements, 40 source records, and one documented reference frame.
   - Confirmed the ten-star Gaia DR3 source bundle is committed and validated. Its browser integration and uncertainty-aware motion layer are documented in completed work 8–10 below.

7. **Automated checks and deployment**
   - Added GitHub Actions workflows for Python tests, Solar System data imports, moon-dynamics imports, browser trajectory data, and the Gaia DR3 stellar catalog.
   - The latest observed Python model test run and GitHub Pages deployment completed successfully on 2026-12-01.

8. **Initial independent Gaia DR3 nearby-star browser layer**
   - Added the separate stellar browser-artifact build and ten-star selection/inspection interface.
   - Kept recognizable display names, canonical SIMBAD identities, Gaia DR3 source IDs, measurements, uncertainties, and source provenance available to the browser.
   - This initial point-distance implementation was superseded by the full covariance and epoch-motion model in completed work 9; the browser continues to load only the committed artifact and does not reconstruct the scientific catalog at page load.

9. **Correlated 3D stellar uncertainty and epoch-dependent motion**
   - Replaced the previous point-distance approximation with a joint 5×5 Gaia DR3 astrometric covariance model. All ten within-source correlation coefficients are propagated; RA uncertainty is interpreted in Gaia's native alpha*cos(dec) convention.
   - Added deterministic posterior sampling: 1,024 joint astrometric/distance states per star, an exponentially decreasing space-density distance prior, 3D Cartesian position covariance, Cartesian uncertainty intervals, and principal-axis directions.
   - Added source-specific Gaia EDR3/DR3 parallax zero-point evaluation using the published `gaiadr3-zeropoint` recipe when its calibration inputs are complete and within its valid domain. Out-of-domain and incomplete cases remain explicitly uncorrected; no global offset or extrapolation is substituted.
   - Added epoch-dependent 3D rectilinear space motion from J2016.0, with sampled Gaia radial velocities and their uncertainties where valid. A zero-over-zero radial-velocity placeholder is treated as unavailable, not as a measured zero. Unknown radial motion is explicitly omitted and disclosed.
   - Added a browser epoch slider (J1800–J2200) that updates star positions and the selected star's projected 1σ uncertainty ellipse from the committed state samples. The browser does not reconstruct astrometry or rebuild Solar System trajectories.
   - Added independent Hipparcos I/239 reference checks for 61 Cygni A/B at J1991.25, comparing propagated sky positions and parallax with published catalog values.
   - Embedded direct references to the Gaia DR3 source model, within-source correlation and epoch-propagation documentation, the Lindegren et al. parallax zero-point recipe, and its reference implementation in the derived artifact.
   - Added regression tests for covariance positive-definiteness, source-specific zero-point calibration, deterministic posterior samples, epoch propagation, radial-velocity missing-value handling, and independent Hipparcos comparisons.
   - The stellar artifact builder and Python tests run independently. A NumPy 2 incompatibility in the third-party zero-point implementation was found and resolved by pinning NumPy below 2; proper-motion sampling was also corrected after the independent epoch comparison exposed a doubled-motion error.

10. **Stellar artifact freshness and workflow handoff**
   - Added a deterministic SHA-256 fingerprint of the canonical Gaia source bundle to `stellar-playback.json`, allowing CI to reject an artifact built from stale catalog data.
   - Updated the stellar-catalog import workflow to run the full model tests against the refreshed measurements and explicitly dispatch the independent browser-artifact workflow after import. This avoids relying on a push event from a GitHub Actions token, which does not automatically start another push-triggered workflow.
   - Added CI validation that the committed browser artifact fingerprint matches the current `stellar-catalog.json`. The stellar artifact remains a separate build product; no Solar System trajectory rebuild is involved.
   - Verified on 2026-12-01: the refreshed Gaia import completed, tests passed both before and after ingestion, the independent stellar artifact build and source-fingerprint/invariant checks passed, and the Python test suite plus browser JavaScript syntax check passed.

## Project entry points

- [Live Solar System explorer](https://fenw1ck.github.io/Space/)
- [Astronomical data model](model/README.md)
- [Data ingestion and validation tools](tools/README.md)
- [Scientific data directory](data/README.md)
