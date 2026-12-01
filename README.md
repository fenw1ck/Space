# Space

## Remaining work

The goal is an evidence-led, interactive model of the known universe. Work is ordered by dependency: finish the first scientifically defensible interactive layers before expanding the subject matter. Scientific models are built and validated as versioned artifacts; the browser reuses those artifacts and changes only their presentation.

1. **Resolve non-NSS binary dynamics and high-RUWE anomalies before expanding the ten-star model.**
   - The exact-source Gaia DR3 NSS cross-match is complete: all ten IDs resolve in `gaiadr3.gaia_source`, and all four NSS tables returned zero rows for the ten IDs.
   - Investigate why Epsilon Eridani and Tau Ceti have strongly elevated RUWE and significant astrometric excess noise despite having no source-matched NSS solutions; evaluate the corrected BP/RP flux-excess criterion and other astrometric diagnostics before assigning a cause.
   - Obtain and validate the complete external 61 Cygni A/B visual-binary orbit, including adopted elements, covariance, reference epoch/frame, and component mass split, before implementing a paired-component orbital layer.
   - Revisit the 61 Cygni B radial-velocity residual using epoch-matched spectroscopy and photocentre/barycentre effects.
   - Evaluate whether Proxima Centauri's wide Alpha Centauri AB orbit has any material effect over the model's intended time span; do not add a partial three-body correction while Alpha Centauri AB remains outside the sample.
   - Keep the rectilinear model for all ten stars until a validated source-matched dynamical solution supports a change. Do not expand the sample before these reviews are complete.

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

**Next chunk: resolve the remaining non-NSS dynamical cases before expanding the sample.** Investigate Epsilon Eridani and Tau Ceti's high astrometric residuals, obtain the complete external 61 Cygni A/B orbit solution and uncertainty model, and quantify whether Proxima's wide Alpha Centauri AB orbit matters over the playback interval. Revisit the 61 Cygni B radial-velocity residual with epoch-matched spectroscopy. Do not add stars or alter rectilinear propagation until a source-matched dynamical model is validated.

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

11. **Independent astrometric, spectroscopic, and uncertainty validation of the ten-star sample**
   - Expanded the independent Hipparcos I/239 J1991.25 reference set from 61 Cygni A/B to all eight sample stars represented in the Hipparcos main catalogue: Proxima Centauri, Barnard's Star, Lalande 21185, Ross 128, Epsilon Eridani, Tau Ceti, and 61 Cygni A/B. Wolf 359 and Teegarden's Star have no Hipparcos I/239 main-catalogue reference records and are explicitly listed as unavailable rather than silently omitted.
   - Added data/stellar-reference-checks.json with original Hipparcos positions, parallaxes, formal parallax errors, proper motions, source provenance, and five independent ground-based spectroscopic radial-velocity references.
   - Added tools/validate-stellar-references.py and committed data/stellar-validation.json. The validator propagates Gaia state samples back to J1991.25, records angular separations, parallax residuals and normalized residuals, and proper-motion component differences without modifying Gaia measurements.
   - The eight Hipparcos angular residuals range from approximately 0.0012 to 0.1375 arcsec. Parallax residuals range from -4.26 to +0.59 mas; the largest absolute residual is about 1.76 combined formal sigma when the explicitly illustrative 0.02 mas systematic floor is included.
   - Compared five valid Gaia DR3 radial velocities with independent spectroscopy. Proxima, Barnard's Star, and 61 Cygni A are within 1.2 combined formal sigma; 61 Cygni B is close to the 3-sigma review boundary at 2.92; Lalande 21185 differs by -0.471 km/s but the extracted independent reference does not provide a defensible uncertainty, so no significance is invented.
   - Quantified missing-radial-velocity sensitivity for Wolf 359, Ross 128, Epsilon Eridani, Tau Ceti, and Teegarden's Star. An illustrative ±100 km/s velocity envelope over ±200 years produces a maximum line-of-sight displacement of 0.02045 pc, approximately 0.53–0.85% of their current distances. No probability distribution is assigned to unknown velocities.
   - Quantified zero-point and between-source systematic sensitivity with explicit ±0.02 mas parallax and 0.02 mas/yr proper-motion floor scenarios. These are sensitivity assumptions, not a claim that every Gaia source has a universal systematic error of that size; the spatial correlation model remains outstanding.
   - Added astrometric-quality screening. Epsilon Eridani (RUWE 2.72) and Tau Ceti (RUWE 2.63) are flagged for high astrometric residual review. RUWE and astrometric excess noise are not treated as binary classifications or used to silently inflate the posterior. Proxima's multiple-system context and the wide 61 Cygni pair are documented.
   - The validation report explicitly records the remaining limits: no dedicated Gaia DR3 NSS cross-match or orbital solution is yet included; unknown radial velocities are scenarios only; Gaia between-source spatial correlations are not modelled as a covariance field; and rectilinear propagation omits binary orbits and Galactic acceleration.
   - The full Python test suite passed (48 tests), the refreshed Gaia import and post-import tests passed, and the independent stellar artifact plus validation-report build and invariant checks passed. The GitHub Pages build succeeded; deployment was still in progress when this README handoff was written. No Solar System trajectory artifact was rebuilt.



