#!/usr/bin/env python3
"""Retrieve and audit Cassini's authoritative 2017 meta-kernel and SPK segments."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import tarfile
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

BASE = "https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/"
MK_REL = "extras/mk/cas_2017_v05.tm"
HISTORICAL_2017_MK_RELS = [f"extras/mk/cas_2017_v0{version}.tm" for version in range(1, 5)]
HISTORICAL_2016_MK_RELS = [f"extras/mk/cas_2016_v0{version}.tm" for version in range(1, 9)]
# Operational R-series files spanning the same terminal-year event range as the RU set.
# These are confirmed in the NAIF archive SPK directory, but are not loaded by cas_2017_v05.tm.
OPERATIONAL_R_SPKS = [
    "170323R_SCPSE_16329_16363.bsp",
    "170509R_SCPSE_16363_17061.bsp",
    "170720R_SCPSE_17061_17104.bsp",
    "170811R_SCPSE_17104_17117.bsp",
    "171017R_SCPSE_17117_17146.bsp",
    "171024R_SCPSE_17146_17177.bsp",
    "171031R_SCPSE_17177_17224.bsp",
    "171214R_SCPSE_17224_17258.bsp",
]

def fetch(url: str, dest: Path) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "fenw1ck-Space-Cassini-SPICE-audit/1.0"})
    with urllib.request.urlopen(req, timeout=120) as response:
        data = response.read()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return data

def assignment(text: str, name: str) -> list[str]:
    match = re.search(r"(?im)^\s*" + re.escape(name) + r"\s*=\s*\((.*?)\)", text, re.S)
    if not match:
        return []
    return re.findall(r"""['"]([^'"]+)['"]""", match.group(1))

def parse_kernel_list(raw: bytes) -> tuple[list[str], dict[str, str]]:
    text = raw.decode("utf-8")
    symbols, values = assignment(text, "PATH_SYMBOLS"), assignment(text, "PATH_VALUES")
    if len(symbols) != len(values):
        raise ValueError(f"PATH_SYMBOLS/PATH_VALUES length mismatch: {len(symbols)} vs {len(values)}")
    paths = dict(zip(symbols, values))
    entries = assignment(text, "KERNELS_TO_LOAD")
    if not entries:
        raise ValueError("KERNELS_TO_LOAD is missing or empty")
    return entries, paths

def expand_path(entry: str, paths: dict[str, str]) -> str:
    result = entry
    for symbol, value in paths.items():
        result = result.replace("$" + symbol, value)
    if "$" in result:
        raise ValueError(f"Unresolved path symbol in {entry!r}: {result!r}")
    return result

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("build/cassini-spk-audit"))
    args = parser.parse_args()
    out = args.output
    mk_url = urljoin(BASE, MK_REL)
    mk_path = out / "source" / "cas_2017_v05.tm"
    raw = fetch(mk_url, mk_path)
    entries, symbols = parse_kernel_list(raw)
    historical_meta_kernels = []
    for historical_rel in HISTORICAL_2017_MK_RELS:
        historical_url = urljoin(BASE, historical_rel)
        historical_path = out / "source" / "versions" / Path(historical_rel).name
        historical_raw = fetch(historical_url, historical_path)
        historical_entries, historical_symbols = parse_kernel_list(historical_raw)
        historical_scpse = []
        for historical_index, historical_entry in enumerate(historical_entries):
            historical_expanded = expand_path(historical_entry, historical_symbols)
            historical_name = Path(historical_expanded).name
            if "SCPSE" in historical_name and historical_name.lower().endswith(".bsp"):
                historical_scpse.append({
                    "load_order": historical_index,
                    "file": historical_name,
                    "family": "RU" if "RU_SCPSE" in historical_name else ("R" if "R_SCPSE" in historical_name else "other"),
                })
        historical_meta_kernels.append({
            "file": Path(historical_rel).name,
            "url": historical_url,
            "bytes": len(historical_raw),
            "sha256": hashlib.sha256(historical_raw).hexdigest(),
            "ordered_kernel_count": len(historical_entries),
            "scpse_files_in_load_order": historical_scpse,
        })
    historical_2016_meta_kernels = []
    for historical_rel in HISTORICAL_2016_MK_RELS:
        historical_url = urljoin(BASE, historical_rel)
        historical_path = out / "source" / "versions" / Path(historical_rel).name
        historical_raw = fetch(historical_url, historical_path)
        historical_entries, historical_symbols = parse_kernel_list(historical_raw)
        historical_scpse = []
        for historical_index, historical_entry in enumerate(historical_entries):
            historical_expanded = expand_path(historical_entry, historical_symbols)
            historical_name = Path(historical_expanded).name
            if "SCPSE" in historical_name and historical_name.lower().endswith(".bsp"):
                historical_scpse.append({
                    "load_order": historical_index,
                    "file": historical_name,
                    "family": "RU" if "RU_SCPSE" in historical_name else ("R" if "R_SCPSE" in historical_name else "other"),
                })
        historical_2016_meta_kernels.append({
            "file": Path(historical_rel).name,
            "url": historical_url,
            "bytes": len(historical_raw),
            "sha256": hashlib.sha256(historical_raw).hexdigest(),
            "ordered_kernel_count": len(historical_entries),
            "scpse_files_in_load_order": historical_scpse,
        })
    historical_2016_r_mk = next((
        item for item in reversed(historical_2016_meta_kernels)
        if any(entry["family"] == "R" and entry["file"] in OPERATIONAL_R_SPKS
               for entry in item["scpse_files_in_load_order"])
    ), None)
    ordered = []
    selected = []
    for index, entry in enumerate(entries):
        expanded = expand_path(entry, symbols)
        # NAIF PATH_VALUES is relative to the archive data root for this file.
        url = urljoin(BASE, expanded)
        record = {"load_order": index, "literal": entry, "expanded": expanded, "url": url}
        ordered.append(record)
        base = Path(urlparse(url).path).name
        if base.lower().endswith(".bsp") and ("SCPSE" in base or base.startswith("co_")):
            selected.append(record)

    if not selected:
        raise ValueError("No spacecraft SCPSE or merged cruise SPKs found in meta-kernel list")

    import spiceypy as spice
    segments = []
    downloaded = []
    for item in selected:
        name = Path(urlparse(item["url"]).path).name
        local = out / "spk" / name
        print(f"Downloading selected SPK {name}: {item['url']}", flush=True)
        blob = fetch(item["url"], local)
        digest = hashlib.sha256(blob).hexdigest()
        handle = spice.dafopr(str(local))
        try:
            spice.dafbfs(handle)
            seg_index = 0
            while spice.daffna():
                seg_index += 1
                summary = spice.dafgs()
                dc, ic = spice.dafus(summary, 2, 6)
                segname = spice.dafgn().strip()
                segments.append({
                    "file": name,
                    "file_load_order": item["load_order"],
                    "segment_order_in_file": seg_index,
                    "segment_name": segname,
                    "target": int(ic[0]),
                    "center": int(ic[1]),
                    "frame": int(ic[2]),
                    "spk_type": int(ic[3]),
                    "start_et_seconds_past_j2000": float(dc[0]),
                    "stop_et_seconds_past_j2000": float(dc[1]),
                    "file_sha256": digest,
                })
        finally:
            spice.dafcls(handle)
        downloaded.append({
            "file": name, "url": item["url"], "load_order": item["load_order"],
            "bytes": len(blob), "sha256": digest,
        })

    # Separately inspect operational R-series files confirmed in the NAIF SPK directory.
    # They are not in cas_2017_v05.tm, so their chronological filename order is not treated
    # as a verified SPICE load order and no cross-family priority winner is asserted.
    operational_r_downloads = []
    operational_r_segments = []
    for directory_order, name in enumerate(OPERATIONAL_R_SPKS):
        url = urljoin(BASE, "data/spk/" + name)
        local = out / "spk_operational_R" / name
        print(f"Downloading operational R-series SPK {name}: {url}", flush=True)
        blob = fetch(url, local)
        digest = hashlib.sha256(blob).hexdigest()
        handle = spice.dafopr(str(local))
        try:
            spice.dafbfs(handle)
            seg_index = 0
            while spice.daffna():
                seg_index += 1
                summary = spice.dafgs()
                dc, ic = spice.dafus(summary, 2, 6)
                operational_r_segments.append({
                    "file": name,
                    "directory_sequence_order": directory_order,
                    "segment_order_in_file": seg_index,
                    "segment_name": spice.dafgn().strip(),
                    "target": int(ic[0]),
                    "center": int(ic[1]),
                    "frame": int(ic[2]),
                    "spk_type": int(ic[3]),
                    "start_et_seconds_past_j2000": float(dc[0]),
                    "stop_et_seconds_past_j2000": float(dc[1]),
                    "file_sha256": digest,
                    "spice_load_order": None,
                })
        finally:
            spice.dafcls(handle)
        operational_r_downloads.append({
            "file": name, "url": url, "directory_sequence_order": directory_order,
            "bytes": len(blob), "sha256": digest,
        })

    operational_r_spacecraft = [x for x in operational_r_segments if x["target"] == -82]
    ru_spacecraft = [x for x in segments if x["target"] == -82]
    # Construct an explicit chronological R-series load order from the annual
    # Latest 2016 annual MK that still lists operational R files, then 2017 v03.
    # Preserve each source list's exact order; this is a project-defined concatenation,
    # not a single NAIF all-mission meta-kernel.
    verified_r_load_order = []
    historical_r_sources = []
    if historical_2016_r_mk is not None:
        historical_r_sources.append(historical_2016_r_mk["scpse_files_in_load_order"])
    historical_r_sources.append(
        next(x for x in historical_meta_kernels if x["file"] == "cas_2017_v03.tm")["scpse_files_in_load_order"]
    )
    for source_list in historical_r_sources:
        for item in source_list:
            if item["family"] == "R" and item["file"] in OPERATIONAL_R_SPKS and item["file"] not in verified_r_load_order:
                verified_r_load_order.append(item["file"])
    verified_r_priority = {name: order for order, name in enumerate(verified_r_load_order)}
    operational_r_internal_overlaps = []
    operational_r_cross_file_overlaps = []
    for i, left in enumerate(operational_r_spacecraft):
        for right in operational_r_spacecraft[i + 1:]:
            start = max(left["start_et_seconds_past_j2000"], right["start_et_seconds_past_j2000"])
            stop = min(left["stop_et_seconds_past_j2000"], right["stop_et_seconds_past_j2000"])
            if start <= stop and left["file"] == right["file"]:
                winner = max((left, right), key=lambda x: x["segment_order_in_file"])
                operational_r_internal_overlaps.append({
                    "file": left["file"],
                    "left_segment_order": left["segment_order_in_file"],
                    "right_segment_order": right["segment_order_in_file"],
                    "start_et": start, "stop_et": stop,
                    "higher_priority_segment_order": winner["segment_order_in_file"],
                    "priority": "resolved_later_segment_in_same_spk_file",
                })
            elif start <= stop:
                left_order = verified_r_priority.get(left["file"])
                right_order = verified_r_priority.get(right["file"])
                if left_order is not None and right_order is not None:
                    winner = max(
                        (left, right),
                        key=lambda x: (verified_r_priority[x["file"]], x["segment_order_in_file"])
                    )
                    priority = "resolved_project_sequence_from_2016_R_meta_kernel_then_2017_v03"
                    winner_file = winner["file"]
                    winner_segment = winner["segment_order_in_file"]
                else:
                    priority = "unresolved_no_verified_annual_meta_kernel_order"
                    winner_file = None
                    winner_segment = None
                operational_r_cross_file_overlaps.append({
                    "left_file": left["file"],
                    "left_segment_order": left["segment_order_in_file"],
                    "right_file": right["file"],
                    "right_segment_order": right["segment_order_in_file"],
                    "start_et": start, "stop_et": stop,
                    "higher_priority_file": winner_file,
                    "higher_priority_segment_order": winner_segment,
                    "priority": priority,
                })
    ru_r_cross_family_overlaps = []
    for ru in ru_spacecraft:
        for rseg in operational_r_spacecraft:
            start = max(ru["start_et_seconds_past_j2000"], rseg["start_et_seconds_past_j2000"])
            stop = min(ru["stop_et_seconds_past_j2000"], rseg["stop_et_seconds_past_j2000"])
            if start <= stop:
                ru_r_cross_family_overlaps.append({
                    "ru_file": ru["file"], "operational_r_file": rseg["file"],
                    "start_et": start, "stop_et": stop,
                    "priority": "not_comparable_as_one_load_set_without_explicit_selection",
                })

    # Later-loaded files and later segments within a file have higher priority.
    for segment in segments:
        segment["priority"] = [segment["file_load_order"], segment["segment_order_in_file"]]
    overlaps = []
    for i, left in enumerate(segments):
        for right in segments[i + 1:]:
            if left["target"] != right["target"]:
                continue
            start = max(left["start_et_seconds_past_j2000"], right["start_et_seconds_past_j2000"])
            stop = min(left["stop_et_seconds_past_j2000"], right["stop_et_seconds_past_j2000"])
            if start <= stop:
                winner = max((left, right), key=lambda x: tuple(x["priority"]))
                overlaps.append({
                    "target": left["target"], "start_et": start, "stop_et": stop,
                    "left": [left["file"], left["segment_order_in_file"]],
                    "right": [right["file"], right["segment_order_in_file"]],
                    "higher_priority": [winner["file"], winner["segment_order_in_file"]],
                })

    spacecraft_segments = [segment for segment in segments if segment["target"] == -82]
    spacecraft_overlaps = [overlap for overlap in overlaps if overlap["target"] == -82]
    spacecraft_metadata_valid = (
        len(spacecraft_segments) == 9
        and all(segment["center"] == 6 and segment["frame"] == 1 and segment["spk_type"] == 1
                for segment in spacecraft_segments)
        and len(spacecraft_overlaps) == 8
        and all(abs((overlap["stop_et"] - overlap["start_et"]) - 1.0) < 1e-9
                for overlap in spacecraft_overlaps)
    )

    report = {
        "source_meta_kernel": mk_url,
        "meta_kernel_path": str(mk_path),
        "meta_kernel_bytes": len(raw),
        "meta_kernel_sha256": hashlib.sha256(raw).hexdigest(),
        "path_symbols": symbols,
        "ordered_kernel_list": ordered,
        "historical_2017_meta_kernels": historical_meta_kernels,
        "historical_2016_meta_kernels": historical_2016_meta_kernels,
        "historical_2016_r_series_source_meta_kernel": historical_2016_r_mk,
        "selected_spk_count": len(selected),
        "downloaded_spks": downloaded,
        "segment_count": len(segments),
        "segments": segments,
        "cassini_spacecraft_target_id": -82,
        "cassini_spacecraft_segments": spacecraft_segments,
        "cassini_spacecraft_overlaps": spacecraft_overlaps,
        "same_target_segment_overlaps": overlaps,
        "operational_r_series": {
            "source_directory": urljoin(BASE, "data/spk/"),
            "files": operational_r_downloads,
            "verified_load_order_source": [
                historical_2016_r_mk["file"] if historical_2016_r_mk else None, "cas_2017_v03.tm"
            ],
            "verified_load_order": verified_r_load_order,
            "segment_count": len(operational_r_segments),
            "segments": operational_r_segments,
            "cassini_spacecraft_segments": operational_r_spacecraft,
            "cassini_internal_overlaps": operational_r_internal_overlaps,
            "cassini_cross_file_overlaps": operational_r_cross_file_overlaps,
            "ru_r_cross_family_overlaps": ru_r_cross_family_overlaps,
            "priority_note": (
                "Within-file overlaps are resolved by later DAF segment order. Cross-file R-series "
                f"priority is resolved under the explicit project sequence formed by concatenating "
                f"{historical_2016_r_mk['file']} and cas_2017_v03.tm R-series entries in their "
                "published KERNELS_TO_LOAD order. This is not a single published all-mission "
                "meta-kernel. RU/R cross-family overlaps remain unresolved because RU and operational "
                "R products are separate reconstruction families and are not loaded together in this baseline."
            ),
        },
        "priority_rule": "Higher load_order wins across files; higher segment_order_in_file wins within a file, per NAIF SPK priority rules.",
        "validation": {
            "ordered_kernel_list_has_102_entries": len(ordered) == 102,
            "all_four_prior_2017_meta_kernels_retrieved": len(historical_meta_kernels) == 4,
            "all_eight_2016_meta_kernel_versions_retrieved": len(historical_2016_meta_kernels) == 8,
            "historical_2016_operational_r_meta_kernel_found": historical_2016_r_mk is not None,
            "operational_r_load_order_covers_all_eight_files": set(verified_r_load_order) == set(OPERATIONAL_R_SPKS),
            "all_path_symbols_resolved": all("$" not in item["expanded"] for item in ordered),
            "selected_nine_terminal_year_scpse_files": len(selected) == 9,
            "all_selected_spks_downloaded": len(downloaded) == len(selected),
            "all_selected_spks_have_segments": all(any(s["file"] == d["file"] for s in segments) for d in downloaded),
            "metadata_fields_present": all(all(k in s for k in ("target","center","frame","spk_type","start_et_seconds_past_j2000","stop_et_seconds_past_j2000")) for s in segments),
            "cassini_spacecraft_segment_frame_center_type_and_overlap_valid": spacecraft_metadata_valid,
            "all_eight_operational_r_spks_downloaded": len(operational_r_downloads) == len(OPERATIONAL_R_SPKS),
            "all_eight_operational_r_spks_have_cassini_segments": all(
                any(segment["file"] == name for segment in operational_r_spacecraft)
                for name in OPERATIONAL_R_SPKS
            ),
            "operational_r_spacecraft_metadata_fields_present": all(
                all(key in segment for key in ("target", "center", "frame", "spk_type",
                    "start_et_seconds_past_j2000", "stop_et_seconds_past_j2000"))
                for segment in operational_r_spacecraft
            ),
            "operational_r_within_file_overlaps_have_daf_priority": all(
                item["priority"] == "resolved_later_segment_in_same_spk_file"
                and item["higher_priority_segment_order"] == max(
                    item["left_segment_order"], item["right_segment_order"])
                for item in operational_r_internal_overlaps
            ),
            "operational_r_cross_file_overlaps_have_verified_priority": all(
                item["priority"] == "resolved_project_sequence_from_2016_R_meta_kernel_then_2017_v03"
                and item["higher_priority_file"] is not None
                for item in operational_r_cross_file_overlaps
            ),
        },
    }
    if not all(report["validation"].values()):
        print(json.dumps({"validation": report["validation"],
                          "operational_r_spacecraft_segment_count": len(operational_r_spacecraft)}, indent=2))
        raise SystemExit("Cassini SPK audit validation failed")
    out.mkdir(parents=True, exist_ok=True)
    inventory_path = out / "cassini-spk-segment-inventory.json"
    inventory_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    checksum_paths = [
        mk_path, *sorted((out / "source" / "versions").glob("*.tm")),
        *sorted((out / "spk").glob("*.bsp")),
        *sorted((out / "spk_operational_R").glob("*.bsp")), inventory_path
    ]
    (out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(out)}\n"
        for path in checksum_paths
    ))
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    archive_path = out.parent / f"cassini-spk-audit-{run_id}.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(out, arcname=out.name)
    print(json.dumps({
        "meta_kernel_bytes": report["meta_kernel_bytes"],
        "meta_kernel_sha256": report["meta_kernel_sha256"],
        "ordered_kernel_entries": len(ordered),
        "historical_2017_meta_kernel_versions": len(historical_meta_kernels),
        "historical_2016_meta_kernel_versions": len(historical_2016_meta_kernels),
        "historical_2016_scpse_counts": {
            item["file"]: len(item["scpse_files_in_load_order"])
            for item in historical_2016_meta_kernels
        },
        "historical_2016_r_series_source": (
            historical_2016_r_mk["file"] if historical_2016_r_mk else None
        ),
        "verified_operational_r_load_order": verified_r_load_order,
        "historical_2017_scpse_counts": {
            item["file"]: len(item["scpse_files_in_load_order"])
            for item in historical_meta_kernels
        },
        "selected_spk_count": len(selected),
        "segment_count": len(segments),
        "cassini_spacecraft_segments": len(spacecraft_segments),
        "cassini_spacecraft_overlaps": len(spacecraft_overlaps),
        "operational_r_spk_count": len(operational_r_downloads),
        "operational_r_spacecraft_segments": len(operational_r_spacecraft),
        "operational_r_within_file_overlaps": len(operational_r_internal_overlaps),
        "operational_r_cross_file_overlaps": len(operational_r_cross_file_overlaps),
        "ru_r_cross_family_overlaps": len(ru_r_cross_family_overlaps),
        "archive": str(archive_path),
        "validation": report["validation"],
    }, indent=2))

if __name__ == "__main__":
    main()
