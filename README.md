# Space

## Remaining work

The goal is an evidence-led, interactive model of the known universe. Work is ordered by dependency: finish the first scientifically defensible interactive layers before expanding the subject matter. Scientific models are built and validated as versioned artifacts; the browser reuses those artifacts and changes only their presentation.

1. **Resolve the remaining astrometric uncertainty and bright-source anomalies before expanding the ten-star model.**
   - The exact-source Gaia DR3 NSS review is complete: all ten source IDs resolve, and all four NSS tables return zero source-matched rows. No NSS-supported orbital or acceleration correction is available for this sample.
   - Epsilon Eridani (G=3.466) and Tau Ceti (G=3.300) have corrected BP/RP flux-excess C* values of -0.0322 and -0.0638. Their extrapolated |C*|/sigma values (5.38 and 10.65) are descriptive only: the published sigma gate applies for G>4 and is not valid in their bright-source saturation regime. Both retain large RUWE (2.7166/2.6343) and excess noise (1.001/1.107 mas), but show no IPD multi-peak/odd-window flags, duplicated-source flags, or BP/RP blended/contaminated transits.
   - Tau Ceti's latest literature cross-check is recorded in `data/tau-ceti-dynamics-review.json`. The 2019 Hipparcos PM anomaly remains a possible outer-companion clue, while the previously reported short-period RV planets are not supported by the 2025 ESPRESSO and 35-year archival-RV analyses. The 5-AU hypothesis remains unresolved pending the original HIP 8102 IAD, epoch RV inputs, and a joint astrometric/RV fit.
   - Literature context points to substellar, not stellar, companions at the relevant angular scale. Epsilon Eridani b is a known ~0.78 M_Jup planet at 3.48 AU; its estimated stellar reflex semimajor axis is 0.95 mas and its maximum midpoint-tangent departure over Gaia's 2.84-year baseline is about 0.66 mas. Tau Ceti has a tentative Hipparcos proper-motion anomaly consistent with a 1–2 M_Jup companion near 5 AU; that scenario gives 1.45–2.90 mas reflex semimajor axes and about 0.40–0.79 mas midpoint-tangent departure over the Gaia baseline. The much larger Gaia DR2 Tau Ceti anomaly is considered unreliable because of bright-star saturation. These are plausible contributors to the ~1 mas Gaia excess-noise values, not fitted orbits. No stellar blend is indicated by the Gaia IPD/BP/RP flags.
   - The complete 2025 61 Cygni A/B orbit and marginal parameter uncertainties have been transcribed and checked against Gaia DR3 source IDs 1872046609345556480 (A) and 1872046574983497216 (B). The projected separation matches to 0.57 mas and position angle to 0.0062 deg. The Gaia mean B-A radial-velocity difference matches the orbit to 0.10 formal sigma. The relative-proper-motion RA residual is 1.45 mas/yr (23.8 formal Gaia sigmas), but the periastron-epoch marginal uncertainty alone shifts the prediction by about 1.3 mas/yr, and both components are bright Gaia sources (G=4.77/5.45). The paper's Figure A2 gives qualitative contours for selected parameters, but no numeric full joint covariance or posterior chain is available. A bright-source-aware Gaia error model is still needed before judging the PM residual.
   - The historical Kervella et al. 2019 61 Cyg B third-body candidate implied about 3.36 M_Jup at 1.30 AU (P≈1.87 yr, reflex semimajor axis≈1.90 mas). The later 2025 study finds no significant periodic signal in the 61 Cyg relative-astrometry residuals; its dominant B RV residual is 49.043 days and appears in H-alpha/Ca II activity indicators. The candidate is therefore not confirmed, and no third-body correction is applied.
   - The 61 Cygni B epoch-RV check is complete. VizieR Table 3 provides 203 B measurements and 246 A measurements between JD 2456894.994 and 2457893.812; the B subset comprises 189 APF and 14 HIRES-post observations. Adding the published Table 6 B-instrument RVZP values gives a weighted mean orbit residual of +5.98 m/s and 3.39 m/s residual scatter (6.80 m/s weighted RMS about zero). The opposite zero-point sign leaves a ~1.44 km/s mismatch. This is a reproducibility check because the B series contributed to the published fit. A mass-weighted systemic velocity from the Gaia A/B means predicts B at -64.58485 km/s versus Gaia's -64.59354 km/s mean (residual -8.7 m/s); the corresponding A residual is +8.1 m/s. These are J2016 approximations because the Gaia means span 919 and 894 days. The older Soubiran B value (-64.248 km/s) still has no observation epoch and is not an orbital residual.
   - The 2026 preprint *Worlds Next Door V* (Sanghi et al., arXiv:2609.32893) separately finds that a candidate ~8 M_Jup companion near ~8 AU around either component is compatible with the Hipparcos-Gaia velocity anomaly, Gaia DR3 RUWE, RV completeness, imaging, and stability constraints. It remains unconfirmed and is distinct from the A/B binary orbit; the preprint adopts the 2025 A/B orbit parameters as priors, so it does not supply the missing binary-orbit joint covariance.
   - The orbit-uncertainty/reproduction review is recorded in `data/61-cygni-orbit-uncertainty-review.json`. The preferred first independent fit is HGCA-based `orvara` using the complete published RV and relative-astrometry inputs; the Hipparcos Java Tool IAD is a separate epoch-level diagnostic, not a substitute for HGCA.
   - Proxima's Alpha Centauri AB wide orbit is negligible for the parsec-scale 2026–2038 playback. With M_AB=1.988 M_sun, the inferred 2016 separation is about 12,206 AU; the estimated angular departure from the J2016 tangent is 0.098 mas by 2038 and 0.078 mas of curvature over 2026–2038. A conservative periapsis bound is 0.857 mas. No three-body correction is warranted at the current playback scale.
   - Keep the ten-star sample fixed and rectilinear propagation unchanged until the 61 Cygni relative-PM uncertainty and Epsilon/Tau astrometric residuals are sufficiently constrained. No orbital or acceleration corrections have been applied.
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
- **Every work chunk ends with a documented handoff:** the final work step of each chunk is to propose the next chunk and update this README. Record what was completed, what validation passed or failed, known limitations, and the next prioritized task. The final response for the chunk must state that next task. No chunk is complete until this handoff is committed. If no prioritized tasks remain, state "End of Planned Work.". This is a project rule, not an optional reporting preference.

## Reproducibility and completed-work retention

A computational task is not **Completed** merely because a GitHub Actions job exits successfully. The exact inputs, configuration, environment, complete outputs, diagnostics, and validation evidence must be recoverable and tied to the source commit that produced them. A successful sampler process is not evidence of posterior convergence or scientific validity.

### Required record for a completed computational run

Retain and identify all of the following:

- Source commit SHA and workflow run URL/ID.
- Input files, source URLs/identifiers, retrieval metadata, and checksums.
- Exact configuration, priors, likelihood definition, sampler settings, dependency versions, and relevant upstream code revision.
- Complete unmodified sampler output (including all temperatures/chains where produced), sampler logs, and run metadata.
- Analysis code revision, posterior summaries, trace/stationarity diagnostics, autocorrelation time and effective sample size, predictive checks, and documented limitations.
- SHA-256 checksums and a manifest mapping each output to its source and configuration.
- A durable archive location and a human-readable report stating what was tested and what passed or failed.

### Retention policy

GitHub Actions artifacts are temporary workflow-transfer objects, not permanent archives. The 90-day Actions artifact is retained for immediate downstream analysis, but every accepted fit must also be archived as a run-specific GitHub Release asset (or an explicitly documented equivalent durable archive). The release tag identifies the workflow run; its asset contains the complete reproducibility bundle and checksum manifest. Do not mark a run Completed if archive upload or verification fails. Do not rely on an Actions artifact URL as the sole long-term record because artifacts expire under repository retention settings and may require repository access.

