"""Command-line interface for Space data validation and ingestion."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ingest import merge_bundles, read_bundle, write_bundle
from .validation import validate_bundle, validate_file
from .sources.jpl_sbdb import fetch_sbdb, normalize_sbdb
from .sources.gaia_dr3 import DEFAULT_STELLAR_TARGETS, fetch_stellar_catalog
from .sources.jpl_horizons import fetch_vectors, normalize_vectors, SOLAR_SYSTEM_TARGETS, SYSTEM_DYNAMICS_TARGETS, FAST_MOON_DYNAMICS_TARGETS
from .dynamics import derive_relative_states


def _default_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(prog="space-data")
    parser.add_argument("--root", type=Path, default=_default_root(),
                        help="Repository root (defaults to detected project root)")
    subparsers = parser.add_subparsers(dest="action", required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a canonical JSON bundle")
    validate_parser.add_argument("bundle", type=Path)

    merge_parser = subparsers.add_parser("merge-json", help="Merge an incoming canonical JSON bundle")
    merge_parser.add_argument("incoming", type=Path)
    merge_parser.add_argument("--into", type=Path, required=True)

    gaia_parser = subparsers.add_parser(
        "fetch-gaia-stars",
        help="Resolve named stars through SIMBAD and import exact Gaia DR3 astrometry",
    )
    gaia_parser.add_argument(
        "--names", nargs="+", default=list(DEFAULT_STELLAR_TARGETS),
        help="Named stellar identifiers to resolve (default: curated nearby-star sample)",
    )
    gaia_parser.add_argument(
        "--into", type=Path, default=Path("data/stellar-catalog.json"),
    )
    sbdb_parser = subparsers.add_parser("fetch-sbdb", help="Fetch and import one object from NASA/JPL SBDB")
    sbdb_parser.add_argument("query", help="Object name or designation, e.g. Eros or 433")
    sbdb_parser.add_argument("--into", type=Path, default=Path("data/catalog.json"))

    horizons_parser = subparsers.add_parser("fetch-horizons", help="Fetch a JPL Horizons Cartesian state-vector series")
    horizons_parser.add_argument("target", help="JPL Horizons target identifier")
    horizons_parser.add_argument("--object-id", required=True, help="Stable Space object ID")
    horizons_parser.add_argument("--name", required=True, help="Display name for the target")
    horizons_parser.add_argument("--object-type", required=True, choices=[
        "star", "planet", "dwarf_planet", "natural_satellite", "small_solar_system_body", "comet",
        "exoplanet", "star_system", "star_cluster", "nebula", "galaxy", "galaxy_group",
        "galaxy_cluster", "large_scale_structure", "black_hole", "neutron_star",
        "supernova_remnant", "spacecraft", "other"
    ])
    horizons_parser.add_argument("--start", required=True, help="Start time accepted by Horizons")
    horizons_parser.add_argument("--stop", required=True, help="Stop time accepted by Horizons")
    horizons_parser.add_argument("--step", default="1 d", help="Output interval, e.g. '1 d' or '1 h'")
    horizons_parser.add_argument("--center", default="500@0", help="Horizons center; default is Solar System barycenter")
    horizons_parser.add_argument("--into", type=Path, default=Path("data/catalog.json"))

    solar_parser = subparsers.add_parser("fetch-solar-system", help="Import barycentric vectors for the Sun, planets, Moon, and Pluto")
    solar_parser.add_argument("--start", required=True, help="Start time accepted by Horizons")
    solar_parser.add_argument("--stop", required=True, help="Stop time accepted by Horizons")
    solar_parser.add_argument("--step", default="1 d", help="Output interval, e.g. '1 d' or '1 h'")
    solar_parser.add_argument("--center", default="500@0", help="Horizons center; default is Solar System barycenter")
    solar_parser.add_argument("--into", type=Path, default=Path("data/catalog.json"))

    dynamics_parser = subparsers.add_parser(
        "fetch-system-dynamics",
        help="Import the Sun, planets, major moons, and derive parent-relative trajectories",
    )
    dynamics_parser.add_argument("--start", required=True, help="Start time accepted by Horizons")
    dynamics_parser.add_argument("--stop", required=True, help="Stop time accepted by Horizons")
    dynamics_parser.add_argument("--step", default="1 d", help="Output interval, e.g. '1 d' or '1 h'")
    dynamics_parser.add_argument("--into", type=Path, default=Path("data/catalog.json"))

    moon_parser = subparsers.add_parser(
        "fetch-moon-dynamics",
        help="Import hourly vectors for rapidly orbiting moons and derive their parent-relative trajectories",
    )
    moon_parser.add_argument("--start", required=True, help="Start time accepted by Horizons")
    moon_parser.add_argument("--stop", required=True, help="Stop time accepted by Horizons")
    moon_parser.add_argument("--step", default="1 h", help="High-cadence interval, e.g. '1 h'")
    moon_parser.add_argument("--into", type=Path, default=Path("data/moon-dynamics-hourly.json"))

    cycle_parser = subparsers.add_parser(
        "fetch-barycentric-cycle",
        help="Import a multi-year monthly barycentric series to reveal the Sun's motion around the SSB",
    )
    cycle_parser.add_argument("--start", required=True, help="Start time accepted by Horizons")
    cycle_parser.add_argument("--stop", required=True, help="Stop time accepted by Horizons")
    cycle_parser.add_argument("--step", default="30 d", help="Long-baseline interval, e.g. '30 d'")
    cycle_parser.add_argument("--into", type=Path, default=Path("data/barycentric-cycle.json"))

    args = parser.parse_args()
    schema_dir = args.root / "model" / "schema"

    try:
        if args.action == "validate":
            errors = validate_file(args.bundle, schema_dir)
        elif args.action == "merge-json":
            existing = read_bundle(args.into)
            incoming = read_bundle(args.incoming)
            merged = merge_bundles(existing, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                print(f"Validated and merged into {args.into}")
                return 0
        elif args.action == "fetch-gaia-stars":
            incoming = fetch_stellar_catalog(args.names)
            if args.into.exists():
                existing = read_bundle(args.into)
            else:
                existing = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            merged = merge_bundles(existing, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                print(
                    f"Imported {len(incoming['objects'])} SIMBAD-resolved stars and "
                    f"{len(incoming['measurements'])} Gaia DR3 measurements into {args.into}"
                )
                return 0
        elif args.action == "fetch-sbdb":
            incoming = normalize_sbdb(fetch_sbdb(args.query))
            if args.into.exists():
                existing = read_bundle(args.into)
            else:
                existing = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            merged = merge_bundles(existing, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                imported_name = incoming["objects"][0]["canonical_name"]
                print(f"Imported {imported_name} and validated {len(incoming['measurements'])} orbital elements into {args.into}")
                return 0
        elif args.action == "fetch-horizons":
            response = fetch_vectors(args.target, args.start, args.stop, args.step, args.center)
            incoming = normalize_vectors(response, args.object_id, args.name, args.object_type)
            if args.into.exists():
                existing = read_bundle(args.into)
            else:
                existing = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            merged = merge_bundles(existing, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                print(f"Imported {args.name}: {len(incoming['measurements'])} state-vector components into {args.into}")
                return 0
        elif args.action == "fetch-system-dynamics":
            if args.into.exists():
                merged = read_bundle(args.into)
            else:
                merged = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            for target in SYSTEM_DYNAMICS_TARGETS:
                response = fetch_vectors(target["command"], args.start, args.stop, args.step, "500@0")
                incoming = normalize_vectors(response, target["object_id"], target["name"], target["object_type"])
                merged = merge_bundles(merged, incoming)
            derived = derive_relative_states(merged)
            merged = merge_bundles(merged, derived)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                raw_count = sum(1 for m in merged["measurements"] if m.get("reference_frame_id") == "jpl-horizons-ssb-icrf-tdb")
                derived_count = len(merged["measurements"]) - raw_count
                print(
                    f"Imported {len(SYSTEM_DYNAMICS_TARGETS)} bodies; "
                    f"validated {raw_count} barycentric and {derived_count} parent-relative "
                    f"measurements across {len(merged['sources'])} source records into {args.into}"
                )
                return 0
        elif args.action == "fetch-barycentric-cycle":
            if args.into.exists():
                merged = read_bundle(args.into)
            else:
                merged = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            for target in SOLAR_SYSTEM_TARGETS:
                response = fetch_vectors(target["command"], args.start, args.stop, args.step, "500@0")
                incoming = normalize_vectors(response, target["object_id"], target["name"], target["object_type"])
                merged = merge_bundles(merged, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                print(
                    f"Imported {len(SOLAR_SYSTEM_TARGETS)} long-baseline barycentric targets; "
                    f"validated {len(merged['measurements'])} measurements into {args.into}"
                )
                return 0
        elif args.action == "fetch-moon-dynamics":
            if args.into.exists():
                merged = read_bundle(args.into)
            else:
                merged = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            for target in FAST_MOON_DYNAMICS_TARGETS:
                response = fetch_vectors(target["command"], args.start, args.stop, args.step, "500@0")
                incoming = normalize_vectors(response, target["object_id"], target["name"], target["object_type"])
                merged = merge_bundles(merged, incoming)
            derived = derive_relative_states(merged)
            merged = merge_bundles(merged, derived)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                raw_count = sum(1 for m in merged["measurements"] if m.get("reference_frame_id") == "jpl-horizons-ssb-icrf-tdb")
                derived_count = len(merged["measurements"]) - raw_count
                print(
                    f"Imported {len(FAST_MOON_DYNAMICS_TARGETS)} high-cadence bodies; "
                    f"validated {raw_count} barycentric and {derived_count} parent-relative "
                    f"measurements into {args.into}"
                )
                return 0
        else:
            if args.into.exists():
                merged = read_bundle(args.into)
            else:
                merged = {key: [] for key in ("objects", "measurements", "relationships", "sources", "reference_frames")}
            for target in SOLAR_SYSTEM_TARGETS:
                response = fetch_vectors(target["command"], args.start, args.stop, args.step, args.center)
                incoming = normalize_vectors(response, target["object_id"], target["name"], target["object_type"])
                merged = merge_bundles(merged, incoming)
            errors = validate_bundle(merged, schema_dir)
            if not errors:
                write_bundle(merged, args.into)
                print(f"Imported {len(SOLAR_SYSTEM_TARGETS)} Solar System targets and validated {len(merged['measurements'])} total measurements into {args.into}")
                return 0

        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
            return 1
        print("Validation passed.")
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
