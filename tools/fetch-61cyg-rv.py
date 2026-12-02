"""Fetch the published 61 Cyg B RV time series from Giovinazzi et al. (2025)."""
from __future__ import annotations

import csv
import gzip
import io
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "61-cygni-rv-epoch.json"
CATALOGUE = "J/AJ/170/52/table3"
JD_MIN, JD_MAX = 2456860.0, 2457900.0
PARAMS = {
    "-source": CATALOGUE,
    "-out": "Star,JD,RVel,e_RVel,Inst",
    "-out.max": "10000",
}
QUERY_URLS = (
    "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv",
    "https://vizier.idia.ac.za/viz-bin/asu-tsv",
)
STATIC_URLS = (
    "https://vizier.idia.ac.za/vizier/ftp/cats/J/AJ/170/52/table3.dat.gz",
    "https://vizier.cfa.harvard.edu/vizier/ftp/cats/J/AJ/170/52/table3.dat.gz",
    "https://vizier.cfa.harvard.edu/ftp/cats/J/AJ/170/52/table3.dat.gz",
)
INSTRUMENT_ZERO_POINTS_M_S = {
    "NEID": 752.93,
    "HIRES-post": 712.32,
    "APF": 729.62,
    "Hamilton": 666.86,
}


def normalize_target(value: str) -> str | None:
    name = " ".join(value.strip().split())
    aliases = {
        "61 Cyg A": "61 Cyg A",
        "61CygA": "61 Cyg A",
        "61 Cygni A": "61 Cyg A",
        "HD201091": "61 Cyg A",
        "HD 201091": "61 Cyg A",
        "61 Cyg B": "61 Cyg B",
        "61CygB": "61 Cyg B",
        "61 Cygni B": "61 Cyg B",
        "HD201092": "61 Cyg B",
        "HD 201092": "61 Cyg B",
    }
    return aliases.get(name)


def parse_tsv(payload: str) -> list[dict]:
    lines = [line.rstrip("\r\n") for line in payload.splitlines() if line.strip()]
    header_index = None
    header = None
    required = {"Star", "JD", "RVel", "e_RVel", "Inst"}
    for index, line in enumerate(lines):
        candidate = line.lstrip("#").strip()
        columns = {part.strip() for part in candidate.split("\t")}
        if required.issubset(columns):
            header_index, header = index, candidate
            break
    if header_index is None:
        return []
    table_lines = [header]
    for line in lines[header_index + 1:]:
        if line.lstrip().startswith("#"):
            continue
        if not line.strip() or set(line.strip()) <= set("-+| "):
            continue
        table_lines.append(line)
    reader = csv.DictReader(io.StringIO("\n".join(table_lines)), delimiter="\t")
    result = []
    for row in reader:
        raw_name = (row.get("Star") or "").strip()
        if not raw_name:
            continue
        name = normalize_target(raw_name)
        try:
            jd = float(row["JD"])
            rv = float(row["RVel"])
            error = float(row["e_RVel"])
        except (KeyError, TypeError, ValueError):
            continue
        result.append({
            "star": name or raw_name, "target_label_raw": raw_name,
            "jd": jd, "rv_m_s_as_published": rv,
            "rv_error_m_s": error, "instrument": (row.get("Inst") or "").strip(),
        })
    return result


def parse_fixed_width(payload: bytes) -> list[dict]:
    decoded = payload.decode("ascii", "replace")
    result = []
    for line in decoded.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        raw_name = line[0:8].strip()
        if not raw_name:
            continue
        name = normalize_target(raw_name)
        try:
            jd = float(line[9:20])
            rv = float(line[21:30])
            error = float(line[31:36])
        except ValueError:
            continue
        result.append({
            "star": name or raw_name, "target_label_raw": raw_name,
            "jd": jd, "rv_m_s_as_published": rv,
            "rv_error_m_s": error, "instrument": line[37:47].strip(),
        })
    return result


