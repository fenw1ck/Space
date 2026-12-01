"""NASA/JPL Horizons state-vector adapter.

This adapter requests geometric barycentric Cartesian vectors in ICRF,
with TDB epochs and AU / AU-per-day units. It records the exact query URL
and does not convert frames, interpolate, or invent missing values.
"""
from __future__ import annotations

import csv
import io
import json
import math
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from typing import Any

API_URL = "https://ssd.jpl.nasa.gov/api/horizons.api"
SSB_ID = "solar-system-barycenter"
FRAME_ID = "jpl-horizons-ssb-icrf-tdb"
COMPONENTS = (
    ("x", "position_x", "AU"),
    ("y", "position_y", "AU"),
    ("z", "position_z", "AU"),
    ("vx", "velocity_x", "AU/d"),
    ("vy", "velocity_y", "AU/d"),
    ("vz", "velocity_z", "AU/d"),
)


class HorizonsError(RuntimeError):
    """Raised when Horizons returns an error or an unparseable vector table."""


def fetch_vectors(
    command: str,
    start_time: str,
    stop_time: str,
    step_size: str = "1 d",
    center: str = "500@0",
    timeout: int = 45,
) -> dict[str, Any]:
    """Fetch a geometric Cartesian state-vector ephemeris from JPL Horizons."""
    if not all(value.strip() for value in (command, start_time, stop_time, step_size, center)):
        raise ValueError("command, dates, step size, and center must be non-empty")
    params = {
        "format": "json",
        "COMMAND": f"'{command.strip()}'",
        "OBJ_DATA": "NO",
        "MAKE_EPHEM": "YES",
        "EPHEM_TYPE": "'VECTORS'",
        "CENTER": f"'{center.strip()}'",
        "START_TIME": f"'{start_time.strip()}'",
        "STOP_TIME": f"'{stop_time.strip()}'",
        "STEP_SIZE": f"'{step_size.strip()}'",
        "TIME_TYPE": "'TDB'",
        "REF_PLANE": "'FRAME'",
        "REF_SYSTEM": "'ICRF'",
        "OUT_UNITS": "'AU-D'",
        "VEC_TABLE": "'2'",
        "VEC_CORR": "'NONE'",
        "VEC_LABELS": "'NO'",
        "CSV_FORMAT": "'YES'",
        "CAL_FORMAT": "'JD'",
    }
    url = f"{API_URL}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "fenw1ck-space-model/0.1 (scientific-data-ingestion)"})
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise HorizonsError(f"Could not retrieve Horizons vectors for {command!r}: {exc}") from exc
    if payload.get("error"):
        raise HorizonsError(f"JPL Horizons API error: {payload['error']}")
    result = payload.get("result")
    if not isinstance(result, str):
        raise HorizonsError("Horizons response did not contain a text result table")
    return {
        "url": url,
        "request": {
            "command": command.strip(),
            "center": center.strip(),
            "start_time": start_time.strip(),
            "stop_time": stop_time.strip(),
            "step_size": step_size.strip(),
        },
        "payload": payload,
    }


def parse_vector_rows(result_text: str) -> list[dict[str, Any]]:
    """Parse the documented CSV state-vector block between $$SOE and $$EOE."""
    if "$$SOE" not in result_text or "$$EOE" not in result_text:
        raise HorizonsError("Horizons result is missing $$SOE / $$EOE data markers")
    block = result_text.split("$$SOE", 1)[1].split("$$EOE", 1)[0]
    rows: list[dict[str, Any]] = []
    for raw in csv.reader(io.StringIO(block)):
        if not raw or not any(cell.strip() for cell in raw):
            continue
        if len(raw) < 8:
            raise HorizonsError(f"Expected at least 8 CSV columns in state-vector row; got {len(raw)}")
        try:
            jd_tdb = float(raw[0].strip())
            values = [float(raw[index].strip()) for index in range(2, 8)]
        except ValueError as exc:
            raise HorizonsError(f"Invalid numeric state-vector row: {raw!r}") from exc
        if not math.isfinite(jd_tdb) or not all(math.isfinite(value) for value in values):
            raise HorizonsError(f"Non-finite state-vector row: {raw!r}")
        rows.append({
            "jd_tdb": jd_tdb,
            "calendar_date_tdb": raw[1].strip(),
            "components": dict(zip(("x", "y", "z", "vx", "vy", "vz"), values)),
            "reported_components": dict(zip(("x", "y", "z", "vx", "vy", "vz"), [raw[i].strip() for i in range(2, 8)])),
        })
    if not rows:
        raise HorizonsError("Horizons returned an empty state-vector table")
    return rows


