"""Validate the official HGCA EDR3 FITS file for the 61 Cygni components.

The FITS file is downloaded by the dedicated GitHub Actions workflow and is
kept as a workflow artifact rather than committed as a large binary.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
FITS_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "HGCA_vEDR3.fits"
OUTPUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data/61-cygni-hgca-fits-validation.json"

EXPECTED = {
    104214: "1872046609345556480",
    104217: "1872046574983497216",
}


def json_value(value):
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace").strip()
    if isinstance(value, (list, tuple)):
        return [json_value(x) for x in value]
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and (value != value or abs(value) == float("inf")):
        return str(value)
    return value


def main() -> None:
    if not FITS_PATH.is_file():
        raise FileNotFoundError(FITS_PATH)
    digest = hashlib.sha256(FITS_PATH.read_bytes()).hexdigest()

    with fits.open(FITS_PATH, memmap=False) as hdus:
        hdu_report = []
        for index, hdu in enumerate(hdus):
            names = list(hdu.columns.names) if getattr(hdu, "columns", None) else []
            hdu_report.append({
                "index": index,
                "name": hdu.name,
                "type": type(hdu).__name__,
                "data_shape": list(hdu.data.shape) if hdu.data is not None and hasattr(hdu.data, "shape") else None,
                "columns": names,
                "header": {
                    key: json_value(hdu.header[key])
                    for key in ("EXTNAME", "XTENSION", "NAXIS", "NAXIS1", "NAXIS2", "TFIELDS")
                    if key in hdu.header
                },
            })

        if len(hdus) < 2 or hdus[1].data is None:
            raise ValueError("Official HGCA FITS has no binary table in HDU 1")
        table = hdus[1].data
        names = list(table.names or [])
        lower = {name.lower(): name for name in names}

        def find(*aliases):
            for alias in aliases:
                if alias.lower() in lower:
                    return lower[alias.lower()]
            return None

        hip_col = find("hip_id", "hip", "hipparcos_id")
        gaia_col = find("gaia_source_id", "gaia_id", "gaia", "source_id")
        if hip_col is None or gaia_col is None:
            raise ValueError(
                "HGCA FITS lacks the required HIP/Gaia identity columns; "
                f"available columns={names}"
            )

        selected = {}
        for hip, expected_gaia in EXPECTED.items():
            rows = table[table[hip_col] == hip]
            if len(rows) != 1:
                raise ValueError(f"Expected exactly one HIP {hip} row; found {len(rows)}")
            row = rows[0]
            actual_gaia = str(json_value(row[gaia_col])).strip()
            if actual_gaia != expected_gaia:
                raise ValueError(
                    f"HIP {hip} maps to Gaia {actual_gaia}, expected {expected_gaia}"
                )
            selected[str(hip)] = {
                "gaia_source_id": actual_gaia,
                "values": {name: json_value(row[name]) for name in names},
            }

        covariance_columns = [
            name for name in names
            if any(token in name.lower() for token in ("cov", "corr", "rho", "pmra_pmdec"))
        ]
        cross_source_covariance_fields = [
            name for name in names
            if any(token in name.lower() for token in ("cross_source", "between_source", "ab_cov"))
        ]
        error_columns = [name for name in names if "error" in name.lower() or name.lower().startswith("e_")]
        report = {
            "schema_version": "1.0.0",
            "artifact": "61-cygni-official-hgca-edr3-fits-validation",
            "source_url": "https://cdsarc.cds.unistra.fr/ftp/J/ApJS/254/42/HGCA_vEDR3.fits",
            "retrieved_from": "https://github.com/t-brandt/orvara/blob/764dae85c90c030431ebf5c722ce32e3729b28ba/HGCA_vEDR3.fits",
            "retrieval_note": "CDS hostname resolution failed in the GitHub runner; retrieved the HGCA_vEDR3.fits distribution copy from the pinned orvara repository commit. The SHA-256 below identifies the exact bytes inspected.",
            "retrieved_utc": datetime.now(timezone.utc).isoformat(),
            "file": FITS_PATH.name,
            "file_size_bytes": FITS_PATH.stat().st_size,
            "sha256": digest,
            "hdus": hdu_report,
            "table_hdu": 1,
            "row_count": len(table),
            "identity_columns": {"hip": hip_col, "gaia_source_id": gaia_col},
            "validated_61_cyg_rows": selected,
            "all_table_columns": names,
            "covariance_or_correlation_columns": covariance_columns,
            "uncertainty_columns": error_columns,
            "covariance_assessment": {
                "within_source_ra_dec_correlation_columns_present": bool(covariance_columns),
                "within_source_ra_dec_correlation_columns": covariance_columns,
                "cross_source_covariance_fields_present": bool(cross_source_covariance_fields),
                "cross_source_covariance_fields": cross_source_covariance_fields,
                "orbit_gaia_cross_covariance_available": False,
                "interpretation": (
                    "The three pmra_pmdec_* fields are within-source RA/Dec proper-motion "
                    "correlation coefficients for Gaia, Hipparcos-Gaia, and Hipparcos. "
                    "They are not cross-source A/B covariance or orbit/Gaia posterior covariance. "
                    "Do not infer those missing terms from marginal errors."
                ),
            },
            "orvara_compatibility_fields_present": {
                key: key in lower for key in (
                    "hip_id", "parallax_gaia", "parallax_gaia_error",
                    "pmra_hip", "pmdec_hip", "pmra_hg", "pmdec_hg",
                    "pmra_gaia", "pmdec_gaia", "epoch_ra_hip",
                    "epoch_dec_hip", "epoch_ra_gaia", "epoch_dec_gaia",
                )
            },
        }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "file": report["file"],
        "sha256": digest,
        "row_count": report["row_count"],
        "hdu_count": len(report["hdus"]),
        "covariance_columns": covariance_columns,
        "validated_identities": {
            hip: row["gaia_source_id"] for hip, row in selected.items()
        },
        "report": str(OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