def fetch_rows() -> tuple[list[dict], str | None, list[str]]:
    errors = []
    headers = {"User-Agent": "fenw1ck-Space-stellar-validation/1.0"}
    for base in QUERY_URLS:
        url = base + "?" + urlencode(PARAMS)
        try:
            request = Request(url, headers=headers)
            with urlopen(request, timeout=25) as response:
                payload = response.read().decode("utf-8-sig", "replace")
            rows = parse_tsv(payload)
            if rows:
                return rows, url, errors
            errors.append(f"{url}: response did not contain parseable 61 Cyg A/B rows; prefix={payload[:3000]!r}")
        except Exception as exc:  # noqa: BLE001 - retain mirror diagnostics
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    for url in STATIC_URLS:
        try:
            request = Request(url, headers=headers)
            with urlopen(request, timeout=25) as response:
                payload = response.read()
            if payload.startswith(b"\x1f\x8b"):
                payload = gzip.decompress(payload)
            rows = parse_fixed_width(payload)
            if rows:
                return rows, url, errors
            errors.append(f"{url}: file downloaded but contained no parseable 61 Cyg A/B rows")
        except Exception as exc:  # noqa: BLE001 - retain mirror diagnostics
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    return [], None, errors


def main() -> None:
    rows, used_source, errors = fetch_rows()
    by_star = {"61 Cyg A": [], "61 Cyg B": []}
    target_labels = sorted({row.get("target_label_raw", row["star"]) for row in rows})
    for row in rows:
        target = normalize_target(row.get("target_label_raw", row["star"]))
        if target and JD_MIN <= row["jd"] <= JD_MAX and row["rv_error_m_s"] > 0:
            row["star"] = target
            by_star[target].append(row)

    # Table 3's summary lists 61 Cyg B as the fitted RV target. A rows are
    # optional and are not required to declare the published B time series complete.
    status = "complete" if by_star["61 Cyg B"] else "unavailable"
    report = {
        "schema_version": "1.1.0",
        "catalogue": "Giovinazzi et al. 2025, The NEID Earth Twin Survey II",
        "cds_catalogue": CATALOGUE,
        "source": "https://vizier.cfa.harvard.edu/viz-bin/cat/J/AJ/170/52",
        "readme": "https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "table_description": "Table 3, relative radial-velocity measurements; Star field is an 8-character target label.",
        "epoch_window_jd": [JD_MIN, JD_MAX],
        "epoch_window_utc_approx": ["2014-07-25", "2017-05-28"],
        "query_status": status,
        "source_used": used_source,
        "observed_table_target_labels": target_labels,
        "mirror_errors": errors,
        "rows_by_star": by_star,
        "published_instrument_zero_points_m_s": INSTRUMENT_ZERO_POINTS_M_S,
        "zero_point_handling": {
            "rule": "The publication gives maximum-likelihood instrument RV zero points in Table 6 and says relative RVel values can be recovered using those offsets. Raw values and offsets are preserved separately; no sign convention or absolute correction is applied in this ingestion step.",
            "source": "https://doi.org/10.3847/1538-3881/add922",
            "raw_values_preserved": True,
            "offsets_applied": False,
        },
        "notes": [
            "The published Table 3 includes relative and absolute/heliocentric values from different original instruments; they must not be pooled without instrument-specific zero-point treatment.",
            "The Gaia-epoch subset is retained with its individual Julian dates, uncertainties, and instrument labels.",
            "The table is not assumed to contain a complete contemporaneous A/B pair; 61 Cyg B is the fitted RV target in the paper's Table 3 summary.",
            "The published marginal orbit intervals are not a joint posterior covariance, so no formal orbit-parameter uncertainty is assigned to per-epoch residuals here.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"61 Cyg epoch RV query status: {status}; "
        + ", ".join(f"{name}={len(items)}" for name, items in by_star.items())
    )
    if status != "complete":
        print("VizieR mirrors did not provide the epoch table; retaining the retrieval failure explicitly.")


if __name__ == "__main__":
    main()
