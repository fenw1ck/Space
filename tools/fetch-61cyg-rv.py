"""Fetch epoch-tagged 61 Cyg A/B spectroscopy from the 2025 NETS II CDS table."""
from __future__ import annotations
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "61-cygni-rv-epoch.json"
URLS = (
    "https://cdsarc.cds.unistra.fr/ftp/J/AJ/170/52/table3.dat",
    "https://cdsarc.u-strasbg.fr/ftp/J/AJ/170/52/table3.dat",
)
JD_MIN, JD_MAX = 2456860.0, 2457900.0


def download() -> str:
    errors = []
    for url in URLS:
        try:
            request = Request(url, headers={"User-Agent":"fenw1ck-Space-stellar-validation/1.0"})
            with urlopen(request, timeout=25) as response:
                raw = response.read().decode("ascii")
            if "61 Cyg" not in raw or len(raw) < 1000:
                raise RuntimeError("CDS file response did not look like table3.dat")
            return raw
        except Exception as exc:  # noqa: BLE001 - retain mirror failure details
            errors.append(f"{url}: {exc}")
    raise RuntimeError("Could not download the CDS RV table: " + " | ".join(errors))


def parse(raw: str) -> dict[str, list[dict[str, object]]]:
    rows = {"61 Cyg A": [], "61 Cyg B": []}
    for line in raw.splitlines():
        if len(line) < 47 or line.startswith("#"):
            continue
        star = line[0:8].strip()
        if star not in rows:
            continue
        try:
            jd = float(line[9:20])
            rv = float(line[21:30])
            error = float(line[31:36])
        except ValueError:
            continue
        if JD_MIN <= jd <= JD_MAX:
            rows[star].append({
                "star": star, "jd": jd, "rv_m_s_as_published": rv,
                "rv_error_m_s": error, "instrument": line[37:47].strip(),
            })
    return rows


def main() -> None:
    rows = parse(download())
    if not rows["61 Cyg A"] or not rows["61 Cyg B"]:
        raise ValueError(f"No Gaia-epoch spectroscopy for both components: { {k: len(v) for k,v in rows.items()} }")
    report = {
        "schema_version":"1.0.0",
        "catalogue":"Giovinazzi et al. 2025, The NEID Earth Twin Survey II",
        "cds_catalogue":"J/AJ/170/52/table3",
        "source":"https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52",
        "readme":"https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "epoch_window_jd":[JD_MIN,JD_MAX],
        "epoch_window_utc_approx":["2014-07-25","2017-05-28"],
        "query_status":"complete",
        "rows_by_star":rows,
        "instrument_zero_point_handling":{
            "rule":"The 2025 analysis adopts the 61 Cyg B instrument zero-points for 61 Cyg A as well. For same-instrument, near-contemporaneous B-A differences, the common instrument offset cancels.",
            "source":"https://doi.org/10.3847/1538-3881/add922",
            "raw_values_preserved":True,
        },
        "notes":[
            "Table 3 radial velocities are reproduced as published; some source datasets are absolute/heliocentric and some are relative.",
            "Do not compare an individual raw RV with Gaia's absolute RV until the relevant systemic and instrument zero-points are accounted for.",
            "The differential B-A RV is evaluated only for near-contemporaneous pairs from the same instrument, for which the common fitted zero-point cancels.",
        ],
    }
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Fetched Gaia-epoch 61 Cyg A/B spectroscopy: "+", ".join(f"{k}={len(v)}" for k,v in rows.items()))


if __name__ == "__main__":
    main()
