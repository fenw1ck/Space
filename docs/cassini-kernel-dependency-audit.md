# Cassini mission-year kernel dependency audit

**Status (2026-12-02):** the existing 2017 RU and operational-R source/DAF inventories remain validated. This document scopes the next archive-wide retrieval and dependency-validation stage. It does not claim that the 21 mission-year meta-kernels or all their dependencies have yet been downloaded or audited. No numerical Cassini states have been imported.

## Authoritative yearly meta-kernel set

The NAIF archive publishes annual files named \`cas_YYYY_vVV.tm\`. Its \`mkinfo.txt\` states that the highest version for a given year supersedes all earlier versions, and that the latest yearly meta-kernels may be loaded together in chronological year order. The directory index as inspected on 2026-12-02 lists these latest versions:

| Mission year | Latest version |
|---|---|
| 1997 | \`cas_1997_v24.tm\` |
| 1998 | \`cas_1998_v24.tm\` |
| 1999 | \`cas_1999_v24.tm\` |
| 2000 | \`cas_2000_v26.tm\` |
| 2001 | \`cas_2001_v27.tm\` |
| 2002 | \`cas_2002_v26.tm\` |
| 2003 | \`cas_2003_v28.tm\` |
| 2004 | \`cas_2004_v28.tm\` |
| 2005 | \`cas_2005_v29.tm\` |
| 2006 | \`cas_2006_v28.tm\` |
| 2007 | \`cas_2007_v26.tm\` |
| 2008 | \`cas_2008_v24.tm\` |
| 2009 | \`cas_2009_v21.tm\` |
| 2010 | \`cas_2010_v20.tm\` |
| 2011 | \`cas_2011_v19.tm\` |
| 2012 | \`cas_2012_v16.tm\` |
| 2013 | \`cas_2013_v14.tm\` |
| 2014 | \`cas_2014_v10.tm\` |
| 2015 | \`cas_2015_v10.tm\` |
| 2016 | \`cas_2016_v08.tm\` |
| 2017 | \`cas_2017_v05.tm\` |

Retrieve and preserve each original text file byte-for-byte. Record URL, byte count, SHA-256, version, retrieval timestamp, literal \`PATH_SYMBOLS\`, \`PATH_VALUES\`, and the exact ordered \`KERNELS_TO_LOAD\` entries. Resolve each path symbol without changing the original source text. Deduplicate downloads by resolved archive path, but preserve every occurrence and load position in each annual list.

## Kernel families required by the archive meta-kernels

NAIF's \`mkinfo.txt\` describes the annual lists as including:

- latest archived LSK;
- latest generic PCK and Enceladus PCK;
- project FK, rocks FK, dynamic-frames FK, and MIMI FK;
- latest archived IK for each instrument;
- final reconstructed spacecraft SCLK;
- selected satellite and planetary SPKs, including merged cruise SPKs where applicable;
- post-mission uniform-reconstruction spacecraft SPKs in the later annual files;
- predicted and operational reconstructed spacecraft CKs, with reconstructed CKs listed later and therefore taking precedence where coverage overlaps;
- CDA, MIMI/LEMMS, and CAPS CKs;
- low-resolution global Enceladus DSK.

The archive guidance says no ISS c-smithed CKs are included because their coverage is sparse, and no EK files are included because they are generally unnecessary for the intended SPICE applications. Do not silently add either family to the baseline.

**PCK warning:** NAIF explicitly warns that the generic PCK in the yearly meta-kernels does not contain every parameter present in Cassini-specific PCKs, and that some common parameters differ. The application must identify whether a Cassini-specific PCK is required; loading the generic PCK alone is not proof that every body-orientation or shape parameter is correct.

## Reconstruction families and load-order boundaries

Keep the existing operational-R and post-mission-RU baselines distinct.

- The operational NAV R-series order already audited for terminal-year coverage is the project-defined composition of the R entries from \`cas_2016_v06.tm\` followed by \`cas_2017_v03.tm\`.
- The latest annual files \`cas_2016_v08.tm\` and \`cas_2017_v05.tm\` use RU spacecraft products for the relevant late-mission coverage.
- Do not load R and RU spacecraft reconstructions together as though they were one coherent trajectory solution.
- Preserve the exact order from each source meta-kernel. Across files, later-loaded kernels have higher priority; within a DAF file, later segments have higher priority where applicable.
- Predicted and reconstructed CKs are a separate priority case explicitly documented by NAIF: reconstructed CKs are listed later and take precedence, while predicted CKs may fill gaps.

The three merged cruise SPKs identified in the existing inventory must be included in the archive-wide deduplicated SPK inventory, even where they are repeated in multiple yearly meta-kernel lists. Their exact DAF segment coverage and provenance must be retained.

## Validation sequence before state import

1. **Retrieval and completeness:** retrieve all 21 latest annual meta-kernels; resolve every listed path; verify every referenced kernel exists; preserve source bytes and hashes; identify missing, obsolete, or path-symbol anomalies.
2. **SPK DAF audit:** for every distinct SPK, record segment name/order, target, center, frame, SPK type, exact ET start/stop, comments/provenance, and file checksum. Compute within-file and cross-file overlaps using the actual annual load order.
3. **CK DAF audit:** record CK segment instrument/frame IDs, reference frame, CK type, time bounds, angular-velocity availability, and SCLK ID. Determine coverage and precedence separately for predicted, reconstructed spacecraft, CDA, MIMI/LEMMS, and CAPS CKs.
4. **LSK time conversion:** load the exact LSK selected by the meta-kernel and test known UTC-to-ET and ET-to-UTC conversions, including a leap-second boundary. Record the kernel hash and round-trip residuals.
5. **FK/PCK frame validation:** load the required FK and generic plus mission-specific PCKs. Enumerate the frame graph and validate expected frame IDs and representative transforms with \`pxform\`/\`sxform\`. Do not assume an SPK segment's frame from the FK.
6. **SCLK/CK validation:** verify ET-to-SCLK and SCLK-to-ET conversions using the final reconstructed SCLK. At selected epochs inside and around CK coverage intervals, query CK attitude with the required CK and compare the returned frame/coverage against DAF metadata. Test gap and overlap boundaries explicitly.
7. **IK validation:** load the relevant instrument kernels and validate instrument IDs, frame associations, and field-of-view definitions. An IK load alone does not prove that the corresponding CK attitude is available at a chosen epoch.
8. **Small numerical-state sample:** only after the above passes, query a deliberately small set of Cassini states at epochs spanning cruise, early Saturn operations, and late mission. Compare state vectors against independently executed SPICE queries using the same documented kernel selection and epoch/frame conventions. Preserve both query inputs and outputs, tolerances, and kernel manifests.

The state sample must not be imported into the playback artifact until time, frame, clock, attitude, and independent-query checks pass. The existing validated 2017 RU/R archive and checksums remain immutable baselines.

## Sources

- [NAIF Cassini annual meta-kernel directory](https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/extras/mk/)
- [NAIF Cassini meta-kernel guidance, mkinfo.txt](https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/extras/mk/mkinfo.txt)
- [NAIF Cassini SPICE archive overview](https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/aareadme.htm)
- [NAIF SPICE kernel relationships and production overview](https://naif.jpl.nasa.gov/naif/Ancillary_Data_Production_v2.pdf)
