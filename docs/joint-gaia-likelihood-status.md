[object Object]

## ORVARA adapter layer (implementation scaffold; runtime integration pending)

The adapter now has pure functions to:
- construct the eight Gaia observables and transformed covariance from the two Gaia source audit records, with an explicit standardized cross-source matrix;
- extract the J2016.0 relative position and the A/B mission-averaged Gaia PM coefficients through ORVARA's public Model.return_relsep(), Model.return_PAs(), and public PM attributes;
- reconstruct the Hipparcos/HGCA 2x2 PM covariance from the corresponding HGCA FITS row;
- assemble Gaia, Hipparcos PM, HGCA PM, and independent relative-astrometry sufficient statistics, then marginalize the common (parallax, barycentric PMRA, barycentric PMDec) vector once;
- reproduce the pinned ORVARA RV zero-point marginalization from returned model RV arrays and raw RV inputs.

The pinned ORVARA source confirms the relative-astrometry expansion already implemented: with dPA = model_PA - observed_PA, its normal-equation RHS has the positive rho * model_separation * dPA term, while the chi-square has the negative 2*rho*(model_separation*parallax-observed_separation)*dPA term. The helper's signs match that source. ORVARA defines PA as atan2(relative_east, relative_north), so the adapter uses east = separation*sin(PA), north = separation*cos(PA). The unique J2016.0 row supplies the Gaia position prediction and is excluded from the independent relative-astrometry block.

The RV adapter reproduces the pinned calcL expression up to constants, including its current relative-RV loop behavior: chisq_relRV is assigned on each iteration rather than accumulated, so only the final relative-RV datum contributes. This is retained solely for a like-for-like reference path; it is a source-level behavior that should be reported and reviewed separately rather than silently changed during this integration.

**Critical equivalence qualification:** setting the new cross-source matrix K to zero does not, by itself, make the new full likelihood identical to native ORVARA. Native calcL uses the HGCA Gaia PM covariance for primary B, the separate companion-A PM covariance, one HGCA parallax prior, and the J2016.0 relative-astrometry datum. The joint likelihood instead uses the two Gaia DR3 5x5 source covariances (including their within-source position, parallax, and PM correlations), both source parallaxes, and the A-minus-B Gaia position while excluding the duplicated J2016.0 relative-astrometry datum. K=0 removes only cross-source covariance; it does not remove these differences in covariance provenance or data representation. Therefore a valid zero-cross-covariance check must first compare like-for-like overlapping normal equations (Hipparcos/HGCA PM, Gaia PM under matched covariance, and shared nuisance marginalization), then separately test the position/parallax replacement against its explicit data model. It would be misleading to demand numerical equality of the two full objectives without reconciling these different inputs.

**Not yet completed:** this is still not wired into the deterministic optimizer. No ORVARA runtime adapter test, native-equivalence test, Python test run, or optimizer run has been performed. The new tests are committed but unexecuted. Before optimizer use, the next code change must add a runtime comparison harness using the exact pinned ORVARA installation and a matched-input reference objective; the test must report both overlapping-component equivalence and the deliberate position/parallax likelihood replacement separately.
