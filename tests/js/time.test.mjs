import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  createLeapSecondTable, taiMinusUtc, utcToTt, ttToUtc, utcToTdb, tdbToUtc, tdbMinusTt,
  ttToTdb, tdbToTt, tcbToTdb, tdbToTcb, julianEpochToJd, jdToJulianEpoch, utcCoverage,
  isoToUtcJd, utcJdToIso, EngineClock, TimeError,
} from "../../engine/time.js";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const table = createLeapSecondTable(read("../../data/time/leap-seconds.json"));
const fx = read("../fixtures/engine/time-scales.json");
const US = 1e-6 / 86400; // one microsecond in days
// A Julian Date held in one 64-bit number near the present resolves 2^-31 day
// (about 40 microseconds). Comparisons allow one and a half of those steps.
const JD_STEP = 2 ** -31;
const TOL = 1.5 * JD_STEP;

test("leap-second table: 10 s in 1972, 37 s since 2017", () => {
  assert.equal(taiMinusUtc(2441317.5, table), 10);
  assert.equal(taiMinusUtc(2457754.5 - 1e-6, table), 36);
  assert.equal(taiMinusUtc(2457754.5, table), 37);
  assert.throws(() => taiMinusUtc(2441317.4, table), TimeError);
  assert.equal(utcCoverage(2461377.5, table), "valid");
  assert.equal(utcCoverage(2470000.5, table), "beyond_table");
  assert.equal(utcCoverage(2440000.5, table), "before_1972_unsupported");
});

test("UTC -> TT and TDB match astropy/ERFA to JD resolution (TDB within 30 microseconds more)", () => {
  for (const c of fx.utc) {
    const jdUtc = isoToUtcJd(c.utc);
    // ERFA stretches the JD of a day that ends in a leap second over 86401 s;
    // the engine keeps 86400 s days, so only the physical TT is compared there.
    if (!c.utc.startsWith("2016-12-31")) assert.ok(Math.abs(jdUtc - c.jd_utc) < TOL, `${c.utc} JD`);
    assert.ok(Math.abs(utcToTt(jdUtc, table) - c.jd_tt) < TOL, `${c.utc} TT`);
    assert.ok(Math.abs(utcToTdb(jdUtc, table) - c.jd_tdb) < TOL + 30 * US, `${c.utc} TDB`);
  }
});

test("TT/TDB -> UTC round trips", () => {
  for (const c of fx.utc) {
    if (!c.utc.startsWith("2016-12-31")) assert.ok(Math.abs(ttToUtc(c.jd_tt, table) - c.jd_utc) < TOL, c.utc);
    assert.ok(Math.abs(tdbToUtc(utcToTdb(c.jd_utc, table), table) - c.jd_utc) < TOL, c.utc);
  }
});

test("TDB - TT series agrees with ERFA dtdb within 30 microseconds", () => {
  for (const c of fx.tdb_minus_tt) {
    const diff = Math.abs(tdbMinusTt(c.jd_tt) - c.tdb_minus_tt_s);
    assert.ok(diff < 30e-6, `JD ${c.jd_tt}: off by ${diff} s`);
    assert.ok(Math.abs(tdbToTt(ttToTdb(c.jd_tt)) - c.jd_tt) < TOL);
  }
});

test("TCB <-> TDB matches astropy to JD resolution", () => {
  for (const c of fx.tcb) {
    assert.ok(Math.abs(julianEpochToJd(c.julian_epoch) - c.jd_tcb) < 1e-9);
    assert.ok(Math.abs(tcbToTdb(c.jd_tcb) - c.jd_tdb) < TOL, `J${c.julian_epoch}`);
    assert.ok(Math.abs(tdbToTcb(c.jd_tdb) - c.jd_tcb) < TOL, `J${c.julian_epoch} inverse`);
  }
  // At Gaia DR3's J2016.0 reference epoch TCB runs about 19 s ahead of TDB.
  const diffS = (julianEpochToJd(2016) - tcbToTdb(julianEpochToJd(2016))) * 86400;
  assert.ok(diffS > 19 && diffS < 19.2, `TCB - TDB at J2016.0 = ${diffS} s`);
  assert.equal(jdToJulianEpoch(julianEpochToJd(2016)), 2016);
});

test("ISO formatting round trip", () => {
  assert.equal(utcJdToIso(isoToUtcJd("2026-12-03T05:00:00.000Z")), "2026-12-03T05:00:00.000Z");
  assert.throws(() => isoToUtcJd("2026-12-03T05:00:00"), TimeError);
});

test("engine clock never leaves its coverage", () => {
  const clock = new EngineClock({ startJdTdb: 10, endJdTdb: 20, jdTdb: 15 });
  assert.equal(clock.set(25), "clamped_to_coverage");
  assert.equal(clock.jdTdb, 20);
  clock.set(19);
  clock.rateDaysPerSecond = 1;
  assert.equal(clock.tick(5), "clamped_to_coverage");
  assert.equal(clock.jdTdb, 20);
  assert.equal(clock.rateDaysPerSecond, 0);
  assert.throws(() => new EngineClock({ startJdTdb: 2, endJdTdb: 1 }), TimeError);
});
