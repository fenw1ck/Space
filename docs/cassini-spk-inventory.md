# Cassini operational reconstructed SPK inventory and frame policy

**Status:** source-file retrieval, exact meta-kernel parsing, SPK segment metadata extraction, and operational-R/RU overlap precedence are validated; numerical trajectory ingestion remains pending.

## Source snapshot

Primary archive volume: NAIF/PDS Cassini SPICE dataset CO-S/J/E/V-SPICE-6-V1.0, volume COSP_1000.

- Archive overview: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/aareadme.htm
- SPK-specific file naming and provenance guide: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/data/spk/spkinfo.txt
- SPK directory listing: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/data/spk/
- Annual meta-kernel directory: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/extras/mk/
- Meta-kernel precedence notes: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/extras/mk/mkinfo.txt
- Frame kernel directory: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/data/fk/
- Latest listed Cassini FK: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/data/fk/cas_v44.tf

The archive directory and kernel metadata were reviewed on 2026-12-02. The SPK documentation was published 2024-02-01. The PDS dataset record gives the mission coverage as 1997-10-15 through 2017-09-15.

## Spacecraft SPK inventory

The SPK directory contains three merged cruise products followed by the operational Cassini Navigation-team reconstructed SCPSE sequence.

| Product family | Filename / nominal coverage | Interpretation |
|---|---|---|
| Launch merged cruise | `co_1997288_97318_launch_v1.bsp`, 1997-10-15 to 1997-11-14 | Merged solar-system and spacecraft states; spacecraft component attributed to Cassini NAV source `000331R_SK_LP0_V1P32` |
| Interplanetary cruise merged | `co_1997319_99311_i_cru_v1.bsp`, 1997-11-15 to 1999-11-07 | Merged cruise states; spacecraft components cite Cassini NAV products |
| Outer cruise merged | `co_1999312_01066_o_cru_v1.bsp`, 1999-11-08 to 2001-03-07 | Merged cruise states; documentation says the source spacecraft ephemeris is `010420R_SCPSE_EP1_JP83` |
| Operational reconstructed SCPSE | Files named `[delivery date][version][R]_SCPSE_[start YYDOY]_[end YYDOY].bsp`; directory listing begins `041014R_SCPSE_01066_04199.bsp` and continues through `171214R_SCPSE_17224_17258.bsp` | Cassini NAV operational reconstructions; event-coded envelope 2001 day 066 through 2017 day 258 |

The operational SCPSE listing contains many successive files with overlapping event boundaries. Representative intervals show the segmentation pattern: `041014R_SCPSE_01066_04199`, `041219R_SCPSE_04199_04247`, and late-mission files `170720R_SCPSE_17061_17104`, `170811R_SCPSE_17104_17117`, `171017R_SCPSE_17117_17146`, `171024R_SCPSE_17146_17177`, `171031R_SCPSE_17177_17224`, and `171214R_SCPSE_17224_17258`. The YYDOY filename bounds are event identifiers/nominal coverage labels, not a substitute for the exact ET coverage in each SPK segment.

The directory also contains other SPK families that must not be mistaken for the spacecraft trajectory:
- `*AP_RE_*` are predicted outer-satellite ephemeris products (the P token is prediction); not the operational spacecraft reconstruction.
- `*P_IRRE_*` / `*AP_IRRE_*` / related `IRRE` files are irregular-satellite ephemerides.
- `180628RU_SCPSE_*` and `200128RU_SCPSE_*` are post-mission uniform reconstructions. They are alternatives, not the operational NAV baseline.

### Naming exceptions and provenance distinctions

The SPK guide explicitly records four reconstructed files with the version and type tokens swapped in their names:
- `050105RB_SCPSE_04247_04336.bsp`
- `050414RB_SCPSE_05034_05060.bsp`
- `050513RB_SCPSE_05097_05114.bsp`
- `061129RB_SCPSE_06292_06308.bsp`