### Finding and recovering the 61 Cygni chain

1. Open the repository **Actions** tab: https://github.com/fenw1ck/Space/actions.
2. Select **Reproduce 61 Cygni B orbit with orvara** (workflow file `.github/workflows/61-cygni-orvara-fit.yml`). Open the run matching the fit's commit and timestamp. A green run means the job finished; it does not establish convergence.
3. On the run summary page, scroll to **Artifacts** and download `61-cygni-orvara-first-pass`. It is a ZIP archive. Extract it and open `build/orvara_61cyg/output/`.
4. The essential file is the `*_chain*.fits` file: the full posterior chain. Preserve `fit-run-report.json`, `build/orvara_61cyg/manifest.json`, `build/orvara_61cyg/61cyg_B.ini`, prepared inputs, and `HGCA_vEDR3.fits` as well. The downstream analysis expects the complete bundle, not only the chain FITS.
5. For long-term recovery, open **Releases**: https://github.com/fenw1ck/Space/releases. Find `orvara-61cygni-fit-<run-id>` and download `61-cygni-orvara-fit-bundle.tar.gz`. This is the durable archive; the Actions artifact is the temporary workflow handoff.
6. The **Analyze completed 61 Cygni orbit chain** workflow downloads the exact Actions artifact from the fit run. Its `61-cygni-orvara-posterior-analysis` artifact contains `posterior-comparison.json`; the analysis release retains that report separately. If the Actions artifact expires, recover the fit bundle from Releases and rerun analysis against the matching source revision and inputs.

If the relevant fit run has neither the `61-cygni-orvara-first-pass` artifact nor a matching fit prerelease, the chain is not currently recoverable from published workflow outputs. Provide the downloaded ZIP or release asset to the analysis environment; do not substitute workflow YAML, run logs, or a posterior summary for the actual chain.

### Scientific completion gate

A run remains **Pending** until the chain is present, provenance and checksums validate, and analysis is complete. Do not rely on a single split-Rhat calculated by treating coupled ensemble walkers as independent chains. Inspect parameter traces and stationarity, autocorrelation/ESS, temperature behavior where available, posterior boundaries and multimodality, likelihood components, and independent-run consistency. Investigate likelihood or sampler pathologies before increasing the production run. A non-converged pilot is diagnostic evidence, not a production posterior. The published 2025 orbit remains provisional until the independent fit and predictive comparisons are defensible.

## Current handoff

**Completed in the current chunk:** added and ran a source-preserving 61 Cygni A/B input acquisition pipeline for CDS J/AJ/170/52 Table 2 relative astrometry, Table 3 component radial velocities, and the exact HIP 104214 / HIP 104217 HGCA EDR3 catalogue rows. The retrieved data contain 1,358 relative-astrometry records for the 61 Cygni B relative orbit (1822.72–2021.775), 1,534 RV records (933 for A, 601 for B) across eight instrument labels, and exactly two HGCA rows with the expected Gaia EDR3 source IDs. Full VizieR columns, source URLs, retrieval times, and RV instrument identifiers are retained. The VizieR HGCA table extract has no covariance-named columns and is not the official FITS file required by `orvara`; no missing relative-astrometry correlation or cross-source covariance is invented. The acquisition workflow passed after parser/identity and artifact checks. The full Python suite, including the VizieR footer-parser regression test, passed: 72 tests. No orbit fit, orbital correction, ten-star propagation change, stellar playback rebuild, or Solar System trajectory rebuild has been performed.

**Next chunk:** obtain the official HGCA EDR3 FITS product (`HGCA_vEDR3.fits`) and validate its HDUs, column/covariance schema, and exact HIP/Gaia rows for 61 Cyg A/B. Review `orvara`'s RV and relative-astrometry input formats against the two separately preserved component RV series and the 1,358 relative-astrometry measurements; do not collapse the A/B RV curves into a single series without a model that handles both components. Build a reproducible first-pass fit configuration with `use_epoch_astrometry=False` only after the input conventions, instrument offsets, priors, and covariance assumptions are explicit. Record hashes, sampler settings, convergence checks, and posterior-predictive comparisons with the 2025 published orbit. Retrieve Hipparcos Java Tool IAD through HTOF as a separate epoch-level diagnostic, not as a substitute for HGCA. Keep the ten-star propagation unchanged until the posterior is defensible. The Epsilon Eridani author request remains in **Pending** and must be reviewed before Remaining work item 10 begins.
## Pending

Pending work is identified and scoped but is not counted as completed. Review this section before starting **Remaining work item 10 (cross-project quality and release review)**. For each pending item, decide whether it is ready to resume, still blocked, or should be reprioritized. Do not silently promote pending work to completed; move it only after its stated acceptance checks pass.

1. **Epsilon Eridani 2025 joint-orbit input acquisition and independent reproduction**
   - **Status:** waiting on external data access and the user's email to the corresponding author. The email draft has been prepared; it has not been sent by the project.
   - **Contact:** Dr. William Thompson, NRC Herzberg, `william.thompson@nrc-cnrc.gc.ca`. The full-model posterior is available by request, not as a public download.
   - **Requested materials:** posterior samples for the full joint model; parameter names and units; sampler diagnostics; model code/configuration, priors, and likelihood; astrometric input vectors and covariance matrices; the exact Hipparcos Java Tool IAD file for HIP 16537 (`H016537.d`); Hubble/FGS residual input; HGCA and Gaia DR2/DR3 covariance inputs; and the eight-instrument RV time series with epochs, uncertainties, instrument identifiers, and preprocessing.
   - **Known access blocker:** the ESA archive endpoint for `H016537.d` returned HTTP 451 in this environment. The `orbitize!` van Leeuwen (2007) re-reduction is a distinct data product and must not be substituted as though it were the paper's adopted ESA Java Tool IAD. VizieR I/311/hip2 is catalogue astrometry, not epoch-resolved IAD.
   - **Acceptance checks:** validate source identity, epoch coverage, units, uncertainties, covariance conventions, and provenance for every acquired input; reproduce the paper's Hipparcos catalogue solution from its IAD; then reproduce or independently validate the published joint posterior. Until those checks pass, the orbit remains a literature result, not a project-generated result.
   - **Project constraints:** keep the ten-star sample fixed, rectilinear propagation unchanged, and do not apply an orbital correction or rebuild the stellar playback or Solar System trajectory artifact while inputs/posterior remain unvalidated.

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


