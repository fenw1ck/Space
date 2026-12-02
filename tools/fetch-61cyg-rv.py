"""Fetch epoch-tagged 61 Cyg A/B spectroscopy from the 2025 NETS II VizieR mirrors."""
from __future__ import annotations
import csv, io, json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"data"/"61-cygni-rv-epoch.json"
MIRRORS=(
    "https://vizier.idia.ac.za/viz-bin/asu-tsv",
    "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv",
)
PARAMS={"-source":"J/AJ/170/52/table3","-out":"Star,JD,RVel,e_RVel,Inst","-out.max":"10000"}
JD_MIN,JD_MAX=2456860.0,2457900.0


def fetch_payload():
    errors=[]
    for base in MIRRORS:
        try:
            url=base+"?"+urlencode(PARAMS)
            request=Request(url,headers={"User-Agent":"fenw1ck-Space-stellar-validation/1.0"})
            with urlopen(request,timeout=25) as response:
                payload=response.read().decode("utf-8-sig")
            if "61 Cyg" in payload and "RVel" in payload:
                return payload,base,errors
            errors.append(f"{base}: response did not contain the requested table")
        except Exception as exc:  # noqa: BLE001 - preserve mirror failure details
            errors.append(f"{base}: {exc}")
    return None,None,errors


def main():
    payload,used_mirror,errors=fetch_payload()
    by_star={"61 Cyg A":[],"61 Cyg B":[]}
    status="complete"
    if payload is not None:
        lines=[line for line in payload.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        lines=[line for line in lines if not set(line.strip())<=set("-+| ")]
        reader=csv.DictReader(io.StringIO("\n".join(lines)),delimiter="\t")
        for row in reader:
            name=(row.get("Star") or "").strip()
            if name not in by_star:
                continue
            try:
                jd=float(row["JD"]); rv=float(row["RVel"]); error=float(row["e_RVel"])
            except (TypeError,ValueError,KeyError):
                continue
            if JD_MIN<=jd<=JD_MAX and rv!=-1 and error>0:
                by_star[name].append({"star":name,"jd":jd,"rv_m_s_as_published":rv,
                    "rv_error_m_s":error,"instrument":(row["Inst"] or "").strip()})
        if not by_star["61 Cyg A"] or not by_star["61 Cyg B"]:
            status="unavailable"
            errors.append(f"VizieR response parsed but had no usable Gaia-epoch rows: { {k:len(v) for k,v in by_star.items()} }")
    else:
        status="unavailable"
    report={
        "schema_version":"1.0.0",
        "catalogue":"Giovinazzi et al. 2025, The NEID Earth Twin Survey II",
        "cds_catalogue":"J/AJ/170/52/table3",
        "source":"https://vizier.cfa.harvard.edu/viz-bin/cat/J/AJ/170/52",
        "readme":"https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/AJ/170/52?format=html&tex=true",
        "epoch_window_jd":[JD_MIN,JD_MAX],
        "epoch_window_utc_approx":["2014-07-25","2017-05-28"],
        "query_status":status,"mirror_used":used_mirror,"mirror_errors":errors,
        "rows_by_star":by_star,
        "instrument_zero_point_handling":{
            "rule":"The 2025 analysis adopts the 61 Cyg B instrument zero-points for 61 Cyg A as well. For near-contemporaneous same-instrument B-A differences, the common offset cancels.",
            "source":"https://doi.org/10.3847/1538-3881/add922","raw_values_preserved":True},
        "notes":[
            "Table 3 velocities are quoted as published; some source datasets are absolute/heliocentric and some are relative.",
            "Do not compare individual raw velocities with Gaia's absolute RV without systemic and instrument zero-points.",
            "Only near-contemporaneous same-instrument B-A pairs are used for the differential check.",
        ],
    }
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"61 Cyg epoch RV query status: {status}; "+", ".join(f"{k}={len(v)}" for k,v in by_star.items()))
    if status!="complete":
        print("VizieR mirrors unavailable; the scientific review will retain this as an explicit unresolved item.")


if __name__=="__main__":
    main()
