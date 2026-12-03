"""Build data/manifest.json, the list of artifacts the browser engine may load.

Standard library only, so artifact-building workflows can run it right after
they rebuild an artifact. Each entry records the file's SHA-256 and size, which
the engine checks before use, plus its frames and time coverage. Reference
frame records are copied from the canonical bundles so the engine uses the
same definitions as the data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"
FRAME_BUNDLES = ("data/catalog.json", "data/moon-dynamics-hourly.json", "data/stellar-catalog.json")

# IAU 2006 Resolution B3 constants (TCB -> TDB), matching engine/time.js.
L_B = 1.550519768e-8
T0_JD = 2443144.5003725
TDB0_S = -6.55e-5


def tcb_to_tdb(jd_tcb: float) -> float:
    return jd_tcb - L_B * (jd_tcb - T0_JD) + TDB0_S / 86400


def julian_epoch_to_jd(year: float) -> float:
    return 2451545.0 + (year - 2000) * 365.25


def _rows_range(bodies: list[dict[str, Any]]) -> tuple[float, float]:
    # Common interval over which every body in the view has samples.
    ranges = [(b["states"][0][0], b["states"][-1][0]) for b in bodies if b.get("states")]
    return max(r[0] for r in ranges), min(r[1] for r in ranges)


def trajectory_entry(data: dict[str, Any]) -> dict[str, Any]:
    if data.get("time_standard") != "TDB":
        raise SystemExit("trajectory-playback.json must be in TDB")
    views: dict[str, dict[str, Any]] = {}
    for name in ("ssb", "heliocentric"):
        view = data["views"][name]
        start, end = _rows_range(view["bodies"])
        views[name] = {"reference_frame_id": view["reference_frame_id"], "start_jd_tdb": start, "end_jd_tdb": end}
    for parent, view in data["views"]["planet_centered"].items():
        start, end = _rows_range(view["bodies"])
        views[f"planet_centered.{parent}"] = {
            "reference_frame_id": f"jpl-horizons-relative-icrf-tdb-{parent}",
            "start_jd_tdb": start,
            "end_jd_tdb": end,
        }
    return {
        "kind": "state_vector_playback",
        "schema_version": data["schema_version"],
        "position_unit": data["position_unit"],
        "velocity_unit": data["velocity_unit"],
        "reference_frame_ids": sorted({v["reference_frame_id"] for v in views.values()}),
        "coverage": {
            "time_standard": "TDB",
            "start_jd_tdb": min(v["start_jd_tdb"] for v in views.values()),
            "end_jd_tdb": max(v["end_jd_tdb"] for v in views.values()),
            "views": views,
        },
    }


def stellar_entry(data: dict[str, Any]) -> dict[str, Any]:
    frame = data["reference_frame"]
    if frame.get("time_standard") != "TCB":
        raise SystemExit("stellar-playback.json is expected in TCB")
    lo, hi = data["epoch_motion_model"]["epoch_control_range_julian_year"]
    return {
        "kind": "stellar_epoch_motion",
        "schema_version": data["schema_version"],
        "position_unit": frame["position_unit"],
        "velocity_unit": frame["velocity_unit"],
        "reference_frame_ids": ["gaia-dr3-icrs-j2016-tcb"],
        "coverage": {
            "time_standard": "TCB",
            "epoch_control_range_julian_year": [lo, hi],
            "start_jd_tdb": tcb_to_tdb(julian_epoch_to_jd(lo)),
            "end_jd_tdb": tcb_to_tdb(julian_epoch_to_jd(hi)),
            "note": "Propagation range offered by the artifact's epoch control (rectilinear motion; see the artifact's epoch_motion_model limitations). Bounds converted from TCB to TDB.",
        },
    }


def leap_entry(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": "time_table",
        "schema_version": data["schema_version"],
        "reference_frame_ids": [],
        "coverage": {"time_standard": "UTC", "valid_until_utc": data["valid_until_utc"]},
    }


def accuracy_entry(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": "validation_report",
        "schema_version": "1.0.0",
        "reference_frame_ids": [],
        "coverage": {"note": f"Display accuracy of the trajectory artifact against {data['reference']}."},
    }


ARTIFACTS = (
    ("trajectory-playback", "data/trajectory-playback.json", trajectory_entry),
    ("stellar-playback", "data/stellar-playback.json", stellar_entry),
    ("utc-leap-seconds", "data/time/leap-seconds.json", leap_entry),
    ("viewer-accuracy", "data/validation/viewer-accuracy.json", accuracy_entry),
)


def collect_frames(root: Path) -> list[dict[str, Any]]:
    frames: dict[str, dict[str, Any]] = {}
    for rel in FRAME_BUNDLES:
        for record in json.loads((root / rel).read_text(encoding="utf-8")).get("reference_frames", []):
            # source_ids change with every re-import (retrieval timestamps) and
            # stay in the canonical bundle; the engine needs only the definition.
            record = {k: v for k, v in record.items() if k != "source_ids"}
            fid = record["reference_frame_id"]
            if fid in frames and frames[fid] != record:
                raise SystemExit(f"Conflicting reference_frame records for {fid} across bundles")
            frames[fid] = record
    return [frames[k] for k in sorted(frames)]


def build(root: Path) -> dict[str, Any]:
    entries = []
    for artifact_id, rel, describe in ARTIFACTS:
        raw = (root / rel).read_bytes()
        entry = {"id": artifact_id, "path": rel.removeprefix("data/"), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        entry.update(describe(json.loads(raw)))
        entries.append(entry)
    frames = collect_frames(root)
    known = {f["reference_frame_id"] for f in frames}
    for entry in entries:
        missing = set(entry["reference_frame_ids"]) - known
        if missing:
            raise SystemExit(f"{entry['id']} uses frames with no record: {sorted(missing)}")
    return {
        "schema_version": SCHEMA_VERSION,
        "description": "Artifacts the browser engine may load, with hashes and coverage, and the reference_frame records they use (source_ids omitted; see the canonical bundles in data/). Generated by tools/build-browser-manifest.py; do not edit by hand.",
        "artifacts": entries,
        "reference_frames": frames,
    }


def render(root: Path) -> str:
    return json.dumps(build(root), indent=1) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--check", action="store_true", help="fail if data/manifest.json is out of date")
    args = parser.parse_args()
    target = args.root / "data/manifest.json"
    text = render(args.root)
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != text:
            print("data/manifest.json is out of date; run tools/build-browser-manifest.py")
            return 1
        print("data/manifest.json is current")
        return 0
    target.write_text(text, encoding="utf-8")
    print(f"Wrote {target} ({len(json.loads(text)['artifacts'])} artifacts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