These are archive naming exceptions, not predicted products. Their PDS labels and internal SPK comments must be retained and checked rather than relying on a filename-only parser.

The `RU` uniform reconstruction was produced after the mission. NAIF's SPK documentation says feedback indicated it was not better than the operational reconstruction, so the RU products were retained in the archive but not placed in the archive meta-kernels. They must not silently replace the operational NAV sequence.

## Kernel precedence

NAIF's meta-kernel guide defines these rules:

1. Within one SPK file, later segments have higher priority over earlier segments for the same target where their intervals overlap.
2. Across loaded files, the file loaded later has higher priority for overlapping target/time coverage.
3. The archive's yearly meta-kernels list files in intended priority order; for overlapping body coverage, the later-listed SPK is higher priority.
4. If multiple versions of a yearly meta-kernel exist, the highest version supersedes earlier versions. The directory currently lists `cas_2017_v05.tm` (modified 2026-06-10) as the latest 2017 yearly meta-kernel.
5. The archive meta-kernel guidance explicitly orders reconstructed CKs after predicted CKs, so reconstructed attitude takes precedence while predicted CK coverage may fill gaps. This is a CK rule; do not assume it defines SPK priority without inspecting the SPK list.

For the first reproducible baseline, use the archive's latest appropriate yearly meta-kernel(s) and record the expanded ordered file list exactly. Do not load all duplicate SPKs ad hoc. If the implementation loads a custom SPK subset instead, its order must be explicit and tested at overlap epochs.

## Reference frames and time systems

The latest listed Cassini frames kernel is `cas_v44.tf`, published in the archive on 2026-06-11; its internal text-kernel version is CASSINI_FRAMES V4.4.0. It defines the Cassini spacecraft and instrument frame graph. In particular:
- `CASSINI_SC_COORD` (NAIF ID -82000) is a CK frame relative to inertial `J2000`.
- Cassini ISS NAC and WAC instrument frames are `CASSINI_ISS_NAC` (-82360) and `CASSINI_ISS_WAC` (-82361), fixed relative to `CASSINI_SC_COORD`.
- The FK includes additional instrument, antenna, dynamic, and articulated frames; it cautions that some instrument paths depend on CK availability and that conflicting CKs require care.

Important distinction: the FK spacecraft-frame graph is not proof that every SPK segment is expressed in J2000. The reference-frame ID for each SPK segment must be read from the segment metadata/comment area (SPACIT/COMMNT or CSPICE inspection). Record target ID, center ID, frame ID, SPK data type, and exact ET start/stop for every segment used. If a requested output frame differs from a segment frame, transform using the matching frame kernels and CK/PCK coverage; do not relabel coordinates.

Time conversion and geometry require the corresponding LSK. SPK use requires LSK; project-defined or non-inertial frame use also requires applicable FK and PCK. Spacecraft-clock image times require the matching SCLK. ISS camera geometry additionally requires the appropriate CK and IK. Record kernel names, versions, checksums, and exact load order.

## Pre-ingestion audit procedure

Before importing any numerical Cassini state:
1. Obtain the latest yearly meta-kernel(s) for the requested coverage and inspect their exact ordered kernel lists.
2. Inventory each candidate operational NAV SPK using SPICE utilities (`brief`, `spacit`, `commnt`) or CSPICE: target/center IDs, frame ID, data type, exact ET coverage, segment count/order, comment provenance, and source delivery/version.
3. Compare each file's actual segment coverage with filename YYDOY labels and PDS labels. Detect gaps and overlaps at segment level; event-code adjacency alone is insufficient.
4. Resolve duplicate/revision overlaps using the official meta-kernel ordering, and record which segment supplies each queried epoch. Never infer priority from lexicographic filename order.
5. Confirm the required LSK, SCLK, FK, PCK, CK, and IK dependencies for the chosen state and image geometry.
6. Check selected epochs on both sides of every overlap and at mission-phase boundaries against SPICE state queries and independent archived navigation documentation.
7. Save a machine-readable inventory with source URLs, retrieval time, SHA-256 checksums, exact file order, segment metadata, and validation results.

