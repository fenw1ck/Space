"""Fetch epoch-tagged 61 Cyg A/B spectroscopy from the 2025 NETS II VizieR mirror."""
from __future__ import annotations
import csv, io, json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"data"/"61-cygni-rv-epoch.json"
BASE="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
PARAMS={
    "-source":"J/AJ/170/52/table3",
    "-out":"Star,JD,RVel,e_RVel,Inst",
    "-out.max":"10000",
}
JD_MIN,JD_MAX=2456860.0,2457900.0


def main():
    url=BASE+"?"+urlencode(PARAMS)
    request=Request(url,headers={"User-Agent":"fenw1ck-Space-stellar-validation/1.0"})
    with urlopen(request,timeout=45) as response:
        payload=response.read().decode("utf-8-sig")
    if not payload.strip() or "61 Cyg" not in payload:
        raise RuntimeError("CfA VizieR mirror did not return the requested table")
    lines=[line for line in payload.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    lines=[line for line in lines if not set(line.strip()) <= set("-+| ")]
    if not lines:
        raise RuntimeError("VizieR TSV contained no tabular rows")
    reader=csv.DictReader(io.StringIO("\n".join(lines)),delimiter="\t")
    by_star={"61 Cyg A":[],"61 Cyg B":[]}
    for row in reader:
        name=(row.get("Star") or "").strip()
        if name not in by_star:
            continue
        try:
            jd=float(row["JD"])
            rv=float(row["RVel"])
            error=float(row["e_RVel"])
        except (TypeError,ValueError,KeyError):
            continue  # VizieR unit/header rows or null measurements
        if JD_MIN<=jd<=JD_MAX and rv!=-1 and error>0:
            by_star[name].append({
                "star":name,"jd":jd,"rv_m_s_as_published":rv,
                "rv_error_m_s":error,"instrument":(row["Inst"] or "").strip(),
            })
    if not by_star["61 Cyg A"] or not by_star["61 Cyg B"]:
        raise ValueError(f"No Gaia-epoch RV rows for both components: { {k:len(v) for k,v in by_star.items()} }")
    report={
        "schema_version":"1.0.0",
        "catalogue":"Giovinazzi et al. 2025, The NEID Earth Twin Survey II",
        "cds_catalogue":"J/AJ/170/52/table3",
        "source":"https://vizier.cfa.harvard.edu/viz-bin/cat/J/AJ/170/52",
        "readme":"https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "epoch_window_jd":[JD_MIN,JD_MAX],
        "epoch_window_utc_approx":["2014-07-25","2017-05-28"],
        "query_status":"complete","rows_by_star":by_star,
        "instrument_zero_point_handling":{
            "rule":"The 2025 analysis adopts the 61 Cyg B instrument zero-points for 61 Cyg A as well. For near-contemporaneous same-instrument B-A differences, the common offset cancels.",
            "source":"https://doi.org/10.3847/1538-3881/add922",
            "raw_values_preserved":True,
        },
        "notes":[
            "Table 3 velocities are quoted as published; some source datasets are absolute/heliocentric and some are relative.",
            "Do not compare individual raw velocities with Gaia's absolute RV without systemic and instrument zero-points.",
            "Only near-contemporaneous same-instrument B-A pairs are used for the differential check.",
        ],
    }
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Fetched Gaia-epoch 61 Cyg RVs: "+", ".join(f"{k}={len(v)}" for k,v in by_star.items()))


if __name__=="__main__":
    main()
