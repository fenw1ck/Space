# Cassini mission selection for the spacecraft trajectory and imaging layer

**Selection status:** mission selected; trajectory and image ingestion remain pending.

## Selected mission

Use the **Cassini-Huygens mission**, with the Cassini orbiter as the first spacecraft trajectory, and the Imaging Science Subsystem (ISS) as the first image-linked instrument.

This is a strong first implementation target because its archived products connect a long reconstructed spacecraft trajectory with a large, time-indexed imaging archive and SPICE observation geometry. It supports the project's requirement to link spacecraft motion to actual observations without generating synthetic imagery.

## Authoritative trajectory source

Primary source: NASA/JPL Planetary Data System (PDS) Navigation and Ancillary Information Facility (NAIF), Cassini SPICE Kernels, dataset CO-S/J/E/V-SPICE-6-V1.0, DOI https://doi.org/10.17189/1520114.

- NAIF Cassini SPICE archive overview: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/aareadme.htm
- NAIF SPK kernel documentation: https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/data/spk/spkinfo.txt
- PDS dataset record: https://pds.nasa.gov/ds-view/pds/viewDataset.jsp?dsid=CO-S/J/E/V-SPICE-6-V1.0

The archive covers the mission from launch on 1997-10-15 through the end epoch of the latest spacecraft trajectory file in the archived volume. It includes SPICE navigation and observation-geometry kernels, including SPK ephemerides, CK orientation/pointing, frame definitions, instrument kernels, spacecraft clock correlation, and leap-second data.

The SPK documentation distinguishes predicted (P) and reconstructed (R) operational products produced by the Cassini Navigation team. The first trajectory ingestion should use explicitly identified **reconstructed operational NAV products**, not predicted products. Preserve kernel filenames, versions, coverage intervals, source labels, and checksums. SPK files can contain competing trajectory segments; kernel load order and coverage must be recorded because they affect which state is returned.

The archive also contains a later RU uniform trajectory reconstruction delivered 2020-01-28. NAIF documents that it was generated after mission end but was not considered demonstrably better than the operational reconstruction and was therefore retained for the record but omitted from the archive meta-kernels. Do not silently substitute it for the operational NAV reconstruction. It may be evaluated separately as an alternative after the baseline trajectory is reproducible.

## Image and observation source

Primary image source: PDS Ring-Moon Systems Node, Cassini ISS archive guide: https://pds-rings.seti.org/cassini/iss/about.html

The ISS archive includes raw image products and associated pointing, navigation, spacecraft orientation, instrument documentation, calibration files, algorithms, and sample calibrated images. The image records are organized by spacecraft clock time; image labels and index products provide the metadata needed to resolve observation time and instrument mode.

The PDS archive comprises:
- launch through Saturn approach image data (COISS_1xxx);
- Saturn tour image data (COISS_2xxx);
- calibration data (COISS_0xxx);
- cartographic products (COISS_3xxx).

Use PDS labels and calibrated/geometry-corrected products where available. Retain raw product identifiers and label files as provenance. Do not treat a raw image as calibrated or geometrically corrected merely because it is archived.

Useful access points:
- PDS Ring-Moon Systems Node Cassini ISS guide: https://pds-rings.seti.org/cassini/iss/about.html
- OPUS image search: https://opus.pds-rings.seti.org/
- NASA PDS Cassini ISS EDR dataset record: https://pds.nasa.gov/ds-view/pds/viewProfile.jsp?dsid=CO-S-ISSNA%2FISSWA-2-EDR-V1.0

## Why Cassini is the first mission

1. A mission-specific PDS SPICE archive provides a coherent set of trajectory, attitude, frame, instrument, and time-correlation products.
2. The SPK documentation identifies the origin and type of operational reconstructed trajectory products, allowing predicted and reconstructed states to be kept distinct.
3. The ISS archive connects image products to spacecraft-clock time, pointing, navigation, and orientation information.
4. The mission has extensive Saturn-system imagery and a well-described public archive, making it possible to build an image-linked trajectory demonstration with primary-source provenance.

## Ingestion boundary and remaining checks

This selection does **not** authorize a trajectory import or establish a validated trajectory artifact.

Before ingestion:
- inventory SPK files and labels; extract object IDs, frames, time coverage, segment types, delivery/version metadata, and source provenance;
- identify non-overlapping operational reconstructed NAV intervals and document precedence in overlaps;
- inspect kernel comments and use SPICE tools such as brief/spacit to confirm coverage and target/center IDs;
- load the matching LSK, SCLK, FK, IK, PCK, and CK products needed for each state or image geometry calculation;
- retain raw kernel checksums and the exact meta-kernel/load order;
- validate selected epochs against an independent authoritative Cassini navigation or PDS product;
- link a small, representative ISS image sample to observation times and geometry, retaining instrument, filter, target, calibration level, processing, attribution, and license metadata.

Planned trajectories, reconstructed trajectories, and observed image products must remain separate data products. A reconstructed state is a navigation solution, not a direct position measurement by the camera; an image is an observation with its own acquisition time and instrument geometry.


## Follow-on SPK inventory

The archive-level operational reconstructed SPK inventory, kernel precedence rules, and frame policy are now documented separately in [docs/cassini-spk-inventory.md](cassini-spk-inventory.md). Exact segment-level metadata inspection remains a precondition for numerical trajectory ingestion.
