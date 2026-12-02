# Scientific data directory

Only canonical, validated data bundles belong here.

- Preserve original source files separately from normalized records when licensing permits.
- Every imported fact must retain its source record and method.
- Never replace an existing measurement merely because a newer value is available; append a new measurement and retain the older record with its provenance.
- Do not add numerical values until the source, units, uncertainty, epoch, method, and applicable reference frame have been checked.
- Candidate or disputed objects must be labeled as such; do not promote candidates to confirmed objects by ingestion alone.

The first populated catalog will be added after the ingestion adapters and source-selection criteria have been reviewed.


## 61 Cygni Gaia covariance

- `61-cygni-gaia-dr3-astrometric-covariance.json` preserves the Gaia DR3 5-parameter astrometric rows and full within-source covariance matrices for components A and B (exact Gaia source IDs are recorded in the file).
- The derived 6×6 covariance for relative position plus both absolute proper motions explicitly assumes zero cross-source A/B covariance; it is diagnostic and is not yet substituted into the ORVARA likelihood.
- The file records the ADQL query, TAP endpoint, retrieval timestamp, Gaia DR3 reference epoch, covariance parameter order and units, and the comparison with the J2016.000 relative-astrometry anchor.
