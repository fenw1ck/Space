"""Gaia DR3 stellar astrometry adapter with SIMBAD identity resolution.

SIMBAD is used only to resolve human-readable identifiers and cross-identifications.
Numerical astrometry is imported from Gaia DR3 and kept at its native reference
epoch, coordinate system, units, and formal uncertainties.
"""
from __future__ import annotations

import csv
import io
import math
import numpy as np
from decimal import Decimal, InvalidOperation
import os
import time
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from typing import Any

SIMBAD_TAP_URL = "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"
# Gaia@AIP hosts complete official Gaia releases and exposes the standard DR3 schema.
GAIA_TAP_URL = "https://gaia.aip.de/tap/sync"
GAIA_RELEASE = "Gaia DR3"
GAIA_REFERENCE_EPOCH = "J2016.0"
GAIA_FRAME_ID = "gaia-dr3-icrs-j2016-tcb"

DEFAULT_STELLAR_TARGETS = (
    "Proxima Centauri",
    "Barnard's Star",
    "Wolf 359",
    "Lalande 21185",
    "Ross 128",
    "Epsilon Eridani",
    "Tau Ceti",
    "61 Cygni A",
    "61 Cygni B",
    "Teegarden's Star",
)

ASTROMETRIC_PARAMETERS = ("ra", "dec", "parallax", "pmra", "pmdec")
ASTROMETRIC_CORRELATIONS = {
    "ra": ("dec", "parallax", "pmra", "pmdec"),
    "dec": ("parallax", "pmra", "pmdec"),
    "parallax": ("pmra", "pmdec"),
    "pmra": ("pmdec",),
    "pmdec": (),
}
CORRELATION_FIELDS = {
    ("ra", "dec"): "ra_dec_corr",
    ("ra", "parallax"): "ra_parallax_corr",
    ("ra", "pmra"): "ra_pmra_corr",
    ("ra", "pmdec"): "ra_pmdec_corr",
    ("dec", "parallax"): "dec_parallax_corr",
    ("dec", "pmra"): "dec_pmra_corr",
    ("dec", "pmdec"): "dec_pmdec_corr",
    ("parallax", "pmra"): "parallax_pmra_corr",
    ("parallax", "pmdec"): "parallax_pmdec_corr",
    ("pmra", "pmdec"): "pmra_pmdec_corr",
}
PARAMETER_DETAILS = {
    "ra": ("angular_position", "deg", "ra_error", "mas", "Right ascension alpha in ICRS; Gaia's ra_error is sigma(alpha*cos(dec))."),
    "dec": ("angular_position", "deg", "dec_error", "mas", "Declination delta in ICRS."),
    "parallax": ("parallax", "mas", "parallax_error", "mas", "Absolute stellar parallax as published in Gaia DR3; the published global zero-point offset is not corrected here."),
    "pmra": ("proper_motion", "mas/yr", "pmra_error", "mas/yr", "Proper motion in right ascension, mu_alpha*cos(dec), in ICRS."),
    "pmdec": ("proper_motion", "mas/yr", "pmdec_error", "mas/yr", "Proper motion in declination, mu_delta, in ICRS."),
}


class GaiaDR3Error(RuntimeError):
    """Raised when SIMBAD identity resolution or Gaia DR3 retrieval fails."""


