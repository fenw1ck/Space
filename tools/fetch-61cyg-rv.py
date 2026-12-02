"""Fetch epoch-tagged 61 Cyg A/B spectroscopy from the 2025 NETS II VizieR table."""
from __future__ import annotations
import csv, io, json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"data"/"61-cygni-rv-epoch.json"
TAP_URL="https://tapvizier.u-strasbg.fr/TAPVizieR/tap/sync"
QUERY="""SELECT Star, JD, RVel, e_RVel, Inst
FROM "J/AJ/170/52/table3"
WHERE Star IN ('61 Cyg A','61 Cyg B')
AND JD BETWEEN 2456860 AND 2457900"""


def main():
    body=urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":QUERY}).encode("ascii")
    request=Request(TAP_URL,data=body,headers={
        "Content-Type":"application/x-www-form-urlencoded",
        "User-Agent":"fenw1ck-Space-stellar-validation/1.0",
    })
    with urlopen(request,timeout=45) as response:
        payload=response.read().decode("utf-8-sig")
    if not payload.strip() or payload.lstrip().startswith("<"):
        raise RuntimeError("VizieR TAP returned a non-CSV response")
    rows=list(csv.DictReader(io.StringIO(payload)))
    by_star={"61 Cyg A":[],"61 Cyg B":[]}
    for row in rows:
        name=(row.get("Star") or "").strip()
        if name not in by_star:
            raise ValueError(f"Unexpected VizieR target {name!r}")
        by_star[name].append({
            "star":name,"jd":float(row["JD"]),
            "rv_m_s_as_published":float(row["RVel"]),
            "rv_error_m_s":float(row["e_RVel"]),
            "instrument":(row["Inst"] or "").strip(),
        })
    if not by_star["61 Cyg A"] or not by_star["61 Cyg B"]:
        raise ValueError(f"VizieR returned no Gaia-epoch RVs for both components: { {k:len(v) for k,v in by_star.items()} }")
    report={
        "schema_version":"1.0.0",
        "catalogue":"Giovinazzi et al. 2025, The NEID Earth Twin Survey II",
        "cds_catalogue":"J/AJ/170/52/table3",
        "source":"https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/170/52",
        "readme":"https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "epoch_window_jd":[2456860,2457900],
        "epoch_window_utc_approx":["2014-07-25","2017-05-28"],
        "query_status":"complete","rows_by_star":by_star,
        "instrument_zero_point_handling":{
            "rule":"The 2025 analysis adopts the 61 Cyg B instrument zero-points for 61 Cyg A as well. For near-contemporaneous same-instrument B-A differences, the common offset cancels.",
            "source":"https://doi.org/10.3847/1538-3881/add922",
            "raw_values_preserved":True,
        },
        "notes":[
            "Table 3 velocities are quoted as published; some original datasets are absolute/heliocentric and some relative.",
            "Do not compare individual raw velocities with Gaia's absolute RV without systemic and instrument zero-points.",
            "Only near-contemporaneous same-instrument B-A pairs are used for the differential check.",
        ],
    }
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Fetched Gaia-epoch 61 Cyg RVs: "+", ".join(f"{k}={len(v)}" for k,v in by_star.items()))


if __name__=="__main__":
    main()
