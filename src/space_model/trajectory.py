"""Deterministic, bounded interpolation for time-dependent trajectory display.

The source catalog remains the authority. Interpolated states are ephemeral
display samples and are never written back as observed/source measurements.
"""
from __future__ import annotations

from typing import Any

POSITION = ("position_x", "position_y", "position_z")
VELOCITY = ("velocity_x", "velocity_y", "velocity_z")


class TrajectoryError(ValueError):
    """Raised when a trajectory cannot be sampled without extrapolation."""


def _series(bundle: dict[str, Any], object_id: str, frame_id: str) -> dict[float, dict[str, float]]:
    series: dict[float, dict[str, float]] = {}
    for record in bundle.get("measurements", []):
        if (
            record.get("subject_object_id") != object_id
            or record.get("reference_frame_id") != frame_id
            or record.get("quantity") not in POSITION + VELOCITY
        ):
            continue
        try:
            epoch = float(record["epoch"])
            value = float(record["value"])
        except (KeyError, TypeError, ValueError) as exc:
            raise TrajectoryError(f"Invalid state-vector record: {record.get('measurement_id')}") from exc
        if record.get("unit") != ("AU" if record["quantity"] in POSITION else "AU/d"):
            raise TrajectoryError("Trajectory interpolation requires positions in AU and velocities in AU/d")
        series.setdefault(epoch, {})[record["quantity"]] = value
    return dict(sorted(series.items()))


def interpolate_state(
    bundle: dict[str, Any],
    object_id: str,
    reference_frame_id: str,
    jd_tdb: float,
) -> dict[str, Any]:
    """Sample a state using cubic Hermite interpolation between adjacent epochs.

    Position and velocity at both endpoints are required. Extrapolation is
    prohibited. An exact source epoch returns the stored source values.
    """
    series = _series(bundle, object_id, reference_frame_id)
    if not series:
        raise TrajectoryError(f"No state vectors for {object_id!r} in frame {reference_frame_id!r}")
    epochs = list(series)
    if jd_tdb < epochs[0] or jd_tdb > epochs[-1]:
        raise TrajectoryError(
            f"Requested TDB JD {jd_tdb} is outside available interval [{epochs[0]}, {epochs[-1]}]; "
            "extrapolation is disabled"
        )

    def complete(epoch: float) -> dict[str, float]:
        values = series[epoch]
        missing = [q for q in POSITION + VELOCITY if q not in values]
        if missing:
            raise TrajectoryError(f"Incomplete state at TDB JD {epoch}: missing {', '.join(missing)}")
        return values

    if jd_tdb in series:
        values = complete(jd_tdb)
        return {
            "object_id": object_id,
            "reference_frame_id": reference_frame_id,
            "jd_tdb": jd_tdb,
            "position_au": [values[q] for q in POSITION],
            "velocity_au_per_day": [values[q] for q in VELOCITY],
            "method": "exact_source_epoch",
            "source_epoch_jd_tdb": jd_tdb,
        }

    right_index = next(i for i, epoch in enumerate(epochs) if epoch > jd_tdb)
    t0, t1 = epochs[right_index - 1], epochs[right_index]
    left, right = complete(t0), complete(t1)
    dt = t1 - t0
    if dt <= 0:
        raise TrajectoryError("Trajectory epochs must be strictly increasing")
    u = (jd_tdb - t0) / dt
    u2, u3 = u * u, u * u * u

    h00 = 2 * u3 - 3 * u2 + 1
    h10 = u3 - 2 * u2 + u
    h01 = -2 * u3 + 3 * u2
    h11 = u3 - u2

    dh00 = (6 * u2 - 6 * u) / dt
    dh10 = 3 * u2 - 4 * u + 1
    dh01 = (-6 * u2 + 6 * u) / dt
    dh11 = 3 * u2 - 2 * u

    position = []
    velocity = []
    for p, v in zip(POSITION, VELOCITY):
        p0, p1 = left[p], right[p]
        v0, v1 = left[v], right[v]
        position.append(h00 * p0 + h10 * dt * v0 + h01 * p1 + h11 * dt * v1)
        velocity.append(dh00 * p0 + dh10 * v0 + dh01 * p1 + dh11 * v1)

    return {
        "object_id": object_id,
        "reference_frame_id": reference_frame_id,
        "jd_tdb": jd_tdb,
        "position_au": position,
        "velocity_au_per_day": velocity,
        "method": "cubic_hermite_position_velocity_interpolation",
        "bracketing_epochs_jd_tdb": [t0, t1],
        "interpolation_fraction": u,
        "warning": "Display interpolation only; not a new JPL Horizons measurement or a replacement for the source ephemeris.",
    }
