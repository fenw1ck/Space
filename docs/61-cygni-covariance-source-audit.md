# 61 Cygni covariance-source audit

**Status (2026-12-02):** the deterministic K=0 formal-covariance and 1.37 companion-A proper-motion covariance-sensitivity optimizer runs are complete and archived. This document records the remaining source-acquisition and uncertainty-model gaps. It does not change the published 2025 orbit, the ten-star propagation, or the sampler gate. MCMC remains paused.

## 1. Cross-source Gaia A/B covariance

The Gaia DR3 astrometric covariance artifact in this repository contains the full within-source five-parameter covariance for each component and an assembled relative-astrometry diagnostic. Its assembled joint matrix assumes zero cross-source covariance because Gaia's retrieved source catalogue does not provide the A/B block.

The Gaia DR3 documentation distinguishes within-source from between-source correlations. Within-source correlations are provided in the archive; between-source and general correlations are much harder to calculate and are not supplied as source-pair covariance matrices in the release. The documentation describes empirical estimates from spatial correlations of astrometric residuals and quasar samples.

The 61 Cygni components are separated by approximately 31.593 arcsec (0.00878 degree), so small-angle spatial correlations are relevant in principle. However, the pair is exceptionally bright (Gaia G approximately 4.77 and 5.45), while the published empirical spatial-correlation work is largely based on quasar samples. A quasar-derived covariance is therefore not a measured source-specific covariance for this pair.

Required treatment:

- Search for any source-specific Gaia processing or calibration information that can constrain the pair's joint error.
- Reproduce the published empirical angular covariance functions at the pair separation, preserving their sample, magnitude, and validity limitations.
- If no source-specific cross-covariance is available, report a documented sensitivity family rather than inserting a single guessed correlation coefficient.
- Keep the zero-cross-source-covariance result labelled as the current diagnostic baseline, not as a complete joint Gaia solution.

## 2. Relative-astrometry rho/PA covariance

Giovinazzi et al. (2025), Section 2.2, state that most relative astrometry comes from the Washington Double Star (WDS) catalogue. Their cleaning procedure applies program-level selection criteria and internally calibrates poorly reported uncertainties. For each observational program, the paper fits separate second-order polynomials to separation and position angle, estimates the residual scatter, and iteratively removes observations exceeding three sigma in either coordinate. The final 61 Cygni sample contains 1,358 measurements.

The paper's Table 2 gives program identifiers, observation counts, epoch ranges, and average separation and position-angle uncertainties, with references for the observing programs. The machine-readable relative-astrometry table supplies epoch, rho, e_rho, theta, and e_theta, but does not supply a per-row observing-program identifier or rho/PA covariance. Thus the table does not define a full two-dimensional measurement covariance for each observation.

Required treatment:

- Reconstruct the mapping from each retained Table 2 measurement to its WDS record, observing program, and original publication.
- Retrieve original source material for the programs that dominate the residual structure, as well as representative modern programs.
- For each source, determine whether the reported uncertainty is in rectangular coordinates, polar coordinates, or derived from an internal scatter estimate; preserve the source's actual convention.
- Derive rho/PA covariance only where the original measurement model or paired residuals support it. If it cannot be recovered, mark it unknown and retain explicit sensitivity cases; do not silently set it to a measured zero.
- Preserve source identifiers and row-level provenance in any revised data artifact.

The USNO WDS documentation states that its data-request service can provide all data, notes, and references for a requested double star. The WDS catalog itself is a compilation of means, so source-level covariance may still require the original observing publications or records.

## 3. Epoch uncertainty

The published machine-readable table stores observation epochs as decimal Julian years, generally to three decimal places, but does not publish a separate epoch-uncertainty column. The half-unit rounding interval for a value printed to 0.001 year is approximately 0.0005 year (0.183 day); this is only the numerical rounding interval of the published epoch, not a measured uncertainty in the original observation time.

Required treatment:

- Recover the original date/time precision and time convention for each observing program where possible.
- Distinguish the original observation-time uncertainty from the decimal-year rounding applied during compilation.
- Do not convert the printed decimal precision into a physical timing error without source evidence.
- Treat mission/catalogue reference epochs (including Gaia J2016.0) separately from the time distribution of the underlying observations and from the epoch at which a proper-motion estimate is effectively referenced.
- Where a source does not report timing uncertainty, mark it unknown and test a transparent, bounded sensitivity model only if a defensible bound can be established.

## 4. Sampler and propagation boundary

The completed optimizer comparisons show that the companion-A proper-motion inflation reduces but does not eliminate the Gaia residual, while the relative-astrometry residual structure remains substantial. The multi-start results do not establish a unique global optimum. These results do not justify advancing to MCMC before the missing covariance structure is assessed.

- Keep the published 2025 orbit unchanged as the literature baseline.
- Keep the ten-star propagation unchanged; do not apply a binary-orbit correction.
- Keep MCMC paused.
- Do not represent a sensitivity assumption as a measured covariance or epoch error.

## Sources

- Giovinazzi et al. (2025), *The NEID Earth Twin Survey. II. Dynamical Masses in Seven High-acceleration Star Systems*, especially Section 2.2 and Table 2: https://doi.org/10.3847/1538-3881/add922
- CDS/VizieR machine-readable tables: https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52
- Gaia DR3 documentation, “Correlations in the Gaia data”: https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_quality/ssec_cu3ast_quality_corr.html
- USNO Washington Double Star Catalog, data and references: https://crf.usno.navy.mil/wds/
- USNO WDS FAQ, question 14 on requesting all data, notes, and references: https://crf.usno.navy.mil/wdscfaq


### Pulkovo 2014–2019 source overlap: a high-priority covariance issue

A primary source-data cross-check has identified a likely dependency between two separately listed programs in the 2025 relative-astrometry table:

- Program 39 contains 130 observations over 2014.542–2019.725 and is attributed to Izmailov et al. (2021), whose 61 Cygni orbit analysis uses the Pulkovo 26-inch refractor series through 2019.
- Program 40 contains six observations over 2014.687–2019.648 and is attributed to Izmailov et al. (2020).
- The Pulkovo 2014–2019 machine-readable source has a nightly-position table (`table1.dat`) and a six-row annual-average table (`table2.dat`). Its ReadMe explicitly describes Table 1 as single-night positions and Table 2 as average annual positions; the annual table's N column is the number of observation nights. For WDS 21069+3845 AB / ADS 14636, Table 1 spans 2014.542–2019.725 and Table 2 has six annual positions spanning 2014.687–2019.648. The counts, epoch ranges, and average uncertainties match the two programs in Giovinazzi et al. (2025).

This is strong evidence that the six annual-average points are derived from the same Pulkovo nightly observations represented by the 130-point series. They must not be treated as six independent measurements in addition to the nightly data unless their joint covariance is explicitly modeled. The exact row correspondence, the one-night difference between the 131 source nightly records and the 130 retained program-39 records, and the averaging weights must be reconciled before another optimizer run. A safe provisional comparison is to retain the nightly series and omit the six derived annual means, while preserving the original published data and reporting the alternative as a diagnostic rather than changing the published 2025 orbit.

The Pulkovo paper also reports a simultaneous 2019.782 comparison between its PUL26 refractor and the independent MTM-500 telescope. Their position angles differ by 0.153 degrees at a separation of about 31.835 arcsec, corresponding to roughly 0.084 arcsec in the tangential direction; the authors attribute the difference to a telescope-related systematic. This is evidence for an instrument-level systematic term, not a direct estimate of rho/PA random-error correlation.

The Pulkovo source schema provides paired nightly `theta` and `rho`, separate `sigma_theta` and `sigma_rho`, and separate single-frame tangential/radial scatter fields. It does not provide a rho/theta covariance term. Its position angles are referred to the equinox of the observation epoch, not J2000; Giovinazzi et al. (2025) describe undoing the Pulkovo precession correction to maintain continuity across programs. Reproduce that transformation explicitly when matching rows.