**Ingestion boundary:** this is an archive-level inventory and policy, not a validated numerical trajectory. No Cassini states have been imported into `trajectory-playback.json`, and no browser artifact has been changed.


## Latest terminal-year meta-kernel: inventory status

The NAIF archive directory index confirms that `cas_2017_v05.tm` is the latest 2017 meta-kernel version listed: modified 2026-06-10 16:31 UTC, size 7.9 kB. Earlier versions `v01` through `v04` are superseded. The directory lists the analogous latest yearly files through `cas_2016_v08.tm`; the 2017 file is the terminal-year set for the archive's last mission year. NAIF's general meta-kernel guidance says to use the latest version for each year and load yearly meta-kernels in chronological order for multi-year coverage.

The archive's `mkinfo.txt` (publication date 2024-02-01) says that the kernel order inside each meta-kernel determines precedence, with the latest-listed kernel taking priority. It specifically says overlapping satellite SPKs use the later-listed SPK for higher priority. For CKs, both final predicted and operational reconstructed orientation kernels are included, with reconstructed CKs listed later and taking precedence; predicted CKs can fill reconstructed-CK gaps. It also warns that the generic PCK may not contain all Cassini-specific constants and may differ for parameters present in both files.

**Retrieval limitation:** the directory index and `mkinfo.txt` are readable, but the NAIF text endpoint for the actual `cas_2017_v05.tm` body is not retrievable through the available browser/file-fetch path in this session. Consequently, this document does not claim to have extracted or verified its literal `KERNELS_TO_LOAD` array. The exact ordered filename list remains an explicit blocker. Do not construct a substitute list from directory order or a different example meta-kernel. Obtain the text file with a direct NAIF archive download in an environment with network access, preserve its original bytes and SHA-256, then parse and check every referenced file exists before treating the list as complete.

