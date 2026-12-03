#!/usr/bin/env python3
"""Validate Cassini LSK/FK/PCK/SCLK/CK/IK dependencies without importing states."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import tarfile
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

import numpy as np
import spiceypy as spice

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.audit_cassini_mission_kernel_archive import (
    BASE,
    LATEST_META_KERNELS,
    MK_DIR,
    OPERATIONAL_R_META_KERNELS,
    download,
    expand_path,
    kernel_family,
    parse_meta_kernel,
)

ANCILLARY_FAMILIES = {"LSK", "text_PCK", "binary_PCK", "FK", "IK", "SCLK", "CK"}
CASSINI_SCLK_ID = -82
CASSINI_SPACECRAFT_CK_ID = -82000


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [list(ordered[0])]
    for start, stop in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], stop)
        else:
            merged.append([start, stop])
    return [(float(start), float(stop)) for start, stop in merged]


def unpack_ckgp_result(result):
    """Normalize SpiceyPy CKGP's found and not-found return shapes."""
    if len(result) == 3:
        matrix, clock_out, found = result
        return matrix, float(clock_out), bool(found)
    if len(result) == 2:
        matrix, clock_out = result
        return matrix, float(clock_out), False
    raise ValueError(
        f"Unexpected CKGP result length {len(result)}; expected 2 or 3 values"
    )


def ckgp_query_candidates(
    coverage_records: list[dict],
    object_id: int = CASSINI_SPACECRAFT_CK_ID,
    max_candidates: int = 1000,
) -> list[tuple[float, float]]:
    """Return (SCLK epoch, tolerance) probes from CKCOV interval coverage.

    CK type 1 coverage is represented by singleton epochs, which require a
    non-zero CKGP tolerance to accommodate clock-tag roundoff. Continuous
    interpolation intervals are sampled at their midpoint with zero tolerance.
    """
    candidates = []
    for record in coverage_records:
        if record["object_id"] != object_id:
            continue
        for start, stop in record.get("intervals_sclk_ticks", []):
            start, stop = float(start), float(stop)
            if stop > start:
                candidates.append((0.5 * (start + stop), 0.0, stop - start))
            else:
                candidates.append((start, 1.0, 0.0))
    # Prefer wide continuous intervals, then discrete records. Keep the
    # attempt count bounded because annual CK archives can contain many points.
    candidates.sort(key=lambda item: (item[2] == 0.0, -item[2], item[0]))
    return [(epoch, tolerance) for epoch, tolerance, _ in candidates[:max_candidates]]


def matrix_metrics(matrix: np.ndarray) -> dict:
    matrix = np.asarray(matrix, dtype=float)
    return {
        "determinant": float(np.linalg.det(matrix)),
        "orthogonality_error_frobenius": float(
            np.linalg.norm(matrix @ matrix.T - np.eye(3), ord="fro")
        ),
        "finite": bool(np.all(np.isfinite(matrix))),
    }


def collect_profile(profile_name: str, meta_kernel_paths: list[str], source_dir: Path):
    selected: dict[str, dict] = {}
    meta_reports = []
    global_order = 0

    for meta_index, relative in enumerate(meta_kernel_paths):
        url = urljoin(BASE, relative)
        filename = Path(relative).name
        local = source_dir / profile_name / filename
        byte_count, digest = download(url, local)
        entries, symbols = parse_meta_kernel(local.read_bytes())
        ordered = []
        for entry_index, literal in enumerate(entries):
            expanded = expand_path(literal, symbols)
            family = kernel_family(expanded)
            kernel_url = urljoin(BASE, expanded)
            record = {
                "profile": profile_name,
                "meta_kernel": filename,
                "meta_kernel_index": meta_index,
                "entry_index": entry_index,
                "global_load_order": global_order,
                "literal": literal,
                "expanded": expanded,
                "url": kernel_url,
                "family": family,
            }
            ordered.append(record)
            if family in ANCILLARY_FAMILIES:
                if kernel_url not in selected:
                    selected[kernel_url] = {
                        "url": kernel_url,
                        "file": Path(urlparse(kernel_url).path).name,
                        "family": family,
                        "occurrences": [],
                    }
                selected[kernel_url]["occurrences"].append(record)
            global_order += 1

        meta_reports.append({
            "file": filename,
            "url": url,
            "local_path": str(local),
            "bytes": byte_count,
            "sha256": digest,
            "path_symbols": symbols,
            "ordered_kernel_count": len(entries),
            "ordered_kernel_list": ordered,
        })

    return selected, meta_reports


