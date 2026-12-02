#!/usr/bin/env python3
"""Retrieve all Cassini mission-year meta-kernels and audit spacecraft/cruise SPKs.

This is the archive-wide retrieval/DAF stage. It intentionally does not load the
full mission kernel pool or import state vectors; LSK/FK/PCK/SCLK/CK/IK runtime
validation is a separate gate.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tarfile
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

BASE = "https://naif.jpl.nasa.gov/pub/naif/pds/data/co-s_j_e_v-spice-6-v1.0/cosp_1000/"
MK_DIR = "extras/mk/"
LATEST_META_KERNELS = [
    (1997, 24), (1998, 24), (1999, 24), (2000, 26), (2001, 27),
    (2002, 26), (2003, 28), (2004, 28), (2005, 29), (2006, 28),
    (2007, 26), (2008, 24), (2009, 21), (2010, 20), (2011, 19),
    (2012, 16), (2013, 14), (2014, 10), (2015, 10), (2016, 8),
    (2017, 5),
]
OPERATIONAL_R_META_KERNELS = [
    "extras/mk/cas_2016_v06.tm",
    "extras/mk/cas_2017_v03.tm",
]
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
CASSINI_TARGET = -82


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str, destination: Path) -> tuple[int, str]:
    request = urllib.request.Request(
        url, headers={"User-Agent": "fenw1ck-Space-Cassini-kernel-audit/1.0"}
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    byte_count = 0
    with urllib.request.urlopen(request, timeout=180) as response:
        with destination.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
                byte_count += len(chunk)
    return byte_count, digest.hexdigest()


def assignment(raw_text: str, name: str) -> list[str]:
    match = re.search(
        r"(?im)^\\s*" + re.escape(name) + r"\\s*=\\s*\\((.*?)\\)",
        raw_text,
        re.S,
    )
    if not match:
        return []
    return re.findall(r"""['"]([^'"]+)['"]""", match.group(1))


def parse_meta_kernel(raw: bytes) -> tuple[list[str], dict[str, str]]:
    text = raw.decode("utf-8")
    symbols = assignment(text, "PATH_SYMBOLS")
    values = assignment(text, "PATH_VALUES")
    if len(symbols) != len(values):
        raise ValueError(
            f"PATH_SYMBOLS/PATH_VALUES length mismatch: {len(symbols)} vs {len(values)}"
        )
    entries = assignment(text, "KERNELS_TO_LOAD")
    if not entries:
        raise ValueError("KERNELS_TO_LOAD is missing or empty")
    return entries, dict(zip(symbols, values))


def expand_path(entry: str, symbols: dict[str, str]) -> str:
    result = entry
    for symbol, value in symbols.items():
        result = result.replace("$" + symbol, value)
    if "$" in result:
        raise ValueError(f"Unresolved path symbol in {entry!r}: {result!r}")
    return result


def kernel_family(path: str) -> str:
    suffix = Path(path).suffix.lower()
    return {
        ".tls": "LSK",
        ".tpc": "text_PCK",
        ".bpc": "binary_PCK",
        ".tf": "FK",
        ".ti": "IK",
        ".tsc": "SCLK",
        ".bc": "CK",
        ".bsp": "SPK",
        ".dsk": "DSK",
        ".tm": "meta_kernel",
    }.get(suffix, suffix.lstrip(".") or "unknown")


def is_selected_spk(path: str) -> bool:
    name = Path(path).name
    return name.lower().endswith(".bsp") and (
        "SCPSE" in name or name.startswith("co_")
    )


def spk_family(path: str) -> str:
    name = Path(path).name
    if name.startswith("co_"):
        return "cruise"
    if "RU_SCPSE" in name:
        return "RU"
    if "R_SCPSE" in name:
        return "R"
    return "spacecraft_other"


def inspect_spk(path: Path, file_name: str, digest: str, spice) -> list[dict]:
    handle = spice.dafopr(str(path))
    segments = []
    try:
        spice.dafbfs(handle)
        segment_order = 0
        while spice.daffna():
            segment_order += 1
            summary = spice.dafgs()
            dc, ic = spice.dafus(summary, 2, 6)
            segments.append({
                "file": file_name,
                "segment_order_in_file": segment_order,
                "segment_name": spice.dafgn().strip(),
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
    return segments


def add_occurrence(selected: dict[str, dict], url: str, expanded: str,
                   family: str, occurrence: dict) -> None:
    if url not in selected:
        selected[url] = {
            "url": url,
            "expanded_path": expanded,
            "file": Path(urlparse(url).path).name,
            "family": family,
            "occurrences": [],
        }
    selected[url]["occurrences"].append(occurrence)


def find_overlaps(segments: list[dict], family_label: str) -> list[dict]:
    overlaps = []
    for index, left in enumerate(segments):
        for right in segments[index + 1:]:
            if left["target"] != right["target"]:
                continue
            start = max(left["start_et_seconds_past_j2000"],
                        right["start_et_seconds_past_j2000"])
            stop = min(left["stop_et_seconds_past_j2000"],
                       right["stop_et_seconds_past_j2000"])
            if start > stop:
                continue
            left_priority = (left["effective_load_order"], left["segment_order_in_file"])
            right_priority = (right["effective_load_order"], right["segment_order_in_file"])
            winner = left if left_priority >= right_priority else right
            overlaps.append({
                "family": family_label,
                "target": left["target"],
                "start_et": start,
                "stop_et": stop,
                "left": [left["file"], left["segment_order_in_file"]],
                "right": [right["file"], right["segment_order_in_file"]],
                "higher_priority": [winner["file"], winner["segment_order_in_file"]],
                "priority_rule": "later-loaded file, then later DAF segment in the same file",
            })
    return overlaps


def main() -> None:
    import argparse
    import spiceypy as spice

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path,
                        default=Path("build/cassini-mission-kernel-audit"))
    args = parser.parse_args()
    output = args.output
    source_dir = output / "source" / "meta-kernels"

    mkinfo_url = urljoin(BASE, MK_DIR + "mkinfo.txt")
    mkinfo_path = source_dir / "mkinfo.txt"
    mkinfo_bytes, mkinfo_hash = download(mkinfo_url, mkinfo_path)

    selected_annual: dict[str, dict] = {}
    annual_reports = []
    all_kernel_entries = []
    global_load_order = 0

    for year, version in LATEST_META_KERNELS:
        file_name = f"cas_{year}_v{version:02d}.tm"
        relative = MK_DIR + file_name
        url = urljoin(BASE, relative)
        local = source_dir / file_name
        byte_count, digest = download(url, local)
        entries, symbols = parse_meta_kernel(local.read_bytes())
        ordered = []
        selected_count = 0
        for entry_index, literal in enumerate(entries):
            expanded = expand_path(literal, symbols)
            kernel_url = urljoin(BASE, expanded)
            family = kernel_family(expanded)
            record = {
                "mission_year": year,
                "meta_kernel": file_name,
                "entry_index": entry_index,
                "global_load_order": global_load_order,
                "literal": literal,
                "expanded": expanded,
                "url": kernel_url,
                "kernel_family": family,
            }
            ordered.append(record)
            all_kernel_entries.append(record)
            if is_selected_spk(expanded):
                selected_count += 1
                add_occurrence(
                    selected_annual, kernel_url, expanded, spk_family(expanded),
                    {
                        "mission_year": year,
                        "meta_kernel": file_name,
                        "entry_index": entry_index,
                        "global_load_order": global_load_order,
                        "literal": literal,
                        "expanded": expanded,
                    },
                )
            global_load_order += 1

        annual_reports.append({
            "mission_year": year,
            "version": version,
            "file": file_name,
            "url": url,
            "bytes": byte_count,
            "sha256": digest,
            "path_symbols": symbols,
            "ordered_kernel_count": len(entries),
            "selected_spacecraft_or_cruise_spk_occurrences": selected_count,
            "ordered_kernel_list": ordered,
        })

    # Preserve the two already-validated historical meta-kernels that define the
    # separate operational R-series load sequence.
    selected_r: dict[str, dict] = {}
    r_meta_reports = []
    r_global_order = 0
    for source_index, relative in enumerate(OPERATIONAL_R_META_KERNELS):
        url = urljoin(BASE, relative)
        file_name = Path(relative).name
        local = source_dir / "operational_R_sources" / file_name
        byte_count, digest = download(url, local)
        entries, symbols = parse_meta_kernel(local.read_bytes())
        ordered = []
        for entry_index, literal in enumerate(entries):
            expanded = expand_path(literal, symbols)
            kernel_url = urljoin(BASE, expanded)
            ordered.append({
                "entry_index": entry_index,
                "global_load_order": r_global_order,
                "literal": literal,
                "expanded": expanded,
                "url": kernel_url,
                "kernel_family": kernel_family(expanded),
            })
            name = Path(expanded).name
            if name in OPERATIONAL_R_SPKS and "R_SCPSE" in name:
                add_occurrence(
                    selected_r, kernel_url, expanded, "operational_R",
                    {
                        "source_meta_kernel": file_name,
                        "source_index": source_index,
                        "entry_index": entry_index,
                        "global_load_order": r_global_order,
                        "literal": literal,
                        "expanded": expanded,
                    },
                )
            r_global_order += 1
        r_meta_reports.append({
            "file": file_name,
            "url": url,
            "bytes": byte_count,
            "sha256": digest,
            "ordered_kernel_count": len(entries),
            "ordered_kernel_list": ordered,
        })

    r_names_in_source_order = [
        item["file"] for item in sorted(
            selected_r.values(),
            key=lambda value: min(x["global_load_order"] for x in value["occurrences"]),
        )
    ]
    if set(r_names_in_source_order) != set(OPERATIONAL_R_SPKS):
        raise ValueError(
            "Operational R-series source meta-kernels do not resolve to the validated "
            f"eight-file set. Found: {r_names_in_source_order}"
        )

    def retrieve_and_inspect(items: dict[str, dict], folder: str):
        downloads = []
        segments = []
        for url, item in sorted(
            items.items(),
            key=lambda pair: max(x["global_load_order"] for x in pair[1]["occurrences"]),
        ):
            local_name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12] + "_" + item["file"]
            local = output / folder / local_name
            print(f"Downloading {item['family']} SPK {item['file']}: {url}", flush=True)
            byte_count, digest = download(url, local)
            occurrences = sorted(item["occurrences"],
                                 key=lambda occurrence: occurrence["global_load_order"])
            effective_order = max(x["global_load_order"] for x in occurrences)
            file_segments = inspect_spk(local, item["file"], digest, spice)
            for segment in file_segments:
                segment["family"] = item["family"]
                segment["effective_load_order"] = effective_order
                segment["source_occurrences"] = occurrences
                segments.append(segment)
            downloads.append({
                "file": item["file"],
                "url": url,
                "family": item["family"],
                "local_path": str(local),
                "bytes": byte_count,
                "sha256": digest,
                "effective_load_order": effective_order,
                "occurrences": occurrences,
                "segment_count": len(file_segments),
            })
        return downloads, segments

    annual_downloads, annual_segments = retrieve_and_inspect(
        selected_annual, "spk_mission_year"
    )
    r_downloads, r_segments = retrieve_and_inspect(selected_r, "spk_operational_R")

    annual_overlaps = find_overlaps(annual_segments, "latest_annual_meta_kernels")
    r_overlaps = find_overlaps(r_segments, "operational_R")
    ru_segments = [item for item in annual_segments if item["family"] == "RU"]
    cross_family_overlaps = []
    for ru in ru_segments:
        for rseg in r_segments:
            if ru["target"] != rseg["target"]:
                continue
            start = max(ru["start_et_seconds_past_j2000"],
                        rseg["start_et_seconds_past_j2000"])
            stop = min(ru["stop_et_seconds_past_j2000"],
                       rseg["stop_et_seconds_past_j2000"])
            if start <= stop:
                cross_family_overlaps.append({
                    "ru_file": ru["file"],
                    "operational_r_file": rseg["file"],
                    "start_et": start,
                    "stop_et": stop,
                    "priority": "not resolved; RU and operational R are separate reconstruction families",
                })

    cruise_files = sorted(item["file"] for item in annual_downloads
                          if item["family"] == "cruise")
    annual_spacecraft_segments = [x for x in annual_segments if x["target"] == CASSINI_TARGET]
    r_spacecraft_segments = [x for x in r_segments if x["target"] == CASSINI_TARGET]
    all_segments = annual_segments + r_segments
    metadata_complete = all(
        all(key in item for key in (
            "target", "center", "frame", "spk_type",
            "start_et_seconds_past_j2000", "stop_et_seconds_past_j2000",
        ))
        for item in all_segments
    )

    report = {
        "archive_root": BASE,
        "mkinfo": {
            "url": mkinfo_url,
            "local_path": str(mkinfo_path),
            "bytes": mkinfo_bytes,
            "sha256": mkinfo_hash,
        },
        "annual_meta_kernels": annual_reports,
        "annual_meta_kernel_count": len(annual_reports),
        "all_ordered_kernel_entries": all_kernel_entries,
        "selected_annual_spk_count": len(annual_downloads),
        "annual_spk_downloads": annual_downloads,
        "annual_spk_segments": annual_segments,
        "annual_spk_overlaps": annual_overlaps,
        "cruise_spk_files": cruise_files,
        "operational_R_source_meta_kernels": r_meta_reports,
        "operational_R_source_load_order": r_names_in_source_order,
        "operational_R_spk_downloads": r_downloads,
        "operational_R_spk_segments": r_segments,
        "operational_R_spk_overlaps": r_overlaps,
        "RU_operational_R_cross_family_overlaps": cross_family_overlaps,
        "cassini_target_id": CASSINI_TARGET,
        "cassini_annual_spacecraft_segment_count": len(annual_spacecraft_segments),
        "cassini_operational_R_segment_count": len(r_spacecraft_segments),
        "validation": {
            "all_21_latest_annual_meta_kernels_retrieved": len(annual_reports) == 21,
            "all_annual_meta_kernels_have_ordered_entries": all(
                item["ordered_kernel_count"] > 0 for item in annual_reports
            ),
            "all_path_symbols_resolved": all(
                "$" not in entry["expanded"] for entry in all_kernel_entries
            ),
            "all_selected_annual_spks_downloaded": len(annual_downloads) == len(selected_annual),
            "all_selected_annual_spks_have_daf_segments": all(
                item["segment_count"] > 0 for item in annual_downloads
            ),
            "three_merged_cruise_spks_found": len(cruise_files) == 3,
            "all_eight_operational_R_spks_retrieved": set(r_names_in_source_order) == set(OPERATIONAL_R_SPKS),
            "all_operational_R_spks_have_daf_segments": all(
                item["segment_count"] > 0 for item in r_downloads
            ),
            "all_operational_R_spks_contain_cassini_target": all(
                any(segment["file"] == item["file"] and segment["target"] == CASSINI_TARGET
                    for segment in r_segments)
                for item in r_downloads
            ),
            "annual_spk_segments_include_cassini": len(annual_spacecraft_segments) > 0,
            "operational_R_segments_include_cassini": len(r_spacecraft_segments) > 0,
            "all_daf_segment_metadata_complete": metadata_complete,
            "all_annual_overlaps_have_priority": all(
                item["higher_priority"] is not None for item in annual_overlaps
            ),
            "all_operational_R_overlaps_have_priority": all(
                item["higher_priority"] is not None for item in r_overlaps
            ),
        },
    }

    output.mkdir(parents=True, exist_ok=True)
    inventory = output / "cassini-mission-kernel-daf-inventory.json"
    inventory.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n")
    checksum_paths = [
        *sorted(source_dir.glob("*.tm")),
        *sorted((source_dir / "operational_R_sources").glob("*.tm")),
        mkinfo_path,
        *sorted((output / "spk_mission_year").glob("*.bsp")),
        *sorted((output / "spk_operational_R").glob("*.bsp")),
        inventory,
    ]
    (output / "SHA256SUMS").write_text("".join(
        f"{sha256_bytes(path.read_bytes())}  {path.relative_to(output)}\\n"
        for path in checksum_paths
    ))

    if not all(report["validation"].values()):
        print(json.dumps(report["validation"], indent=2))
        raise SystemExit("Cassini archive-wide meta-kernel/SPK DAF validation failed")

    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    archive_path = output.parent / f"cassini-mission-kernel-audit-{run_id}.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(output, arcname=output.name)

    print(json.dumps({
        "annual_meta_kernel_count": len(annual_reports),
        "ordered_kernel_entries": len(all_kernel_entries),
        "selected_annual_spks": len(annual_downloads),
        "cruise_spk_files": cruise_files,
        "annual_daf_segments": len(annual_segments),
        "annual_cassini_segments": len(annual_spacecraft_segments),
        "annual_overlap_count": len(annual_overlaps),
        "operational_R_spks": r_names_in_source_order,
        "operational_R_daf_segments": len(r_segments),
        "operational_R_cassini_segments": len(r_spacecraft_segments),
        "operational_R_overlap_count": len(r_overlaps),
        "RU_R_cross_family_overlap_count": len(cross_family_overlaps),
        "archive": str(archive_path),
        "validation": report["validation"],
    }, indent=2))


if __name__ == "__main__":
    main()
