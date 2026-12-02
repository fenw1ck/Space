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
