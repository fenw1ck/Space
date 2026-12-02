# Joint Gaia likelihood status — 61 Cygni A/B

## Runtime adapter and reference calculation

**Pinned runtime:** ORVARA commit `764dae85c90c030431ebf5c722ce32e3729b28ba`.

The joint likelihood now connects directly to live ORVARA `Data`, `Model`, and `Params` objects through `orvara_runtime_joint_likelihood`. It is called after ORVARA's orbital, RV, relative-RV, offset, and mission-averaged PM model calculations. It does not free or mutate those objects.

The adapter replaces the native Gaia PM and parallax contributions with one eight-observable Gaia A/B block:
1. A-minus-B east position at J2016.0
2. A-minus-B north position at J2016.0
3. Gaia parallax A
4. Gaia parallax B
5–6. Gaia PMRA/PMDec A
7–8. Gaia PMRA/PMDec B

The full within-source 5x5 covariance matrices are transformed into the eight-observable covariance. The standardized cross-source matrix is explicit; (K=0) is the baseline assumption, not a claim that Gaia measured zero cross-source covariance. Hipparcos PM and HGCA PM remain as separate non-Gaia blocks. The independent relative-astrometry block excludes exactly one J2016.0 row. RV and relative-RV terms are retained.

## Matched native reference

`native_orvara_astrometric_reference_statistics` reconstructs the pinned native `calcL` astrometric normal equations from live ORVARA objects. It retains the native HGCA parallax prior and all relative-astrometry rows, including J2016.0; it is a reference implementation, not the replacement likelihood.

The focused tests establish:
- With (K=0) and matched source PM covariance inputs, the four-observation joint Gaia PM projection reproduces the two independent native ORVARA Gaia PM sufficient-statistics blocks.
- The combined Gaia-PM, Hipparcos-PM, HGCA-PM, and relative-astrometry nuisance normal equations agree under the same matched inputs.
- The independent RV expression reproduces the pinned ORVARA RV zero-point/jitter calculation. An end-to-end synthetic runtime test compares the reconstructed native astrometric objective plus RV term directly against (-2,mathrm{calcL}).
- The replacement has eight Gaia observables, two parallax measurements, and a J2016.0 Gaia position row; the duplicated J2016.0 relative-astrometry row is excluded. Hipparcos/HGCA PM observation counts and the retained relative-astrometry count are checked separately.

The nuisance vector in the new implementation is expressed in milliarcseconds, while native ORVARA uses arcseconds. The objective therefore applies the fixed (6\ln(1000)) determinant offset when reporting the equivalent native parameterization. This is a coordinate-unit conversion, not an uncertainty inflation.

The correlated relative-astrometry expansion was checked against the pinned source and corrected. With ΔPA = model PA − observed PA, the native residual term is (-2\rho(m\varpi-y)\Delta PA/(\sigma_s\sigma_{PA})). Its expanded constant term is (+2\rho y\Delta PA/(\sigma_s\sigma_{PA})), and the nuisance RHS term is (+\rho m\Delta PA/(\sigma_s\sigma_{PA})). The code and a direct regression test now use these signs.

## Equivalence boundary and caveats

A full new-objective scalar is not expected to equal native `calcL` at (K=0). Native ORVARA uses the HGCA Gaia PM covariance for B, a separate companion-A PM covariance, one HGCA parallax prior, and the J2016.0 relative-astrometry datum. The joint model uses both Gaia DR3 5x5 source covariances, both source parallaxes, the Gaia A−B position, and excludes the duplicated J2016.0 row. (K=0) removes only cross-source covariance; it does not make those different observations and covariance products identical. The valid equivalence result is the matched-input overlap test, with the position/parallax replacement tested separately.

The pinned ORVARA `calcL` relative-RV loop assigns `chisq_relRV` rather than accumulating it, so only the final relative-RV datum contributes. The adapter preserves that behavior for like-for-like reference calculations. This is a source-level behavior that must be reviewed separately before any proposed correction.

## Deterministic optimizer integration and baseline run

`tools/optimize_61cyg_orvara_likelihood.py` now calls `orvara_runtime_joint_likelihood` in place of native `calcL`. It supplies an explicit zero 5x5 standardized cross-source matrix (K=0), preserves the existing orbital parameterization, bounds, deterministic multi-start initializations, and profiled RV jitter treatment, and uses the already-tested pinned-ORVARA model calculations. It loads the Gaia A/B audit JSON, official fit-specific HGCA FITS, relative-astrometry text input, and primary-B RV input. Before optimization it validates Gaia source IDs, required files, exactly one HIP 104217 row, the relative-astrometry schema, and exactly one J2016.0 duplicate. It does not invoke MCMC.

The report records the marginalized joint astrometric and RV objectives separately; Gaia, Hipparcos PM, HGCA PM, and independent relative-astrometry block chi-square, covariance log determinant, and observation counts at the shared nuisance MLE; per-instrument RV profiled zero points, jitters, chi-square, and objective contributions; all starting-point outcomes; parameter bounds and boundary hits; and the K=0 assumption.

**Validation:** focused tests passed again in run [46823223619](https://github.com/fenw1ck/Space/actions/runs/46823223619): `tests/test_joint_gaia_likelihood.py` and `tests/test_orvara_joint_runtime.py` — **26 passed**. Python compilation, ORVARA input preparation, configuration checks, and published-orbit geometry preflight passed in run [46823007539](https://github.com/fenw1ck/Space/actions/runs/46823007539). Its first optimizer invocation failed before the first likelihood evaluation because an Astropy `FITS_record` does not provide `.copy()`. The code now converts the selected HGCA row to a field dictionary. Run [46823223700](https://github.com/fenw1ck/Space/actions/runs/46823223700) reached the optimizer but was cancelled by a subsequent workflow update before producing a retained result. Retry [46823406157](https://github.com/fenw1ck/Space/actions/runs/46823406157) exposed a workflow dependency omission: `orvara.main` imports `emcee`, `ptemcee`, and HTOF at module import time even when the sampler is not invoked. The workflow was corrected to install the complete pinned ORVARA runtime dependencies. Current retry: [46823696838](https://github.com/fenw1ck/Space/actions/runs/46823696838).

**Not yet established:** no deterministic best-fit solution, successful starting-point count, local-optimum agreement, boundary assessment, or final likelihood decomposition has been retained. The optimizer result is not scientifically assessed. MCMC remains paused.

**Next step:** complete run [46823406157](https://github.com/fenw1ck/Space/actions/runs/46823406157), retrieve and inspect its full report, and assess the baseline solution before any covariance expansion. If it fails, investigate that failure rather than relaxing the scientific model.
