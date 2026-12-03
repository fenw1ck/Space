// Time scales for the engine.
//
// The engine clock runs in TDB, stored as a Julian Date in a 64-bit number.
// Near the present day a JD double resolves about 40 microseconds, which is
// ample for display. Conversions to UTC, TT, TAI and TCB are provided here,
// each with its method and accuracy stated.

import { DAY_S, J2000_JD, JULIAN_YEAR_D } from "./units.js";

export class TimeError extends Error {
  constructor(message) {
    super(message);
    this.name = "TimeError";
  }
}

/** TT - TAI, exact by definition (seconds). */
export const TT_MINUS_TAI_S = 32.184;

/** JD (UTC) of 1972 January 1, the start of the modern leap-second UTC. */
export const UTC_LEAP_SECOND_ERA_START_JD = 2441317.5;

// IAU 2006 Resolution B3 constants for TCB <-> TDB.
const L_B = 1.550519768e-8;
const T0_JD = 2443144.5003725;
const TDB0_S = -6.55e-5;

function calendarToJd(year, month, day) {
  // Gregorian calendar date at 0h to Julian Date (valid for the leap-second era).
  const a = Math.floor((14 - month) / 12);
  const y = year + 4800 - a;
  const m = month + 12 * a - 3;
  const jdn = day + Math.floor((153 * m + 2) / 5) + 365 * y + Math.floor(y / 4)
    - Math.floor(y / 100) + Math.floor(y / 400) - 32045;
  return jdn - 0.5;
}

/**
 * Prepare a leap-second table from the `data/time/leap-seconds.json` artifact.
 * Returns entries sorted by the UTC JD at which each TAI-UTC value starts.
 */
export function createLeapSecondTable(artifact) {
  if (!artifact || !Array.isArray(artifact.entries) || artifact.entries.length === 0) {
    throw new TimeError("Leap-second artifact has no entries");
  }
  const entries = artifact.entries
    .map((entry) => ({
      startJdUtc: calendarToJd(entry.year, entry.month, 1),
      taiMinusUtcS: entry.tai_minus_utc_s,
    }))
    .sort((a, b) => a.startJdUtc - b.startJdUtc);
  for (let i = 1; i < entries.length; i += 1) {
    if (!(entries[i].startJdUtc > entries[i - 1].startJdUtc)) {
      throw new TimeError("Leap-second entries must have strictly increasing start dates");
    }
  }
  if (entries[0].startJdUtc !== UTC_LEAP_SECOND_ERA_START_JD) {
    throw new TimeError("Leap-second table must start at 1972 January 1");
  }
  const [ey, em, ed] = String(artifact.valid_until_utc).split("-").map(Number);
  if (!ey || !em || !ed) throw new TimeError("Leap-second artifact needs valid_until_utc (YYYY-MM-DD)");
  return Object.freeze({ entries: Object.freeze(entries), validUntilJdUtc: calendarToJd(ey, em, ed) });
}

/**
 * Status of a UTC instant against the table: "valid", or "beyond_table" when
 * leap seconds after the table's expiry may be missing. Before 1972 UTC used
 * variable-length seconds and is not supported.
 */
export function utcCoverage(jdUtc, table) {
  if (jdUtc < UTC_LEAP_SECOND_ERA_START_JD) return "before_1972_unsupported";
  return jdUtc <= table.validUntilJdUtc ? "valid" : "beyond_table";
}

/** TAI - UTC in seconds at a UTC Julian Date. */
export function taiMinusUtc(jdUtc, table) {
  if (jdUtc < UTC_LEAP_SECOND_ERA_START_JD) {
    throw new TimeError("UTC before 1972 used variable-length seconds and is not supported");
  }
  let value = table.entries[0].taiMinusUtcS;
  for (const entry of table.entries) {
    if (jdUtc >= entry.startJdUtc) value = entry.taiMinusUtcS;
    else break;
  }
  return value;
}

/** UTC JD to TT JD. */
export function utcToTt(jdUtc, table) {
  return jdUtc + (taiMinusUtc(jdUtc, table) + TT_MINUS_TAI_S) / DAY_S;
}

/**
 * TT JD to UTC JD. The inserted leap second itself (23:59:60) has no distinct
 * UTC Julian Date and maps onto the following midnight.
 */
export function ttToUtc(jdTt, table) {
  // Start from the smallest offset so the first guess never falls before 1972
  // unless the instant really does; then iterate to the applicable offset.
  let jdUtc = jdTt - (table.entries[0].taiMinusUtcS + TT_MINUS_TAI_S) / DAY_S;
  for (let i = 0; i < 4; i += 1) {
    jdUtc = jdTt - (taiMinusUtc(jdUtc, table) + TT_MINUS_TAI_S) / DAY_S;
  }
  return jdUtc;
}

