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
        "selected_spk_count": len(selected),
        "downloaded_spks": downloaded,
        "segment_count": len(segments),
        "segments": segments,
        "cassini_spacecraft_target_id": -82,
        "cassini_spacecraft_segments": spacecraft_segments,
        "cassini_spacecraft_overlaps": spacecraft_overlaps,
        "same_target_segment_overlaps": overlaps,
        "priority_rule": "Higher load_order wins across files; higher segment_order_in_file wins within a file, per NAIF SPK priority rules.",
        "validation": {
            "ordered_kernel_list_has_102_entries": len(ordered) == 102,
            "all_path_symbols_resolved": all("$" not in item["expanded"] for item in ordered),
            "selected_nine_terminal_year_scpse_files": len(selected) == 9,
            "all_selected_spks_downloaded": len(downloaded) == len(selected),
            "all_selected_spks_have_segments": all(any(s["file"] == d["file"] for s in segments) for d in downloaded),
            "metadata_fields_present": all(all(k in s for k in ("target","center","frame","spk_type","start_et_seconds_past_j2000","stop_et_seconds_past_j2000")) for s in segments),
            "cassini_spacecraft_segment_frame_center_type_and_overlap_valid": spacecraft_metadata_valid,
        },
    }
    if not all(report["validation"].values()):
        raise SystemExit("Cassini SPK audit validation failed")
    out.mkdir(parents=True, exist_ok=True)
    inventory_path = out / "cassini-spk-segment-inventory.json"
    inventory_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    checksum_paths = [mk_path, *sorted((out / "spk").glob("*.bsp")), inventory_path]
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
        "selected_spk_count": len(selected),
        "segment_count": len(segments),
        "cassini_spacecraft_segments": len(spacecraft_segments),
        "cassini_spacecraft_overlaps": len(spacecraft_overlaps),
        "archive": str(archive_path),
        "validation": report["validation"],
    }, indent=2))

if __name__ == "__main__":
    main()
