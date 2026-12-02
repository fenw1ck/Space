# Joint Gaia likelihood implementation status

A standalone covariance core is being added for the 61 Cygni A/B analysis.
It uses each source's retrieved Gaia DR3 5x5 covariance. The unavailable
cross-source covariance is represented by an explicit standardized 5x5
sensitivity matrix K. K=0 is the baseline independence assumption; +/-0.25 I
are hypothetical sensitivity scenarios, not measured Gaia correlations.

The six-observable transform is (A-B east, A-B north, A pmra, A pmdec,
B pmra, B pmdec). It retains position/proper-motion and parallax cross terms
inherited from each source covariance.

An uncertainty multiplier f scales covariance by f squared. The helper
refuses a second application when the caller marks the input as already
inflated. This is a guardrail, not proof that the published 1.37 factor applies
to every covariance block. The mapping between Gaia catalogue covariance,
HGCA calibration, and the published 1.37 treatment must be resolved before
the optimizer is scientifically validated. In particular, do not inflate
HGCA errors that already carry the factor a second time.

This core does not yet replace ORVARA calcL, combine the six-dimensional
residual with the orbit model, or generate a deterministic multi-start
optimization report. Those integration and validation steps remain required.
The sampler remains disabled.