def normalize_vectors(
    response: dict[str, Any],
    object_id: str,
    name: str,
    object_type: str,
    accessed_at: datetime | None = None,
) -> dict[str, Any]:
    """Convert one Horizons vector query into a canonical Space bundle fragment."""
    payload = response["payload"]
    signature = payload.get("signature") or {}
    if signature.get("source") and "Horizons" not in signature["source"]:
        raise HorizonsError(f"Unexpected Horizons signature source: {signature['source']}")

    request = response.get("request") or {}
    command = str(request.get("command") or "not-recorded")
    center = str(request.get("center") or "500@0")
    start = str(request.get("start_time") or "not-recorded")
    stop = str(request.get("stop_time") or "not-recorded")
    step = str(request.get("step_size") or "not-recorded")
    retrieved = accessed_at or datetime.now(timezone.utc)
    now = retrieved.isoformat()
    stamp = retrieved.strftime("%Y%m%dt%H%M%sz")
    source_id = f"jpl-horizons-{object_id}-{start[:10]}-{stop[:10]}-{stamp}".lower().replace(" ", "-")

    target_record = {
        "object_id": object_id,
        "canonical_name": name,
        "object_type": object_type,
        "catalog_identifiers": [{"catalog": "JPL Horizons target identifier", "identifier": command}],
        "status": "confirmed",
        "source_ids": [source_id],
    }
    ssb_record = {
        "object_id": SSB_ID,
        "canonical_name": "Solar System Barycenter",
        "alternate_names": ["SSB"],
        "object_type": "other",
        "status": "confirmed",
    }
    frame_record = {
        "reference_frame_id": FRAME_ID,
        "name": "Solar System barycentric ICRF frame (TDB)",
        "frame_kind": "barycentric",
        "origin_object_id": SSB_ID,
        "coordinate_system": "ICRF",
        "time_standard": "TDB",
        "units": {"position": "AU", "velocity": "AU/d"},
        "notes": "Geometric state vectors; Horizons VEC_CORR=NONE; center is the Solar System barycenter.",
    }
    source_record = {
        "source_id": source_id,
        "source_type": "dataset",
        "title": f"NASA/JPL Horizons state vectors: {name}",
        "responsible_institution": "NASA Jet Propulsion Laboratory, Solar System Dynamics",
        "accessed_at": now,
        "uri": response.get("url", API_URL),
        "instrument_or_mission": "JPL Horizons",
        "peer_review_status": "not_applicable",
        "domain_relevance": "Numerically integrated Solar System state-vector ephemeris.",
        "notes": f"COMMAND={command}; CENTER={center}; START_TIME={start}; STOP_TIME={stop}; STEP_SIZE={step}; EPHEM_TYPE=VECTORS; TIME_TYPE=TDB; REF_PLANE=FRAME; REF_SYSTEM=ICRF; OUT_UNITS=AU-D; VEC_TABLE=2; VEC_CORR=NONE. API signature: {signature}.",
    }
    relationship_record = {
        "relationship_id": f"{object_id}.measured-relative-to-ssb",
        "subject_object_id": object_id,
        "predicate": "measured_relative_to",
        "object_object_id": SSB_ID,
        "directionality": "directed",
        "reference_frame_id": FRAME_ID,
        "source_ids": [source_id],
        "notes": "State-vector components are expressed relative to the Solar System barycenter.",
    }

    measurements: list[dict[str, Any]] = []
    rows = parse_vector_rows(payload["result"])
    for row in rows:
        epoch = str(row["jd_tdb"])
        for component, quantity, unit in COMPONENTS:
            value = row["components"][component]
            measurements.append({
                "measurement_id": f"{object_id}.horizons.{epoch}.{component}",
                "subject_object_id": object_id,
                "quantity": quantity,
                "value": value,
                "unit": unit,
                "reported_value": row["reported_components"][component],
                "method": "JPL Horizons geometric state vector",
                "method_details": f"Cartesian {component} component at {row['calendar_date_tdb']}; geometric vector, no light-time correction.",
                "reference_frame_id": FRAME_ID,
                "epoch": epoch,
                "assumptions": ["JPL Horizons dynamical ephemeris; geometric state vector with VEC_CORR=NONE."],
                "derivation": {"kind": "model_inferred", "method_description": "State vector generated by the JPL Horizons ephemeris system."},
                "source_ids": [source_id],
                "uncertainty_status": "not_reported",
            })

    return {
        "objects": [ssb_record, target_record],
        "measurements": measurements,
        "relationships": [relationship_record],
        "sources": [source_record],
        "reference_frames": [frame_record],
    }

# JPL Horizons NAIF identifiers for the major Solar System bodies.
# These are target IDs, not interchangeable with project object IDs.
SOLAR_SYSTEM_TARGETS = (
    {"command": "10", "object_id": "sol", "name": "Sun", "object_type": "star"},
    {"command": "199", "object_id": "mercury", "name": "Mercury", "object_type": "planet"},
    {"command": "299", "object_id": "venus", "name": "Venus", "object_type": "planet"},
    {"command": "399", "object_id": "earth", "name": "Earth", "object_type": "planet"},
    {"command": "301", "object_id": "moon", "name": "Moon", "object_type": "natural_satellite"},
    {"command": "499", "object_id": "mars", "name": "Mars", "object_type": "planet"},
    {"command": "599", "object_id": "jupiter", "name": "Jupiter", "object_type": "planet"},
    {"command": "699", "object_id": "saturn", "name": "Saturn", "object_type": "planet"},
    {"command": "799", "object_id": "uranus", "name": "Uranus", "object_type": "planet"},
    {"command": "899", "object_id": "neptune", "name": "Neptune", "object_type": "planet"},
    {"command": "999", "object_id": "pluto", "name": "Pluto", "object_type": "dwarf_planet"},
)