def retrieve_ancillary(selected: dict[str, dict], output: Path) -> list[dict]:
    downloads = []
    for url, item in sorted(
        selected.items(),
        key=lambda pair: max(x["global_load_order"] for x in pair[1]["occurrences"]),
    ):
        local_name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12] + "_" + item["file"]
        local = output / "kernels" / local_name
        print(f"Downloading {item['family']} {item['file']}", flush=True)
        byte_count, digest = download(url, local)
        item["local_path"] = str(local)
        item["bytes"] = byte_count
        item["sha256"] = digest
        item["effective_load_order"] = max(
            x["global_load_order"] for x in item["occurrences"]
        )
        downloads.append(item)
    return downloads


def load_profile(profile_name: str, selected: dict[str, dict], downloads: list[dict]) -> dict:
    spice.kclear()
    downloaded_by_url = {item["url"]: item for item in downloads}
    ordered_urls = sorted(
        selected,
        key=lambda url: max(x["global_load_order"] for x in selected[url]["occurrences"]),
    )
    loaded = []
    for order, url in enumerate(ordered_urls):
        item = selected[url]
        downloaded = downloaded_by_url[url]
        spice.furnsh(downloaded["local_path"])
        loaded.append({
            "load_order": order,
            "file": item["file"],
            "family": item["family"],
            "sha256": downloaded["sha256"],
            "url": url,
        })

    lsk_files = [x for x in downloads if x["family"] == "LSK"]
    pck_files = [x for x in downloads if x["family"] in {"text_PCK", "binary_PCK"}]
    fk_files = [x for x in downloads if x["family"] == "FK"]
    ik_files = [x for x in downloads if x["family"] == "IK"]
    sclk_files = [x for x in downloads if x["family"] == "SCLK"]
    ck_files = [x for x in downloads if x["family"] == "CK"]

    if not lsk_files or not pck_files or not fk_files or not ik_files or not sclk_files or not ck_files:
        raise RuntimeError(
            f"{profile_name}: missing required family: "
            f"LSK={len(lsk_files)}, PCK={len(pck_files)}, FK={len(fk_files)}, "
            f"IK={len(ik_files)}, SCLK={len(sclk_files)}, CK={len(ck_files)}"
        )

    time_tests = []
    for utc in (
        "2000-01-01T11:58:55.816",
        "2016-12-31T23:59:60",
        "2017-01-01T00:00:00",
        "2017-09-15T00:00:00",
    ):
        et = float(spice.str2et(utc))
        utc_roundtrip = spice.et2utc(et, "ISOC", 3)
        et_roundtrip = float(spice.str2et(utc_roundtrip))
        time_tests.append({
            "input_utc": utc,
            "et_seconds_past_j2000": et,
            "roundtrip_utc": utc_roundtrip,
            "roundtrip_error_seconds": et_roundtrip - et,
        })
    leap_et = float(spice.str2et("2016-12-31T23:59:60"))
    new_year_et = float(spice.str2et("2017-01-01T00:00:00"))
    leap_interval = new_year_et - leap_et

    pck_et = float(spice.str2et("2017-09-15T00:00:00"))
    saturn_frame_id = int(spice.namfrm("IAU_SATURN"))
    if saturn_frame_id == 0:
        raise RuntimeError(f"{profile_name}: IAU_SATURN frame is not defined")
    saturn_rotation = spice.pxform("J2000", "IAU_SATURN", pck_et)
    _, saturn_radii = spice.bodvrd("SATURN", "RADII", 3)

    ck_objects = set()
    ck_daf_segments = []
    ck_coverage = []
    coverage_by_object: dict[int, list[tuple[float, float]]] = {}
    coverage_by_object_sclk: dict[int, list[tuple[float, float]]] = {}

    for ck_item in ck_files:
        ck_path = ck_item["local_path"]
        ids = spice.ckobj(ck_path)
        object_ids = [int(ids[index]) for index in range(spice.card(ids))]
        for object_id in object_ids:
            ck_objects.add(object_id)
            cover_et = spice.ckcov(ck_path, object_id, False, "INTERVAL", 0.0, "TDB")
            intervals_et = [
                tuple(map(float, spice.wnfetd(cover_et, index)))
                for index in range(spice.wncard(cover_et))
            ]
            cover_sclk = spice.ckcov(ck_path, object_id, False, "INTERVAL", 0.0, "SCLK")
            intervals_sclk = [
                tuple(map(float, spice.wnfetd(cover_sclk, index)))
                for index in range(spice.wncard(cover_sclk))
            ]
            coverage_by_object.setdefault(object_id, []).extend(intervals_et)
            coverage_by_object_sclk.setdefault(object_id, []).extend(intervals_sclk)
            ck_coverage.append({
                "file": ck_item["file"],
                "object_id": object_id,
                "interval_count": len(intervals_et),
                "intervals_et": intervals_et,
                "intervals_sclk_ticks": intervals_sclk,
            })

        handle = spice.dafopr(ck_path)
        try:
            spice.dafbfs(handle)
            segment_order = 0
            while spice.daffna():
                segment_order += 1
                summary = spice.dafgs()
                dc, ic = spice.dafus(summary, 2, 6)
                object_id = int(ic[0])
                sclk_id = object_id // 1000
                et_start = et_stop = None
                conversion_error = None
                if sclk_id == CASSINI_SCLK_ID:
                    try:
                        et_start = float(spice.sct2e(CASSINI_SCLK_ID, float(dc[0])))
                        et_stop = float(spice.sct2e(CASSINI_SCLK_ID, float(dc[1])))
                    except Exception as exc:
                        conversion_error = str(exc)
                ck_daf_segments.append({
                    "file": ck_item["file"],
                    "segment_order_in_file": segment_order,
                    "segment_name": spice.dafgn().strip(),
                    "instrument_id": object_id,
                    "reference_frame_id": int(ic[1]),
                    "reference_frame_name": spice.frmnam(int(ic[1])).strip(),
                    "data_type": int(ic[2]),
                    "angular_velocity_flag": int(ic[3]),
                    "start_sclk_ticks": float(dc[0]),
                    "stop_sclk_ticks": float(dc[1]),
                    "start_et": et_start,
                    "stop_et": et_stop,
                    "sclk_conversion_error": conversion_error,
                })
        finally:
            spice.dafcls(handle)

    merged_coverage = {
        object_id: merge_intervals(intervals)
        for object_id, intervals in coverage_by_object.items()
    }
    merged_coverage_sclk = {
        object_id: merge_intervals(intervals)
        for object_id, intervals in coverage_by_object_sclk.items()
    }
    spacecraft_intervals = merged_coverage.get(CASSINI_SPACECRAFT_CK_ID, [])
    spacecraft_sclk_intervals = merged_coverage_sclk.get(CASSINI_SPACECRAFT_CK_ID, [])
    if not spacecraft_intervals or not spacecraft_sclk_intervals:
        raise RuntimeError(f"{profile_name}: no CK coverage for Cassini spacecraft frame -82000")
    # CKGP takes encoded SCLK ticks, not ET seconds. Probe actual CKCOV
    # interpolation intervals and discrete pointing epochs separately:
    # continuous intervals use zero tolerance; singleton (type 1) epochs use
    # one tick to accommodate encoded-clock roundoff.
    query_candidates = ckgp_query_candidates(ck_coverage)
    if not query_candidates:
        raise RuntimeError(
            f"{profile_name}: no CKGP query candidates for "
            f"CK object {CASSINI_SPACECRAFT_CK_ID}"
        )
    ckgp_attempts = []
    found = False
    cmat = np.eye(3)
    clkout = 0.0
    sclk_ticks = query_candidates[0][0]
    ckgp_tolerance_ticks = query_candidates[0][1]
    sample_et = float(spice.sct2e(CASSINI_SCLK_ID, sclk_ticks))
    for candidate_ticks, candidate_tolerance in query_candidates:
        candidate_et = float(spice.sct2e(CASSINI_SCLK_ID, candidate_ticks))
        ck_result = spice.ckgp(
            CASSINI_SPACECRAFT_CK_ID,
            candidate_ticks,
            candidate_tolerance,
            "J2000",
        )
        candidate_matrix, candidate_clock, candidate_found = unpack_ckgp_result(
            ck_result
        )
        ckgp_attempts.append({
            "sclk_ticks": candidate_ticks,
            "et": candidate_et,
            "tolerance_ticks": candidate_tolerance,
            "found": candidate_found,
        })
        if candidate_found:
            sclk_ticks = candidate_ticks
            ckgp_tolerance_ticks = candidate_tolerance
            sample_et = candidate_et
            cmat = candidate_matrix
            clkout = candidate_clock
            found = True
            break

    roundtrip_ticks = float(spice.sce2c(CASSINI_SCLK_ID, sample_et))
    roundtrip_et = float(spice.sct2e(CASSINI_SCLK_ID, roundtrip_ticks))
    sclk_roundtrip_error = roundtrip_et - sample_et
    if not found:
        # Compare the selected coverage epoch with the actual DAF segment
        # bounds, then probe the midpoint of every segment that claims to
        # cover that epoch. Also request each segment's own reference frame
        # to distinguish a time/SCLK mismatch from a frame-chain problem.
        covering_segments = [
            segment for segment in ck_daf_segments
            if segment["instrument_id"] == CASSINI_SPACECRAFT_CK_ID
            and segment["start_et"] is not None
            and segment["stop_et"] is not None
            and segment["start_et"] <= sample_et <= segment["stop_et"]
        ]
        probes = []
        for segment in covering_segments[:50]:
            midpoint_ticks = 0.5 * (
                segment["start_sclk_ticks"] + segment["stop_sclk_ticks"]
            )
            midpoint_et = float(spice.sct2e(CASSINI_SCLK_ID, midpoint_ticks))
            for reference_frame in dict.fromkeys(
                [segment["reference_frame_name"], "J2000"]
            ):
                try:
                    probe = unpack_ckgp_result(spice.ckgp(
                        CASSINI_SPACECRAFT_CK_ID,
                        midpoint_ticks,
                        1.0 if segment["data_type"] == 1 else 0.0,
                        reference_frame,
                    ))
                    probes.append({
                        "file": segment["file"],
                        "segment_order_in_file": segment["segment_order_in_file"],
                        "segment_frame": segment["reference_frame_name"],
                        "requested_frame": reference_frame,
                        "tolerance_ticks": 1.0 if segment["data_type"] == 1 else 0.0,
                        "midpoint_et": midpoint_et,
                        "midpoint_sclk_ticks": midpoint_ticks,
                        "found": probe[2],
                        "returned_sclk_ticks": probe[1],
                    })
                except Exception as exc:
                    probes.append({
                        "file": segment["file"],
                        "segment_order_in_file": segment["segment_order_in_file"],
                        "segment_frame": segment["reference_frame_name"],
                        "requested_frame": reference_frame,
                        "midpoint_et": midpoint_et,
                        "error": str(exc),
                    })
        # Re-run a few coverage-derived queries with exactly one CK loaded.
        # If these succeed in isolation but fail with the full CK set loaded,
        # the cause is CK load priority/overlap rather than bad SCLK epochs.
        ck_path_by_name = {Path(item["local_path"]).name.split("_", 1)[-1]: item["local_path"]
                           for item in ck_files}
        ck_path_by_basename = {item["file"]: item["local_path"] for item in ck_files}
        lsk_paths = [item["local_path"] for item in lsk_files]
        sclk_paths = [item["local_path"] for item in sclk_files]
        fk_paths = [item["local_path"] for item in fk_files]
        isolated_tests = []
        tested_files = set()
        for candidate_ticks, candidate_tolerance in query_candidates[:20]:
            matching_records = [
                record for record in ck_coverage
                if record["object_id"] == CASSINI_SPACECRAFT_CK_ID
                and any(
                    start <= candidate_ticks <= stop
                    for start, stop in record["intervals_sclk_ticks"]
                )
            ]
            for record in matching_records:
                ck_file = record["file"]
                if ck_file in tested_files:
                    continue
                tested_files.add(ck_file)
                ck_path = ck_path_by_basename.get(ck_file)
                if ck_path is None:
                    continue
                try:
                    spice.kclear()
                    for kernel_path in [*lsk_paths, *sclk_paths, *fk_paths, ck_path]:
                        spice.furnsh(kernel_path)
                    isolated_result = unpack_ckgp_result(spice.ckgp(
                        CASSINI_SPACECRAFT_CK_ID,
                        candidate_ticks,
                        candidate_tolerance,
                        "J2000",
                    ))
                    isolated_tests.append({
                        "file": ck_file,
                        "sclk_ticks": candidate_ticks,
                        "tolerance_ticks": candidate_tolerance,
                        "found": isolated_result[2],
                        "returned_sclk_ticks": isolated_result[1],
                    })
                except Exception as exc:
                    isolated_tests.append({
                        "file": ck_file,
                        "sclk_ticks": candidate_ticks,
                        "tolerance_ticks": candidate_tolerance,
                        "error": str(exc),
                    })
                if len(isolated_tests) >= 5 or any(
                    test.get("found") for test in isolated_tests
                ):
                    break
            if len(isolated_tests) >= 5 or any(
                test.get("found") for test in isolated_tests
            ):
                break
        # Probe the first isolated CK at its actual coverage boundaries and
        # midpoint. Also compare CKCOV's encoded SCLK values with values
        # independently regenerated from ET, and test a one-second tolerance.
        detailed_probes = []
        if ck_files and ck_coverage:
            first_record = next(
                (record for record in ck_coverage
                 if record["object_id"] == CASSINI_SPACECRAFT_CK_ID
                 and record["intervals_sclk_ticks"]),
                None,
            )
            if first_record is not None:
                ck_path = ck_path_by_basename.get(first_record["file"])
                if ck_path is not None:
                    try:
                        spice.kclear()
                        for kernel_path in [*lsk_paths, *sclk_paths, *fk_paths, ck_path]:
                            spice.furnsh(kernel_path)
                        one_second_ticks = float(spice.sctiks(CASSINI_SCLK_ID, "1.0"))
                        for start_tick, stop_tick in first_record["intervals_sclk_ticks"][:3]:
                            start_tick, stop_tick = float(start_tick), float(stop_tick)
                            for label, tick in (
                                ("start_plus_1s", start_tick + one_second_ticks),
                                ("midpoint", 0.5 * (start_tick + stop_tick)),
                                ("stop_minus_1s", stop_tick - one_second_ticks),
                            ):
                                if tick < start_tick or tick > stop_tick:
                                    continue
                                et_value = float(spice.sct2e(CASSINI_SCLK_ID, tick))
                                regenerated_tick = float(spice.sce2c(CASSINI_SCLK_ID, et_value))
                                decoded = spice.scdecd(CASSINI_SCLK_ID, tick)
                                for tolerance in (0.0, one_second_ticks):
                                    result = unpack_ckgp_result(spice.ckgp(
                                        CASSINI_SPACECRAFT_CK_ID, tick, tolerance, "J2000"
                                    ))
                                    detailed_probes.append({
                                        "file": first_record["file"],
                                        "probe": label,
                                        "sclk_ticks": tick,
                                        "decoded_sclk": decoded,
                                        "et": et_value,
                                        "regenerated_sclk_ticks": regenerated_tick,
                                        "roundtrip_tick_error": regenerated_tick - tick,
                                        "tolerance_ticks": tolerance,
                                        "found": result[2],
                                    })
                    except Exception as exc:
                        detailed_probes.append({"error": str(exc)})
        diagnostic = {
            "profile": profile_name,
            "selected_sample_et": sample_et,
            "selected_sample_sclk_ticks": sclk_ticks,
            "et_to_sclk_roundtrip_ticks": roundtrip_ticks,
            "sclk_roundtrip_error_seconds": sclk_roundtrip_error,
            "coverage_interval_count": len(spacecraft_intervals),
            "coverage_intervals_et": spacecraft_intervals,
            "daf_segments_for_spacecraft_object": sum(
                segment["instrument_id"] == CASSINI_SPACECRAFT_CK_ID
                for segment in ck_daf_segments
            ),
            "daf_segments_covering_selected_et": len(covering_segments),
            "covering_segments": covering_segments[:50],
            "ckgp_segment_midpoint_probes": probes,
            "ckgp_query_attempts": ckgp_attempts,
            "isolated_ckgp_tests": isolated_tests,
            "detailed_ckgp_probes": detailed_probes,
            "state_vectors_imported": False,
        }
        print("CKGP_DIAGNOSTIC=" + json.dumps(diagnostic, sort_keys=True), flush=True)
        raise RuntimeError(
            f"{profile_name}: CKGP found no spacecraft attitude at sample "
            f"ET={sample_et:.6f}, SCLK={sclk_ticks:.6f}; "
            f"spacecraft coverage intervals={len(spacecraft_intervals)}, "
            f"CK files={len(ck_files)}, "
            f"DAF segments covering sample={len(covering_segments)}, "
            f"query candidates tried={len(ckgp_attempts)}, "
            f"isolated CK tests={len(isolated_tests)}, "
            f"isolated successes={sum(bool(test.get('found')) for test in isolated_tests)}"
        )
    ck_rotation_metrics = matrix_metrics(cmat)
    spacecraft_frame_name = spice.frmnam(CASSINI_SPACECRAFT_CK_ID).strip()
    if not spacecraft_frame_name:
        raise RuntimeError(f"{profile_name}: FK does not name CK frame -82000")
    spacecraft_frame_rotation = spice.pxform(
        "J2000", spacecraft_frame_name, sample_et
    )

    fov_variables = spice.gnpool("INS-*_FOV_SHAPE", 0, 10000)
    fov_records = []
    for variable in fov_variables:
        match = re.match(r"INS(-?\d+)_FOV_SHAPE$", variable)
        if not match:
            continue
        instrument_id = int(match.group(1))
        shape, frame, boresight, n_bounds, bounds = spice.getfov(instrument_id, 100)
        frame_id = int(spice.namfrm(frame))
        fov_records.append({
            "instrument_id": instrument_id,
            "shape_variable": variable,
            "shape": shape,
            "frame": frame,
            "frame_id": frame_id,
            "boresight": np.asarray(boresight, dtype=float).tolist(),
            "boundary_count": int(n_bounds),
            "bounds_finite": bool(np.all(np.isfinite(np.asarray(bounds, dtype=float)))),
        })
    if not fov_records:
        raise RuntimeError(f"{profile_name}: no IK FOV definitions were found")
    resolved_fovs = [item for item in fov_records if item["frame_id"] != 0]
    if not resolved_fovs:
        raise RuntimeError(f"{profile_name}: no IK FOV frame resolves through the FK")

    fov_transform_test = None
    for item in resolved_fovs:
        try:
            rotation = spice.pxform(item["frame"], "J2000", sample_et)
            fov_transform_test = {
                "instrument_id": item["instrument_id"],
                "frame": item["frame"],
                "sample_et": sample_et,
                "rotation_metrics": matrix_metrics(rotation),
            }
            break
        except Exception:
            continue
    if fov_transform_test is None:
        raise RuntimeError(f"{profile_name}: no IK/FK FOV frame transforms at sample CK time")

    result = {
        "profile": profile_name,
        "loaded_kernel_count": len(loaded),
        "loaded_kernel_order": loaded,
        "kernel_family_counts": {
            "LSK": len(lsk_files),
            "PCK": len(pck_files),
            "FK": len(fk_files),
            "IK": len(ik_files),
            "SCLK": len(sclk_files),
            "CK": len(ck_files),
        },
        "time_conversion": {
            "tests": time_tests,
            "leap_second_to_new_year_interval_seconds": leap_interval,
            "leap_second_interval_error_seconds": leap_interval - 1.0,
        },
        "pck_frame_validation": {
            "frame": "IAU_SATURN",
            "frame_id": saturn_frame_id,
            "sample_et": pck_et,
            "rotation_metrics": matrix_metrics(saturn_rotation),
            "saturn_radii_km": np.asarray(saturn_radii, dtype=float).tolist(),
        },
        "ck_inventory": {
            "ck_file_count": len(ck_files),
            "object_ids": sorted(ck_objects),
            "daf_segment_count": len(ck_daf_segments),
            "daf_segments": ck_daf_segments,
            "coverage_records": ck_coverage,
            "merged_coverage_by_object": {
                str(key): value for key, value in merged_coverage.items()
            },
            "merged_coverage_by_object_sclk_ticks": {
                str(key): value for key, value in merged_coverage_sclk.items()
            },
            "cassini_spacecraft_ck_id": CASSINI_SPACECRAFT_CK_ID,
            "cassini_spacecraft_coverage_interval_count": len(spacecraft_intervals),
            "cassini_spacecraft_coverage_et": spacecraft_intervals,
            "cassini_spacecraft_coverage_sclk_ticks": spacecraft_sclk_intervals,
        },
        "sclk_ck_validation": {
            "sclk_id": CASSINI_SCLK_ID,
            "sample_et": sample_et,
            "sample_sclk_ticks": sclk_ticks,
            "ckgp_tolerance_ticks": ckgp_tolerance_ticks,
            "sclk_roundtrip_error_seconds": sclk_roundtrip_error,
            "ckgp_found": bool(found),
            "ckgp_output_sclk_ticks": float(clkout),
            "ckgp_rotation_metrics": ck_rotation_metrics,
            "spacecraft_frame_name": spacecraft_frame_name,
            "spacecraft_frame_rotation_metrics": matrix_metrics(spacecraft_frame_rotation),
        },
        "ik_validation": {
            "fov_definition_count": len(fov_records),
            "resolved_fov_frame_count": len(resolved_fovs),
            "fov_definitions": fov_records,
            "representative_fov_frame_transform": fov_transform_test,
        },
        "state_vectors_imported": False,
    }
    validations = {
        "time_roundtrips_within_1ms": all(
            abs(item["roundtrip_error_seconds"]) < 0.001 for item in time_tests
        ),
        "leap_second_interval_is_one_second": abs(leap_interval - 1.0) < 1e-6,
        "saturn_pck_frame_is_orthonormal": (
            matrix_metrics(saturn_rotation)["orthogonality_error_frobenius"] < 1e-10
            and abs(matrix_metrics(saturn_rotation)["determinant"] - 1.0) < 1e-10
        ),
        "saturn_radii_are_positive": bool(np.all(np.asarray(saturn_radii) > 0)),
        "cassini_spacecraft_ck_coverage_exists": bool(spacecraft_intervals),
        "sample_sclk_within_ck_coverage": any(
            start <= sclk_ticks <= stop for start, stop in spacecraft_sclk_intervals
        ),
        "ckgp_query_used_discrete_tolerance_only_for_singleton": (
            ckgp_tolerance_ticks == 0.0
            or any(
                start == stop == sclk_ticks
                for record in ck_coverage
                if record["object_id"] == CASSINI_SPACECRAFT_CK_ID
                for start, stop in record["intervals_sclk_ticks"]
            )
        ),
        "sclk_to_et_conversion_finite": math.isfinite(sample_et),
        "ckgp_returns_spacecraft_attitude": bool(found),
        "ckgp_rotation_is_orthonormal": (
            ck_rotation_metrics["orthogonality_error_frobenius"] < 1e-10
            and abs(ck_rotation_metrics["determinant"] - 1.0) < 1e-10
        ),
        "cassini_fk_frame_resolves": spice.namfrm(spacecraft_frame_name) == CASSINI_SPACECRAFT_CK_ID,
        "ik_fov_definitions_found": len(fov_records) > 0,
        "ik_fov_frames_resolve": len(resolved_fovs) == len(fov_records),
        "ik_fk_ck_frame_transform_succeeds": fov_transform_test is not None,
    }
    result["validation"] = validations
    if not all(validations.values()):
        raise RuntimeError(f"{profile_name} dependency validation failed: {validations}")
    return result


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("build/cassini-dependency-validation"))
    args = parser.parse_args()
    output = args.output
    source_dir = output / "source" / "meta-kernels"

    latest_paths = [f"{MK_DIR}cas_{year}_v{version:02d}.tm"
                    for year, version in LATEST_META_KERNELS]
    profiles = {
        "latest_annual_meta_kernels": latest_paths,
        "operational_R_sources": OPERATIONAL_R_META_KERNELS,
    }

    selected_by_profile = {}
    meta_reports = {}
    all_selected: dict[str, dict] = {}
    for profile_name, paths in profiles.items():
        selected, reports = collect_profile(profile_name, paths, source_dir)
        selected_by_profile[profile_name] = selected
        meta_reports[profile_name] = reports
        for url, item in selected.items():
            if url not in all_selected:
                all_selected[url] = {
                    "url": url,
                    "file": item["file"],
                    "family": item["family"],
                    "occurrences": [],
                }
            all_selected[url]["occurrences"].extend(item["occurrences"])

    downloads = retrieve_ancillary(all_selected, output)
    download_by_url = {item["url"]: item for item in downloads}
    profile_results = {}
    for profile_name, selected in selected_by_profile.items():
        profile_downloads = [download_by_url[url] for url in selected]
        profile_results[profile_name] = load_profile(
            profile_name, selected, profile_downloads
        )

    report = {
        "archive_root": BASE,
        "meta_kernels": meta_reports,
        "unique_ancillary_kernel_count": len(downloads),
        "ancillary_kernel_downloads": downloads,
        "profiles": profile_results,
        "state_vectors_imported": False,
        "next_gate": (
            "Only after these dependency checks pass should a small, explicitly selected "
            "set of numerical states be queried and compared with an independent SPICE path."
        ),
    }

    output.mkdir(parents=True, exist_ok=True)
    report_path = output / "cassini-kernel-dependency-validation.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    checksum_paths = [
        *[Path(item["local_path"]) for item in downloads],
        *[Path(meta["local_path"]) for group in meta_reports.values() for meta in group],
        report_path,
    ]
    (output / "SHA256SUMS").write_text("".join(
        f"{sha256(path)}  {path.relative_to(output)}\n"
        for path in checksum_paths
    ))
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    archive_path = output.parent / f"cassini-dependency-validation-{run_id}.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(output, arcname=output.name)

    summary = {
        "unique_ancillary_kernels": len(downloads),
        "profiles": {
            name: {
                "kernel_family_counts": result["kernel_family_counts"],
                "ck_files": result["ck_inventory"]["ck_file_count"],
                "ck_segments": result["ck_inventory"]["daf_segment_count"],
                "ck_object_ids": result["ck_inventory"]["object_ids"],
                "spacecraft_coverage_intervals": result["ck_inventory"]["cassini_spacecraft_coverage_interval_count"],
                "ik_fov_count": result["ik_validation"]["fov_definition_count"],
                "validation": result["validation"],
            }
            for name, result in profile_results.items()
        },
        "archive": str(archive_path),
        "state_vectors_imported": False,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
