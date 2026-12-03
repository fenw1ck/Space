// Display interpolation of state vectors.
//
// Behaviour matches src/space_model/trajectory.py exactly (tested against
// fixtures it produces): source states are returned unchanged at sampled
// epochs, cubic Hermite interpolation from positions and velocities is used
// between them, and extrapolation is refused.

export class InterpolationError extends Error {
  constructor(message) {
    super(message);
    this.name = "InterpolationError";
  }
}

export const DISPLAY_ONLY_WARNING =
  "Display interpolation only; not a new JPL Horizons measurement or a replacement for the source ephemeris.";

/**
 * Sample rows of [jd_tdb, x, y, z, vx, vy, vz] (strictly increasing jd) at jdTdb.
 * Returns { position, velocity, method, ... } or throws InterpolationError.
 */
export function sampleHermite(rows, jdTdb) {
  if (!Array.isArray(rows) || rows.length === 0) throw new InterpolationError("No state rows");
  const first = rows[0][0];
  const last = rows[rows.length - 1][0];
  if (!(jdTdb >= first && jdTdb <= last)) {
    throw new InterpolationError(
      `Requested TDB JD ${jdTdb} is outside available interval [${first}, ${last}]; extrapolation is disabled`,
    );
  }
  // Binary search for the first row with epoch >= jdTdb.
  let lo = 0;
  let hi = rows.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (rows[mid][0] < jdTdb) lo = mid + 1;
    else hi = mid;
  }
  const right = rows[lo];
  if (right[0] === jdTdb) {
    return {
      jdTdb,
      position: right.slice(1, 4),
      velocity: right.slice(4, 7),
      method: "exact_source_epoch",
      sourceEpochJdTdb: jdTdb,
    };
  }
  const left = rows[lo - 1];
  const t0 = left[0];
  const t1 = right[0];
  const dt = t1 - t0;
  if (!(dt > 0)) throw new InterpolationError("Trajectory epochs must be strictly increasing");
  const u = (jdTdb - t0) / dt;
  const u2 = u * u;
  const u3 = u * u * u;
  const h00 = 2 * u3 - 3 * u2 + 1;
  const h10 = u3 - 2 * u2 + u;
  const h01 = -2 * u3 + 3 * u2;
  const h11 = u3 - u2;
  const dh00 = (6 * u2 - 6 * u) / dt;
  const dh10 = 3 * u2 - 4 * u + 1;
  const dh01 = (-6 * u2 + 6 * u) / dt;
  const dh11 = 3 * u2 - 2 * u;
  const position = [];
  const velocity = [];
  for (let i = 0; i < 3; i += 1) {
    const p0 = left[1 + i];
    const p1 = right[1 + i];
    const v0 = left[4 + i];
    const v1 = right[4 + i];
    position.push(h00 * p0 + h10 * dt * v0 + h01 * p1 + h11 * dt * v1);
    velocity.push(dh00 * p0 + dh10 * v0 + dh01 * p1 + dh11 * v1);
  }
  return {
    jdTdb,
    position,
    velocity,
    method: "cubic_hermite_position_velocity_interpolation",
    bracketingEpochsJdTdb: [t0, t1],
    interpolationFraction: u,
    warning: DISPLAY_ONLY_WARNING,
  };
}