14. **Resolve and quantify the non-NSS dynamical cases**
   - Added `tools/fetch-61cyg-rv.py` and `tools/review-stellar-dynamics.py`, with raw source preservation, exact Gaia identity matching, corrected C* calculations, expanded astrometric diagnostics, orbit propagation, and a reproducible Proxima curvature bound. Artifacts: `data/61-cygni-rv-epoch.json` and `data/stellar-dynamics-review.json`.
   - Epsilon Eridani (G=3.466) and Tau Ceti (G=3.300) have C* values of -0.0322 and -0.0638. Their |C*|/sigma values of 5.38 and 10.65 are descriptive only because the published sigma-based NSS criterion is limited to G>4. RUWE is 2.7166 and 2.6343; astrometric excess noise is 1.001 and 1.107 mas with significances 1968.9 and 2114.0. Along-scan goodness-of-fit is 31.41 and 35.68; 250/256 and 349/356 AL observations are marked good. Neither has IPD multi-peak/odd-window flags, duplicated-source flags, or BP/RP blended/contaminated transits.
   - Added literature-backed planetary context. Epsilon Eridani b (0.78 M_Jup, 3.48 AU) has an estimated stellar reflex semimajor axis of 0.950 mas and a 7.05-year period; its Gaia-baseline midpoint-tangent departure scale is 0.664 mas. The Hipparcos PM anomaly (7.6±4.4 m/s) is consistent with the known planet, while the Gaia DR2 PM anomaly (5.7±13.1 m/s) is consistent with zero. For Tau Ceti, Kervella et al. 2019 report a Hipparcos PM anomaly of 11.3±4.0 m/s and discuss a possible 1–2 M_Jup companion near 5 AU. That scenario gives a 1.45–2.90 mas reflex semimajor axis and a 0.40–0.79 mas tangent-departure scale across the 2.84-year Gaia baseline. The much larger Gaia DR2 anomaly (131.9±28.2 m/s) is considered unreliable because of saturation. These are plausible substellar contributors to the Gaia residual scale, not fitted orbits.
   - Adopted the 2025 joint solution from Giovinazzi et al., *The NEID Earth Twin Survey II*, AJ 170, 52, Table 6. It gives M_B=0.6289 (+0.0092/-0.0094) M_sun, M_A=0.6771 (+0.0051/-0.0052) M_sun, M_A/M_B=1.077 (+/-0.016), a=86.76 (+0.15/-0.16) AU, P=707.1 (+4.4/-4.5) yr, e=0.4424 (+0.0057/-0.0056), i=52.99±0.12 deg, Omega=355.73±0.30 deg, omega=150.61 (+0.67/-0.68) deg, parallax=286.006±0.029 mas, mean longitude=313.66±0.33 deg at JD 2455197.5, and T_p=JD 2596496 (+1233/-1255). Table 6 publishes marginal posterior intervals and Figure A2 shows selected qualitative contours, but no numeric full joint covariance or posterior chain is available. The public CDS tables do not contain the fitted `orvara` posterior samples.
   - Checked the orbit against Gaia DR3 source IDs 1872046609345556480 (61 Cyg A/HIP 104214) and 1872046574983497216 (61 Cyg B/HIP 104217). At J2016.0, predicted relative separation is 31.59378 arcsec versus 31.59321 arcsec observed (0.57 mas residual); position-angle residual is -0.0062 deg. Nominal relative-PM residuals are +1.45 mas/yr in RA and +0.14 mas/yr in Dec. The RA residual is 23.8 times Gaia's formal pair error, but a +/-3.4-year periastron-epoch marginal shift changes predicted RA PM by about +/-1.3 mas/yr. Both stars are bright (G=4.77/5.45); published Gaia EDR3 work warns that astrometry degrades for G≲6. Without the joint posterior covariance and a bright-source-aware Gaia covariance, the PM residual has no valid combined significance. The paper also notes the Hipparcos acceleration solution for 61 Cyg A is corrupted and centers the dynamical fit on B's acceleration.
   - Reviewed the historical Kervella et al. 2019 Gaia DR2 PM-anomaly candidate around 61 Cyg B: normalized mass 2.95 (+0.83/-0.34) M_Jup AU^-1/2 at 1.30 AU, implying about 3.36 M_Jup, a 1.87-year period, ~1.90 mas reflex semimajor axis, and ~106 m/s edge-on RV semiamplitude. The 2025 paper reports no significant periodic signal in 61 Cyg relative-astrometry residuals; the dominant B RV residual is 49.043 days and appears in H-alpha/Ca II activity indicators. The candidate is not confirmed by the later follow-up and no third-body correction is applied.
   - Retrieved the 2014–2017 61 Cygni RV data from VizieR Table 3 using the actual catalogue labels `61CygA` and `61CygB`. The epoch subset contains 203 B rows and 246 A rows (189 APF and 14 HIRES-post B measurements). Adding the published Table 6 B-instrument RVZP values by addition gives a weighted mean B-orbit residual of +5.98 m/s, 3.39 m/s residual scatter, and 6.80 m/s weighted RMS about zero; the opposite sign leaves a ~1.44 km/s mismatch. These data were used in the published fit, so this is a reproducibility check, not independent validation. The mass-weighted Gaia A/B means imply a system velocity of -65.30985 km/s and a J2016 predicted B absolute RV of -64.58485 km/s, versus Gaia's -64.59354 km/s mean (residual -8.7 m/s); the A residual is +8.1 m/s. The Gaia means span 918.8 and 894.1 days, so these are reference-epoch approximations. The Soubiran B standard-star value (-64.248 km/s) has no observation epoch and remains unsuitable as an orbital residual.
   - For Proxima, the 2016 orbital phase is near apastron at an estimated separation of 12,205.7 AU (a=8.2 kAU, e=0.497, P=511 kyr). The Alpha Cen AB mass used is 1.988 M_sun. The estimated angular departure is 0.098 mas by 2038 from the J2016 tangent state, with 0.078 mas curvature across 2026–2038. A conservative periapsis bound is 0.857 mas. The 3D displacement is about 0.00013 AU, negligible for parsec-scale playback; no three-body correction was applied.
   - Kept the ten-star sample fixed, retained rectilinear propagation, and did not rebuild the Solar System trajectory artifact. The stellar pipeline passed source-identity, NSS completeness, dynamics-review, and artifact invariants. The Python suite passed **65 tests**, the structural model validation and browser JavaScript syntax check passed.