def _finite_number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _tap_csv(endpoint: str, query: str, timeout: int = 60) -> tuple[list[dict[str, str]], str]:
    tap_format = "csv" if endpoint.startswith(SIMBAD_TAP_URL) else "votable"
    params = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": tap_format, "QUERY": query}
    url = f"{endpoint}?{urlencode(params)}"
    headers = {
        "User-Agent": "fenw1ck-space-model/0.1 (Gaia DR3 stellar catalog)",
    }
    # Gaia@AIP permits token-authenticated TAP access. Public queries may work
    # without a token; when configured, use the documented Authorization scheme.
    token = os.environ.get("GAIA_AIP_TOKEN")
    if endpoint.startswith("https://gaia.aip.de/") and token:
        headers["Authorization"] = f"Token {token}"
    request = Request(url, headers=headers)
    body = None
    last_error: Exception | None = None
    last_detail: str | None = None
    for attempt in range(3):
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read().decode("utf-8-sig")
            break
        except Exception as exc:
            detail = str(exc)
            # urllib raises HTTPError before returning a response; retain the TAP
            # service's diagnostic body so ADQL/schema failures are actionable.
            try:
                error_body = exc.read().decode("utf-8", errors="replace")
            except (AttributeError, OSError):
                error_body = ""
            if error_body:
                detail = f"{detail}: {error_body[:1200]}"
            last_error = exc
            last_detail = detail
            if attempt < 2:
                time.sleep(2 ** attempt)
    if body is None:
        raise GaiaDR3Error(
            f"Could not query astronomical TAP service {endpoint}: {last_detail or last_error}"
        ) from last_error
    if body.lstrip().startswith("ERROR") or ("QUERY_STATUS" in body[:500] and "ERROR" in body[:500]) or "<html" in body[:500].lower():
        raise GaiaDR3Error(f"TAP query failed at {endpoint}: {body[:500]}")
    if body.lstrip().startswith("<?xml") or body.lstrip().startswith("<VOTABLE"):
        try:
            from astropy.io.votable import parse_single_table

            table = parse_single_table(io.BytesIO(body.encode("utf-8"))).to_table(
                use_names_over_ids=True
            )
            rows = []
            for record in table:
                item = {}
                for column in table.colnames:
                    value = record[column]
                    if np.ma.is_masked(value):
                        value = None
                    elif hasattr(value, "item"):
                        value = value.item()
                    if isinstance(value, bytes):
                        value = value.decode("utf-8", errors="replace")
                    item[str(column).strip().lower()] = "" if value is None else str(value)
                rows.append(item)
        except Exception as exc:
            raise GaiaDR3Error(
                f"Could not parse TAP VOTable response from {endpoint}: {exc}"
            ) from exc
    else:
        try:
            csv_lines = [line for line in body.splitlines() if not line.lstrip().startswith("#")]
            parsed = csv.DictReader(csv_lines)
            rows = [
                {str(key).strip().lower(): value for key, value in row.items() if key is not None}
                for row in parsed
            ]
        except csv.Error as exc:
            raise GaiaDR3Error(f"Could not parse TAP CSV response from {endpoint}: {exc}") from exc
    if not rows:
        raise GaiaDR3Error(f"TAP query returned no rows from {endpoint}")
    return rows, url


def _sql_string(value: str) -> str:
    return value.replace("'", "''")


def resolve_simbad_identifier(name: str, timeout: int = 60) -> dict[str, Any]:
    """Resolve one exact SIMBAD identifier to one Gaia DR3 cross-identification."""
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Stellar identifier cannot be empty")
    escaped = _sql_string(cleaned)
    query = (
        "SELECT DISTINCT b.oid, b.main_id, g.id AS gaia_dr3_identifier "
        "FROM ident AS requested "
        "JOIN basic AS b ON b.oid = requested.oidref "
        "JOIN ident AS g ON g.oidref = b.oid "
        f"WHERE requested.id = '{escaped}' "
        "AND g.id LIKE 'Gaia DR3 %'"
    )
    rows, url = _tap_csv(SIMBAD_TAP_URL, query, timeout=timeout)
    candidates: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        oid = str(row.get("oid") or "").strip()
        main_id = str(row.get("main_id") or "").strip()
        gaia_identifier = str(row.get("gaia_dr3_identifier") or "").strip()
        if oid and main_id and gaia_identifier.startswith("Gaia DR3 "):
            candidates[(oid, gaia_identifier)] = {
                "oid": oid,
                "main_id": main_id,
                "gaia_dr3_identifier": gaia_identifier,
            }
    if not candidates:
        raise GaiaDR3Error(
            f"SIMBAD resolved {cleaned!r} but supplied no Gaia DR3 cross-identification. "
            "No positional guess was substituted."
        )
    if len(candidates) != 1:
        labels = ", ".join(sorted(value["gaia_dr3_identifier"] for value in candidates.values()))
        raise GaiaDR3Error(
            f"SIMBAD identifier {cleaned!r} maps to multiple Gaia DR3 sources ({labels}); "
            "select a component explicitly."
        )
    result = next(iter(candidates.values()))
    try:
        result["gaia_source_id"] = result["gaia_dr3_identifier"].split()[-1]
        int(result["gaia_source_id"])
    except (ValueError, IndexError) as exc:
        raise GaiaDR3Error(
            f"SIMBAD returned malformed Gaia DR3 identifier {result['gaia_dr3_identifier']!r}"
        ) from exc
    result["query_url"] = url
    result["queried_identifier"] = cleaned
    return result


