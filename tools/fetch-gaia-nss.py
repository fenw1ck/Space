"""Fetch a complete, source_id-keyed Gaia DR3 NSS snapshot for the curated sample.

All rows are retained: a Gaia source may have multiple independent solutions
within or across NSS tables. An empty per-source list is meaningful only when
the corresponding table query completed successfully.
"""
from __future__ import annotations

import csv
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "stellar-catalog.json"
OUTPUT = ROOT / "data" / "stellar-nss-crossmatch.json"
TAP_SYNC = "https://gaia.ari.uni-heidelberg.de/tap/sync"
TABLES = (
    "nss_acceleration_astro",
    "nss_two_body_orbit",
    "nss_non_linear_spectro",
    "nss_vim_fl",
)
GAIA_SOURCE_TABLE = "gaia_source"
GAIA_SOURCE_COLUMNS = (
    "source_id,ra,ra_error,dec,dec_error,ref_epoch,parallax,parallax_error,"
    "pmra,pmra_error,pmdec,pmdec_error,radial_velocity,radial_velocity_error,"
    "ruwe,astrometric_excess_noise,astrometric_excess_noise_sig,"
    "visibility_periods_used,duplicated_source,phot_variable_flag,"
    "phot_g_mean_mag,bp_rp,phot_bp_rp_excess_factor,"
    "ipd_frac_multi_peak,ipd_frac_odd_win,ipd_gof_harmonic_amplitude,ipd_gof_harmonic_phase,"
    "astrometric_params_solved,astrometric_primary_flag,astrometric_n_obs_al,"
    "astrometric_n_good_obs_al,astrometric_n_bad_obs_al,astrometric_gof_al,"
    "astrometric_chi2_al,astrometric_sigma5d_max,astrometric_matched_transits,"
    "matched_transits,matched_transits_removed,scan_direction_strength_k1,"
    "scan_direction_strength_k2,scan_direction_strength_k3,scan_direction_strength_k4,"
    "phot_bp_n_obs,phot_rp_n_obs,phot_bp_n_blended_transits,phot_rp_n_blended_transits,"
    "phot_bp_n_contaminated_transits,phot_rp_n_contaminated_transits,"
    "phot_bp_mean_mag,phot_rp_mean_mag,phot_bp_mean_flux,phot_rp_mean_flux,phot_g_mean_flux,"
    "rv_method_used,rv_nb_transits,rv_nb_deblended_transits,rv_time_duration,"
    "rv_amplitude_robust,rv_chisq_pvalue,has_epoch_rv"
)
AUXILIARY_TABLES = ("vari_epoch_radial_velocity",)


def sample_source_ids(catalog: dict[str, Any]) -> list[str]:
    found: set[str] = set()
    for obj in catalog.get("objects", []):
        for identifier in obj.get("catalog_identifiers", []):
            if identifier.get("catalog") == "Gaia DR3 source_id":
                value = str(identifier.get("identifier", "")).strip()
                if value:
                    found.add(value)
    if len(found) != 10:
        raise ValueError(f"Expected exactly ten unique Gaia DR3 source IDs; found {len(found)}")
    return sorted(found)


def parse_csv_rows(payload: str, expected_ids: set[str]) -> list[dict[str, str | None]]:
    reader = csv.DictReader(io.StringIO(payload))
    if not reader.fieldnames or "source_id" not in reader.fieldnames:
        raise ValueError("Gaia TAP response is not a CSV table containing source_id")
    rows: list[dict[str, str | None]] = []
    for raw in reader:
        source_id = (raw.get("source_id") or "").strip()
        if source_id not in expected_ids:
            raise ValueError(f"Gaia TAP returned unexpected source_id {source_id!r}")
        rows.append({key: (value if value != "" else None) for key, value in raw.items()})
    return rows


def query_table(table: str, source_ids: list[str], opener: Callable[..., Any] = urlopen) -> list[dict[str, str | None]]:
    if table not in (*TABLES, *AUXILIARY_TABLES, GAIA_SOURCE_TABLE):
        raise ValueError(f"Unsupported Gaia DR3 table: {table}")
    ids = set(source_ids)
    columns = GAIA_SOURCE_COLUMNS if table == GAIA_SOURCE_TABLE else "*"
    adql = (
        "SELECT " + columns + " FROM gaiadr3." + table +
        " WHERE source_id IN (" + ",".join(source_ids) + ")"
    )
    form = urlencode({
        "REQUEST": "doQuery",
        "LANG": "ADQL",
        "FORMAT": "csv",
        "QUERY": adql,
        "MAXREC": "100000",
    }).encode("ascii")
    request = Request(
        TAP_SYNC,
        data=form,
        headers={
            "User-Agent": "fenw1ck-Space/stellar-nss-crossmatch",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "text/csv",
        },
        method="POST",
    )
    with opener(request, timeout=120) as response:
        payload = response.read().decode("utf-8-sig")
        content_type = response.headers.get("Content-Type", "")
    if payload.lstrip().startswith("<") or "csv" not in content_type.lower():
        excerpt = " ".join(payload[:500].split())
        raise RuntimeError(
            f"Gaia TAP returned a non-CSV response for {table} "
            f"(Content-Type={content_type!r}): {excerpt}"
        )
    return parse_csv_rows(payload, ids)