# Major moons are imported as barycentric targets too. Their parent-relative
# states are derived later from same-epoch barycentric vectors.
SYSTEM_DYNAMICS_TARGETS = SOLAR_SYSTEM_TARGETS + (
    {"command": "401", "object_id": "phobos", "name": "Phobos", "object_type": "natural_satellite"},
    {"command": "402", "object_id": "deimos", "name": "Deimos", "object_type": "natural_satellite"},
    {"command": "501", "object_id": "io", "name": "Io", "object_type": "natural_satellite"},
    {"command": "502", "object_id": "europa", "name": "Europa", "object_type": "natural_satellite"},
    {"command": "503", "object_id": "ganymede", "name": "Ganymede", "object_type": "natural_satellite"},
    {"command": "504", "object_id": "callisto", "name": "Callisto", "object_type": "natural_satellite"},
    {"command": "601", "object_id": "mimas", "name": "Mimas", "object_type": "natural_satellite"},
    {"command": "602", "object_id": "enceladus", "name": "Enceladus", "object_type": "natural_satellite"},
    {"command": "603", "object_id": "tethys", "name": "Tethys", "object_type": "natural_satellite"},
    {"command": "604", "object_id": "dione", "name": "Dione", "object_type": "natural_satellite"},
    {"command": "605", "object_id": "rhea", "name": "Rhea", "object_type": "natural_satellite"},
    {"command": "606", "object_id": "titan", "name": "Titan", "object_type": "natural_satellite"},
    {"command": "608", "object_id": "iapetus", "name": "Iapetus", "object_type": "natural_satellite"},
    {"command": "705", "object_id": "miranda", "name": "Miranda", "object_type": "natural_satellite"},
    {"command": "701", "object_id": "ariel", "name": "Ariel", "object_type": "natural_satellite"},
    {"command": "702", "object_id": "umbriel", "name": "Umbriel", "object_type": "natural_satellite"},
    {"command": "703", "object_id": "titania", "name": "Titania", "object_type": "natural_satellite"},
    {"command": "704", "object_id": "oberon", "name": "Oberon", "object_type": "natural_satellite"},
    {"command": "801", "object_id": "triton", "name": "Triton", "object_type": "natural_satellite"},
    {"command": "901", "object_id": "charon", "name": "Charon", "object_type": "natural_satellite"},
)

# High-cadence sample for systems whose moon periods are too short to resolve
# from daily samples. Parent planets and the Sun are included at the same cadence
# so relative states can be derived without temporal interpolation.
FAST_MOON_DYNAMICS_TARGETS = (
    {"command": "10", "object_id": "sol", "name": "Sun", "object_type": "star"},
    {"command": "399", "object_id": "earth", "name": "Earth", "object_type": "planet"},
    {"command": "301", "object_id": "moon", "name": "Moon", "object_type": "natural_satellite"},
    {"command": "499", "object_id": "mars", "name": "Mars", "object_type": "planet"},
    {"command": "401", "object_id": "phobos", "name": "Phobos", "object_type": "natural_satellite"},
    {"command": "402", "object_id": "deimos", "name": "Deimos", "object_type": "natural_satellite"},
    {"command": "599", "object_id": "jupiter", "name": "Jupiter", "object_type": "planet"},
    {"command": "501", "object_id": "io", "name": "Io", "object_type": "natural_satellite"},
    {"command": "502", "object_id": "europa", "name": "Europa", "object_type": "natural_satellite"},
    {"command": "503", "object_id": "ganymede", "name": "Ganymede", "object_type": "natural_satellite"},
    {"command": "504", "object_id": "callisto", "name": "Callisto", "object_type": "natural_satellite"},
    {"command": "699", "object_id": "saturn", "name": "Saturn", "object_type": "planet"},
    {"command": "601", "object_id": "mimas", "name": "Mimas", "object_type": "natural_satellite"},
    {"command": "602", "object_id": "enceladus", "name": "Enceladus", "object_type": "natural_satellite"},
    {"command": "603", "object_id": "tethys", "name": "Tethys", "object_type": "natural_satellite"},
    {"command": "604", "object_id": "dione", "name": "Dione", "object_type": "natural_satellite"},
    {"command": "605", "object_id": "rhea", "name": "Rhea", "object_type": "natural_satellite"},
    {"command": "606", "object_id": "titan", "name": "Titan", "object_type": "natural_satellite"},
)
