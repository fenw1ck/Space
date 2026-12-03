"""Build reference fixtures for the browser engine's JavaScript tests.

- interpolation-parity.json: states sampled by src/space_model/trajectory.py
  (the Python reference) from data/trajectory-playback.json rows, at exact
  source epochs and between them. The JS interpolation must reproduce them.
- time-scales.json: UTC/TT/TDB/TCB conversions computed with astropy/ERFA,
  an independent implementation of the IAU time-scale standards.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from space_model.trajectory import interpolate_state

POSITION = ("position_x", "position_y", "position_z")
VELOCITY = ("velocity_x", "velocity_y", "velocity_z")
CASES = (
    ("ssb", None, "earth"),
    ("ssb", None, "sol"),
    ("heliocentric", None, "mars"),
    ("planet_centered", "earth", "moon"),
    ("planet_centered", "jupiter", "io"),
)


def rows_to_bundle(rows: list[list[float]], object_id: str, frame_id: str) -> dict[str, Any]:
    measurements = []
    for row in rows:
        for i, q in enumerate(POSITION + VELOCITY):
            measurements.append({
                "subject_object_id": object_id,
                "reference_frame_id": frame_id,
                "quantity": q,
                "epoch": str(row[0]),
                "value": row[1 + i],
                "unit": "AU" if q in POSITION else "AU/d",
                "measurement_id": f"fixture.{object_id}.{row[0]}.{q}",
            })
    return {"measurements": measurements}


def interpolation_fixture(playback: dict[str, Any]) -> dict[str, Any]:
    cases = []
    for view_name, parent, body_id in CASES:
        view = playback["views"][view_name] if parent is None else playback["views"][view_name][parent]
        frame_id = view.get("reference_frame_id", f"jpl-horizons-relative-icrf-tdb-{parent}")
        body = next(b for b in view["bodies"] if b["id"] == body_id)
        rows = body["states"]
        bundle = rows_to_bundle(rows, body_id, frame_id)
        mid = len(rows) // 2
        times = [rows[0][0], rows[mid][0], rows[-1][0]]
        for k, frac in ((0, 0.25), (mid, 0.5), (len(rows) - 2, 0.9137)):
            times.append(rows[k][0] + frac * (rows[k + 1][0] - rows[k][0]))
        samples = []
        for jd in times:
            result = interpolate_state(bundle, body_id, frame_id, jd)
            samples.append({
                "jd_tdb": jd,
                "position_au": result["position_au"],
                "velocity_au_per_day": result["velocity_au_per_day"],
                "method": result["method"],
            })
        cases.append({
            "view": view_name if parent is None else f"planet_centered.{parent}",
            "object_id": body_id,
            "reference_frame_id": frame_id,
            "samples": samples,
            "outside_coverage_jd_tdb": [rows[0][0] - 0.5, rows[-1][0] + 0.5],
        })
    return {"generated_by": "tools/build-engine-fixtures.py using space_model.trajectory.interpolate_state", "cases": cases}


def time_fixture() -> dict[str, Any]:
    import astropy
    import erfa
    from astropy.time import Time

    utc_strings = [
        "1972-01-01T00:00:00", "1999-06-15T12:00:00", "2016-12-31T23:59:59",
        "2017-01-01T00:00:00", "2026-12-03T05:00:00", "2038-12-01T00:00:00",
    ]
    utc_cases = []
    for s in utc_strings:
        t = Time(s, scale="utc", format="isot")
        utc_cases.append({
            "utc": s + "Z",
            "jd_utc": t.jd1 + t.jd2,
            "jd_tt": t.tt.jd1 + t.tt.jd2,
            "jd_tdb": t.tdb.jd1 + t.tdb.jd2,
            "tt_minus_utc_s": float(((t.tt.jd1 - t.jd1) + (t.tt.jd2 - t.jd2)) * 86400),
        })
    tdb_tt_cases = []
    for jd in (2451545.0, 2455197.5, 2457389.0, 2461377.5, 2465755.5, 2469000.25):
        t = Time(jd, format="jd", scale="tt")
        tdb_tt_cases.append({"jd_tt": jd, "tdb_minus_tt_s": float(((t.tdb.jd1 - t.jd1) + (t.tdb.jd2 - t.jd2)) * 86400)})
    tcb_cases = []
    for year in (1800.0, 2016.0, 2026.9, 2200.0):
        t = Time(year, format="jyear", scale="tcb")
        tcb_cases.append({"julian_epoch": year, "jd_tcb": t.jd1 + t.jd2, "jd_tdb": t.tdb.jd1 + t.tdb.jd2})
    return {
        "generated_by": f"tools/build-engine-fixtures.py using astropy {astropy.__version__} / pyerfa {erfa.__version__}",
        "note": "TDB here is astropy's geocentric TDB (ERFA dtdb with zero observer offset).",
        "utc": utc_cases,
        "tdb_minus_tt": tdb_tt_cases,
        "tcb": tcb_cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("tests/fixtures/engine"))
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    playback = json.loads(Path("data/trajectory-playback.json").read_text(encoding="utf-8"))
    (args.out_dir / "interpolation-parity.json").write_text(json.dumps(interpolation_fixture(playback), indent=1) + "\n", encoding="utf-8")
    (args.out_dir / "time-scales.json").write_text(json.dumps(time_fixture(), indent=1) + "\n", encoding="utf-8")
    print(f"Wrote fixtures to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