def build_crossmatch(
    catalog: dict[str, Any],
    fetcher: Callable[[str, list[str]], list[dict[str, str | None]]],
    retrieved_at: str | None = None,
) -> dict[str, Any]:
    source_ids = sample_source_ids(catalog)
    objects_by_source: dict[str, dict[str, Any]] = {}
    for obj in catalog["objects"]:
        gaia_id = next(
            str(item["identifier"])
            for item in obj.get("catalog_identifiers", [])
            if item.get("catalog") == "Gaia DR3 source_id"
        )
        objects_by_source[gaia_id] = {
            "gaia_dr3_source_id": gaia_id,
            "object_id": obj["object_id"],
            "name": obj.get("alternate_names", [obj.get("canonical_name")])[0],
            "tables": {table: [] for table in TABLES},
        }

    gaia_source_rows = fetcher(GAIA_SOURCE_TABLE, source_ids)
    source_rows_by_id = {str(row["source_id"]): row for row in gaia_source_rows}
    if len(source_rows_by_id) != len(source_ids):
        missing = sorted(set(source_ids) - set(source_rows_by_id))
        raise ValueError(f"Gaia DR3 gaia_source identity check failed; missing source IDs: {missing}")

    table_summaries = {}
    for table in TABLES:
        rows = fetcher(table, source_ids)
        for row in rows:
            sid = str(row["source_id"])
            objects_by_source[sid]["tables"][table].append(row)
        table_summaries[table] = {
            "query_status": "complete",
            "row_count": len(rows),
            "matched_source_count": len({str(row["source_id"]) for row in rows}),
            "solution_count_by_source": {
                sid: len(objects_by_source[sid]["tables"][table]) for sid in source_ids
            },
        }

    auxiliary_rows_by_source = {sid: [] for sid in source_ids}
    auxiliary_summaries = {}
    for table in AUXILIARY_TABLES:
        rows = fetcher(table, source_ids)
        for row in rows:
            auxiliary_rows_by_source[str(row["source_id"])].append(row)
        auxiliary_summaries[table] = {
            "query_status": "complete",
            "row_count": len(rows),
            "matched_source_count": len({str(row["source_id"]) for row in rows}),
            "row_count_by_source": {sid: len(auxiliary_rows_by_source[sid]) for sid in source_ids},
            "rows_by_source_id": auxiliary_rows_by_source,
        }

    return {
        "schema_version": "1.1.0",
        "artifact": "gaia-dr3-nss-ten-star-crossmatch",
        "release": "Gaia DR3",
        "retrieved_at_utc": retrieved_at or datetime.now(timezone.utc).isoformat(),
        "source_catalog": "data/stellar-catalog.json",
        "source_id_count": len(source_ids),
        "source_ids": source_ids,
        "gaia_source_identity_check": {
            "table": "gaiadr3.gaia_source",
            "query_status": "complete",
            "matched_source_count": len(source_rows_by_id),
            "rows_by_source_id": source_rows_by_id,
        },
        "tables": table_summaries,
        "auxiliary_tables": auxiliary_summaries,
        "objects": [objects_by_source[sid] for sid in source_ids],
        "interpretation_policy": {
            "multiple_solutions": "All returned rows are retained; no solution is silently selected.",
            "no_match": "An empty table list means no row was returned for that exact source_id in a successfully queried table; it is not proof that the star is single.",
            "propagation": "This cross-match is diagnostic only. It does not alter the rectilinear playback model. Orbit or acceleration propagation requires separate solution-level validation and epoch/frame compatibility checks.",
            "ruwe": "RUWE is a review statistic, not a binary classification and not a substitute for an NSS source_id match.",
        },
        "provenance": {
            "archive": "ARI Gaia TAP service (Gaia DR3 mirror)",
            "tables": [f"gaiadr3.{table}" for table in TABLES],
            "query_method": "Exact source_id IN (...) predicate; all NSS columns and rows retained; a limited Gaia source identity/quality query verifies all ten IDs in the same mirror",
            "documentation": "https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/",
            "query_service": "https://gaia.ari.uni-heidelberg.de/tap",
        },
    }


def main() -> int:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    report = build_crossmatch(catalog, query_table)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    total = sum(item["row_count"] for item in report["tables"].values())
    print(f"Queried {len(report['source_ids'])} exact Gaia DR3 source IDs across {len(TABLES)} NSS tables; retained {total} rows.")
    for table, summary in report["tables"].items():
        print(f"{table}: {summary['row_count']} rows, {summary['matched_source_count']} matched sources")
    return 0


if __name__ == "__main__":
    sys.exit(main())
