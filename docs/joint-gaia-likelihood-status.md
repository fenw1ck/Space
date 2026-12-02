# Joint Gaia likelihood implementation status

## Covariance layer

The standalone covariance core uses each source's retrieved Gaia DR3 5x5
covariance. The unavailable cross-source covariance is represented by an
explicit standardized 5x5 sensitivity matrix K. K=0 is the baseline
independence assumption; +/-0.25 I are hypothetical sensitivity scenarios,
not measured Gaia correlations.

The current transform retains eight observables in this order:

1. A-B relative east position at J2016.0
2. A-B relative north position at J2016.0
3. Gaia parallax for A
4. Gaia parallax for B
5. Gaia PMRA and PMDec for A
6. Gaia PMRA and PMDec for B

Within-source position/parallax/proper-motion covariance is propagated into
the eight-dimensional covariance. The two parallaxes remain separate
measurements but are constrained by the orbit model to one shared physical
parallax. A covariance inflation factor scales covariance by its square; the
helper refuses a second application when the caller marks the input as
already inflated. This is a guardrail, not proof that the published 1.37 factor
applies to every covariance block.

## Integration blockers established by source inspection

The Gaia DR3 positions of the two 61 Cyg components at J2016.0 reproduce the
2016 relative-astrometry entry (separation difference about -0.0026 mas;
position-angle difference about 0.00036 degrees). This is strong evidence
that the catalogue-position difference and that 2016 relative-astrometry
datum are the same underlying measurement. They must not both contribute
independent position information. Before the joint position likelihood is
activated, the 2016 relative-astrometry row must be excluded or its shared
measurement covariance must be modeled. Other relative-astrometry epochs
remain subject to their own provenance checks.

Pinned ORVARA source inspection shows that `calcL` jointly marginalizes
parallax and barycentric proper motion while evaluating RV, relative
separation/PA, Hipparcos PM, HG PM, Gaia PM, Gaia parallax, and (where
present) Gaia acceleration/jerk terms. Adding the new joint Gaia term on top
of `calcL` would double-count the existing Gaia PM/parallax terms. Integration
must therefore replace those terms inside the objective while retaining the
non-Gaia contributions and a consistent nuisance-parameter treatment.

ORVARA's Gaia mission PM predictions are derived from mission-window samples,
not simply instantaneous central-epoch velocities. For 5/7-parameter Gaia
solutions, the source code uses RA sample indices 0..2 and Dec indices 3..5;
the PMs are endpoint differences divided by the mission duration. The
companion prediction uses the corresponding companion-offset arrays. Any
joint design matrix must preserve this mission-averaged PM convention and
confirm which model arrays correspond to HIP 104217 (primary B) and HIP 104214
(resolved companion A). Relative-position signs must also be tested against
ORVARA's Thiele-Innes convention before connecting the generic design matrix.

## Validation status

The covariance and nuisance-parameter primitives have unit tests committed,
but no test execution result is available. The optimizer has not been run
with the joint likelihood. The 1.37 inflation mapping between the Gaia source
covariance, HGCA calibration, and published uncertainties remains unresolved.
No deterministic multi-start report has been generated or scientifically
inspected. The sampler remains disabled.

## Required next integration sequence

1. Establish and encode the 2016 relative-astrometry/Gaia-position overlap so
   it is never counted twice; retain only independently sourced epochs.
2. Add explicit tests for ORVARA's A/B position and PM signs, units, and
   mission-window averaging.
3. Implement an objective that replaces, rather than supplements, ORVARA's
   Gaia PM/parallax likelihood while preserving RV, Hipparcos, HGCA, and
   independent relative-astrometry contributions.
4. Reconcile the 1.37 inflation against the actual covariance provenance.
5. Run covariance, zero-cross-covariance equivalence, and objective component
   tests; then run baseline and alternative cross-source covariance
   optimizations and inspect deterministic multi-start stability.
6. Reconsider MCMC only after the deterministic likelihood is validated.

