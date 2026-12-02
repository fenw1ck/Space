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