/**
 * TDB - TT in seconds, from the series in USNO Circular 179 (Kaplan 2005,
 * eq. 2.6), for a geocentric observer. Stated accuracy about 10 microseconds
 * over 1600-2200. The difference never exceeds about 1.7 ms.
 */
export function tdbMinusTt(jdTt) {
  const T = (jdTt - J2000_JD) / 36525;
  return 0.001657 * Math.sin(628.3076 * T + 6.2401)
    + 0.000022 * Math.sin(575.3385 * T + 4.2970)
    + 0.000014 * Math.sin(1256.6152 * T + 6.1969)
    + 0.000005 * Math.sin(606.9777 * T + 4.0212)
    + 0.000005 * Math.sin(52.9691 * T + 0.4444)
    + 0.000002 * Math.sin(21.3299 * T + 5.5431)
    + 0.000010 * T * Math.sin(628.3076 * T + 4.2490);
}

/** TT JD to TDB JD. */
export function ttToTdb(jdTt) {
  return jdTt + tdbMinusTt(jdTt) / DAY_S;
}

/** TDB JD to TT JD (two fixed-point iterations; error far below 1 ns). */
export function tdbToTt(jdTdb) {
  let jdTt = jdTdb;
  for (let i = 0; i < 2; i += 1) jdTt = jdTdb - tdbMinusTt(jdTt) / DAY_S;
  return jdTt;
}

/** UTC JD to TDB JD. */
export function utcToTdb(jdUtc, table) {
  return ttToTdb(utcToTt(jdUtc, table));
}

/** TDB JD to UTC JD. */
export function tdbToUtc(jdTdb, table) {
  return ttToUtc(tdbToTt(jdTdb), table);
}

/** TCB JD to TDB JD (IAU 2006 Resolution B3, exact linear relation). */
export function tcbToTdb(jdTcb) {
  return jdTcb - L_B * (jdTcb - T0_JD) + TDB0_S / DAY_S;
}

/** TDB JD to TCB JD (inverse of tcbToTdb). */
export function tdbToTcb(jdTdb) {
  return T0_JD + (jdTdb - T0_JD - TDB0_S / DAY_S) / (1 - L_B);
}

/** Julian epoch (for example 2016.0 for J2016.0) to Julian Date in the same time scale. */
export function julianEpochToJd(epochYear) {
  return J2000_JD + (epochYear - 2000) * JULIAN_YEAR_D;
}

/** Julian Date to Julian epoch year in the same time scale. */
export function jdToJulianEpoch(jd) {
  return 2000 + (jd - J2000_JD) / JULIAN_YEAR_D;
}

/** UTC JD to an ISO 8601 string (millisecond resolution), for display. */
export function utcJdToIso(jdUtc) {
  const ms = Math.round((jdUtc - 2440587.5) * DAY_S * 1000);
  return new Date(ms).toISOString();
}

/** ISO 8601 UTC string (must end in Z) to UTC JD. */
export function isoToUtcJd(iso) {
  if (!/Z$/.test(iso)) throw new TimeError("UTC strings must end in Z");
  const ms = Date.parse(iso);
  if (Number.isNaN(ms)) throw new TimeError(`Unparseable UTC string: ${iso}`);
  return ms / (DAY_S * 1000) + 2440587.5;
}

/**
 * The engine clock. Holds TDB and never moves outside the coverage it is
 * given, so playback cannot run past validated data.
 */
export class EngineClock {
  constructor({ startJdTdb, endJdTdb, jdTdb = startJdTdb }) {
    if (!(Number.isFinite(startJdTdb) && Number.isFinite(endJdTdb) && endJdTdb >= startJdTdb)) {
      throw new TimeError("Clock coverage must be a finite, ordered TDB interval");
    }
    this.startJdTdb = startJdTdb;
    this.endJdTdb = endJdTdb;
    this.rateDaysPerSecond = 0;
    this.set(jdTdb);
  }

  /** Set the time; values outside coverage are clamped and reported. */
  set(jdTdb) {
    const clamped = Math.min(this.endJdTdb, Math.max(this.startJdTdb, jdTdb));
    this.jdTdb = clamped;
    return clamped === jdTdb ? "set" : "clamped_to_coverage";
  }

  /** Advance by elapsed real seconds at the current rate; stops at either end. */
  tick(elapsedRealSeconds) {
    const status = this.set(this.jdTdb + this.rateDaysPerSecond * elapsedRealSeconds);
    if (status !== "set") this.rateDaysPerSecond = 0;
    return status;
  }
}
