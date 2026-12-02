"""Fetch epoch-tagged 61 Cyg A/B spectroscopy from the 2025 NETS II CDS table."""
from __future__ import annotations
import csv
import io
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "61-cygni-rv-epoch.json"
TAP_URLS = (
    "https://tapvizier.cds.unistra.fr/TAPVizieR/tap/sync",
    "https://tapvizier.u-strasbg.fr/TAPVizieR/tap/sync",
)
RV_QUERY = """SELECT Star, JD, RVel, e_RVel, Inst
FROM "J/AJ/170/52/table3"
WHERE Star IN ('61 Cyg A', '61 Cyg B')
AND JD BETWEEN 2456860 AND 2457900"""
TARGET_QUERY = """SELECT *
FROM "J/AJ/170/52/targets"
WHERE Star IN ('61 Cyg A', '61 Cyg B')"""


def tap_csv(query: str) -> list[dict[str, str]]:
    body = urlencode({
        "REQUEST": "doQuery",
        "LANG": "ADQL",
        "FORMAT": "csv",
        "QUERY": query,
    }).encode("ascii")
    errors = []
    for endpoint in TAP_URLS:
        for attempt in range(3):
            try:
                request = Request(endpoint, data=body, headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": "fenw1ck-Space-stellar-validation/1.0",
                })
                with urlopen(request, timeout=90) as response:
                    payload = response.read().decode("utf-8-sig")
                if not payload.strip() or payload.lstrip().startswith("<"):
                    raise RuntimeError("TAP did not return CSV data")
                return list(csv.DictReader(io.StringIO(payload)))
            except Exception as exc:  # noqa: BLE001 - preserve mirror diagnostics
                errors.append(f"{endpoint} attempt {attempt+1}: {exc}")
                time.sleep(2 ** attempt)
    raise RuntimeError("All VizieR TAP endpoints failed: " + " | ".join(errors))


def main() -> None:
    rv_rows = tap_csv(RV_QUERY)
    target_rows = tap_csv(TARGET_QUERY)
    by_star = {name: [] for name in ("61 Cyg A", "61 Cyg B")}
    for row in rv_rows:
        name = row.get("Star", "").strip()
        if name not in by_star:
            raise ValueError(f"Unexpected 61 Cyg target in RV table: {name!r}")
        by_star[name].append(row)
    targets = {row.get("Star", "").strip(): row for row in target_rows}
    if set(targets) != {"61 Cyg A", "61 Cyg B"}:
        raise ValueError(f"Expected both target offset records, found {sorted(targets)}")
    if not all(by_star.values()):
        raise ValueError("No epoch-tagged RV observations returned for one or both components")
    report = {
        "schema_version": "1.0.0",
        "catalogue": "Giovinazzi et al. 2025, The NEID Earth Twin Survey II",
        "cds_catalogue": "J/AJ/170/52",
        "rv_table": "J/AJ/170/52/table3",
        "target_table": "J/AJ/170/52/targets",
        "source": "https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52",
        "readme": "https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "epoch_window_jd": [2456860, 2457900],
        "epoch_window_utc_approx": ["2014-07-25", "2017-05-28"],
        "query_status": "complete",
        "rows_by_star": by_star,
        "target_instrument_zero_points": targets,
        "notes": [
            "Table 3 RV values are reproduced as published; some are absolute/heliocentric and some are relative.",
            "The target table contains instrument-specific RV zero-point offsets needed to recover relative RVs.",
            "Do not combine instruments or compare raw relative velocities to Gaia until the applicable offset and sign convention have been verified.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Fetched {sum(map(len, by_star.values()))} 61 Cyg RV measurements in the Gaia DR3 epoch window.")


if __name__ == "__main__":
    main()
