"""Build a compact browser playback catalog from the full Horizons bundles.

The source bundles remain canonical. This is a deterministic presentation
projection containing only state vectors needed by the browser renderer.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

RAW_FRAME = "jpl-horizons-ssb-icrf-tdb"
RELATIVE_PREFIX = "jpl-horizons-relative-icrf-tdb"
COMPONENTS = (
    "position_x", "position_y", "position_z",
    "velocity_x", "velocity_y", "velocity_z",
)
PARENTS = {
    "earth": ("moon",),
    "mars": ("phobos", "deimos"),
    "jupiter": ("io", "europa", "ganymede", "callisto"),
    "saturn": ("mimas", "enceladus", "tethys", "dione", "rhea", "titan", "iapetus"),
    "uranus": ("miranda", "ariel", "umbriel", "titania", "oberon"),
    "neptune": ("triton",),
    "pluto": ("charon",),
}
PLANETS = ("mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto")


def _objects(bundle: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["object_id"]: item for item in bundle.get("objects", [])}


def _series(bundle: dict[str, Any], frame_id: str) -> dict[str, dict[float, dict[str, float]]]:
    values: dict[str, dict[float, dict[str, float]]] = {}
    for row in bundle.get("measurements", []):
        if row.get("reference_frame_id") != frame_id or row.get("quantity") not in COMPONENTS:
            continue
        object_id = row["subject_object_id"]
        epoch = float(row["epoch"])
        values.setdefault(object_id, {}).setdefault(epoch, {})[row["quantity"]] = float(row["value"])
    result: dict[str, dict[float, dict[str, float]]] = {}
    for object_id, epochs in values.items():
        complete = {}
        for epoch, components in epochs.items():
            if all(key in components for key in COMPONENTS):
                complete[epoch] = components
        if complete:
            result[object_id] = complete
    return result


def _body(object_id: str, objects: dict[str, dict[str, Any]], states: dict[float, dict[str, float]], interval: str, related_ids: tuple[str, ...] = ()) -> dict[str, Any]:
    obj = objects.get(object_id, {})
    rows = []
    for epoch, components in sorted(states.items()):
        rows.append([epoch, *(components[key] for key in COMPONENTS)])
    return {
        "id": object_id,
        "name": obj.get("canonical_name", object_id),
        "object_type": obj.get("object_type", "other"),
        "sample_interval": interval,
        "source_ids": sorted(set(obj.get("source_ids", []) + [
            source_id for related_id in related_ids
            for source_id in objects.get(related_id, {}).get("source_ids", [])
        ])),
        "states": rows,
    }


def _zero_body(object_id: str, name: str, epochs: list[float], source_ids: list[str] | None = None) -> dict[str, Any]:
    return {
        "id": object_id,
        "name": name,
        "object_type": "planet" if object_id != "sol" else "star",
        "sample_interval": "origin",
        "source_ids": sorted(set(source_ids or [])),
        "states": [[epoch, 0, 0, 0, 0, 0, 0] for epoch in epochs],
    }


def _sources(*bundles: dict[str, Any]) -> list[dict[str, Any]]:
    found = {}
    for bundle in bundles:
        for source in bundle.get("sources", []):
            found[source["source_id"]] = {
                "source_id": source["source_id"],
                "title": source.get("title", "JPL Horizons state vectors"),
                "uri": source.get("uri"),
                "accessed_at": source.get("accessed_at"),
            }
    return [found[key] for key in sorted(found)]


def build_playback_catalog(daily: dict[str, Any], hourly: dict[str, Any], cycle: dict[str, Any] | None = None) -> dict[str, Any]:
    """Create three explicit views, preferring hourly moon states where available."""
    daily_objects = _objects(daily)
    hourly_objects = _objects(hourly)
    objects = {**daily_objects, **hourly_objects}
    daily_raw = _series(daily, RAW_FRAME)
    hourly_raw = _series(hourly, RAW_FRAME)
    cycle_raw = _series(cycle, RAW_FRAME) if cycle else {}
    barycentric_raw = cycle_raw if "sol" in cycle_raw else daily_raw
    barycentric_objects = _objects(cycle) if cycle and "sol" in cycle_raw else daily_objects
    barycentric_interval = "30 d" if cycle and "sol" in cycle_raw else "1 d"
    daily_helio = _series(daily, f"{RELATIVE_PREFIX}-heliocentric")
    cycle_helio = {}
    if cycle_raw.get("sol"):
        sun_states = cycle_raw["sol"]
        for object_id in PLANETS:
            if object_id not in cycle_raw:
                continue
            relative = {}
            for epoch, child_state in cycle_raw[object_id].items():
                sun_state = sun_states.get(epoch)
                if sun_state and all(key in child_state and key in sun_state for key in COMPONENTS):
                    relative[epoch] = {key: child_state[key] - sun_state[key] for key in COMPONENTS}
            if relative:
                cycle_helio[object_id] = relative
    heliocentric_series = cycle_helio if cycle_helio else daily_helio
    heliocentric_objects = barycentric_objects if cycle_helio else daily_objects
    heliocentric_interval = barycentric_interval if cycle_helio else "1 d"
    daily_parent = {
        parent: _series(daily, f"{RELATIVE_PREFIX}-{parent}")
        for parent in PARENTS
    }
    hourly_parent = {
        parent: _series(hourly, f"{RELATIVE_PREFIX}-{parent}")
        for parent in PARENTS
    }

    ssb_bodies = [
        _body(object_id, barycentric_objects, states, barycentric_interval)
        for object_id, states in sorted(barycentric_raw.items())
        if object_id != "solar-system-barycenter"
        and barycentric_objects.get(object_id, {}).get("object_type") != "natural_satellite"
    ]
    helio_bodies = [_zero_body(
        "sol", "Sun",
        sorted({e for states in heliocentric_series.values() for e in states}),
        heliocentric_objects.get("sol", {}).get("source_ids", []),
    )]
    helio_bodies.extend(
        _body(object_id, heliocentric_objects, heliocentric_series[object_id], heliocentric_interval, ("sol",))
        for object_id in PLANETS if object_id in heliocentric_series
    )

    planet_views = {}
    for parent, moon_ids in PARENTS.items():
        high = hourly_parent.get(parent, {})
        low = daily_parent.get(parent, {})
        selected = high or low
        if not selected:
            continue
        interval = "1 h" if high else "1 d"
        epochs = sorted({epoch for states in selected.values() for epoch in states})
        parent_obj = objects.get(parent, {})
        bodies = [_zero_body(parent, parent_obj.get("canonical_name", parent.title()), epochs, parent_obj.get("source_ids", []))]
        for moon_id in moon_ids:
            states = selected.get(moon_id) or low.get(moon_id) or {}
            if states:
                bodies.append(_body(moon_id, objects, states, interval if moon_id in high else "1 d", (parent,)))
        if len(bodies) > 1:
            planet_views[parent] = {
                "parent_id": parent,
                "parent_name": parent_obj.get("canonical_name", parent.title()),
                "sample_interval": interval,
                "start_jd_tdb": epochs[0],
                "end_jd_tdb": epochs[-1],
                "bodies": bodies,
            }

    if not ssb_bodies or not helio_bodies or not planet_views:
        raise ValueError("Input bundles do not contain the required SSB, heliocentric, and moon-centered states")

    return {
        "schema_version": "1.0.0",
        "model": "JPL Horizons geometric state vectors; same-epoch parent subtraction; bounded cubic-Hermite display interpolation",
        "time_standard": "TDB",
        "coordinate_axes": "ICRF",
        "position_unit": "AU",
        "velocity_unit": "AU/day",
        "state_row_format": ["jd_tdb", "x_au", "y_au", "z_au", "vx_au_per_day", "vy_au_per_day", "vz_au_per_day"],
        "interpolation": {
            "method": "cubic Hermite using endpoint positions and velocities",
            "extrapolation": "disabled",
            "status": "display-only; never a new source measurement",
        },
        "views": {
            "ssb": {
                "title": "Solar System barycentric",
                "description": "Sun and planets relative to the Solar System barycenter.",
                "reference_frame_id": RAW_FRAME,
                "origin_id": "solar-system-barycenter",
                "sample_interval": barycentric_interval,
                "bodies": ssb_bodies,
            },
            "heliocentric": {
                "title": "Heliocentric",
                "description": "Planet trajectories relative to the Sun, derived by subtracting simultaneous barycentric states. The Sun is the origin in this frame; its barycentric wobble is available in the SSB view.",
                "reference_frame_id": f"{RELATIVE_PREFIX}-heliocentric",
                "origin_id": "sol",
                "sample_interval": heliocentric_interval,
                "bodies": helio_bodies,
            },
            "planet_centered": planet_views,
        },
        "sources": _sources(daily, hourly, cycle or {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daily", type=Path, default=Path("data/catalog.json"))
    parser.add_argument("--hourly", type=Path, default=Path("data/moon-dynamics-hourly.json"))
    parser.add_argument("--cycle", type=Path, default=Path("data/barycentric-cycle.json"))
    parser.add_argument("--output", type=Path, default=Path("data/trajectory-playback.json"))
    args = parser.parse_args()
    daily = json.loads(args.daily.read_text(encoding="utf-8"))
    hourly = json.loads(args.hourly.read_text(encoding="utf-8"))
    cycle = json.loads(args.cycle.read_text(encoding="utf-8")) if args.cycle.exists() else None
    result = build_playback_catalog(daily, hourly, cycle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    body_count = sum(len(view["bodies"]) for view in result["views"].values() if isinstance(view, dict) and "bodies" in view)
    body_count += sum(len(view["bodies"]) for view in result["views"]["planet_centered"].values())
    print(f"Wrote {args.output}: {body_count} trajectory series across 3 view modes and {len(result['sources'])} source records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
