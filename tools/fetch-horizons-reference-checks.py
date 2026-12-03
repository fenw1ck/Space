"""Fetch independent JPL Horizons reference states for accuracy checks.

The browser shows positions between the artifact's sample epochs by
interpolation. To measure how close that is to the real Solar System, this
tool asks JPL Horizons for states at epochs that are deliberately *not*
sample epochs (seeded random times inside each view's coverage), with the
same settings as the source artifacts: geometric vectors, ICRF axes, TDB, AU
and AU/day, no light-time or aberration correction.

Output: data/validation/horizons-reference-checks.json. These are reference
values for validation only; they are not merged into the scientific catalog.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from space_model.sources.jpl_horizons import API_URL, parse_vector_rows

SEED = 20261203
PLANET_CENTER = {"earth": "399", "mars": "499", "jupiter": "599", "saturn": "699", "uranus": "799", "neptune": "899", "pluto": "999"}


def commands_from_sources(playback: dict[str, Any]) -> dict[str, str]:
    commands: dict[str, str] = {}
    for source in playback["sources"]:
        match = re.search(r"COMMAND=%27([^%]+)%27", source.get("uri", ""))
        if match:
            name = source["title"].split(": ", 1)[1].lower()
            commands[name] = match.group(1)
    return commands


def epochs_between(rows_list: list[list[list[float]]], count: int, rng: random.Random) -> list[float]:
    start = max(rows[0][0] for rows in rows_list)
    end = min(rows[-1][0] for rows in rows_list)
    samples = {row[0] for rows in rows_list for row in rows}
    out: list[float] = []
    width = (end - start) / count
    for k in range(count):
        while True:
            # Stratified: one epoch per equal slice, rounded to 1e-5 d.
            jd = round(start + width * (k + rng.uniform(0.02, 0.98)), 5)
            if all(abs(jd - s) > 1e-3 for s in samples):
                break
        out.append(jd)
    return out


def fetch_tlist(command: str, center: str, epochs: list[float], timeout: int = 60) -> dict[str, Any]:
    params = {
        "format": "json",
        "COMMAND": f"'{command}'",
        "OBJ_DATA": "NO",
        "MAKE_EPHEM": "YES",
        "EPHEM_TYPE": "'VECTORS'",
        "CENTER": f"'{center}'",
        "TLIST": " ".join(f"'{jd:.5f}'" for jd in epochs),
        "TLIST_TYPE": "'JD'",
        "TIME_TYPE": "'TDB'",
        "REF_PLANE": "'FRAME'",
        "REF_SYSTEM": "'ICRF'",
        "OUT_UNITS": "'AU-D'",
        "VEC_TABLE": "'2'",
        "VEC_CORR": "'NONE'",
        "VEC_LABELS": "'NO'",
        "CSV_FORMAT": "'YES'",
        "CAL_FORMAT": "'JD'",
    }
    url = f"{API_URL}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "fenw1ck-space-model/0.1 (validation-reference-checks)"})
    for attempt in range(4):
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    if payload.get("error"):
        raise RuntimeError(f"Horizons error for {command} @ {center}: {payload['error']}")
    rows = parse_vector_rows(payload["result"])
    got = [round(r["jd_tdb"], 5) for r in rows]
    if got != [round(jd, 5) for jd in epochs]:
        raise RuntimeError(f"Horizons returned unexpected epochs for {command} @ {center}")
    return {
        "uri": url,
        "accessed_at": datetime.now(timezone.utc).isoformat(),
        "api_version": payload.get("signature", {}).get("version"),
        "rows": [[r["jd_tdb"], *[r["components"][k] for k in ("x", "y", "z", "vx", "vy", "vz")]] for r in rows],
    }


def build(playback: dict[str, Any]) -> dict[str, Any]:
    rng = random.Random(SEED)
    commands = commands_from_sources(playback)
    checks = []
    plans = [("ssb", "500@0", playback["views"]["ssb"]["bodies"], 72)]
    for parent, view in playback["views"]["planet_centered"].items():
        moons = [b for b in view["bodies"] if b["id"] != parent]
        plans.append((f"planet_centered.{parent}", f"500@{PLANET_CENTER[parent]}", moons, 24))
    for view_key, center, bodies, count in plans:
        epochs = epochs_between([b["states"] for b in bodies], count, rng)
        for body in bodies:
            command = commands[body["name"].lower()]
            result = fetch_tlist(command, center, epochs)
            checks.append({"view": view_key, "object_id": body["id"], "command": command, "center": center, **result})
            time.sleep(0.5)
    return {
        "schema_version": "1.0.0",
        "artifact": "horizons-reference-checks",
        "purpose": "Independent JPL Horizons states at epochs between the browser artifact's samples, used to measure display accuracy. Validation reference only; not merged into the scientific catalog.",
        "settings": "Geometric state vectors; ICRF axes; TDB; AU and AU/day; VEC_CORR=NONE; same COMMAND codes as data/trajectory-playback.json sources.",
        "epoch_selection": f"Stratified seeded random epochs (Python random, seed {SEED}), at least 0.001 d from any artifact sample epoch.",
        "row_format": ["jd_tdb", "x_au", "y_au", "z_au", "vx_au_per_day", "vy_au_per_day", "vz_au_per_day"],
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--playback", type=Path, default=Path("data/trajectory-playback.json"))
    parser.add_argument("--output", type=Path, default=Path("data/validation/horizons-reference-checks.json"))
    args = parser.parse_args()
    result = build(json.loads(args.playback.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}: {len(result['checks'])} series")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