Sources:
- Pulkovo 2014–2019 ReadMe: https://izmccd.puldb.ru/vds4/ReadMe
- Pulkovo nightly positions: https://izmccd.puldb.ru/vds4/table1.dat
- Pulkovo annual-average positions: https://izmccd.puldb.ru/vds4/table2.dat
- Izmailov et al. (2020), *Astronomische Nachrichten*, 341, 762: https://doi.org/10.1002/asna.202013815
- Izmailov et al. (2021), *Astrophysics*, 64, 160: https://doi.org/10.1007/s10511-021-09677-0
- Giovinazzi et al. (2025), Table 2 and Section 2.2.2: https://doi.org/10.3847/1538-3881/add922


### Direct Pulkovo source reconciliation and residual covariance

The original Pulkovo source files have now been retrieved and reconciled against the 2025 machine-readable relative-astrometry table. The audit is reproducible in tools/audit_61_cygni_pulkovo_source.py; its original source files, row mapping, report, and checksums are preserved in the successful [GitHub Actions artifact](https://github.com/fenw1ck/Space/actions/runs/46865751861).

- Pulkovo Table 1 contains **131** single-night 61 Cygni AB positions. Table 2 contains **six** annual-average positions. The six Table 2 observation-night counts are 27, 27, 12, 6, 33, and 26, summing to 131.
- The 2025 machine-readable table contains **130** of the 131 nightly positions and all six annual means. The unmatched nightly source row is epoch **2018.600**. It is absent from the retained 2025 nightly series but contributes to the published annual means.
- The six annual means are not independent measurements. Recomputing each annual position from the original nightly data with inverse-variance weights \(w_i=1/\sigma_i^2\), separately for rho and theta, reproduces all six published annual positions to better than 0.0001 arcsec and 0.0001 degrees. This confirms that the annual values are aggregates of the nightly observations.
- The simple inverse-variance standard errors \(\sqrt{1/\sum_i w_i}\) do **not** reproduce all six published annual-mean errors. Their error calculation or additional scatter/systematic term remains to be reconstructed.
- Based on the source-table average errors, the six annual means carry approximately **94.3 nightly-observation equivalents in rho** and **54.4 in PA** under an independent-error likelihood. Including them as independent points alongside the nightly series could nearly double the effective weight of this Pulkovo material.

For one coordinate \(x\), if \(\bar{x}=\sum_i w_i x_i/\sum_i w_i\), the random-error covariance between a nightly observation and its annual mean is \(\operatorname{Cov}(x_i,\bar{x})=w_i\sigma_i^2/\sum_j w_j\). Under inverse-variance weights this reduces to \(1/\sum_j w_j\). The six annual means therefore require a joint covariance with their contributing nightly positions, not six independent likelihood terms. The 2018.600 night must also be represented in that aggregation because it is absent from the 130-point cleaned nightly series but contributes to the six means. The safe sensitivity case is to retain the 130 nightly points and omit the six derived means; this does not alter the published 2025 orbit.

#### Source-derived rho/PA residual correlation

The direct calculation uses all 131 original Pulkovo nightly observations, fits separate linear, quadratic, and cubic trends, and standardizes paired residuals by their reported per-night errors:

| Trend | Fit | Raw residual correlation | Standardized residual correlation |
|---|---|---:|---:|
| Linear | Unweighted | +0.292 | +0.079 |
| Quadratic | Unweighted | +0.295 | +0.074 |
| Cubic | Unweighted | +0.279 | +0.078 |
| Linear | Inverse-variance | +0.282 | +0.069 |
| Quadratic | Inverse-variance | +0.274 | +0.077 |
| Cubic | Inverse-variance | +0.277 | +0.066 |

The raw residual correlation is not the measurement-error correlation because the observations are heteroscedastic. The standardized residual correlation is consistently small and positive, approximately **+0.07**, across these fits. The same analysis on the 130 nightly rows retained in the 2025 table gives +0.0657 to +0.0787, so the omitted 2018.600 point does not drive the result. This is a source-derived diagnostic, not yet a production covariance: the standardized residual RMS remains above one (about 1.33 in rho and 1.21 in theta), the Pulkovo paper reports additional systematic errors, and a block/bootstrap uncertainty assessment is still needed.

The Pulkovo paper defines its epoch field as \(T=2000+\) decimal year; the raw value 14.542 means 2014.542. Table 2's paper note defines N as observation nights, although the online ReadMe byte description labels it CCD frames. The audit preserves this metadata discrepancy. The paper states that annual means use weights based on errors from nightly CCD-image processing, which is consistent with the inverse-variance reconstruction of the published mean positions. The reported annual-mean error formula remains unresolved.

### Gaia EDR3 proper-motion covariance benchmark

The Gaia DR3 documentation confirms that the archive supplies within-source covariance but not the required A/B source-pair covariance. A useful, explicitly non-source-specific benchmark is the empirical EDR3 proper-motion covariance function reported by Vasiliev et al. (2021, MNRAS 505, 5978):

`V_mu(theta) = 400/(1 + theta/0.3 deg) + 300 exp(-theta/12 deg)`

in `(microarcsec/year)^2`. At the measured A/B separation of 31.593207 arcsec (`theta = 0.00877589 deg`), this gives `V_mu = 688.4 (microarcsec/year)^2`, or a common-mode scale of `0.02624 mas/year`.

Using that value as a diagonal cross-source covariance for each matching proper-motion component gives illustrative correlation coefficients of approximately 0.482 for pmRA and 0.467 for pmDec, based on the retrieved within-source standard errors. The corresponding relative proper-motion uncertainties would change from approximately 0.0610 to 0.0484 mas/year in pmRA and from 0.0612 to 0.0487 mas/year in pmDec.

This is a sensitivity benchmark only, not a measured 61 Cygni covariance:

- Vasiliev & Baumgardt's model is inferred from Gaia EDR3 globular-cluster samples. They report a reasonably consistent proper-motion covariance amplitude across their tested magnitude ranges, but do not establish its applicability to exceptionally bright G < 6 field stars such as 61 Cygni or to this mixed 5p/6p source pair.
- The model concerns spatial covariance of proper-motion systematics in cluster samples. Treating its value as the cross-covariance of this individual field-star pair is itself a sensitivity assumption. It does not provide the complete cross-source position, parallax, or position/proper-motion covariance blocks required for a full joint A/B covariance.
- Component A has a six-parameter Gaia solution (`astrometric_params_solved = 95`), while B has a five-parameter solution (`astrometric_params_solved = 31`). The cluster benchmark is not a matched calibration for this mixed solution pair.

Use the zero-covariance baseline and scaled versions of this benchmark as sensitivity cases, with positive-semidefinite checks on the complete joint matrix. Do not insert the full benchmark as the measured covariance or change the optimizer baseline until the source/magnitude applicability has been assessed.

### Gaia EDR3 parallax cross-source sensitivity

The Gaia DR3 documentation explicitly distinguishes within-source covariance from between-source and general correlations, and states that the latter are not supplied in the catalogue. Empirical spatial-covariance studies therefore provide sensitivity models, not a source-pair covariance measurement.

At the 31.593207 arcsec A/B separation, two published small-separation parallax covariance amplitudes give a useful scale check:

- Vasiliev & Baumgardt (2021) report \(V_\varpi(0)\simeq 50\ \mu\mathrm{as}^2\) for their bright 5-parameter cluster sample (\(13<G<18\)); the covariance amplitude rises for fainter samples.
- Maíz Apellániz et al. (2021) derive \(V_\varpi(0)\simeq 106\ \mu\mathrm{as}^2\) from LMC and quasar information.

Using these zero-separation amplitudes as illustrative cross-source covariances, the current Gaia parallax errors (A: 0.05990 mas; B: 0.02894 mas) imply correlations of approximately **0.029** and **0.061**, respectively. The relative-parallax uncertainty changes from 0.06652 mas under zero cross-source covariance to approximately 0.06577 mas and 0.06491 mas. Thus the parallax term is less sensitive than the proper-motion term under these benchmarks.

These amplitudes are not calibrated for the exceptionally bright G < 6 61 Cygni pair, and the Vasiliev cluster estimate uses 5-parameter sources rather than this mixed 6p/5p pair. The values are sensitivity bounds only. They do not resolve cross-source position covariance or cross-parameter blocks between the two stars.

### Epoch precision boundary

For the Pulkovo 2014–2019 observations, the published decimal-year epoch is recorded to 0.001 year. This implies a numerical rounding half-width of 0.0005 year (0.1826 day); if rounding error is modelled as uniform, its standard uncertainty is 0.000289 year (0.1054 day). This is a quantization-only bound, not a reported physical observation-time uncertainty. The Gaia J2016.0 catalogue reference epoch is a defined reference epoch and should not receive an additional independent timing error. For all other historical observing programs, the original date precision and time convention must be recovered before assigning epoch uncertainty.

At the Gaia J2016.0 epoch, the relative proper-motion vector from the two source solutions has magnitude about 110.3 mas/year. Using this only as a local scale, the Pulkovo epoch-rounding standard uncertainty corresponds to at most about **0.032 mas** of angular displacement. That is much smaller than the roughly 10 mas nightly Pulkovo separation errors. This is not a substitute for source-specific timing metadata, and the Gaia J2016.0 reference epoch itself is defined rather than uncertain.


Additional sources:
- Vasiliev et al. (2021), *Gaia EDR3 view on galactic globular clusters*, MNRAS 505, 5978: https://doi.org/10.1093/mnras/stab1475
- Maíz Apellániz et al. (2021), *Validation of the accuracy and precision of Gaia EDR3 parallaxes with globular clusters*, A&A 649, A13: https://doi.org/10.1051/0004-6361/202140418
- Gaia DR3 documentation, correlations in the Gaia data: https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_quality/ssec_cu3ast_quality_corr.html


The direct source audit estimates that the six annual means represent approximately 94.3 nightly-observation equivalents in rho and 54.4 in PA. Their positions are reproduced by inverse-variance aggregation of the 131 nightly source rows. They must not be treated as independent of the nightly series.


### Pulkovo source metadata clarification

The original Pulkovo paper states that its epoch field is \(T = 2000 + \text{decimal year}\); for example, 14.542 means 2014.542. This conversion is now explicit in the source-audit script. The paper also clarifies that Table 1 contains single-night positions and Table 2 contains annual-average positions; its Table 2 note defines N as the number of observation nights. The online ReadMe's byte-by-byte description instead labels Table 2 N as CCD frames. The audit records this metadata inconsistency rather than silently choosing one interpretation.

The paper says annual positions use weights based on errors derived during nightly CCD-image processing, but does not state a complete numerical formula in the table description. The source audit therefore tests inverse-variance reconstruction against all six published annual means and their reported errors; it does not assume that formula is correct in advance. The paper additionally warns that observed-minus-calculated residuals often substantially exceed the listed observational errors, consistent with possible systematic errors. This supports keeping instrument/systematic uncertainty separate from the random rho/PA covariance estimate.


The residual-correlation result is insensitive to the 2018.600 omission: the 130 retained nightly rows give standardized residual correlations from +0.0657 to +0.0787, essentially the same as the 131-row range. Reconstructing the 2018 annual mean from only the 32 retained 2018 nights changes the published mean by \(+7.33\times10^{-5}\) arcsec in rho and \(+2.21\times10^{-4}\) degrees in theta. The difference is small, but confirms that the retained nightly subset alone does not exactly generate the published annual mean.


### Full cross-source covariance: what the public Gaia release can and cannot identify

The source-level audit confirms that 61 Cyg A has astrometric_params_solved=95 (six-parameter solution) and B has astrometric_params_solved=31 (five-parameter solution). The five published astrometric parameters for each source have their own within-source covariance matrices. A's additional pseudocolour parameter is not part of the five-parameter astrometric state used in the current relative-position model.

The Gaia DR3 documentation makes a critical distinction:

- The catalogue supplies within-source correlations, derived while neglecting between-source correlations.
- Gaia DR3 does not supply the A/B between-source covariance or the general cross-parameter covariance block.
- Its empirical DR3 between-source investigation is based on quasar samples. It does not provide a source-specific covariance for this exceptionally bright pair.

The available spatial-covariance studies therefore support only parameter-specific sensitivity benchmarks (notably parallax and proper motion). They do not identify the full \(5\times5\) A-to-B cross-covariance matrix. In particular, they do not determine cross terms such as position–parallax, position–proper-motion, parallax–proper-motion, or RA–Dec between the two different sources. The previous PM and parallax values remain sensitivity cases and must not be combined into a purportedly measured full covariance.

A mathematically admissible sensitivity family can be parameterized as
\[
\Sigma_{AB}=\Sigma_A^{1/2}R\Sigma_B^{1/2},
\]
where \(R\) is a dimensionless cross-correlation matrix with spectral norm no greater than one. This guarantees that the assembled block covariance is positive semidefinite when the marginal blocks are positive definite. It does not make any chosen \(R\) physically measured. A diagonal \(R\) reproduces same-parameter-only sensitivity; off-diagonal elements are additional unconstrained assumptions. No single full A/B covariance should be adopted until source-specific Gaia processing information or a defensible empirical calibration for bright field stars becomes available.

### Pulkovo rho/PA covariance and annual means

The direct source audit establishes that all six annual means are computed from the 131 nightly positions in the original Pulkovo table. The 2025 retained nightly series contains 130 of those positions; the omitted 2018.600 night still contributes to the annual mean. Consequently, the six means are statistically dependent on the nightly series.

If the annual means are represented as a linear aggregation \(m=A y\) of nightly measurements \(y\), then their covariance is not an independent block:
\[
\operatorname{Cov}(y,m)=\Sigma_y A^\mathsf{T},\qquad
\operatorname{Cov}(m)=A\Sigma_y A^\mathsf{T}.
\]
Stacking both the nightly points and derived means as independent observations double-counts information and creates a singular or near-singular joint likelihood. The safe likelihood choice is to use the nightly observations only, or use annual means only, unless the exact aggregation operator and full covariance are carried through. The existing 2025 orbit data remain untouched.

The source publishes separate marginal uncertainties for rho and theta, plus radial and tangential scatter fields, but no per-night rho/theta covariance. The approximately +0.07 standardized residual correlation is a property of residuals after a chosen trend fit;

The fitted residual correlation is small relative to its sampling uncertainty. For \(n=130\)–131 paired nightly residuals and \(r\simeq0.07\), the approximate Fisher-\(z\) 95% interval is **about -0.10 to +0.24**. This interval is only a rough diagnostic because the residuals are time-ordered and the fitted trend consumes degrees of freedom; serial correlation would widen it further. The present data therefore do not establish a non-zero rho/PA measurement-error correlation. The appropriate production status is **unknown**, with \(r=0\) and modest positive/negative alternatives retained as sensitivity cases rather than interpreting +0.07 as a measured value.
 it is not by itself a measurement-error covariance. Model mismatch, unmodelled instrument systematics, and correlated measurement errors can all contribute. Retain it as a diagnostic and test sensitivity separately; do not insert +0.07 as a measured covariance.

### Epoch precision inventory

All 1,358 decimal-year values in the 2025 relative-astrometry table are serialized to exactly three decimal places. This establishes the precision of the compiled table, not the precision of the original observations. For the Pulkovo 2014–2019 source, the original nightly and annual tables likewise publish decimal years to three places, and no clock-time uncertainty is given in the source metadata.

For the remaining historical programs, the machine-readable 2025 table does not retain per-row program identifiers or original timestamps. It is therefore not possible to map each of the 1,358 epochs to its original publication and establish the source's time convention from this table alone. A source-by-source epoch inventory requires the missing observing-program-to-row crosswalk and original source records. Until recovered, record the compiled 0.001-year quantization as a data-format fact, and keep physical epoch uncertainty unknown rather than assigning 0.0005 year as an observation-time error.


## 5. Gaia DR3 processing-level constraints on cross-source covariance

A review of the Gaia DR3 processing documentation establishes a useful distinction between the published catalogue covariance and the covariance that would be needed for the 61 Cygni pair.

- AGIS is not one monolithic least-squares solution over every catalogue source. A primary-source solution jointly adjusts selected source astrometry with spacecraft attitude and instrument calibration; the remaining sources receive secondary solutions using the attitude, calibration, and global parameters fixed from the primary solution.
- The catalogue's five-parameter covariance describes the source-level solution uncertainty. It does not provide the cross-source block between 61 Cygni A and B, nor the covariance of the common attitude/calibration solution propagated into both stars.
- Therefore, the original processing architecture makes a common-mode contribution physically plausible, but does not determine its magnitude or sign from the released source records. In particular, it is not valid to infer a pair-specific covariance simply from the fact that the stars were observed by the same spacecraft.
- The six-parameter versus five-parameter solution flags identify different source solution models (including the pseudo-colour dimension); they do not by themselves establish whether either star was an AGIS primary or provide its normal-equation block.

A source-specific reconstruction would require DPAC/internal processing products identifying each source's primary/secondary status, its observation/transit membership and solution version, the relevant source normal-equation blocks, and the covariance (or a recoverable normal matrix) for shared attitude, calibration, and global parameters. The required pair covariance would then be obtained from the joint inverse normal system or by propagating the common-parameter covariance and source/common-parameter cross terms. Public Gaia DR3 catalogue fields and published processing documentation do not contain these pair-specific quantities. This is now a concrete data-access request to DPAC/ESA, not an additional computation that can be completed from the public source catalogue alone.

The Gaia DR3 documentation explicitly describes the primary/secondary split and the fixed attitude/calibration inputs to secondary solutions: https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_proc/ . The processing documentation also describes the transit-level AstroElementary inputs and pre-processing: https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_proc/ .

## 6. Historical observing-program crosswalk: present limit and acquisition route

The 2025 CDS/VizieR relative-astrometry table contains 1,358 selected 61 Cygni rows, but its published row schema contains only target, epoch, separation, position angle, and marginal errors; it has no WDS observation identifier, observing-program identifier, observer, instrument, or reference code. Matching a row by epoch and rounded rho/theta is therefore a candidate match, not a traceable source identity. Program epoch ranges overlap, so assigning every row by range alone would be ambiguous.

A source-level crosswalk is confirmed for the Pulkovo material: the 130 retained nightly observations correspond to Giovinazzi et al. (2025) program 39 (Izmailov et al. 2021), and the six annual means correspond to program 40 (Izmailov et al. 2020). The annual means are derived from the nightly measurements and must not be treated as independent observations. This confirms one duplicated-data dependency but does not solve the remaining historical programs.

The authoritative next source is the USNO Washington Double Star Observation Catalog record for WDS 21069+3845 (ADS 14636). USNO states that its data-request service supplies all measures, notes, and references for a particular double star, typically within 24 hours. Request the complete measures, notes, and references for WDS 21069+3845 / ADS 14636, including original WDS reference codes and any unpublished-measure notes. Official request instructions: https://crf.usno.navy.mil/request ; WDS catalog description and ancillary reference files: https://crf.usno.navy.mil/wdstext . Once received, cross-identify by epoch, rho, theta, and reference code, preserving ambiguity where multiple source rows coincide. Do not publish a complete program crosswalk until each retained row has a source-backed match or an explicit unresolved status.
