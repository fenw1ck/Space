// Unit constants used by the engine. Each value states its definition so that
// conversions can be checked against the defining standard.

/** Astronomical unit in metres. Exact by IAU 2012 Resolution B2. */
export const AU_M = 149597870700;

/** Parsec in astronomical units. Exact by IAU 2015 Resolution B2 (648000/pi au). */
export const PC_AU = 648000 / Math.PI;

/** Parsec in metres. */
export const PC_M = PC_AU * AU_M;

/** Seconds in a day (SI seconds; a day of 86400 s as used by JD time scales). */
export const DAY_S = 86400;

/** Julian year in days. Exact by definition. */
export const JULIAN_YEAR_D = 365.25;

/** Julian Date of J2000.0 (2000 January 1, 12h TT). */
export const J2000_JD = 2451545.0;

const LENGTH_IN_M = { m: 1, km: 1000, AU: AU_M, au: AU_M, pc: PC_M };

/**
 * Convert a length between named units. Throws on an unknown unit rather than
 * guessing, so that a misspelled unit cannot silently produce a wrong scale.
 */
export function convertLength(value, fromUnit, toUnit) {
  const from = LENGTH_IN_M[fromUnit];
  const to = LENGTH_IN_M[toUnit];
  if (from === undefined) throw new RangeError(`Unknown length unit: ${fromUnit}`);
  if (to === undefined) throw new RangeError(`Unknown length unit: ${toUnit}`);
  return (value * from) / to;
}
