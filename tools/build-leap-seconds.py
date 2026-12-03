"""Build data/time/leap-seconds.json, the leap-second table used by the engine.

The table is the IERS Leap_Second.dat file bundled in the installed
astropy-iers-data package (no network download), which reproduces IERS
Bulletin C. The output records the package version and the file's expiry date
so the browser can say when a UTC time lies beyond the table.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from importlib.metadata import version

from astropy.utils import iers


def build() -> dict:
    iers.conf.auto_download = False
    table = iers.LeapSeconds.from_iers_leap_seconds()
    expires = table.expires
    entries = [
        {"year": int(row["year"]), "month": int(row["month"]), "tai_minus_utc_s": float(row["tai_utc"])}
        for row in table
        if int(row["year"]) >= 1972
    ]
    if entries[0] != {"year": 1972, "month": 1, "tai_minus_utc_s": 10.0}:
        raise SystemExit("Unexpected start of the leap-second era in the ERFA table")
    return {
        "schema_version": "1.0.0",
        "artifact": "utc-leap-seconds",
        "description": "TAI - UTC in seconds from each listed date (day 1 of the month, 0h UTC). Starts at 1972 January 1; earlier UTC used variable-length seconds and is not covered.",
        "valid_until_utc": expires.strftime("%Y-%m-%d"),
        "entries": entries,
        "source": {
            "source_id": "iers-bulletin-c-leap-second-dat",
            "source_type": "technical_documentation",
            "title": "IERS Leap_Second.dat (Bulletin C leap-second table)",
            "responsible_institution": "International Earth Rotation and Reference Systems Service (IERS)",
            "uri": "https://hpiers.obspm.fr/iers/bul/bulc/Leap_Second.dat",
            "dataset_version": f"astropy-iers-data {version('astropy-iers-data')}",
            "notes": "Read from the copy bundled in astropy-iers-data via astropy.utils.iers.LeapSeconds.from_iers_leap_seconds(); valid_until_utc is the file's stated expiry. Rebuild when IERS issues a new Bulletin C.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/time/leap-seconds.json"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