def fetch_gaia_dr3_sources(source_ids: list[str], timeout: int = 60) -> tuple[list[dict[str, str]], str]:
    """Fetch exact Gaia DR3 source IDs; never perform an unverified nearest-neighbour match."""
    normalized = sorted({str(int(source_id)) for source_id in source_ids})
    if not normalized:
        raise ValueError("At least one Gaia DR3 source ID is required")
    query = (
        "SELECT source_id, designation, astrometric_params_solved, ref_epoch, "
        "ra, ra_error, dec, dec_error, parallax, parallax_error, "
        "pmra, pmra_error, pmdec, pmdec_error, "
        "ra_dec_corr, ra_parallax_corr, ra_pmra_corr, ra_pmdec_corr, "
        "dec_parallax_corr, dec_pmra_corr, dec_pmdec_corr, "
        "parallax_pmra_corr, parallax_pmdec_corr, pmra_pmdec_corr, "
        "radial_velocity, radial_velocity_error, rv_method_used, rv_nb_transits, "
        "phot_g_mean_mag, nu_eff_used_in_astrometry, pseudocolour, pseudocolour_error, ecl_lat, "
        "ruwe, astrometric_excess_noise, visibility_periods_used "
        "FROM gaiadr3.gaia_source "
        f"WHERE source_id IN ({', '.join(normalized)})"
    )
    rows, url = _tap_csv(GAIA_TAP_URL, query, timeout=timeout)
    def canonical_source_id(value: Any) -> str:
        text = str(value or "").strip()
        try:
            number = Decimal(text)
            if number.is_finite() and number == number.to_integral_value():
                return str(int(number))
        except (InvalidOperation, ValueError):
            pass
        return text

    by_id = {
        canonical_source_id(row.get("source_id")): row
        for row in rows
        if canonical_source_id(row.get("source_id"))
    }
    missing = sorted(set(normalized) - set(by_id))
    if missing:
        sample = rows[0] if rows else {}
        raise GaiaDR3Error(
            f"Gaia DR3 returned no source rows for source IDs: {', '.join(missing)}. "
            f"Response columns: {sorted(sample)}; first row: {sample}"
        )
    return [by_id[source_id] for source_id in normalized], url


def _correlations(row: dict[str, Any], parameter: str) -> dict[str, float]:
    result: dict[str, float] = {}
    for other in ASTROMETRIC_CORRELATIONS[parameter]:
        key = tuple(sorted((parameter, other), key=ASTROMETRIC_PARAMETERS.index))
        field = CORRELATION_FIELDS[key]
        value = _finite_number(row.get(field))
        if value is not None:
            result[other] = value
    return result