Sources: NAIF [meta-kernel directory index](https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/extras/mk/), [mkinfo.txt](https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/extras/mk/mkinfo.txt), and [general meta-kernel guidance](https://naif.jpl.nasa.gov/naif/furnsh_details.html).


## Automated original-file retrieval and segment audit (2026-12-02)

Added `tools/audit_cassini_spk_archive.py` and workflow [cassini-spk-audit.yml](../.github/workflows/cassini-spk-audit.yml). The workflow runs in a network-enabled GitHub Actions runner and retrieves the original `cas_2017_v05.tm` from the NAIF archive, preserving its bytes under `build/cassini-spk-audit/source/` and recording SHA-256. It parses the meta-kernel's path symbols and literal ordered kernel list, selects the operational SCPSE and merged cruise SPKs, downloads those source files, and uses SPICE DAF summary APIs to record segment target, center, frame, type, exact ET start/stop, segment order, and source checksum. It also identifies same-target overlaps and computes precedence from meta-kernel load order and within-file segment order.

The initial workflow [46833564073](https://github.com/fenw1ck/Space/actions/runs/46833564073) failed on URL resolution before SPK retrieval. That defect was corrected. The final successful, checksummed archive is [cassini-spk-audit-46836616322](https://github.com/fenw1ck/Space/releases/tag/cassini-spk-audit-46836616322); its source and SPK checksums were independently verified.


## Direct retrieval of the 2017 terminal-year meta-kernel (2026-12-02)

The original NAIF file was successfully retrieved by the network-enabled GitHub Actions runner and preserved byte-for-byte in artifact [15579734790](https://github.com/fenw1ck/Space/actions/runs/46833670966/artifacts/15579734790). The source file is 8,041 bytes and its SHA-256 is `ea94dae3d2ae46fb5bb251ed0541d18f83f0c4408d31403e000ade7f1be86cba`. The file identifies itself as created 2026-06-10 by Alyssa Bailey (NAIF/JPL), with original name `cas_2017_v05.tm`.

The file has `PATH_VALUES = ('./data')`, `PATH_SYMBOLS = ('KERNELS')`, and 102 ordered `KERNELS_TO_LOAD` entries. The selected SPK portion appears in this exact order at zero-based list positions 21–32:
- `180927AP_RE_90165_18018.bsp`
- `140809BP_IRRE_00256_25017.bsp`
- `sat427.bsp`
- Nine `200128RU_SCPSE` files, covering filename event intervals 16329–17026 through 17235–17258.

**Important source discrepancy:** this 2026 meta-kernel explicitly loads the nine post-mission RU spacecraft reconstructions, despite the older 2024 `spkinfo.txt` statement that RU spacecraft SPKs were excluded from archive meta-kernels. It does not list operational R-series SCPSE spacecraft files. Thus, the 2017 meta-kernel's actual order is now known, but it cannot be used as evidence that the operational R-series was selected for the terminal year. Keep RU and operational NAV products separate pending comparison of segment comments, exact ET coverage, and source provenance.

The first automated segment-audit attempt failed with HTTP 404 because the script initially resolved the meta-kernel's `./data` path relative to `extras/mk/` instead of the archive root. The URL-resolution defect was corrected and the final audit now downloads and inspects all selected RU and operational R SPKs. The final release includes the original source bytes, all downloaded SPKs, exact DAF metadata, and verified SHA256SUMS.


## Segment-level result for the 2017 meta-kernel (2026-12-02)

The successful workflow [46834030561](https://github.com/fenw1ck/Space/actions/runs/46834030561) parsed the original file and inspected all nine SCPSE SPKs actually listed in its ordered kernel array. The resulting inventory contains 279 segment descriptors across those nine files and 248 same-target overlap intersections across all represented bodies. All nine selected SPKs downloaded and yielded segment metadata; all required fields are present. The 2017 meta-kernel's spacecraft target is NAIF ID -82.

The nine Cassini spacecraft segments (target -82) have identical descriptor metadata apart from coverage: center 6 (Saturn barycenter), frame 1 (J2000), SPK type 1. Exact DAF descriptor ET intervals, in seconds past J2000:

| Meta-kernel order | SPK file | Segment | ET start | ET stop |
|---:|---|---:|---:|---:|
| 24 | `200128RU_SCPSE_16329_17026.bsp` | 1 | 533296800.000 | 538747201.000 |
| 25 | `200128RU_SCPSE_17026_17034.bsp` | 1 | 538747200.000 | 539380801.000 |
| 26 | `200128RU_SCPSE_17034_17098.bsp` | 1 | 539380800.000 | 544968001.000 |
| 27 | `200128RU_SCPSE_17098_17126.bsp` | 1 | 544968000.000 | 547308001.000 |
| 28 | `200128RU_SCPSE_17126_17158.bsp` | 1 | 547308000.000 | 550098001.000 |
| 29 | `200128RU_SCPSE_17158_17177.bsp` | 1 | 550098000.000 | 551768401.000 |
| 30 | `200128RU_SCPSE_17177_17208.bsp` | 1 | 551768400.000 | 554443201.000 |
| 31 | `200128RU_SCPSE_17208_17235.bsp` | 1 | 554443200.000 | 556804801.000 |
| 32 | `200128RU_SCPSE_17235_17258.bsp` | 1 | 556804800.000 | 558744258.991 |

Each adjacent spacecraft segment overlaps its successor for exactly one ET second, inclusive. Because the successor is later in the verified `KERNELS_TO_LOAD` list, it has higher priority throughout the overlap. The audit script now asserts the nine spacecraft segments, center/frame/type values, and eight one-second overlaps before it accepts the report. The other 270 descriptors and non-spacecraft overlaps remain in the full JSON inventory.

The successful artifact [15581455991](https://github.com/fenw1ck/Space/actions/runs/46834030561/artifacts/15581455991) has ZIP SHA-256 `797bcb800fdef2e5f712b87bfe6f17e57315422be7a98a5e63cfe7b227f34f8b`. The final release workflow [46834255820](https://github.com/fenw1ck/Space/actions/runs/46834255820) adds a checksummed tarball and durable release; its completion and release digest must be verified before marking archive retention complete.

**Operational-R versus RU selection:** the 2017 v05 meta-kernel lists nine RU files, not operational R files. The operational R baseline is reconstructed from the latest annual meta-kernel versions still listing R products: `cas_2016_v06.tm` followed by `cas_2017_v03.tm`. This yields the verified eight-file sequence `170323R`, `170509R`, `170720R`, `170811R`, `171017R`, `171024R`, `171031R`, `171214R`. Keep the RU set as a separate post-mission alternative; do not merge the two reconstruction families.


## Operational R-series segment audit and verified project load order (2026-12-02)

The final successful workflow [46836616322](https://github.com/fenw1ck/Space/actions/runs/46836616322) retrieved all eight 2016 meta-kernel versions and all four prior 2017 versions, then selected the latest annual meta-kernel versions that still list operational R-series spacecraft files: `cas_2016_v06.tm` and `cas_2017_v03.tm`. The later 2016 versions v07/v08 and 2017 versions v04/v05 list RU rather than R products for the relevant spacecraft coverage.

The operational R-series project load order is the deduplicated concatenation of the R-series entries from those two exact `KERNELS_TO_LOAD` arrays:
1. `170323R_SCPSE_16329_16363.bsp`
2. `170509R_SCPSE_16363_17061.bsp`
3. `170720R_SCPSE_17061_17104.bsp`
4. `170811R_SCPSE_17104_17117.bsp`
5. `171017R_SCPSE_17117_17146.bsp`
6. `171024R_SCPSE_17146_17177.bsp`
7. `171031R_SCPSE_17177_17224.bsp`
8. `171214R_SCPSE_17224_17258.bsp`

This is an explicit project sequence assembled from two verified annual lists, not a single published all-mission meta-kernel. Under NAIF SPK precedence, later-loaded files supersede earlier ones; within each SPK file, later DAF segments supersede earlier segments. This resolves the seven cross-file boundary overlaps and 67 within-file segment-boundary overlaps in the operational R series.

The eight R files contain 299 total SPK segment descriptors, including 75 for Cassini target -82. Every Cassini spacecraft segment has center 6, frame 1 (J2000), and SPK type 1. The R-series spacecraft coverage is continuous over ET 533296800.000–558743640.000 seconds past J2000. Its 67 within-file overlaps are resolved by DAF segment order. Its seven cross-file overlaps occur only at adjacent event boundaries (0 or 0.005 seconds) and are resolved by the composed annual load order.

The nine RU files listed by `cas_2017_v05.tm` contain nine Cassini target -82 segments, each center 6, frame 1, type 1, covering ET 533296800.000–558744258.991 seconds past J2000. Their eight adjacent overlaps are one second and are resolved by the verified order in `cas_2017_v05.tm`. The R and RU segment sets have 83 pairwise cross-family intersections; they are alternative reconstruction products and are not loaded together. RU extends 618.991 seconds beyond the operational R-series coverage, but must not be silently used to extend the operational baseline.

The durable archive is [cassini-spk-audit-46836616322](https://github.com/fenw1ck/Space/releases/tag/cassini-spk-audit-46836616322). Its tarball SHA-256 is `ec26e1a21cce3611ce071df0b345b2ac021cde2ab6a2b0bfffa3348043c7e6a0`; the Actions artifact SHA-256 is `30a932001528e96d6c25441173066ce44a3af9b10dc5f3676e0e80e6bed24429`. All 31 source/SPK/inventory hashes in `SHA256SUMS` were recomputed and matched. Numerical state ingestion remains a separate next phase.
