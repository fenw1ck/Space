#!/usr/bin/env python3
"""Retrieve Gaia DR3 5-parameter covariance for both 61 Cyg components.

The Gaia source catalogue publishes within-source correlations, including
position--proper-motion terms. It does not publish cross-source A/B covariance.
The derived joint covariance therefore records the explicit zero cross-source
assumption and is a diagnostic input, not yet an ORVARA likelihood replacement.
"""
from __future__ import annotations

import csv
import io
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

SOURCES = {
    "A": 1872046609345556480,
    "B": 1872046574983497216,
}
COLUMNS = [
    "source_id", "ref_epoch", "ra", "dec", "ra_error", "dec_error",
    "parallax", "parallax_error", "pmra", "pmra_error", "pmdec",
    "pmdec_error", "ra_dec_corr", "ra_parallax_corr", "ra_pmra_corr",
    "ra_pmdec_corr", "dec_parallax_corr", "dec_pmra_corr",
    "dec_pmdec_corr", "parallax_pmra_corr", "parallax_pmdec_corr",
    "pmra_pmdec_corr", "astrometric_params_solved", "ruwe",
    "astrometric_n_good_obs_al", "astrometric_excess_noise",
]
PARAMS = ["ra", "dec", "parallax", "pmra", "pmdec"]
ERRORS = ["ra_error", "dec_error", "parallax_error", "pmra_error", "pmdec_error"]
CORRS = {
    (0, 1): "ra_dec_corr",
    (0, 2): "ra_parallax_corr",
    (0, 3): "ra_pmra_corr",
    (0, 4): "ra_pmdec_corr",
    (1, 2): "dec_parallax_corr",
    (1, 3): "dec_pmra_corr",
    (1, 4): "dec_pmdec_corr",
    (2, 3): "parallax_pmra_corr",
    (2, 4): "parallax_pmdec_corr",
    (3, 4): "pmra_pmdec_corr",
}
GAIA_URLS = [
    "https://gea.esac.esa.int/tap-server/tap/sync",
    "https://gaia.aip.de/tap/sync",
]


def parse_votable(payload: str) -> list[dict]:
    root = ET.fromstring(payload)
    fields = [el.attrib.get("name") for el in root.iter() if el.tag.endswith("FIELD")]
    fields = [name for name in fields if name]
    tabledata = next((el for el in root.iter() if el.tag.endswith("TABLEDATA")), None)
    if tabledata is None:
        raise ValueError("Gaia TAP VOTable did not contain TABLEDATA")
    rows = []
    for tr in tabledata:
        if not tr.tag.endswith("TR"):
            continue
        cells = [td.text or "" for td in tr if td.tag.endswith("TD")]
        if len(cells) != len(fields):
            raise ValueError(f"VOTable row has {len(cells)} cells for {len(fields)} fields")
        rows.append(dict(zip(fields, cells)))
    return rows


def query_gaia() -> tuple[list[dict], str, str]:
    ids = ",".join(str(v) for v in SOURCES.values())
    query = (
        "SELECT " + ",".join(COLUMNS) +
        " FROM gaiadr3.gaia_source WHERE source_id IN (" + ids + ")"
    )
    params = urllib.parse.urlencode({
        "REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "votable", "MAXREC": "10", "QUERY": query,
    })
    errors = []
    for base in GAIA_URLS:
        url = base + "?" + params
        for attempt in range(3):
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": "fenw1ck-Space/61-Cygni-covariance-audit"}
                )
                with urllib.request.urlopen(req, timeout=90) as response:
                    content_type = response.headers.get_content_type()
                    payload = response.read().decode("utf-8-sig")
                stripped = payload.lstrip()
                if content_type in ("application/xml", "text/xml") or stripped.startswith("<?xml"):
                    rows = parse_votable(payload)
                elif stripped.startswith("<"):
                    raise ValueError(f"Non-VOTable HTML response from {base}: {payload[:1200]}")
                else:
                    csv.field_size_limit(sys.maxsize)
                    rows = list(csv.DictReader(io.StringIO(payload)))
                if not rows or "source_id" not in rows[0]:
                    raise ValueError(f"Gaia TAP response ({content_type}) did not contain source_id rows; begins: {payload[:1200]}")
                return rows, base, query
            except (OSError, urllib.error.URLError, ValueError, ET.ParseError) as exc:
                errors.append(f"{base} attempt {attempt + 1}: {type(exc).__name__}: {exc}")
                time.sleep(3 * (attempt + 1))
    raise RuntimeError("All Gaia TAP endpoints failed: " + " | ".join(errors))


def covariance(row: dict) -> list[list[float]]:
    sig = [float(row[k]) for k in ERRORS]
    if not all(math.isfinite(x) and x > 0 for x in sig):
        raise ValueError(f"Invalid astrometric standard errors for source {row['source_id']}")
    c = [[0.0] * 5 for _ in range(5)]
    for i in range(5):
        c[i][i] = sig[i] ** 2
    for (i, j), key in CORRS.items():
        rho = float(row[key])
        if not math.isfinite(rho) or abs(rho) > 1:
            raise ValueError(f"Invalid {key} for source {row['source_id']}: {rho}")
        c[i][j] = c[j][i] = rho * sig[i] * sig[j]
    return c


def f(row: dict, key: str):
    value = row.get(key, "")
    if value in ("", None, "null", "NULL"):
        return None
    try:
        if key == "source_id":
            return int(value)
        v = float(value)
        return int(v) if key in ("astrometric_params_solved", "astrometric_n_good_obs_al") else v
    except ValueError:
        return value