12. **Gaia DR3 NSS cross-match ingestion**
   - Added `tools/fetch-gaia-nss.py`, which derives the exact ten Gaia DR3 source IDs from the curated identity catalog and queries the ESA Gaia Archive TAP service for all rows in `nss_acceleration_astro`, `nss_two_body_orbit`, `nss_non_linear_spectro`, and `nss_vim_fl`.
   - The snapshot retains every returned column and row, groups results by exact `source_id`, preserves multiple solutions, and records per-table query completion, row counts, matched-source counts, and per-source solution counts. A failed query aborts the snapshot rather than being represented as an empty match.
   - Added tests for multiple solutions, explicit empty results after successful queries, exact source-ID filtering, and null-field preservation.
   - Updated the stellar artifact workflow to fetch and validate the four-table snapshot and commit `data/stellar-nss-crossmatch.json` alongside the existing stellar artifacts.
   - The first ESA Gaia Archive endpoint returned an HTML page rather than TAP data. The fetcher was corrected to use the public ARI Gaia TAP mirror, with form-encoded POST requests and explicit response validation. The subsequent exact-source queries completed successfully; the inspected results and scientific conclusions are recorded in completed work item 13.


13. **Complete ten-star Gaia DR3 NSS cross-match and scientific review**
   - Queried the exact ten Gaia DR3 source IDs against `gaiadr3.gaia_source` and all four NSS tables: `nss_acceleration_astro`, `nss_two_body_orbit`, `nss_non_linear_spectro`, and `nss_vim_fl`. All ten source IDs resolved in the source table. All four NSS queries completed successfully and returned zero rows for these ten IDs. The zero-row results are therefore confirmed catalogue non-matches, not failed queries or source-ID mismatches.
   - Preserved the full source identity/quality rows and every NSS row in `data/stellar-nss-crossmatch.json`; multiple solution rows remain supported by the schema and fetcher. Added `tools/review-stellar-nss.py` and `data/stellar-nss-review.json` for reproducible review and a conservative propagation decision.
   - Epsilon Eridani has RUWE 2.7166, astrometric excess noise 1.001 mas, and excess-noise significance 1968.9. Tau Ceti has RUWE 2.6343, excess noise 1.107 mas, and significance 2114.0. Both have 15 or more visibility periods, no IPD multi-peak flags, and harmonic amplitudes below 0.1; both meet several published astrometric-binary prefilter conditions. The corrected BP/RP flux-excess (C^*) gate has not yet been evaluated. Neither has a source-matched NSS solution. These residual diagnostics do not identify the cause and are not treated as proof of binarity.
   - Proxima Centauri has no Gaia DR3 NSS solution. External literature establishes its wide bound orbit around Alpha Centauri AB (period about 511 kyr, semimajor axis about 8.2 kau, eccentricity about 0.497), but Alpha Centauri AB is outside the fixed sample. No partial three-body correction was applied.
   - 61 Cygni A and B have no Gaia DR3 NSS solution. Their Gaia DR3 positions imply a separation of 31.593 arcsec and relative proper-motion magnitude of 110.297 mas/yr at a mean parallax of 286.000 mas (about 3.497 pc). Gaia's own review describes the pair's period as just under 700 years and says the Gaia proper-motion difference agrees with the orbital motion around 2015. A 2024 external orbit study also uses Gaia astrometry, radial-velocity differences, and radial accelerations. This is a candidate for a separately validated paired-component model, but its full adopted elements, covariance, epoch/frame, and component mass split have not yet been ingested.
   - No Gaia DR3 NSS solution supports non-rectilinear propagation for any of the ten stars. The current rectilinear model remains unchanged, and the ten-star sample remains fixed. Zero NSS rows do not prove that a star is single; Gaia DR3 NSS is not a complete binary census.
   - Validation: 56 Python tests passed; the NSS fetch, source-identity checks, four-table completeness checks, review artifact build, stellar playback/validation builds, and invariant checks passed in GitHub Actions. No Solar System trajectory artifact was rebuilt.

## Project entry points

- [Live Solar System explorer](https://fenw1ck.github.io/Space/)
- [Astronomical data model](model/README.md)
- [Data ingestion and validation tools](tools/README.md)
- [Scientific data directory](data/README.md)