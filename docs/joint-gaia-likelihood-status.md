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

 If it fails, investigate that failure rather than relaxing the scientific model.


## Completed deterministic K=0 baseline (2026-12-02)

The optimizer integration and deterministic run are complete. Workflow [46823696838](https://github.com/fenw1ck/Space/actions/runs/46823696838) passed all stages, including 26 focused tests, input/configuration checks, published-orbit geometry preflight, 12 optimizer starts, provenance generation, artifact upload, and durable prerelease publication. Pinned ORVARA commit: `764dae85c90c030431ebf5c722ce32e3729b28ba`. Repository source commit: `f84a625b1a125bbb3cc231f4e3782d5fb2ab6d1c`. No sampler was invoked.

Best solution: (-2\ln L=15,342.197389) up to constants; (M_B=0.6286221\,M_\odot), (M_A=0.6768043\,M_\odot), (a=86.76571\,\mathrm{AU}), (e=0.4419767), (i=52.98652^\circ), (\omega=150.5770^\circ), (\Omega=355.7517^\circ), mean longitude (313.6630^\circ) at JD 2455197.5. The best point is interior with no bound hits.

All 12 starts report optimizer success and relative-function-reduction convergence, but they do not converge to one solution. Objective differences from the best, by start 0–11: 0, 15,503,045.476, 611.138, 568.646, 610.610, 59.272, 851.989, 372.470, 738.384, 19.884, 121.529, and 851.975. Start 1 reaches mass and semimajor-axis upper bounds and is an extreme poor-fit boundary solution; starts 2 and 8 reach the ascending-node lower bound. Starts 0, 5, 9, and 10 form a recognizable cluster, but their objective differences remain material. Global-optimum stability is not established.

Best-fit block diagnostics: Gaia joint A/B chi-square 750.976 (8 observables); Hipparcos PM 4.829 (2); HGCA PM 27.303 (2); relative astrometry 12,327.350 (2,714 observables; 4.54 per coordinate). Primary-B RV chi-square 600.476 across 601 measurements/four instruments, with profiled jitters 2.075, 2.615, 9.189, and 3.109 m/s. The report does not decompose Gaia into separate A and B observable contributions. Relative RV is excluded because the two RV series have independently calibrated zero points and the pinned ORVARA relative-RV input does not represent their differential zero point safely. (K=0) is an explicit independent-source assumption, not a measured covariance result.

Durable archive: [release 61-cygni-joint-likelihood-K0-46823696838](https://github.com/fenw1ck/Space/releases/tag/61-cygni-joint-likelihood-K0-46823696838), asset `61-cygni-joint-likelihood-baseline.tar.gz`, SHA-256 `dd4614a6aaa535149f5b59a82bcecf540738764213c8ad666490d48116054951`. Actions artifact ZIP SHA-256: `78a7d5c583599e0b45c9585e271abbece263fac42ae005c136f63edf74c1839f`; temporary artifact expires 2027-03-02. The tarball includes the full optimizer report, input files, manifest, provenance, Gaia covariance audit, and preflight record. Provenance identifies source commit, workflow run, pinned ORVARA revision, and that no sampler was invoked.

**Next step:** resolve the aggregate Gaia chi-square and high relative-astrometry chi-square by adding per-observable Gaia residual/contribution diagnostics and relative-astrometry residual summaries; verify these against the matched native reference and covariance transformations. Reassess the low-objective cluster and poor/boundary basins without altering the established optimizer settings. Only then test source-supported covariance alternatives. MCMC remains paused.


## Joint Gaia residual diagnostics and covariance sensitivity (2026-12-02)

**Implementation completed:** `tools/joint_gaia_likelihood.py` now reports all eight Gaia observable residuals at the shared nuisance MLE. It provides marginal standardized residuals and symmetric-whitened squared contributions; the latter sum to the correlated Gaia-block chi-square, while the marginal z-scores are explicitly non-additive. Relative astrometry now has separation and position-angle residual summaries, standardized residual summaries, the 20 largest per-epoch chi-square contributions, and a direct per-row versus expanded-quadratic consistency check. Position-angle residuals are converted from radians to milliarcseconds correctly. These diagnostics run only for the final best-fit evaluation, not during every optimizer objective call.

**Reference and covariance tests:** the focused runtime suite checks the eight-observable covariance Jacobian transformation, zero-cross-source matched Gaia PM equivalence to the two native ORVARA PM blocks, the native relative-astrometry residual convention, and equality of the per-row relative-astrometry chi-square with the likelihood block to floating-point cancellation tolerance. The focused tests passed in workflow [46830623071](https://github.com/fenw1ck/Space/actions/runs/46830623071). The test also verifies that the published 1.37 companion-A PM inflation changes the joint likelihood.

**Covariance alternatives:** the formal Gaia DR3 within-source covariance remains the baseline. A diagonal-only covariance is evaluated as a fixed-orbit diagnostic approximation, not a preferred model. The source-supported alternative applies the published 1.37 inflation to companion A's PM standard deviations and associated covariance rows/columns while preserving the published correlations. The optimizer workflow runs a separate 12-start refit under that alternative. Cross-source A/B covariance and relative-astrometry rho/PA correlations remain unavailable in the retrieved source data; no arbitrary values are substituted.

**Local-solution interpretation:** the original 12-start run still does not establish a unique global optimum. Starts 0, 5, 9, and 10 form the closest low-objective group, but their objective differences range from 0 to 121.529 and their primary-mass and eccentricity estimates remain spread. Start 1 is an extreme upper-bound solution; starts 2 and 8 hit the ascending-node lower bound. The optimizer success flag is not treated as proof of global convergence.

**Run status:** workflow [46830623080](https://github.com/fenw1ck/Space/actions/runs/46830623080) completed both the formal-covariance and 1.37 companion-A covariance 12-start optimizations. The two reports and provenance are archived in the Actions artifact and durable release. No sampler has been invoked, and the ten-star propagation and published orbit remain unchanged.

**Next step:** resolve the remaining scientific inputs that limit the likelihood—especially unavailable cross-source A/B Gaia covariance, the source-derived relative-astrometry rho/PA correlation, and epoch uncertainty—then reassess the local basins with those terms represented. Keep MCMC paused until the residual structure and basin stability are defensible.


## Completed 61 Cygni covariance-sensitivity optimizer (2026-12-02)

Workflow [46830623080](https://github.com/fenw1ck/Space/actions/runs/46830623080) completed successfully, including both the formal Gaia DR3 covariance 12-start baseline and the separate 1.37 companion-A PM covariance refit. No sampler was invoked. Both reports are retained in the Actions artifact [15581380900](https://github.com/fenw1ck/Space/actions/runs/46830623080/artifacts/15581380900) and durable prerelease [61-cygni-joint-likelihood-K0-46830623080](https://github.com/fenw1ck/Space/releases/tag/61-cygni-joint-likelihood-K0-46830623080).

- Formal covariance: best objective 15,342.197389; 12/12 optimizer starts report success. The best solution is interior, but other starts include a pathological boundary solution (start 1: both masses and semimajor axis at upper bounds, argument at 2π, mean longitude at 0) and near-lower-bound ascending-node solutions (starts 2 and 8). Starts 0, 5, 9, and 10 form the best low-objective cluster (deltas 0, 59.272, 19.884, and 121.529); these are not identical parameter solutions.
- 1.37 PM inflation: best objective 15,026.308768; 10/12 starts report success; two starts terminate abnormally (starts 5 and 6). The best solution is interior, but starts 1, 4, 8, 10, and 11 reach or approach parameter bounds; notably, start 11 is +314.965 with the ascending node very near its lower bound. The next best local solution is +224.600, followed by +278.894 and +314.965. This is not evidence of a unique global optimum.
- The orbital parameters of the two best solutions are very close (mass_B 0.628622 vs 0.628516 M_sun; mass_A 0.676804 vs 0.676877 M_sun; semimajor axis 86.76571 vs 86.76840 AU; eccentricity 0.441977 vs 0.442119). The raw objective difference (-315.889) must not be interpreted as a model-selection statistic because the covariance and its determinant change in the alternative.
- Gaia joint chi-square decreases from 750.976 to 469.487. Companion-A PMRA remains the dominant Gaia residual: marginal standardized residual 23.65 to 17.91 sigma (residual 1.307 to 1.356 mas/yr). PMDec_A remains 5.77 to 4.29 sigma. The 1.37 inflation reduces but does not resolve the Gaia discrepancy.
- Independent relative-astrometry chi-square remains 12,327.350 to 12,310.465 for 2,714 coordinates (about 4.54 per coordinate). The largest per-epoch contributions remain concentrated at 1961.706, 1932.870, 2018.675, and 2019.648. The zero rho/PA correlation remains a working assumption because the source table provides marginal errors only.

**Archive verification:** the Actions ZIP digest is `sha256:23dca3fb4397bb5a0c8cf497a7dad3c91b35a56ad9b9674a26cb9b1f7719379d`. The durable tarball digest is `sha256:1695062c760aaee6377b9da1a595d16da7d7b63467797e5281d1115310827a42`, matching the GitHub Release asset digest. Every retained file hash in the provenance manifest was recomputed from the tarball and matched. The provenance identifies repository commit `29f235660af555d88d40a53beac5003b8d8de3e6`, pinned ORVARA commit `764dae85c90c030431ebf5c722ce32e3729b28ba`, and `sampler_invoked=false`.

**Interpretation:** covariance sensitivity is now quantified, but the companion-A Gaia PMRA residual remains very large and the relative-astrometry residual structure is still concerning. Local-basin stability is not established by the multi-start runs. Keep the published 2025 orbit provisional, keep MCMC paused, and do not alter the ten-star propagation.
