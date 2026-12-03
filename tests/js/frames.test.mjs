import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { FrameRegistry, FrameError, registerOriginShift } from "../../engine/frames.js";
import { sampleHermite } from "../../engine/interpolation.js";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const manifest = read("../../data/manifest.json");
const playback = read("../../data/trajectory-playback.json");
const SSB = "jpl-horizons-ssb-icrf-tdb";
const HELIO = "jpl-horizons-relative-icrf-tdb-heliocentric";
const GAIA = "gaia-dr3-icrs-j2016-tcb";

function registry() {
  const r = new FrameRegistry();
  for (const record of manifest.reference_frames) r.addFrame(record);
  return r;
}

const rows = (view, id) => playback.views[view].bodies.find((b) => b.id === id).states;

test("frame records from the manifest load, and unknown frames are refused", () => {
  const r = registry();
  assert.equal(r.getFrame(SSB).frame_kind, "barycentric");
  assert.equal(r.getFrame(GAIA).time_standard, "TCB");
  assert.throws(() => r.getFrame("no-such-frame"), FrameError);
});

test("combining frames with no registered transform is an error, never a guess", () => {
  const r = registry();
  assert.throws(() => r.resolve(SSB, GAIA), /No registered transform/);
  assert.throws(
    () => r.transform({ frameId: SSB, position: [0, 0, 0], unit: "AU", jdTdb: 2461375.5 }, GAIA),
    FrameError,
  );
});

test("transforms must state method and accuracy", () => {
  const r = registry();
  assert.throws(() => r.registerTransform({ from: SSB, to: HELIO, apply: (s) => s }), /method and accuracy/);
});

test("barycentric -> heliocentric origin shift reproduces the artifact's heliocentric states", () => {
  const r = registry();
  const sun = rows("ssb", "sol");
  registerOriginShift(r, {
    from: SSB,
    to: HELIO,
    method: "same-epoch vector subtraction of the Sun's barycentric state",
    accuracy: "exact at source epochs; display interpolation between them",
    originState: (jd) => ({ ...sampleHermite(sun, jd), unit: "AU" }),
  });
  const earthSsb = rows("ssb", "earth");
  const earthHelio = rows("heliocentric", "earth");
  for (const k of [0, 10, earthSsb.length - 1]) {
    const [jd, x, y, z, vx, vy, vz] = earthSsb[k];
    const out = r.transform({ frameId: SSB, jdTdb: jd, position: [x, y, z], velocity: [vx, vy, vz], unit: "AU" }, HELIO);
    assert.equal(out.frameId, HELIO);
    assert.equal(out.steps.length, 1);
    assert.match(out.steps[0].method, /vector subtraction/);
    const helioRow = earthHelio.find((row) => row[0] === jd);
    for (let i = 0; i < 3; i += 1) {
      assert.ok(Math.abs(out.position[i] - helioRow[1 + i]) < 1e-12, `position ${i} at ${jd}`);
      assert.ok(Math.abs(out.velocity[i] - helioRow[4 + i]) < 1e-14, `velocity ${i} at ${jd}`);
    }
    const back = r.transform(out, SSB);
    for (let i = 0; i < 3; i += 1) assert.ok(Math.abs(back.position[i] - [x, y, z][i]) < 1e-12);
    assert.equal(back.steps.length, 2);
  }
});

test("conflicting frame records are rejected", () => {
  const r = registry();
  const record = { ...manifest.reference_frames[0], name: "something else" };
  assert.throws(() => r.addFrame(record), /Conflicting/);
});
