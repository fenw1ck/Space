"""Acquire the published 61 Cyg AB relative astrometry and exact HGCA rows.

This is an ingestion step only. It preserves the complete VizieR row payloads
and does not infer missing covariance terms or prepare an orvara likelihood.
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RELATIVE_OUTPUT = ROOT / "data" / "61-cygni-relative-astrometry.json"
HGCA_OUTPUT = ROOT / "data" / "61-cygni-hgca.json"
RV_OUTPUT = ROOT / "data" / "61-cygni-rv-full.json"

RELATIVE_CATALOGUE = "J/AJ/170/52/table2"
RV_CATALOGUE = "J/AJ/170/52/table3"
HGCA_CATALOGUE = "J/ApJS/254/42/catalog"
HGCA_IDENTITIES = {
    "104214": "1872046609345556480",
    "104217": "1872046574983497216",
}
MIRRORS = (
    "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv",
    "https://vizier.idia.ac.za/viz-bin/asu-tsv",
)
HEADERS = {"User-Agent": "fenw1ck-Space-orbit-inputs/1.0"}

RELATIVE_REQUIRED = {"Star", "Year", "rho", "e_rho", "theta", "e_theta"}
HGCA_REQUIRED = {"HIP", "Gaia"}
RV_REQUIRED = {"Star", "JD", "RVel", "e_RVel", "Inst"}


def _header_and_rows(payload: str, required: set[str]) -> list[dict[str, str]]:
    """Parse VizieR TSV while tolerating its commented metadata/header rows."""
    lines = [line.rstrip("\r\n") for line in payload.splitlines() if line.strip()]
    header_index = None
    header_line = None
    for index, line in enumerate(lines):
        candidate = line.lstrip("#").strip()
        names = {part.strip() for part in candidate.split("\t")}
        if required.issubset(names):
            header_index, header_line = index, candidate
            break
    if header_index is None or header_line is None:
        raise ValueError(
            "VizieR response did not contain the expected columns "
            f"{sorted(required)}; response prefix={payload[:1200]!r}"
        )

    table = [header_line]
    for line in lines[header_index + 1:]:
        if line.lstrip().startswith("#"):
            continue
        if not line.strip() or set(line.strip()) <= set("-+| "):
            continue
        table.append(line)
    reader = csv.DictReader(io.StringIO("\n".join(table)), delimiter="\t")
    rows = []
    for row in reader:
        clean = {str(k).strip(): (v or "").strip() for k, v in row.items() if k}
        # VizieR TSV responses can append a non-tabular footer. Count only
        # complete records containing every required field.
        if required.issubset(clean) and all(clean.get(key) for key in required):
            rows.append(clean)
    return rows


def _query(catalogue: str, required: set[str], constraints: dict[str, str] | None = None) -> tuple[list[dict[str, str]], str, list[str]]:
    params = {"-source": catalogue, "-out.all": "", "-out.max": "10000"}
    if constraints:
        params.update(constraints)
    errors = []
    for base in MIRRORS:
        url = base + "?" + urlencode(params)
        try:
            request = Request(url, headers=HEADERS)
            with urlopen(request, timeout=40) as response:
                payload = response.read().decode("utf-8-sig", "replace")
            rows = _header_and_rows(payload, required)
            if rows:
                return rows, url, errors
            errors.append(f"{url}: parsed response contained no rows")
        except Exception as exc:  # retain mirror diagnostics for reproducibility
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    raise RuntimeError(
        f"Unable to retrieve {catalogue} from VizieR mirrors: " + " | ".join(errors)
    )


def _number(row: dict[str, str], key: str) -> float:
    value = row.get(key, "")
    if not value or value in {"--", "null", "NULL"}:
        raise ValueError(f"Required numeric field {key!r} is blank")
    result = float(value)
    if not (result == result and abs(result) != float("inf")):
        raise ValueError(f"Non-finite numeric field {key!r}: {value!r}")
    return result


def _is_61_cyg_label(value: str) -> bool:
    compact = re.sub(r"[^a-z0-9]", "", value.lower())
    return compact.startswith("61cyg")


def _preserve_retrieval_time_if_payload_unchanged(path: Path, report: dict) -> None:
    """Keep commits deterministic when a catalogue query returns identical data."""
    if not path.exists():
        return
    try:
        previous = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    old_payload = dict(previous)
    new_payload = dict(report)
    old_payload.pop("retrieved_utc", None)
    new_payload.pop("retrieved_utc", None)
    if old_payload == new_payload:
        report["retrieved_utc"] = previous.get("retrieved_utc", report["retrieved_utc"])


def acquire_relative_astrometry() -> dict:
    rows, source_url, mirror_errors = _query(
        RELATIVE_CATALOGUE, RELATIVE_REQUIRED
    )
    selected = []
    for row_index, row in enumerate(rows, start=1):
        label = row.get("Star", "")
        if not _is_61_cyg_label(label):
            continue
        year = _number(row, "Year")
        rho = _number(row, "rho")
        e_rho = _number(row, "e_rho")
        theta = _number(row, "theta")
        e_theta = _number(row, "e_theta")
        if year <= 1800 or year >= 2200 or rho <= 0 or e_rho <= 0 or e_theta <= 0:
            raise ValueError(f"Out-of-domain or non-positive relative-astrometry row: {row}")
        selected.append({
            "source_row_id": row.get("recno") or None,
            "source_row_index": row_index,
            "target_label": label,
            "epoch_decimal_year": year,
            "separation_arcsec": rho,
            "separation_error_arcsec": e_rho,
            "position_angle_deg_east_of_north": theta,
            "position_angle_error_deg": e_theta,
            "raw_columns": row,
        })
    if not selected:
        raise RuntimeError("The published relative-astrometry table returned no 61 Cyg rows")
    selected.sort(key=lambda item: (item["epoch_decimal_year"], item["target_label"]))
    return {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-relative-astrometry",
        "catalogue": RELATIVE_CATALOGUE,
        "publication": "Giovinazzi et al. 2025, AJ 170, 52",
        "source_catalogue_url": "https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52",
        "source_readme_url": "https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "source_query_url": source_url,
        "mirror_errors": mirror_errors,
        "table_description": "CDS Table 2: relative astrometry (rho, theta) with marginal uncertainties.",
        "units": {
            "epoch": "decimal Julian year",
            "separation": "arcsec",
            "position_angle": "degree east of north",
        },
        "rows_returned_in_full_table": len(rows),
        "rows_selected_for_61_cygni": len(selected),
        "rows": selected,
        "uncertainty_policy": {
            "preserved": ["reported separation error", "reported position-angle error"],
            "unreported": ["separation-position-angle covariance/correlation, unless explicitly present in raw_columns"],
            "orvara_ready": False,
            "reason": "The ingestion does not silently set an unreported separation/PA correlation to zero or assume that marginal errors fully describe the likelihood.",
        },
    }



def _component_name(value: str) -> str | None:
    compact = re.sub(r"[^a-z0-9]", "", value.lower())
    return {"61cyga": "61 Cyg A", "61cygb": "61 Cyg B"}.get(compact)


def acquire_rv() -> dict:
    rows, source_url, mirror_errors = _query(RV_CATALOGUE, RV_REQUIRED)
    selected = {"61 Cyg A": [], "61 Cyg B": []}
    for row_index, row in enumerate(rows, start=1):
        component = _component_name(row.get("Star", ""))
        if component is None:
            continue
        jd = _number(row, "JD")
        rv = _number(row, "RVel")
        error = _number(row, "e_RVel")
        instrument = row.get("Inst", "").strip()
        if error <= 0 or not instrument:
            raise ValueError(f"Invalid 61 Cyg RV record: {row}")
        selected[component].append({
            "source_row_index": row_index,
            "target_label": row.get("Star", ""),
            "component": component,
            "jd": jd,
            "rv_m_s_as_published": rv,
            "rv_error_m_s": error,
            "instrument": instrument,
            "raw_columns": row,
        })
    if not selected["61 Cyg A"] or not selected["61 Cyg B"]:
        raise RuntimeError(
            "The full CDS Table 3 query must contain both 61 Cyg components; "
            f"found A={len(selected['61 Cyg A'])}, B={len(selected['61 Cyg B'])}"
        )
    instruments = sorted({
        row["instrument"] for component_rows in selected.values()
        for row in component_rows
    })
    instrument_ids = {name: index for index, name in enumerate(instruments)}
    for component_rows in selected.values():
        for row in component_rows:
            row["instrument_id"] = instrument_ids[row["instrument"]]
        component_rows.sort(key=lambda row: (row["jd"], row["instrument_id"]))
    return {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-rv-full-table3",
        "catalogue": RV_CATALOGUE,
        "publication": "Giovinazzi et al. 2025, AJ 170, 52",
        "source_catalogue_url": "https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52",
        "source_readme_url": "https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "source_query_url": source_url,
        "mirror_errors": mirror_errors,
        "rows_returned_in_full_table": len(rows),
        "rows_selected_for_61_cygni": sum(map(len, selected.values())),
        "rows_by_component": selected,
        "instrument_id_map": instrument_ids,
        "units": {"epoch": "JD", "radial_velocity": "m/s", "radial_velocity_error": "m/s"},
        "zero_point_policy": {
            "raw_rv_preserved": True,
            "published_instrument_zero_points_applied": False,
            "note": "Published Table 6 zero points are retained separately in the existing review artifact. Raw RV values are not shifted during ingestion; instrument labels and stable IDs are preserved for later likelihood review.",
        },
        "orvara_ready": False,
        "notices": [
            "Both component series are preserved separately; they are not concatenated into a single-primary RV likelihood.",
            "The source table's RVel convention and the applicability/sign of published Table 6 zero points must be validated before fitting.",
            "This artifact is source-preserving ingestion, not an independent RV reduction or orbit fit.",
        ],
    }


def acquire_hgca() -> dict:
    rows, source_url, mirror_errors = _query(
        HGCA_CATALOGUE,
        HGCA_REQUIRED,
        {"HIP": "104214..104217"},
    )
    selected = {}
    for row in rows:
        hip = row.get("HIP", "").strip()
        if hip not in HGCA_IDENTITIES:
            continue
        expected_gaia = HGCA_IDENTITIES[hip]
        actual_gaia = row.get("Gaia", "").strip()
        if actual_gaia != expected_gaia:
            raise ValueError(
                f"HIP {hip} resolved to Gaia {actual_gaia}, expected {expected_gaia}"
            )
        if hip in selected:
            raise ValueError(f"HGCA returned duplicate exact HIP row {hip}")
        selected[hip] = row
    if set(selected) != set(HGCA_IDENTITIES):
        raise RuntimeError(
            "HGCA exact-source query incomplete; "
            f"found HIP IDs {sorted(selected)}, expected {sorted(HGCA_IDENTITIES)}"
        )
    covariance_columns = sorted({
        key for row in selected.values() for key in row
        if "cov" in key.lower() or "corr" in key.lower()
    })
    return {
        "schema_version": "1.0.0",
        "artifact": "61-cygni-hgca-exact-records",
        "catalogue": HGCA_CATALOGUE,
        "publication": "Brandt 2021, ApJS 254, 42, Gaia EDR3 edition",
        "source_catalogue_url": "https://cdsarc.cds.unistra.fr/viz-bin/cat/J/ApJS/254/42",
        "source_readme_url": "https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/ApJS/254/42?format=html&tex=true",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "source_query_url": source_url,
        "mirror_errors": mirror_errors,
        "identity_validation": {
            "104214": {"gaia_edr3_source_id": HGCA_IDENTITIES["104214"], "verified": True},
            "104217": {"gaia_edr3_source_id": HGCA_IDENTITIES["104217"], "verified": True},
        },
        "rows": [
            {"hip_id": int(hip), "gaia_edr3_source_id": HGCA_IDENTITIES[hip], "raw_columns": selected[hip]}
            for hip in sorted(selected, key=int)
        ],
        "covariance_field_names_in_returned_table": covariance_columns,
        "covariance_policy": {
            "all_returned_columns_preserved": True,
            "full_joint_covariance_confirmed": False,
            "note": "The exact catalogue rows are preserved verbatim. This is not a substitute for the official HGCA FITS product required by orvara, and no absent cross-covariance is inferred.",
        },
        "orvara_ready": False,
    }


def main() -> None:
    relative = acquire_relative_astrometry()
    rv = acquire_rv()
    hgca = acquire_hgca()
    _preserve_retrieval_time_if_payload_unchanged(RELATIVE_OUTPUT, relative)
    _preserve_retrieval_time_if_payload_unchanged(RV_OUTPUT, rv)
    _preserve_retrieval_time_if_payload_unchanged(HGCA_OUTPUT, hgca)
    RELATIVE_OUTPUT.write_text(json.dumps(relative, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    RV_OUTPUT.write_text(json.dumps(rv, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    HGCA_OUTPUT.write_text(json.dumps(hgca, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        "61 Cyg inputs acquired: "
        f"{relative['rows_selected_for_61_cygni']} relative-astrometry rows; "
        f"{rv['rows_selected_for_61_cygni']} RV rows "
        f"(A={len(rv['rows_by_component']['61 Cyg A'])}, "
        f"B={len(rv['rows_by_component']['61 Cyg B'])}); "
        f"{len(hgca['rows'])} exact HGCA rows."
    )
    print("These artifacts are source-preserving inputs, not an orbit fit.")

if __name__ == "__main__":
    main()
