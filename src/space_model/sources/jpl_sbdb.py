"""NASA/JPL Small-Body Database (SBDB) API adapter.

The adapter imports object identity and published osculating orbital elements.
It preserves JPL's element names, units, orbit epoch, and reported 1-sigma
uncertainties. It does not extrapolate positions or infer physical properties.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from typing import Any

API_URL = "https://ssd-api.jpl.nasa.gov/sbdb.api"
ELEMENT_MAP = {
    "a": ("semi_major_axis", "AU"),
    "e": ("eccentricity", "1"),
    "i": ("inclination", "deg"),
    "om": ("longitude_ascending_node", "deg"),
    "w": ("argument_of_perihelion", "deg"),
    "ma": ("mean_anomaly", "deg"),
    "q": ("perihelion_distance", "AU"),
    "per": ("orbital_period", "d"),
    "n": ("mean_motion", "deg/d"),
}


class SBDBError(RuntimeError):
    """Raised when the JPL SBDB service returns an unusable response."""


def fetch_sbdb(query: str, timeout: int = 30) -> dict[str, Any]:
    """Fetch one object from the JPL SBDB API by name or designation."""
    if not query.strip():
        raise ValueError("SBDB query cannot be empty")
    params = {
        "sstr": query.strip(),
        "alt-des": "1",
        "phys-par": "1",
        "discovery": "1",
        "full-prec": "1",
    }
    url = f"{API_URL}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "fenw1ck-space-model/0.1 (scientific-data-ingestion)"})
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise SBDBError(f"Could not retrieve SBDB record for {query!r}: {exc}") from exc
    if payload.get("code") not in (None, 200):
        raise SBDBError(f"JPL SBDB API error {payload.get('code')}: {payload.get('message', 'unknown error')}")
    if not isinstance(payload.get("object"), dict):
        raise SBDBError(f"SBDB returned no object record for {query!r}")
    return {"url": url, "payload": payload}


def _finite_number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def normalize_sbdb(response: dict[str, Any], accessed_at: datetime | None = None) -> dict[str, Any]:
    """Convert a raw SBDB API response into a canonical Space bundle fragment."""
    payload = response["payload"]
    obj = payload["object"]
    spkid = str(obj.get("spkid") or "").strip()
    if not spkid:
        raise SBDBError("SBDB object has no SPK-ID; cannot assign a stable external identity")

    fullname = str(obj.get("fullname") or obj.get("des") or spkid).strip()
    kind = str(obj.get("kind") or "")
    object_type = "comet" if kind.startswith("c") else "small_solar_system_body"
    object_id = f"jpl.spk.{spkid}"
    retrieved = accessed_at or datetime.now(timezone.utc)
    now = retrieved.isoformat()
    source_id = f"jpl-sbdb-spk-{spkid}-{retrieved.strftime('%Y%m%dt%H%M%sz')}"
    source_uri = response.get("url", API_URL)

    identifiers = [{"catalog": "JPL SBDB SPK-ID", "identifier": spkid}]
    designation = obj.get("des")
    if designation:
        identifiers.append({"catalog": "JPL SBDB primary designation", "identifier": str(designation)})
    for alternate in obj.get("des_alt") or []:
        if alternate:
            identifiers.append({"catalog": "JPL SBDB alternate designation", "identifier": str(alternate)})

    object_record: dict[str, Any] = {
        "object_id": object_id,
        "canonical_name": fullname,
        "alternate_names": [str(x) for x in (obj.get("des_alt") or []) if x and str(x) != fullname],
        "object_type": object_type,
        "catalog_identifiers": identifiers,
        "status": "confirmed",
        "source_ids": [source_id],
        "notes": "Imported from the JPL Small-Body Database. Object classification follows the SBDB kind code.",
    }

    source_record = {
        "source_id": source_id,
        "source_type": "catalog",
        "title": f"NASA/JPL Small-Body Database record: {fullname}",
        "responsible_institution": "NASA Jet Propulsion Laboratory, Solar System Dynamics",
        "accessed_at": now,
        "uri": source_uri,
        "peer_review_status": "not_applicable",
        "domain_relevance": "Authoritative JPL catalog record for small-body identity and orbit solution.",
        "notes": "The orbit solution is computed by JPL from observational data. " + (f"SBDB solution date: {obj.get('soln_date')}. " if obj.get("soln_date") else "") + "Consult the live record for observation arc and fit diagnostics.",
    }

    orbit = payload.get("orbit") or {}
    epoch = orbit.get("epoch")
    equinox = str(orbit.get("equinox") or "not-reported")
    frame_suffix = equinox.lower().replace(".", "-").replace(" ", "-")
    frame_id = f"jpl-sbdb-heliocentric-ecliptic-{frame_suffix}"
    sun_record = {
        "object_id": "sol",
        "canonical_name": "Sun",
        "alternate_names": ["Sol"],
        "object_type": "star",
        "status": "confirmed",
    }
    frame_record = {
        "reference_frame_id": frame_id,
        "name": f"JPL SBDB heliocentric ecliptic ({equinox})",
        "frame_kind": "heliocentric",
        "origin_object_id": "sol",
        "coordinate_system": "Heliocentric IAU76/80 ecliptic",
        "reference_epoch": equinox,
        "time_standard": "TDB",
        "units": {"position": "AU"},
        "notes": "Frame convention for the JPL SBDB osculating orbital elements. The equinox is retained as reported; not-reported is not silently replaced with an assumed epoch.",
    }
    relationship_record = {
        "relationship_id": f"{object_id}.orbits.sol",
        "subject_object_id": object_id,
        "predicate": "orbits",
        "object_object_id": "sol",
        "directionality": "directed",
        "source_ids": [source_id],
        "notes": "Heliocentric orbital solution reported by JPL SBDB.",
    }

    measurements: list[dict[str, Any]] = []
    for element in orbit.get("elements") or []:
        name = str(element.get("name") or "")
        mapped = ELEMENT_MAP.get(name)
        value = _finite_number(element.get("value"))
        if not mapped or value is None:
            continue
        quantity, default_unit = mapped
        unit = str(element.get("units") or default_unit).strip() or default_unit
        sigma = _finite_number(element.get("sigma"))
        epoch_token = (
            re.sub(r"[^a-z0-9._:-]+", "-", str(epoch).strip().lower()).strip("-")
            if epoch is not None
            else source_id
        )
        measurement: dict[str, Any] = {
            "measurement_id": f"{object_id}.orbit.{epoch_token}.{name}",
            "subject_object_id": object_id,
            "quantity": quantity,
            "value": value,
            "unit": unit,
            "reported_value": str(element.get("value")),
            "method": "JPL SBDB osculating orbital solution",
            "reference_frame_id": frame_id,
            "method_details": f"Orbital element {name} ({element.get('label') or element.get('title') or name}) as reported by the JPL Small-Body Database.",
            "epoch": str(epoch) if epoch is not None else None,
            "assumptions": ["This is an osculating orbital element at the stated epoch, not a time-independent physical property."],
            "derivation": {"kind": "model_inferred", "method_description": "JPL orbit determination using observational data and a dynamical model."},
            "source_ids": [source_id],
            "uncertainty_status": "reported" if sigma is not None else "not_reported",
        }
        if sigma is not None:
            measurement["uncertainty"] = {"lower": sigma, "upper": sigma, "description": "JPL-reported 1-sigma formal uncertainty."}
        if epoch is None:
            measurement.pop("epoch")
        measurements.append(measurement)

    return {
        "objects": [sun_record, object_record],
        "measurements": measurements,
        "relationships": [relationship_record],
        "sources": [source_record],
        "reference_frames": [frame_record],
    }