def normalize_gaia_star(
    identity: dict[str, Any],
    row: dict[str, Any],
    accessed_at: datetime | None = None,
    gaia_query_url: str | None = None,
) -> dict[str, Any]:
    """Normalize one SIMBAD-resolved Gaia DR3 source into a canonical bundle fragment."""
    source_id_value = str(row.get("source_id") or identity.get("gaia_source_id") or "").strip()
    if not source_id_value.isdigit():
        raise GaiaDR3Error("Gaia DR3 row has no valid numeric source_id")
    source_id_value = str(int(source_id_value))
    if source_id_value != str(identity.get("gaia_source_id")):
        raise GaiaDR3Error("Gaia DR3 result does not match the SIMBAD-resolved source_id")

    solution = str(row.get("astrometric_params_solved") or "").strip()
    if solution not in {"31", "95"}:
        raise GaiaDR3Error(
            f"Gaia DR3 source {source_id_value} does not have a five- or six-parameter astrometric solution"
        )
    epoch = _finite_number(row.get("ref_epoch"))
    if epoch is None:
        raise GaiaDR3Error(f"Gaia DR3 source {source_id_value} has no finite reference epoch")
    if abs(epoch - 2016.0) > 1e-9:
        raise GaiaDR3Error(
            f"Gaia DR3 source {source_id_value} has unexpected reference epoch {epoch}; expected 2016.0"
        )

    required = ("ra", "ra_error", "dec", "dec_error", "parallax", "parallax_error",
                "pmra", "pmra_error", "pmdec", "pmdec_error")
    missing = [field for field in required if _finite_number(row.get(field)) is None]
    if missing:
        raise GaiaDR3Error(
            f"Gaia DR3 source {source_id_value} is missing required astrometric fields: {', '.join(missing)}"
        )

    retrieved = accessed_at or datetime.now(timezone.utc)
    timestamp = retrieved.isoformat()
    stamp = retrieved.strftime("%Y%m%dt%H%M%sz")
    gaia_source_id = f"esa-gaia-dr3-{source_id_value}-{stamp}"
    simbad_source_id = f"simbad-identity-{identity['oid']}-{stamp}"
    object_id = f"simbad.oid.{identity['oid']}"
    designation = str(row.get("designation") or identity["gaia_dr3_identifier"])
    main_id = str(identity["main_id"])
    requested = str(identity.get("queried_identifier") or main_id)

    object_record = {
        "object_id": object_id,
        "canonical_name": main_id,
        "alternate_names": sorted({requested} if requested and requested != main_id else set()),
        "object_type": "star",
        "catalog_identifiers": [
            {"catalog": "SIMBAD OID", "identifier": str(identity["oid"]),
             "uri": f"https://simbad.cfa.harvard.edu/simbad/sim-id?Ident=%40{identity['oid']}"},
            {"catalog": "Gaia DR3 source_id", "identifier": source_id_value,
             "uri": f"https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html"},
        ],
        "status": "confirmed",
        "source_ids": [simbad_source_id, gaia_source_id],
        "notes": (
            "Stellar identity resolved through a SIMBAD cross-identification to one exact Gaia DR3 source. "
            "The Gaia source_id is release-specific; it is not assumed to be a permanent identifier across releases."
        ),
    }

    simbad_source = {
        "source_id": simbad_source_id,
        "source_type": "catalog",
        "title": f"SIMBAD identity and cross-identification: {main_id}",
        "responsible_institution": "Centre de Donnees astronomiques de Strasbourg (CDS); Harvard-Smithsonian mirror",
        "accessed_at": timestamp,
        "uri": identity.get("query_url") or f"https://simbad.cfa.harvard.edu/simbad/sim-id?Ident={identity['oid']}",
        "peer_review_status": "not_applicable",
        "domain_relevance": "Name resolution and catalog cross-identification only; SIMBAD values are not used as Gaia astrometric measurements.",
        "notes": f"Resolved requested identifier {requested!r} to SIMBAD OID {identity['oid']} and Gaia DR3 source {source_id_value}.",
    }
    gaia_source = {
        "source_id": gaia_source_id,
        "source_type": "dataset",
        "title": f"{GAIA_RELEASE} astrometry: {designation}",
        "responsible_institution": "Leibniz Institute for Astrophysics Potsdam (Gaia@AIP mirror); European Space Agency Gaia Data Processing and Analysis Consortium",
        "release_date": "2022-06-13",
        "accessed_at": timestamp,
        "uri": gaia_query_url or "https://gea.esac.esa.int/archive/",
        "catalog_identifier": designation,
        "dataset_version": GAIA_RELEASE,
        "instrument_or_mission": "ESA Gaia",
        "peer_review_status": "not_applicable",
        "domain_relevance": "Five- or six-parameter stellar astrometry and optional Gaia radial velocity.",
        "metadata": {
            "astrometric_params_solved": int(solution),
            "phot_g_mean_mag": _finite_number(row.get("phot_g_mean_mag")),
            "nu_eff_used_in_astrometry": _finite_number(row.get("nu_eff_used_in_astrometry")),
            "pseudocolour": _finite_number(row.get("pseudocolour")),
            "pseudocolour_error": _finite_number(row.get("pseudocolour_error")),
            "ecl_lat": _finite_number(row.get("ecl_lat")),
            "ruwe": _finite_number(row.get("ruwe")),
            "astrometric_excess_noise": _finite_number(row.get("astrometric_excess_noise")),
            "visibility_periods_used": _finite_number(row.get("visibility_periods_used")),
            "rv_method_used": _finite_number(row.get("rv_method_used")),
            "rv_nb_transits": _finite_number(row.get("rv_nb_transits")),
        },
        "notes": (
            "Numerical rows were retrieved from the Gaia@AIP hosted copy of Gaia DR3. "
            "Astrometric parameters are referred to ICRS at Julian epoch J2016.0 in TCB. "
            "Gaia DR3 astrometry is the same astrometric solution as EDR3. Formal uncertainties and "
            "published within-source correlation coefficients are preserved. The observed parallax is not corrected "
            "in this source artifact; the source-specific parallax zero point is evaluated separately during the browser-artifact build."
        ),
    }

    frame_record = {
        "reference_frame_id": GAIA_FRAME_ID,
        "name": f"{GAIA_RELEASE} ICRS at {GAIA_REFERENCE_EPOCH} (TCB)",
        "frame_kind": "inertial",
        "coordinate_system": "ICRS",
        "reference_epoch": GAIA_REFERENCE_EPOCH,
        "time_standard": "TCB",
        "units": {"angle": "deg"},
        "source_ids": [gaia_source_id],
        "notes": (
            "Gaia DR3 astrometric parameters are barycentric and referred to ICRS at reference epoch "
            "J2016.0 in TCB. Proper motion is expressed in the local tangent-plane components "
            "mu_alpha*cos(dec) and mu_delta."
        ),
    }

    measurements: list[dict[str, Any]] = []
    for parameter, (quantity, unit, error_field, error_unit, detail) in PARAMETER_DETAILS.items():
        value = _finite_number(row.get(parameter))
        sigma = _finite_number(row.get(error_field))
        if value is None or sigma is None:
            raise GaiaDR3Error(f"Gaia DR3 {parameter} and its formal uncertainty are required")
        correlations = _correlations(row, parameter)
        uncertainty = {
            "lower": sigma,
            "upper": sigma,
            "unit": error_unit,
            "description": "Gaia DR3 formal standard error (1 sigma).",
        }
        if correlations:
            uncertainty["correlations"] = correlations
        measurements.append({
            "measurement_id": f"gaia.dr3.{source_id_value}.j2016.{parameter}",
            "subject_object_id": object_id,
            "quantity": quantity,
            "value": value,
            "unit": unit,
            "reported_value": str(row[parameter]),
            "method": "Gaia DR3 five- or six-parameter astrometric solution",
            "method_details": detail,
            "reference_frame_id": GAIA_FRAME_ID,
            "epoch": f"{GAIA_REFERENCE_EPOCH} TCB",
            "instrument": "Gaia",
            "data_product_id": designation,
            "derivation": {
                "kind": "calibrated",
                "method_description": "Published Gaia DR3 astrometric catalog parameter; no distance inversion or additional correction applied.",
            },
            "source_ids": [gaia_source_id],
            "uncertainty_status": "reported",
            "uncertainty": uncertainty,
            "quality_note": (
                f"RUWE={row.get('ruwe')}; astrometric_excess_noise={row.get('astrometric_excess_noise')}; "
                f"visibility_periods_used={row.get('visibility_periods_used')}; "
                "quality indicators are retained for review and are not used as automatic rejection thresholds."
            ),
        })

    radial_velocity = _finite_number(row.get("radial_velocity"))
    radial_error = _finite_number(row.get("radial_velocity_error"))
    # Gaia TAP nulls can be represented as masked VOTable cells. Never turn a
    # masked RV into a numeric zero; 0 +/- 0 is not a usable measurement.
    if radial_velocity is not None and radial_error is not None and radial_error > 0:
        radial_measurement = {
            "measurement_id": f"gaia.dr3.{source_id_value}.j2016.radial_velocity",
            "subject_object_id": object_id,
            "quantity": "velocity",
            "value": radial_velocity,
            "unit": "km/s",
            "reported_value": str(row["radial_velocity"]),
            "method": "Gaia DR3 Radial Velocity Spectrometer pipeline",
            "method_details": "Published Gaia DR3 barycentric radial velocity; availability is limited to sources with suitable RVS spectra.",
            "instrument": "Gaia Radial Velocity Spectrometer",
            "data_product_id": designation,
            "derivation": {"kind": "calibrated", "method_description": "Published Gaia DR3 radial-velocity catalog parameter."},
            "source_ids": [gaia_source_id],
            "uncertainty_status": "reported" if radial_error is not None else "not_reported",
        }
        if radial_error is not None:
            radial_measurement["uncertainty"] = {
                "lower": radial_error,
                "upper": radial_error,
                "unit": "km/s",
                "description": "Gaia DR3 formal radial-velocity standard error (1 sigma).",
            }
        measurements.append(radial_measurement)

    return {
        "objects": [object_record],
        "measurements": measurements,
        "relationships": [],
        "sources": [simbad_source, gaia_source],
        "reference_frames": [frame_record],
    }