def main():
    rows, endpoint, query = query_gaia()
    by_id = {int(row["source_id"]): row for row in rows}
    if set(by_id) != set(SOURCES.values()):
        raise ValueError(f"Expected exactly Gaia sources {SOURCES}; received {sorted(by_id)}")

    sources = {}
    subcov = {}
    for component, source_id in SOURCES.items():
        row = by_id[source_id]
        ref_epoch = float(row["ref_epoch"])
        if abs(ref_epoch - 2016.0) > 1e-8:
            raise ValueError(f"Unexpected Gaia reference epoch for {component}: {ref_epoch}")
        solved = int(float(row["astrometric_params_solved"]))
        if solved not in (31, 95):
            raise ValueError(f"Expected a 5-parameter-capable solution for {component}, got {solved}")
        cov = covariance(row)
        sources[component] = {
            key: f(row, key) for key in COLUMNS
        }
        sources[component]["covariance_parameter_order"] = PARAMS
        sources[component]["covariance_units"] = [
            "mas", "mas", "mas", "mas/yr", "mas/yr"
        ]
        sources[component]["covariance_5x5"] = cov
        # RA*, Dec, pmRA*, pmDec submatrix; parallax is omitted only for this
        # position/proper-motion diagnostic, not from the preserved 5x5 matrix.
        idx = [0, 1, 3, 4]
        subcov[component] = [[cov[i][j] for j in idx] for i in idx]

    # Construct y = (position_A - position_B, proper_motion_A, proper_motion_B)
    # from x = (position_A, proper_motion_A, position_B, proper_motion_B).
    # Cross-source covariance is set to zero because Gaia/HGCA does not publish it.
    block = [[0.0] * 8 for _ in range(8)]
    for comp, offset in (("A", 0), ("B", 4)):
        for i in range(4):
            for j in range(4):
                block[offset + i][offset + j] = subcov[comp][i][j]
    transform = [[0.0] * 8 for _ in range(6)]
    transform[0][0], transform[0][4] = 1.0, -1.0
    transform[1][1], transform[1][5] = 1.0, -1.0
    transform[2][2] = transform[3][3] = 1.0
    transform[4][6] = transform[5][7] = 1.0
    joint = [[
        sum(transform[i][a] * block[a][b] * transform[j][b]
            for a in range(8) for b in range(8))
        for j in range(6)] for i in range(6)]

    a, b = sources["A"], sources["B"]
    # Separation is the spherical great-circle distance; PA is measured in
    # the local tangent plane at primary B (east = delta_RA*cos(dec_B)).
    ra_a, ra_b = math.radians(a["ra"]), math.radians(b["ra"])
    dec_a, dec_b = math.radians(a["dec"]), math.radians(b["dec"])
    dra = ra_a - ra_b
    cos_rho = (math.sin(dec_a)*math.sin(dec_b)
               + math.cos(dec_a)*math.cos(dec_b)*math.cos(dra))
    rho_arcsec = math.degrees(math.acos(max(-1.0, min(1.0, cos_rho)))) * 3600.0
    east = math.degrees(dra) * math.cos(dec_b) * 3.6e6
    north = (a["dec"] - b["dec"]) * 3.6e6
    pa_deg = math.degrees(math.atan2(east, north)) % 360.0

    report = {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-gaia-dr3-astrometric-covariance-audit",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "source_endpoint": endpoint,
        "adql_query": query,
        "source_ids": SOURCES,
        "sources": sources,
        "joint_covariance": {
            "parameter_order": [
                "relative_position_east_mas", "relative_position_north_mas",
                "A_pmra_mas_per_year", "A_pmdec_mas_per_year",
                "B_pmra_mas_per_year", "B_pmdec_mas_per_year",
            ],
            "units": ["mas", "mas", "mas/yr", "mas/yr", "mas/yr", "mas/yr"],
            "matrix": joint,
            "cross_source_covariance_assumed_zero": True,
            "note": "This is a diagnostic covariance assembled from the two published within-source Gaia 5x5 covariance matrices. Gaia does not provide cross-source A/B covariance in the retrieved source catalogue."
        },
        "relative_position_check": {
            "direction": "A relative to B",
            "separation_method": "spherical great-circle distance",
            "position_angle_method": "local tangent plane at B: east = delta_RA*cos(dec_B), north = delta_Dec",
            "gaia_dr3_epoch": 2016.0,
            "gaia_catalogue_separation_arcsec": rho_arcsec,
            "gaia_catalogue_position_angle_deg": pa_deg,
            "table2_2016_separation_arcsec": 31.59321,
            "table2_2016_position_angle_deg": 332.5743,
            "separation_difference_mas": (rho_arcsec - 31.59321) * 1000.0,
            "position_angle_difference_deg": ((pa_deg - 332.5743 + 180.0) % 360.0) - 180.0,
        },
        "limitations": [
            "Within-source Gaia position/proper-motion covariance is now exposed, but the cross-source A/B covariance remains unavailable.",
            "The assembled joint covariance assumes zero cross-source covariance; it is not a complete joint Gaia solution.",
            "The covariance audit does not modify ORVARA or any sampler configuration.",
            "A custom joint likelihood is not implemented by this retrieval step."
        ],
    }
    out = Path("build/gaia_covariance")
    out.mkdir(parents=True, exist_ok=True)
    (out / "61-cygni-gaia-dr3-astrometric-covariance.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "source_endpoint": endpoint,
        "source_ids": SOURCES,
        "relative_position_check": report["relative_position_check"],
        "joint_covariance_parameter_order": report["joint_covariance"]["parameter_order"],
        "output": str(out / "61-cygni-gaia-dr3-astrometric-covariance.json"),
    }, indent=2))


if __name__ == "__main__":
    main()