15. **Epoch astrometry and bright-source uncertainty research**
   - Added `epoch_astrometry_research_review` to `data/stellar-dynamics-review.json`, preserving the ten-star sample and unchanged rectilinear propagation.
   - Confirmed the public 2025 61 Cygni CDS release contains the target/instrument-zero-point table, 1,721 relative-astrometry measurements, and 5,895 relative-RV measurements. It does not expose the fitted `orvara` posterior chain or numerical full joint covariance. Table 6 marginal intervals and Figure A2 qualitative contours cannot be substituted for a joint covariance. A reproducible refit remains possible in principle, but has not been performed.
   - Tightened the 61 Cygni Gaia error assessment: A and B have G=4.7667 and 5.4506, both in the documented G<6 degraded-astrometry regime. The formal 23.8-sigma RA relative-PM residual is not adopted as a rejection statistic. No generic 1.37 population-level inflation or invented source-specific systematic is applied; the missing terms include per-source bright calibration, inter-source covariance, orbit/Gaia cross-covariance, and effective-epoch uncertainty.
   - Identified a materially newer Epsilon Eridani analysis: Thompson et al. 2025, AJ 170, 301, jointly models eight RV instruments and Hipparcos IAD (1990.036–1992.563), Hubble/FGS astrometric residuals digitized from Benedict et al. 2006 Figure 7 (not a raw-data FGS re-reduction), HGCA, and Gaia DR2/DR3 proper motions with shared-measurement covariance. The complete model reports 0.98 (+0.09/-0.10) M_Jup, P=7.33±0.08 yr, a=3.53±0.04 AU, and i=41 (+6/-5) deg; the authors report all proper-motion data are well fit. They also caution that bright/high-proper-motion DR2-to-DR3 processing changes may cause non-physical shifts. This is strong published evidence for the planet model against the available catalog-level acceleration constraints, but it does not directly refit the Gaia along-scan residuals behind DR3 RUWE/excess noise. The older 0.78 M_Jup context in completed work 14 is superseded. The project has not yet ingested or independently reproduced the 2025 inputs/posterior.
   - Confirmed Tau Ceti has an independent Hipparcos tangential-velocity anomaly of 11.3±4.0 m/s in Kervella et al. 2019. The proposed 1–2 M_Jup companion near 5 AU is an illustrative interpretation, not a measured orbit. The much larger Gaia DR2 anomaly (131.9±28.2 m/s) is saturation-limited and is not used as a precision constraint. A Tau Ceti-specific Hipparcos IAD extraction and validated outer-companion posterior remain outstanding.
   - References: Giovinazzi et al. 2025 (https://doi.org/10.3847/1538-3881/add922; https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52); Dravins et al. 2021 (https://doi.org/10.1051/0004-6361/202141344); Brandt 2021 (https://doi.org/10.3847/1538-4365/abf93c); Thompson et al. 2025 (https://doi.org/10.3847/1538-3881/ae0cbd); Kervella et al. 2019 (https://doi.org/10.1051/0004-6361/201834371).
   - No orbit correction was applied, no stellar sample expansion occurred, and no Solar System trajectory artifact was rebuilt. This research update has not yet been run through the full Python test suite.

16. **Tau Ceti non-NSS dynamics literature cross-check**
    - Added `data/tau-ceti-dynamics-review.json` for HIP 8102 / HD 10700 / Gaia DR3 source 2452378776434477184. The artifact separates the Hipparcos proper-motion anomaly from the unreliable saturated Gaia DR2 anomaly, the disputed short-period RV planet claims, and the still-unresolved long-period companion hypothesis.
    - Kervella et al. (2019) report a Hipparcos tangential-velocity anomaly of 11.3±4.0 m/s and show that a Jupiter analog near 5 AU is one possible explanation. This is a degenerate mass–separation interpretation, not an orbit solution. Their Gaia DR2 anomaly of 132±28 m/s is explicitly treated as unreliable for this very bright star.
    - Figueira et al. (2025) find the 20-day ESPRESSO signal becomes formally non-significant when stellar activity is modelled. Harada et al. (2025) analyse 1,692 nightly RV epochs over 29.1 years, do not recover the previously reported short-period candidates, and classify their one detected Tau Ceti Keplerian signal as a false alarm near the one-third annual harmonic. Their reported HZ limits are 4.4–6.5 M⊕ at 50% completeness and 9.5–13.9 M⊕ at 90% completeness; these are not 5-AU giant-planet limits.
    - A circular, edge-on 1–2 M_Jup companion at 5 AU around the adopted 0.783 M☉ star would have P≈12.64 years and K≈14.3–28.7 m/s. This is a scale calculation only, not a fit or a published completeness result. Although this period lies within Harada et al.'s 3–10,000 day search grid, their paper does not provide a Tau-Ceti-specific 5-AU injection-recovery limit or a joint Hipparcos/RV orbit fit. The outer-companion hypothesis therefore remains unresolved rather than confirmed or excluded.
    - **Not completed:** the original ESA Hipparcos Java Tool IAD file `H008102.d` has not been acquired or validated; the 1,692-night RV series and activity indicators have not been ingested; and the Gaia/HGCA covariance inputs have not been assembled into a joint fit. No posterior, orbital correction, or propagation change is claimed.
    - Validation: literature/provenance review only; no Python code or scientific playback artifact was changed or rebuilt. The fixed ten-star sample, rectilinear propagation, and Solar System trajectory artifact remain unchanged.


17. **61 Cygni A/B orbit uncertainty and independent-reproduction review**
    - Added `data/61-cygni-orbit-uncertainty-review.json`, distinguishing the unresolved binary-orbit covariance question from the separate proposed third companion.
    - Identified HGCA-based `orvara` as the preferred first reproduction route using complete relative astrometry, radial velocities, and cross-calibrated absolute astrometry. The documented `orvara` likelihood for a resolved Gaia secondary has assumptions about common reference frame and calibrated errors and neglects covariance between secondary proper motion and projected separation; these limitations must be exposed for the very bright A/B pair.
    - Identified HTOF's `Hip21` mode as a per-source route to the preferred Hipparcos 2007 Java Tool IAD for HIP 104214 and HIP 104217. The files have not yet been retrieved or validated. Literature on Hipparcos IAD cautions that residuals can be overfit, particularly for bright sources, and recommends HGCA as the primary orbit-fitting input.
    - Reviewed Sanghi et al. 2026 (arXiv:2609.32893), which finds an unconfirmed ~8 M_Jup companion candidate at ~8 AU compatible with the Hipparcos-Gaia anomaly and other constraints. This candidate is not the A/B orbit; the preprint adopts the 2025 A/B solution as a prior and does not provide its missing joint covariance.
    - **Not completed:** no Hipparcos IAD, full joint posterior, or joint covariance was acquired; the full CDS inputs were not re-ingested for a refit; no independent `orvara` chain was run. The ESA bulk archive was inaccessible from this environment. No orbital correction, propagation change, or playback rebuild was made.
    - Validation: repository JSON syntax and README handoff are verified after commit; no Python tests were run because no code or executable model was changed.

18. **Website project goals and development roadmap**
    - Added a public-facing Goals section describing the evidence-led interactive learning model, exploration across astronomical scales, inspectable evidence and assumptions, and scientific standards for coordinate frames, epochs, uncertainty, and provenance.
    - Added header navigation for the live explorers, Goals, and Development roadmap.
    - Implemented six accessible website-area tabs corresponding only to Remaining work items 3–8: Spacecraft, Constellations, Evidence and assumptions, Historical models, Origins and evolution, and Black holes and other phenomena. Remaining work items 1–2 are prerequisite scientific/data work, while items 9–10 are cross-project map expansion and quality/release work; these are not presented as additional website-area tabs.
    - Added keyboard tab navigation and responsive styling. No scientific data, model code, Solar System trajectory, or stellar playback artifact was changed.
    - Validation: source content was re-fetched and checked for matching tab/panel IDs and README coverage. Browser automation, runtime interaction tests, and a full deployment test have not yet been run.
    
## Project entry points


## Remaining work

The goal is an evidence-led, interactive model of the known universe. Work is ordered by dependency: finish the first scientifically defensible interactive layers before expanding the subject matter. Scientific models are built and validated as versioned artifacts; the browser reuses those artifacts and changes only their presentation.

1. **Resolve the remaining astrometric uncertainty and bright-source anomalies before expanding the ten-star model.**
   - The exact-source Gaia DR3 NSS review is complete: all ten source IDs resolve, and all four NSS tables return zero source-matched rows. No NSS-supported orbital or acceleration correction is available for this sample.
   - Epsilon Eridani (G=3.466) and Tau Ceti (G=3.300) have corrected BP/RP flux-excess C* values of -0.0322 and -0.0638. Their extrapolated |C*|/sigma values (5.38 and 10.65) are descriptive only: the published sigma gate applies for G>4 and is not valid in their bright-source saturation regime. Both retain large RUWE (2.7166/2.6343) and excess noise (1.001/1.107 mas), but show no IPD multi-peak/odd-window flags, duplicated-source flags, or BP/RP blended/contaminated transits.
   - Tau Ceti's latest literature cross-check is recorded in `data/tau-ceti-dynamics-review.json`. The 2019 Hipparcos PM anomaly remains a possible outer-companion clue, while the previously reported short-period RV planets are not supported by the 2025 ESPRESSO and 35-year archival-RV analyses. The 5-AU hypothesis remains unresolved pending the original HIP 8102 IAD, epoch RV inputs, and a joint astrometric/RV fit.
   - Literature context points to substellar, not stellar, companions at the relevant angular scale. Epsilon Eridani b is a known ~0.78 M_Jup planet at 3.48 AU; its estimated stellar reflex semimajor axis is 0.95 mas and its maximum midpoint-tangent departure over Gaia's 2.84-year baseline is about 0.66 mas. Tau Ceti has a tentative Hipparcos proper-motion anomaly consistent with a 1–2 M_Jup companion near 5 AU; that scenario gives 1.45–2.90 mas reflex semimajor axes and about 0.40–0.79 mas midpoint-tangent departure over the Gaia baseline. The much larger Gaia DR2 Tau Ceti anomaly is considered unreliable because of bright-star saturation. These are plausible contributors to the ~1 mas Gaia excess-noise values, not fitted orbits. No stellar blend is indicated by the Gaia IPD/BP/RP flags.
   - The complete 2025 61 Cygni A/B orbit and marginal parameter uncertainties have been transcribed and checked against Gaia DR3 source IDs 1872046609345556480 (A) and 1872046574983497216 (B). The projected separation matches to 0.57 mas and position angle to 0.0062 deg. The Gaia mean B-A radial-velocity difference matches the orbit to 0.10 formal sigma. The relative-proper-motion RA residual is 1.45 mas/yr (23.8 formal Gaia sigmas), but the periastron-epoch marginal uncertainty alone shifts the prediction by about 1.3 mas/yr, and both components are bright Gaia sources (G=4.77/5.45). The paper's Figure A2 gives qualitative contours for selected parameters, but no numeric full joint covariance or posterior chain is available. A bright-source-aware Gaia error model is still needed before judging the PM residual.
   - The historical Kervella et al. 2019 61 Cyg B third-body candidate implied about 3.36 M_Jup at 1.30 AU (P≈1.87 yr, reflex semimajor axis≈1.90 mas). The later 2025 study finds no significant periodic signal in the 61 Cyg relative-astrometry residuals; its dominant B RV residual is 49.043 days and appears in H-alpha/Ca II activity indicators. The candidate is therefore not confirmed, and no third-body correction is applied.
   - The 61 Cygni B epoch-RV check is complete. VizieR Table 3 provides 203 B measurements and 246 A measurements between JD 2456894.994 and 2457893.812; the B subset comprises 189 APF and 14 HIRES-post observations. Adding the published Table 6 B-instrument RVZP values gives a weighted mean orbit residual of +5.98 m/s and 3.39 m/s residual scatter (6.80 m/s weighted RMS about zero). The opposite zero-point sign leaves a ~1.44 km/s mismatch. This is a reproducibility check because the B series contributed to the published fit. A mass-weighted systemic velocity from the Gaia A/B means predicts B at -64.58485 km/s versus Gaia's -64.59354 km/s mean (residual -8.7 m/s); the corresponding A residual is +8.1 m/s. These are J2016 approximations because the Gaia means span 919 and 894 days. The older Soubiran B value (-64.248 km/s) still has no observation epoch and is not an orbital residual.
   - The 2026 preprint *Worlds Next Door V* (Sanghi et al., arXiv:2609.32893) separately finds that a candidate ~8 M_Jup companion near ~8 AU around either component is compatible with the Hipparcos-Gaia velocity anomaly, Gaia DR3 RUWE, RV completeness, imaging, and stability constraints. It remains unconfirmed and is distinct from the A/B binary orbit; the preprint adopts the 2025 A/B orbit parameters as priors, so it does not supply the missing binary-orbit joint covariance.
   - The orbit-uncertainty/reproduction review is recorded in `data/61-cygni-orbit-uncertainty-review.json`. The preferred first independent fit is HGCA-based `orvara` using the complete published RV and relative-astrometry inputs; the Hipparcos Java Tool IAD is a separate epoch-level diagnostic, not a substitute for HGCA.
   - Proxima's Alpha Centauri AB wide orbit is negligible for the parsec-scale 2026–2038 playback. With M_AB=1.988 M_sun, the inferred 2016 separation is about 12,206 AU; the estimated angular departure from the J2016 tangent is 0.098 mas by 2038 and 0.078 mas of curvature over 2026–2038. A conservative periapsis bound is 0.857 mas. No three-body correction is warranted at the current playback scale.
   - Keep the ten-star sample fixed and rectilinear propagation unchanged until the 61 Cygni relative-PM uncertainty and Epsilon/Tau astrometric residuals are sufficiently constrained. No orbital or acceleration corrections have been applied.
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
- **Every work chunk ends with a documented handoff:** the final work step of each chunk is to propose the next chunk and update this README. Record what was completed, what validation passed or failed, known limitations, and the next prioritized task. The final response for the chunk must state that next task. No chunk is complete until this handoff is committed. If no prioritized tasks remain, state "End of Planned Work.". This is a project rule, not an optional reporting preference.

## Current handoff

**Completed in the current chunk:** added and ran a source-preserving 61 Cygni A/B input acquisition pipeline for CDS J/AJ/170/52 Table 2 relative astrometry, Table 3 component radial velocities, and the exact HIP 104214 / HIP 104217 HGCA EDR3 catalogue rows. The retrieved data contain 1,358 relative-astrometry records for the 61 Cygni B relative orbit (1822.72–2021.775), 1,534 RV records (933 for A, 601 for B) across eight instrument labels, and exactly two HGCA rows with the expected Gaia EDR3 source IDs. Full VizieR columns, source URLs, retrieval times, and RV instrument identifiers are retained. The VizieR HGCA table extract has no covariance-named columns and is not the official FITS file required by `orvara`; no missing relative-astrometry correlation or cross-source covariance is invented. The acquisition workflow passed after parser/identity and artifact checks. The full Python test suite passed on the preceding pipeline revision; the latest full-suite rerun, including the new VizieR footer-parser regression test, was still running when this handoff was written. No orbit fit, orbital correction, ten-star propagation change, stellar playback rebuild, or Solar System trajectory rebuild has been performed.

**Next chunk:** obtain the official HGCA EDR3 FITS product (`HGCA_vEDR3.fits`) and validate its HDUs, column/covariance schema, and exact HIP/Gaia rows for 61 Cyg A/B. Review `orvara`'s RV and relative-astrometry input formats against the two separately preserved component RV series and the 1,358 relative-astrometry measurements; do not collapse the A/B RV curves into a single series without a model that handles both components. Build a reproducible first-pass fit configuration with `use_epoch_astrometry=False` only after the input conventions, instrument offsets, priors, and covariance assumptions are explicit. Record hashes, sampler settings, convergence checks, and posterior-predictive comparisons with the 2025 published orbit. Retrieve Hipparcos Java Tool IAD through HTOF as a separate epoch-level diagnostic, not as a substitute for HGCA. Keep the ten-star propagation unchanged until the posterior is defensible. The Epsilon Eridani author request remains in **Pending** and must be reviewed before Remaining work item 10 begins.
## Pending

Pending work is identified and scoped but is not counted as completed. Review this section before starting **Remaining work item 10 (cross-project quality and release review)**. For each pending item, decide whether it is ready to resume, still blocked, or should be reprioritized. Do not silently promote pending work to completed; move it only after its stated acceptance checks pass.

1. **Epsilon Eridani 2025 joint-orbit input acquisition and independent reproduction**
   - **Status:** waiting on external data access and the user's email to the corresponding author. The email draft has been prepared; it has not been sent by the project.
   - **Contact:** Dr. William Thompson, NRC Herzberg, `william.thompson@nrc-cnrc.gc.ca`. The full-model posterior is available by request, not as a public download.
   - **Requested materials:** posterior samples for the full joint model; parameter names and units; sampler diagnostics; model code/configuration, priors, and likelihood; astrometric input vectors and covariance matrices; the exact Hipparcos Java Tool IAD file for HIP 16537 (`H016537.d`); Hubble/FGS residual input; HGCA and Gaia DR2/DR3 covariance inputs; and the eight-instrument RV time series with epochs, uncertainties, instrument identifiers, and preprocessing.
   - **Known access blocker:** the ESA archive endpoint for `H016537.d` returned HTTP 451 in this environment. The `orbitize!` van Leeuwen (2007) re-reduction is a distinct data product and must not be substituted as though it were the paper's adopted ESA Java Tool IAD. VizieR I/311/hip2 is catalogue astrometry, not epoch-resolved IAD.
   - **Acceptance checks:** validate source identity, epoch coverage, units, uncertainties, covariance conventions, and provenance for every acquired input; reproduce the paper's Hipparcos catalogue solution from its IAD; then reproduce or independently validate the published joint posterior. Until those checks pass, the orbit remains a literature result, not a project-generated result.
   - **Project constraints:** keep the ten-star sample fixed, rectilinear propagation unchanged, and do not apply an orbital correction or rebuild the stellar playback or Solar System trajectory artifact while inputs/posterior remain unvalidated.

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


14. **Resolve and quantify the non-NSS dynamical cases**
   - Added `tools/fetch-61cyg-rv.py` and `tools/review-stellar-dynamics.py`, with raw source preservation, exact Gaia identity matching, corrected C* calculations, expanded astrometric diagnostics, orbit propagation, and a reproducible Proxima curvature bound. Artifacts: `data/61-cygni-rv-epoch.json` and `data/stellar-dynamics-review.json`.
   - Epsilon Eridani (G=3.466) and Tau Ceti (G=3.300) have C* values of -0.0322 and -0.0638. Their |C*|/sigma values of 5.38 and 10.65 are descriptive only because the published sigma-based NSS criterion is limited to G>4. RUWE is 2.7166 and 2.6343; astrometric excess noise is 1.001 and 1.107 mas with significances 1968.9 and 2114.0. Along-scan goodness-of-fit is 31.41 and 35.68; 250/256 and 349/356 AL observations are marked good. Neither has IPD multi-peak/odd-window flags, duplicated-source flags, or BP/RP blended/contaminated transits.
   - Added literature-backed planetary context. Epsilon Eridani b (0.78 M_Jup, 3.48 AU) has an estimated stellar reflex semimajor axis of 0.950 mas and a 7.05-year period; its Gaia-baseline midpoint-tangent departure scale is 0.664 mas. The Hipparcos PM anomaly (7.6±4.4 m/s) is consistent with the known planet, while the Gaia DR2 PM anomaly (5.7±13.1 m/s) is consistent with zero. For Tau Ceti, Kervella et al. 2019 report a Hipparcos PM anomaly of 11.3±4.0 m/s and discuss a possible 1–2 M_Jup companion near 5 AU. That scenario gives a 1.45–2.90 mas reflex semimajor axis and a 0.40–0.79 mas tangent-departure scale across the 2.84-year Gaia baseline. The much larger Gaia DR2 anomaly (131.9±28.2 m/s) is considered unreliable because of saturation. These are plausible substellar contributors to the Gaia residual scale, not fitted orbits.
   - Adopted the 2025 joint solution from Giovinazzi et al., *The NEID Earth Twin Survey II*, AJ 170, 52, Table 6. It gives M_B=0.6289 (+0.0092/-0.0094) M_sun, M_A=0.6771 (+0.0051/-0.0052) M_sun, M_A/M_B=1.077 (+/-0.016), a=86.76 (+0.15/-0.16) AU, P=707.1 (+4.4/-4.5) yr, e=0.4424 (+0.0057/-0.0056), i=52.99±0.12 deg, Omega=355.73±0.30 deg, omega=150.61 (+0.67/-0.68) deg, parallax=286.006±0.029 mas, mean longitude=313.66±0.33 deg at JD 2455197.5, and T_p=JD 2596496 (+1233/-1255). Table 6 publishes marginal posterior intervals and Figure A2 shows selected qualitative contours, but no numeric full joint covariance or posterior chain is available. The public CDS tables do not contain the fitted `orvara` posterior samples.
   - Checked the orbit against Gaia DR3 source IDs 1872046609345556480 (61 Cyg A/HIP 104214) and 1872046574983497216 (61 Cyg B/HIP 104217). At J2016.0, predicted relative separation is 31.59378 arcsec versus 31.59321 arcsec observed (0.57 mas residual); position-angle residual is -0.0062 deg. Nominal relative-PM residuals are +1.45 mas/yr in RA and +0.14 mas/yr in Dec. The RA residual is 23.8 times Gaia's formal pair error, but a +/-3.4-year periastron-epoch marginal shift changes predicted RA PM by about +/-1.3 mas/yr. Both stars are bright (G=4.77/5.45); published Gaia EDR3 work warns that astrometry degrades for G≲6. Without the joint posterior covariance and a bright-source-aware Gaia covariance, the PM residual has no valid combined significance. The paper also notes the Hipparcos acceleration solution for 61 Cyg A is corrupted and centers the dynamical fit on B's acceleration.
   - Reviewed the historical Kervella et al. 2019 Gaia DR2 PM-anomaly candidate around 61 Cyg B: normalized mass 2.95 (+0.83/-0.34) M_Jup AU^-1/2 at 1.30 AU, implying about 3.36 M_Jup, a 1.87-year period, ~1.90 mas reflex semimajor axis, and ~106 m/s edge-on RV semiamplitude. The 2025 paper reports no significant periodic signal in 61 Cyg relative-astrometry residuals; the dominant B RV residual is 49.043 days and appears in H-alpha/Ca II activity indicators. The candidate is not confirmed by the later follow-up and no third-body correction is applied.
   - Retrieved the 2014–2017 61 Cygni RV data from VizieR Table 3 using the actual catalogue labels `61CygA` and `61CygB`. The epoch subset contains 203 B rows and 246 A rows (189 APF and 14 HIRES-post B measurements). Adding the published Table 6 B-instrument RVZP values by addition gives a weighted mean B-orbit residual of +5.98 m/s, 3.39 m/s residual scatter, and 6.80 m/s weighted RMS about zero; the opposite sign leaves a ~1.44 km/s mismatch. These data were used in the published fit, so this is a reproducibility check, not independent validation. The mass-weighted Gaia A/B means imply a system velocity of -65.30985 km/s and a J2016 predicted B absolute RV of -64.58485 km/s, versus Gaia's -64.59354 km/s mean (residual -8.7 m/s); the A residual is +8.1 m/s. The Gaia means span 918.8 and 894.1 days, so these are reference-epoch approximations. The Soubiran B standard-star value (-64.248 km/s) has no observation epoch and remains unsuitable as an orbital residual.
   - For Proxima, the 2016 orbital phase is near apastron at an estimated separation of 12,205.7 AU (a=8.2 kAU, e=0.497, P=511 kyr). The Alpha Cen AB mass used is 1.988 M_sun. The estimated angular departure is 0.098 mas by 2038 from the J2016 tangent state, with 0.078 mas curvature across 2026–2038. A conservative periapsis bound is 0.857 mas. The 3D displacement is about 0.00013 AU, negligible for parsec-scale playback; no three-body correction was applied.
   - Kept the ten-star sample fixed, retained rectilinear propagation, and did not rebuild the Solar System trajectory artifact. The stellar pipeline passed source-identity, NSS completeness, dynamics-review, and artifact invariants. The Python suite passed **65 tests**, the structural model validation and browser JavaScript syntax check passed.
15. **Epoch astrometry and bright-source uncertainty research**
   - Added `epoch_astrometry_research_review` to `data/stellar-dynamics-review.json`, preserving the ten-star sample and unchanged rectilinear propagation.
   - Confirmed the public 2025 61 Cygni CDS release contains the target/instrument-zero-point table, 1,721 relative-astrometry measurements, and 5,895 relative-RV measurements. It does not expose the fitted `orvara` posterior chain or numerical full joint covariance. Table 6 marginal intervals and Figure A2 qualitative contours cannot be substituted for a joint covariance. A reproducible refit remains possible in principle, but has not been performed.
   - Tightened the 61 Cygni Gaia error assessment: A and B have G=4.7667 and 5.4506, both in the documented G<6 degraded-astrometry regime. The formal 23.8-sigma RA relative-PM residual is not adopted as a rejection statistic. No generic 1.37 population-level inflation or invented source-specific systematic is applied; the missing terms include per-source bright calibration, inter-source covariance, orbit/Gaia cross-covariance, and effective-epoch uncertainty.
   - Identified a materially newer Epsilon Eridani analysis: Thompson et al. 2025, AJ 170, 301, jointly models eight RV instruments and Hipparcos IAD (1990.036–1992.563), Hubble/FGS astrometric residuals digitized from Benedict et al. 2006 Figure 7 (not a raw-data FGS re-reduction), HGCA, and Gaia DR2/DR3 proper motions with shared-measurement covariance. The complete model reports 0.98 (+0.09/-0.10) M_Jup, P=7.33±0.08 yr, a=3.53±0.04 AU, and i=41 (+6/-5) deg; the authors report all proper-motion data are well fit. They also caution that bright/high-proper-motion DR2-to-DR3 processing changes may cause non-physical shifts. This is strong published evidence for the planet model against the available catalog-level acceleration constraints, but it does not directly refit the Gaia along-scan residuals behind DR3 RUWE/excess noise. The older 0.78 M_Jup context in completed work 14 is superseded. The project has not yet ingested or independently reproduced the 2025 inputs/posterior.
   - Confirmed Tau Ceti has an independent Hipparcos tangential-velocity anomaly of 11.3±4.0 m/s in Kervella et al. 2019. The proposed 1–2 M_Jup companion near 5 AU is an illustrative interpretation, not a measured orbit. The much larger Gaia DR2 anomaly (131.9±28.2 m/s) is saturation-limited and is not used as a precision constraint. A Tau Ceti-specific Hipparcos IAD extraction and validated outer-companion posterior remain outstanding.
   - References: Giovinazzi et al. 2025 (https://doi.org/10.3847/1538-3881/add922; https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52); Dravins et al. 2021 (https://doi.org/10.1051/0004-6361/202141344); Brandt 2021 (https://doi.org/10.3847/1538-4365/abf93c); Thompson et al. 2025 (https://doi.org/10.3847/1538-3881/ae0cbd); Kervella et al. 2019 (https://doi.org/10.1051/0004-6361/201834371).
   - No orbit correction was applied, no stellar sample expansion occurred, and no Solar System trajectory artifact was rebuilt. This research update has not yet been run through the full Python test suite.

16. **Tau Ceti non-NSS dynamics literature cross-check**
    - Added `data/tau-ceti-dynamics-review.json` for HIP 8102 / HD 10700 / Gaia DR3 source 2452378776434477184. The artifact separates the Hipparcos proper-motion anomaly from the unreliable saturated Gaia DR2 anomaly, the disputed short-period RV planet claims, and the still-unresolved long-period companion hypothesis.
    - Kervella et al. (2019) report a Hipparcos tangential-velocity anomaly of 11.3±4.0 m/s and show that a Jupiter analog near 5 AU is one possible explanation. This is a degenerate mass–separation interpretation, not an orbit solution. Their Gaia DR2 anomaly of 132±28 m/s is explicitly treated as unreliable for this very bright star.
    - Figueira et al. (2025) find the 20-day ESPRESSO signal becomes formally non-significant when stellar activity is modelled. Harada et al. (2025) analyse 1,692 nightly RV epochs over 29.1 years, do not recover the previously reported short-period candidates, and classify their one detected Tau Ceti Keplerian signal as a false alarm near the one-third annual harmonic. Their reported HZ limits are 4.4–6.5 M⊕ at 50% completeness and 9.5–13.9 M⊕ at 90% completeness; these are not 5-AU giant-planet limits.
    - A circular, edge-on 1–2 M_Jup companion at 5 AU around the adopted 0.783 M☉ star would have P≈12.64 years and K≈14.3–28.7 m/s. This is a scale calculation only, not a fit or a published completeness result. Although this period lies within Harada et al.'s 3–10,000 day search grid, their paper does not provide a Tau-Ceti-specific 5-AU injection-recovery limit or a joint Hipparcos/RV orbit fit. The outer-companion hypothesis therefore remains unresolved rather than confirmed or excluded.
    - **Not completed:** the original ESA Hipparcos Java Tool IAD file `H008102.d` has not been acquired or validated; the 1,692-night RV series and activity indicators have not been ingested; and the Gaia/HGCA covariance inputs have not been assembled into a joint fit. No posterior, orbital correction, or propagation change is claimed.
    - Validation: literature/provenance review only; no Python code or scientific playback artifact was changed or rebuilt. The fixed ten-star sample, rectilinear propagation, and Solar System trajectory artifact remain unchanged.


17. **61 Cygni A/B orbit uncertainty and independent-reproduction review**
    - Added `data/61-cygni-orbit-uncertainty-review.json`, distinguishing the unresolved binary-orbit covariance question from the separate proposed third companion.
    - Identified HGCA-based `orvara` as the preferred first reproduction route using complete relative astrometry, radial velocities, and cross-calibrated absolute astrometry. The documented `orvara` likelihood for a resolved Gaia secondary has assumptions about common reference frame and calibrated errors and neglects covariance between secondary proper motion and projected separation; these limitations must be exposed for the very bright A/B pair.
    - Identified HTOF's `Hip21` mode as a per-source route to the preferred Hipparcos 2007 Java Tool IAD for HIP 104214 and HIP 104217. The files have not yet been retrieved or validated. Literature on Hipparcos IAD cautions that residuals can be overfit, particularly for bright sources, and recommends HGCA as the primary orbit-fitting input.
    - Reviewed Sanghi et al. 2026 (arXiv:2609.32893), which finds an unconfirmed ~8 M_Jup companion candidate at ~8 AU compatible with the Hipparcos-Gaia anomaly and other constraints. This candidate is not the A/B orbit; the preprint adopts the 2025 A/B solution as a prior and does not provide its missing joint covariance.
    - **Not completed:** no Hipparcos IAD, full joint posterior, or joint covariance was acquired; the full CDS inputs were not re-ingested for a refit; no independent `orvara` chain was run. The ESA bulk archive was inaccessible from this environment. No orbital correction, propagation change, or playback rebuild was made.
    - Validation: repository JSON syntax and README handoff are verified after commit; no Python tests were run because no code or executable model was changed.

18. **Website project goals and development roadmap**
    - Added a public-facing Goals section describing the evidence-led interactive learning model, exploration across astronomical scales, inspectable evidence and assumptions, and scientific standards for coordinate frames, epochs, uncertainty, and provenance.
    - Added header navigation for the live explorers, Goals, and Development roadmap.
    - Implemented six accessible website-area tabs corresponding only to Remaining work items 3–8: Spacecraft, Constellations, Evidence and assumptions, Historical models, Origins and evolution, and Black holes and other phenomena. Remaining work items 1–2 are prerequisite scientific/data work, while items 9–10 are cross-project map expansion and quality/release work; these are not presented as additional website-area tabs.
    - Added keyboard tab navigation and responsive styling. No scientific data, model code, Solar System trajectory, or stellar playback artifact was changed.
    - Validation: source content was re-fetched and checked for matching tab/panel IDs and README coverage. Browser automation, runtime interaction tests, and a full deployment test have not yet been run.
    
## Project entry points
19. **61 Cygni A/B orbit-input acquisition pipeline**
    - Added `tools/fetch-61cyg-orbit-inputs.py` to retrieve CDS J/AJ/170/52 Table 2 relative astrometry, the complete Table 3 radial-velocity table for both 61 Cyg components, and exact HGCA EDR3 rows for HIP 104214 and HIP 104217 from VizieR mirrors.
    - Preserves full returned VizieR columns, source row identifiers/retrieval row indices, retrieval timestamp and query URL, and checks the exact HIP-to-Gaia EDR3 source IDs (1872046609345556480 and 1872046574983497216). The RV artifact retains A/B series separately, with per-instrument IDs; published zero-point offsets remain unapplied.
    - Added parser and identity-guard tests plus `.github/workflows/61-cygni-inputs.yml` to fetch, validate, and commit source-preserving input artifacts.
    - Acquired 1,358 relative-astrometry rows (1822.72–2021.775), 1,534 RV rows (A=933, B=601), and exactly two HGCA component rows. No missing relative-astrometry correlation or cross-source covariance is invented.

20. **Official HGCA EDR3 FITS validation and 61 Cygni orbit-fit preparation**
    - Retrieved the 19,851,840-byte `HGCA_vEDR3.fits` distribution copy from pinned `t-brandt/orvara` commit `764dae85c90c030431ebf5c722ce32e3729b28ba`. Direct CDS hostname resolution failed in the GitHub runner, so the pinned upstream distribution copy is retained as a workflow artifact rather than committed as a large binary. SHA-256: `23684d583baaa236775108b360c650e79770a695e16914b1201f290c1826065c`.
    - FITS inspection found two HDUs and 115,346 rows. Both identities validate exactly: HIP 104214 → Gaia DR3 1872046609345556480 (A), and HIP 104217 → Gaia DR3 1872046574983497216 (B). The table includes `pmra_pmdec_gaia`, `pmra_pmdec_hg`, and `pmra_pmdec_hip` within-source RA/Dec correlation coefficients. It does not include cross-source A/B covariance or orbit/Gaia posterior covariance. Full report: `data/61-cygni-hgca-fits-validation.json`.
    - Added `tools/validate-61cyg-hgca-fits.py` and `.github/workflows/61-cygni-hgca-fits.yml` to retrieve, inspect, hash, and archive the FITS plus compact validation report.
    - Added `tools/prepare_61cyg_orvara_inputs.py` and `.github/workflows/61-cygni-orvara-fit.yml`. The fit follows the 2025 paper's B-primary setup: 601 B RV measurements in `RVFile`, 1,358 relative-astrometry rows passed through unchanged as A relative to B; the 2016.000 Table 2 angle (332.5743 deg) matches the published-orbit prediction (332.5716 deg), and A's 933 RV measurements held out for predictive checks. B instrument zero points are marginalized separately, with per-instrument jitter. The 2025 Table 6 orbit initializes walkers only; it is not used as a posterior prior.
    - **Orientation correction (2026-12-02):** the earlier preprocessing assumption that Table 2's 61CygniB angles were B relative to A was incorrect. The Table 2 Star field is a target label, not a vector-origin declaration. Its J2016.000 row has rho=31.59321 arcsec and theta=332.5743 deg; the published Table 6 orbit predicts rho≈31.59499 arcsec and theta≈332.57163 deg for A relative to B. ORVARA expects the imaged companion relative to the primary, so the Table 2 angles are now passed through unchanged. The old +180-degree conversion was removed, and the posterior-analysis helper now reports A relative to B without an additional reversal.
    - Gaia component motions are checked as absolute values: HIP 104214 / Gaia 1872046609345556480 is A, HIP 104217 / Gaia 1872046574983497216 is B. A minus B is (+58.231, +93.672) mas/yr, compared with the published-orbit J2016 prediction (+56.784, +93.516) mas/yr. The configured secondary Gaia values are A's absolute PM; the HGCA primary is B's absolute PM.
    - Added `tools/validate_61cyg_orvara_preflight.py` and `.github/workflows/61-cygni-orvara-preflight.yml`. This performs a deterministic published-orbit geometry check and a likelihood-only evaluation at the Table 6 parameters, recording relative astrometry, Hipparcos, Hipparcos–Gaia, Gaia, parallax, and primary-B RV contributions. It does not run a sampler. The expensive fit workflow is now manual-dispatch only and repeats this preflight as a gate before any diagnostic MCMC run.
    - First completed preflight: [GitHub Actions run 46807791520](https://github.com/fenw1ck/Space/actions/runs/46807791520), artifact `61-cygni-published-orbit-preflight`. The published-parameter ORVARA evaluation gives relative-astrometry chi-square 12,729.97 (4.69 per coordinate), Gaia chi-square 375.61, Hipparcos 4.89, Hipparcos–Gaia 11.34, parallax 0.12, and B-RV chi-square 600.48 for 597 degrees of freedom (reduced chi-square 1.006). The RV fit is acceptable; the Gaia companion-motion residual is not yet defensible.
    - A conservative pre-sampling gate now blocks MCMC unless Gaia chi-square is at most 25, relative-astrometry chi-square per coordinate at most 5, B-RV reduced chi-square at most 2, and the other absolute-astrometry terms meet their documented screens. These are engineering stop/go thresholds, not posterior acceptance criteria. The current published-parameter evaluation fails the Gaia screen.
    - The corrected preprocessing commit inadvertently triggered fit run [46807666188](https://github.com/fenw1ck/Space/actions/runs/46807666188) before the fit workflow was changed to manual dispatch only. It is a bounded diagnostic pilot using the corrected, unrotated Table 2 angles; it is not a production posterior and does not override the likelihood gate.
    - Run #7 remains rejected. A fit workflow run was inadvertently triggered by the preprocessing commit before the manual-only trigger change was committed; it is a diagnostic pilot, not a production result. No new production chain is authorized until the likelihood-only report has been reviewed and its residuals are defensible.
    - The fit-specific HGCA copy applies the published 1.28 parallax-error inflation to HIP 104217 while preserving the retrieved official FITS unchanged. The secondary A Gaia proper-motion prior follows the published Table 5 values and retains the within-source Gaia RA/Dec correlation. The relative-astrometry rho/PA correlation is not published; zero is explicitly recorded as a working likelihood assumption.
    - A and B RV series are not concatenated. The 2025 method fits B's RV series and uses A's RV series as a residual/predictive check. The current `orvara` `relRVFile` input lacks a differential instrument-zero-point parameter for these separately calibrated series; additionally, the pinned source overwrites rather than accumulates the relative-RV chi-square in its data loop. That path is excluded from this fit pending correction and regression tests.
    - **Status: PENDING.** Completed: official HGCA retrieval/identity validation, input preparation, documented prior and instrument-offset configuration, and pre-sampling configuration validation. Pending: MCMC completion, posterior extraction, convergence diagnostics, and posterior-predictive comparison against the published 2025 orbit. A successful configuration check is not a completed fit.
    - The expensive initial configuration (30 temperatures × 100 walkers × 500,000 steps) is being superseded by a bounded diagnostic pilot: 10 temperatures × 64 walkers × 20,000 steps, thinning 10, 2,000-step burn-in, one thread, per-instrument jitter, and `use_epoch_astrometry=False`. This pilot is for likelihood and pipeline validation only; it cannot establish final posterior convergence. Four identical runs were active after successive input/test commits each triggered the expensive workflow. The expensive fit workflow is manual-dispatch only; a separate deterministic preflight workflow runs on relevant code/data changes without starting MCMC, and has a concurrency guard to prevent future duplicate fits. These already-running jobs predate the guard.
    - No posterior, convergence result, or scientific orbit revision is claimed. Keep the 2025 published orbit provisional and leave ten-star propagation, stellar playback, and Solar System trajectory artifacts unchanged until the posterior and predictive checks are defensible.
    - Added `tools/analyze_61cyg_orvara_chain.py` to summarize posterior parameters, compute split-Rhat/autocorrelation diagnostics, compare J2016.0 relative-position predictions with the published orbit, check the full relative-astrometry residuals, and use A's RVs as held-out predictive data once the chain artifact is available. The Gaia J2016.0 reference epoch is JD 2457389.0 (2016-01-01 12:00 TT); a regression test checks the independently projected published Table 6 orbit at that exact epoch. The new `.github/workflows/61-cygni-orvara-analysis.yml` workflow automatically downloads the exact successful fit artifact, runs this analysis, and archives `posterior-comparison.json` separately.
    - The full Python test suite passes (74 tests). No orbit correction, ten-star propagation change, stellar playback rebuild, or Solar System trajectory rebuild has been applied. The next step is to complete the chain, inspect convergence and posterior predictive comparisons, and only then decide whether a defensible dynamical update is warranted.

- [Live Solar System explorer](https://fenw1ck.github.io/Space/)
- [Astronomical data model](model/README.md)
- [Data ingestion and validation tools](tools/README.md)
- [Scientific data directory](data/README.md)
