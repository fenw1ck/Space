#!/usr/bin/env python3
"""Reconcile Pulkovo 61 Cygni nightly astrometry and annual aggregates.

This is a source audit only. It does not modify the published 2025 astrometry,
the optimizer inputs, or the published orbit.
"""
from __future__ import annotations

import hashlib
import json
import math
import tarfile
import urllib.request
from pathlib import Path

import numpy as np

SOURCE_BASE = "https://izmccd.puldb.ru/vds4/"
SOURCE_FILES = {
    "table1": "table1.dat",
    "table2": "table2.dat",
    "readme": "ReadMe",
}
MACHINE_TABLE = Path("data/61-cygni-relative-astrometry.json")
WDS_ID = "21069+3845"
COMPONENTS = "AB"
ADS_ID = "14636"


def fetch(url: str, destination: Path) -> tuple[int, str]:
    request = urllib.request.Request(
        url, headers={"User-Agent": "fenw1ck-Space-61-Cygni-source-audit/1.0"}
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    count = 0
    with urllib.request.urlopen(request, timeout=120) as response:
        with destination.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
                count += len(chunk)
    return count, digest.hexdigest()


def parse_position_table(path: Path) -> list[dict]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split()
        if len(fields) < 11 or fields[0] != WDS_ID or fields[1] != COMPONENTS:
            continue
        if fields[2] != ADS_ID:
            continue
        try:
            rows.append({
                "source_line": line_number,
                "wds": fields[0],
                "components": fields[1],
                "ads": fields[2],
                "epoch": 2000.0 + float(fields[3]),
                "n": int(fields[4]),
                "theta_deg": float(fields[5]),
                "rho_arcsec": float(fields[6]),
                "sigma_theta_deg": float(fields[7]),
                "sigma_rho_arcsec": float(fields[8]),
                "sigma1_tangential": float(fields[9]),
                "sigma1_radial": float(fields[10]),
            })
        except ValueError:
            continue
    return rows


def weighted_mean(values: np.ndarray, sigmas: np.ndarray) -> tuple[float, float, np.ndarray]:
    weights = 1.0 / np.square(sigmas)
    mean = float(np.sum(weights * values) / np.sum(weights))
    standard_error = float(math.sqrt(1.0 / np.sum(weights)))
    return mean, standard_error, weights


def angular_difference(a: float, b: float) -> float:
    return (a - b + 180.0) % 360.0 - 180.0


def match_to_machine_row(source_row: dict, machine_rows: list[dict], used: set[int]) -> dict | None:
    candidates = [
        row for row in machine_rows
        if round(float(row["epoch_decimal_year"]), 3) == round(source_row["epoch"], 3)
        and int(row["source_row_index"]) not in used
    ]
    if not candidates:
        return None
    expected_theta = (source_row["theta_deg"] + 180.0) % 360.0

    def score(row: dict) -> float:
        dtheta = abs(angular_difference(
            float(row["position_angle_deg_east_of_north"]), expected_theta
        ))
        drho = abs(float(row["separation_arcsec"]) - source_row["rho_arcsec"])
        e_theta = max(float(row["position_angle_error_deg"]), 1e-8)
        e_rho = max(float(row["separation_error_arcsec"]), 1e-8)
        sigma_penalty = abs(math.log(e_theta / max(source_row["sigma_theta_deg"], 1e-8)))
        sigma_penalty += abs(math.log(e_rho / max(source_row["sigma_rho_arcsec"], 1e-8)))
        return dtheta / 0.05 + drho / 0.02 + 0.1 * sigma_penalty

    return min(candidates, key=score)


def residual_correlation(rows: list[dict]) -> list[dict]:
    epoch = np.array([row["epoch"] for row in rows], dtype=float)
    x = epoch - np.mean(epoch)
    rho = np.array([row["rho_arcsec"] for row in rows], dtype=float)
    theta = np.array([row["theta_deg"] for row in rows], dtype=float)
    sigma_rho = np.array([row["sigma_rho_arcsec"] for row in rows], dtype=float)
    sigma_theta = np.array([row["sigma_theta_deg"] for row in rows], dtype=float)
    results = []

    for degree in (1, 2, 3):
        for weighted in (False, True):
            weights_rho = 1.0 / sigma_rho if weighted else None
            weights_theta = 1.0 / sigma_theta if weighted else None
            coef_rho = np.polyfit(x, rho, degree, w=weights_rho)
            coef_theta = np.polyfit(x, theta, degree, w=weights_theta)
            residual_rho = rho - np.polyval(coef_rho, x)
            residual_theta = theta - np.polyval(coef_theta, x)
            standardized_rho = residual_rho / sigma_rho
            standardized_theta = residual_theta / sigma_theta
            results.append({
                "degree": degree,
                "fit": "inverse_variance" if weighted else "unweighted",
                "raw_residual_correlation": float(np.corrcoef(residual_rho, residual_theta)[0, 1]),
                "standardized_residual_correlation": float(
                    np.corrcoef(standardized_rho, standardized_theta)[0, 1]
                ),
                "standardized_rho_rms": float(np.sqrt(np.mean(standardized_rho**2))),
                "standardized_theta_rms": float(np.sqrt(np.mean(standardized_theta**2))),
            })
    return results


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("build/61-cygni-pulkovo-source-audit"))
    args = parser.parse_args()
    output = args.output
    source_dir = output / "source"

    source_manifest = {}
    for key, filename in SOURCE_FILES.items():
        url = SOURCE_BASE + filename
        destination = source_dir / filename
        size, digest = fetch(url, destination)
        source_manifest[key] = {
            "url": url,
            "local_path": str(destination),
            "bytes": size,
            "sha256": digest,
        }

    nightly = parse_position_table(source_dir / SOURCE_FILES["table1"])
    annual = parse_position_table(source_dir / SOURCE_FILES["table2"])
    machine = json.loads(MACHINE_TABLE.read_text(encoding="utf-8"))["rows"]

    used_indices: set[int] = set()
    nightly_matches = []
    unmatched_nightly = []
    for source_row in nightly:
        match = match_to_machine_row(source_row, machine, used_indices)
        if match is None:
            unmatched_nightly.append(source_row)
            continue
        index = int(match["source_row_index"])
        used_indices.add(index)
        nightly_matches.append({
            "source_line": source_row["source_line"],
            "epoch": source_row["epoch"],
            "source_row_index": index,
            "machine_epoch": match["epoch_decimal_year"],
            "machine_rho_arcsec": match["separation_arcsec"],
            "machine_theta_deg": match["position_angle_deg_east_of_north"],
            "machine_sigma_rho_arcsec": match["separation_error_arcsec"],
            "machine_sigma_theta_deg": match["position_angle_error_deg"],
        })

    annual_matches = []
    unmatched_annual = []
    for source_row in annual:
        match = match_to_machine_row(source_row, machine, used_indices)
        if match is None:
            unmatched_annual.append(source_row)
            continue
        index = int(match["source_row_index"])
        used_indices.add(index)
        annual_matches.append({
            "source_line": source_row["source_line"],
            "epoch": source_row["epoch"],
            "n_nights": source_row["n"],
            "source_row_index": index,
            "machine_epoch": match["epoch_decimal_year"],
            "machine_rho_arcsec": match["separation_arcsec"],
            "machine_theta_deg": match["position_angle_deg_east_of_north"],
            "machine_sigma_rho_arcsec": match["separation_error_arcsec"],
            "machine_sigma_theta_deg": match["position_angle_error_deg"],
        })

    retained_source_lines = {item["source_line"] for item in nightly_matches}
    retained_nightly = [
        row for row in nightly if row["source_line"] in retained_source_lines
    ]
    annual_reconstructions = []
    retained_annual_reconstructions = []
    for mean_row in annual:
        year = int(mean_row["epoch"])
        group = [row for row in nightly if int(row["epoch"]) == year]
        retained_group = [
            row for row in retained_nightly if int(row["epoch"]) == year
        ]
        if not group:
            annual_reconstructions.append({"year": year, "error": "no nightly rows"})
            continue
        rho_mean, rho_se, rho_weights = weighted_mean(
            np.array([row["rho_arcsec"] for row in group]),
            np.array([row["sigma_rho_arcsec"] for row in group]),
        )
        theta_mean, theta_se, theta_weights = weighted_mean(
            np.array([row["theta_deg"] for row in group]),
            np.array([row["sigma_theta_deg"] for row in group]),
        )
        annual_reconstructions.append({
            "year": year,
            "night_count_in_table1": len(group),
            "n_reported_in_table2": mean_row["n"],
            "nights_count_match": len(group) == mean_row["n"],
            "weighted_rho_arcsec": rho_mean,
            "reported_rho_arcsec": mean_row["rho_arcsec"],
            "rho_difference_arcsec": rho_mean - mean_row["rho_arcsec"],
            "weighted_theta_deg": theta_mean,
            "reported_theta_deg": mean_row["theta_deg"],
            "theta_difference_deg": theta_mean - mean_row["theta_deg"],
            "computed_rho_standard_error_arcsec": rho_se,
            "reported_rho_standard_error_arcsec": mean_row["sigma_rho_arcsec"],
            "computed_theta_standard_error_deg": theta_se,
            "reported_theta_standard_error_deg": mean_row["sigma_theta_deg"],
            "rho_weight_sum": float(np.sum(rho_weights)),
            "theta_weight_sum": float(np.sum(theta_weights)),
            "nightly_rho_mean_covariance_if_inverse_variance": rho_se**2,
            "nightly_theta_mean_covariance_if_inverse_variance": theta_se**2,
        })
        if retained_group:
            retained_rho_mean, retained_rho_se, _ = weighted_mean(
                np.array([row["rho_arcsec"] for row in retained_group]),
                np.array([row["sigma_rho_arcsec"] for row in retained_group]),
            )
            retained_theta_mean, retained_theta_se, _ = weighted_mean(
                np.array([row["theta_deg"] for row in retained_group]),
                np.array([row["sigma_theta_deg"] for row in retained_group]),
            )
            retained_annual_reconstructions.append({
                "year": year,
                "retained_nightly_count": len(retained_group),
                "all_source_nightly_count": len(group),
                "retained_weighted_rho_arcsec": retained_rho_mean,
                "published_annual_rho_arcsec": mean_row["rho_arcsec"],
                "retained_rho_difference_arcsec": retained_rho_mean - mean_row["rho_arcsec"],
                "retained_weighted_theta_deg": retained_theta_mean,
                "published_annual_theta_deg": mean_row["theta_deg"],
                "retained_theta_difference_deg": retained_theta_mean - mean_row["theta_deg"],
                "retained_rho_standard_error_arcsec": retained_rho_se,
                "retained_theta_standard_error_deg": retained_theta_se,
            })

    mean_nightly_rho_error = float(np.mean([
        row["sigma_rho_arcsec"] for row in nightly
    ]))
    mean_nightly_theta_error = float(np.mean([
        row["sigma_theta_deg"] for row in nightly
    ]))
    mean_annual_rho_error = float(np.mean([
        row["sigma_rho_arcsec"] for row in annual
    ]))
    mean_annual_theta_error = float(np.mean([
        row["sigma_theta_deg"] for row in annual
    ]))
    weight_equivalent = {
        "rho_six_annual_means_in_nightly_observation_equivalents": (
            len(annual) * (mean_nightly_rho_error / mean_annual_rho_error) ** 2
        ),
        "theta_six_annual_means_in_nightly_observation_equivalents": (
            len(annual) * (mean_nightly_theta_error / mean_annual_theta_error) ** 2
        ),
    }

    report = {
        "source": {
            "observatory": "Pulkovo Observatory",
            "pair": "61 Cygni AB",
            "wds": WDS_ID,
            "ads": ADS_ID,
            "paper": "Izmailov et al. 2020, Astronomische Nachrichten 341, 762",
            "epoch_convention": "T is given as 2000 + decimal year",
            "table2_N_semantics": "number of observation nights in the paper; the online ReadMe byte description says CCD frames, a metadata inconsistency",
            "annual_aggregation_method": "annual positions use weights based on errors derived during nightly CCD-image processing; exact numerical weight formula is tested below, not assumed",
            "doi": "10.1002/asna.202013815",
            "files": source_manifest,
        },
        "source_row_counts": {
            "nightly_table1_rows": len(nightly),
            "annual_table2_rows": len(annual),
            "annual_observation_nights_total": sum(row["n"] for row in annual),
        },
        "machine_table_reconciliation": {
            "nightly_rows_matched": len(nightly_matches),
            "nightly_rows_unmatched": unmatched_nightly,
            "annual_mean_rows_matched": len(annual_matches),
            "annual_mean_rows_unmatched": unmatched_annual,
            "nightly_matches": nightly_matches,
            "annual_mean_matches": annual_matches,
        },
        "annual_mean_reconstruction_from_all_131_nightly_rows": annual_reconstructions,
        "annual_mean_reconstruction_from_2025_retained_130_rows": retained_annual_reconstructions,
        "annual_mean_weight_equivalents": weight_equivalent,
        "nightly_rho_pa_residual_correlation_all_131": residual_correlation(nightly),
        "nightly_rho_pa_residual_correlation_retained_130": residual_correlation(retained_nightly),
        "retained_nightly_row_count": len(retained_nightly),
        "omitted_nightly_rows": unmatched_nightly,
        "epoch_precision": {
            "source_T_convention": "T is 2000 + decimal year",
            "published_decimal_year_digits": 3,
            "rounding_half_width_years": 0.0005,
            "rounding_half_width_days": 0.0005 * 365.25,
            "uniform_rounding_standard_uncertainty_years": 0.0005 / math.sqrt(3.0),
            "uniform_rounding_standard_uncertainty_days": 0.0005 / math.sqrt(3.0) * 365.25,
            "interpretation": "quantization only; not a formal physical timing uncertainty",
        },
        "interpretation": {
            "annual_means_are_aggregates": (
                "Table 2 reports annual-average positions formed from the nightly positions in Table 1."
            ),
            "independent_likelihood_warning": (
                "Do not treat the nightly positions and their annual means as independent observations."
            ),
            "safe_sensitivity_case": (
                "Retain the nightly series and omit the six derived annual means; do not modify the published orbit."
            ),
            "joint_covariance": (
                "If both are retained, use the reconstructed per-coordinate aggregation covariance; "
                "rho/theta cross-covariance still requires a separate estimate."
            ),
        },
    }

    output.mkdir(parents=True, exist_ok=True)
    report_path = output / "61-cygni-pulkovo-source-dependence.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    checksum_files = [
        *[source_dir / filename for filename in SOURCE_FILES.values()],
        MACHINE_TABLE,
        report_path,
    ]
    (output / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path}\\n"
        for path in checksum_files
    ))
    archive_path = output.parent / "61-cygni-pulkovo-source-audit.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(output, arcname=output.name)

    summary = {
        "nightly_table1_rows": len(nightly),
        "annual_table2_rows": len(annual),
        "annual_observation_nights_total": sum(row["n"] for row in annual),
        "nightly_rows_matched_to_2025_table": len(nightly_matches),
        "nightly_rows_unmatched": [row["epoch"] for row in unmatched_nightly],
        "annual_means_matched_to_2025_table": len(annual_matches),
        "annual_means_unmatched": [row["epoch"] for row in unmatched_annual],
        "annual_mean_reconstruction": annual_reconstructions,
        "weight_equivalents": weight_equivalent,
        "rho_pa_residual_correlation_all_131": report["nightly_rho_pa_residual_correlation_all_131"],
        "rho_pa_residual_correlation_retained_130": report["nightly_rho_pa_residual_correlation_retained_130"],
        "retained_annual_mean_reconstruction": retained_annual_reconstructions,
        "report": str(report_path),
        "archive": str(archive_path),
    }
    print(json.dumps(summary, indent=2))

    if len(nightly) != 131 or len(annual) != 6:
        raise SystemExit("Unexpected Pulkovo source row counts; inspect the archived source tables.")
    if len(nightly_matches) != 130 or len(annual_matches) != 6:
        raise SystemExit("The source-to-2025 row reconciliation did not match 130 nightly and 6 annual rows.")
    if len(unmatched_nightly) != 1 or len(unmatched_annual) != 0:
        raise SystemExit("Unexpected unmatched source rows; do not accept the dependence mapping.")


if __name__ == "__main__":
    main()