Cross-source K scenarios remain sensitivity assumptions, not measured
correlations. The published orbit must not be rejected from the nominal Gaia
residual alone.


## Verified ORVARA component convention (source-level; tests committed, not run)

In the pinned `calc_offsets` implementation, `model.dRA_G` and
`model.dDec_G` receive the primary's reflex orbit. For this fit the primary
is 61 Cyg B (HIP 104217). When the resolved companion is enabled,
`model.dRA_G_B` and `model.dDec_G_B` receive the companion's reflex orbit,
61 Cyg A (HIP 104214), with the opposite sign and mass-ratio scaling
`-mpri/msec` relative to the primary arrays. Thus the joint observable
A-minus-B position is companion-A minus primary-B, not the reverse.

For the 5/7-parameter no-epoch-astrometry path used by the current optimizer,
the Gaia sample layout is RA indices 0,1,2 and Dec indices 3,4,5 at
`(-T/2, 0, +T/2)`. Relative position is evaluated at the central sample
(RA index 1; Dec index 4). Each component's Gaia mission-mean PM is its own
endpoint difference divided by the full mission duration T. These predictions
are orbital offsets in AU and AU/year; multiplying by the shared parallax in
mas gives mas and mas/year. The new pure extraction helper encodes this
layout and has synthetic sign/index/mass-ratio tests.

This establishes the sign mapping from the pinned source code, but it does
not establish a passing test run or validate runtime array contents from the
installed ORVARA build. The Gaia-position/2016-relative-astrometry overlap
remains excluded from the prospective joint position likelihood until the
optimizer's data-ingestion path can explicitly omit that epoch.


## Shared nuisance assembly (implementation scaffold; not yet an ORVARA adapter)

The likelihood primitives now expose additive sufficient statistics for any Gaussian block sharing ORVARA's nuisance vector (parallax, barycentric_pmra, barycentric_pmdec). For a block y = X beta + noise, the stored quantities are X.T C^-1 X, X.T C^-1 y, y.T C^-1 y, and logdet(C). Independent blocks are added first and the shared three-dimensional nuisance vector is marginalized once. This avoids independently marginalizing ORVARA's non-Gaia terms and then adding a separately marginalized Gaia likelihood.

The relative_astrometry_nuisance_statistics helper expands ORVARA's correlated separation/position-angle residual into the same parallax-only quadratic. It recognizes decimal-year epochs or Julian dates, requires exactly one row at J2016.0 within the configured tolerance, and excludes that row. The row is not silently retained if the duplicate cannot be identified unambiguously. The covariance normalization is retained for each surviving separation/PA pair.

The remaining assembly inputs are now well-defined:
- Hipparcos and HGCA PM blocks: two-observable Gaussian blocks with source covariance and ORVARA orbital PM coefficients.
- Relative astrometry: the parallax-only block above, excluding J2016.0.
- Joint Gaia A/B block: the eight-observable covariance and orbital design already defined in this module.
- RV and relative-RV likelihoods: retain ORVARA's existing offset/jitter treatment as independent additive likelihood terms.

**Important limitation:** this is not yet wired into the optimizer. ORVARA's calcL is a Cython routine that owns its nuisance normal equations internally; its Data covariance arrays and relative-astrometry arrays are private Cython fields. The current optimizer still calls native calcL unchanged. A Python integration adapter must therefore reconstruct the non-Gaia PM covariance blocks from the selected HGCA FITS record, use ORVARA's public model proper-motion and relative-astrometry accessors, and reproduce the existing RV/relative-RV terms. It must then combine all blocks with the joint Gaia term before one marginalization. No optimizer result or zero-cross-covariance equivalence has been claimed.

The ORVARA relative-astrometry input is read as columns (epoch, separation, separation_error, PA_deg, PA_error, rho_PA, planet_id), with optional trailing columns. The optimizer must generate a filtered copy of this input for the new likelihood path, removing only the single J2016.0 row after validating the duplicate; it must not mutate the source file. The original native calcL baseline remains available for the required zero-cross-covariance equivalence comparison.