def fetch_stellar_catalog(
    names: tuple[str, ...] | list[str] = DEFAULT_STELLAR_TARGETS,
    accessed_at: datetime | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    """Resolve a curated list of stars and import their exact Gaia DR3 astrometry."""
    if not names:
        raise ValueError("At least one stellar identifier is required")
    retrieved = accessed_at or datetime.now(timezone.utc)
    identities = [resolve_simbad_identifier(name, timeout=timeout) for name in names]
    source_ids = [identity["gaia_source_id"] for identity in identities]
    rows, gaia_url = fetch_gaia_dr3_sources(source_ids, timeout=timeout)
    rows_by_id = {str(row["source_id"]): row for row in rows}

    bundle = {
        "objects": [],
        "measurements": [],
        "relationships": [],
        "sources": [],
        "reference_frames": [],
    }
    for identity in identities:
        fragment = normalize_gaia_star(
            identity,
            rows_by_id[identity["gaia_source_id"]],
            accessed_at=retrieved,
            gaia_query_url=gaia_url,
        )
        for collection in bundle:
            bundle[collection].extend(fragment[collection])

    # The common frame is one record in the bundle, not one duplicate per star.
    frames: dict[str, dict[str, Any]] = {}
    for frame in bundle["reference_frames"]:
        frame_id = frame["reference_frame_id"]
        if frame_id not in frames:
            frames[frame_id] = dict(frame)
        else:
            existing_ids = frames[frame_id].setdefault("source_ids", [])
            for source_id in frame.get("source_ids", []):
                if source_id not in existing_ids:
                    existing_ids.append(source_id)
    bundle["reference_frames"] = list(frames.values())
    return bundle
