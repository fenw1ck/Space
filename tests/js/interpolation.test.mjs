import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { sampleHermite, InterpolationError } from "../../engine/interpolation.js";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const playback = read("../../data/trajectory-playback.json");
const fixture = read("../fixtures/engine/interpolation-parity.json");

function rowsFor(view, objectId) {
  const v = view.startsWith("planet_centered.")
    ? playback.views.planet_centered[view.split(".")[1]]
    : playback.views[view];
  return v.bodies.find((b) => b.id === objectId).states;
}

test("JavaScript interpolation reproduces the Python reference", () => {
  let checked = 0;
  for (const c of fixture.cases) {
    const rows = rowsFor(c.view, c.object_id);
    for (const s of c.samples) {
      const result = sampleHermite(rows, s.jd_tdb);
      assert.equal(result.method, s.method, `${c.object_id} @ ${s.jd_tdb}`);
      for (let i = 0; i < 3; i += 1) {
        const tolP = 1e-14 * Math.max(1, Math.abs(s.position_au[i]));
        const tolV = 1e-14 * Math.max(1e-3, Math.abs(s.velocity_au_per_day[i]));
        assert.ok(Math.abs(result.position[i] - s.position_au[i]) <= tolP, `${c.object_id} position ${i}`);
        assert.ok(Math.abs(result.velocity[i] - s.velocity_au_per_day[i]) <= tolV, `${c.object_id} velocity ${i}`);
      }
      checked += 1;
    }
    for (const jd of c.outside_coverage_jd_tdb) {
      assert.throws(() => sampleHermite(rows, jd), InterpolationError, `${c.object_id} must refuse ${jd}`);
    }
  }
  assert.ok(checked >= 30);
});

test("exact source epochs return the stored values unchanged", () => {
  const rows = rowsFor("ssb", "earth");
  const r = sampleHermite(rows, rows[3][0]);
  assert.equal(r.method, "exact_source_epoch");
  assert.deepEqual(r.position, rows[3].slice(1, 4));
  assert.equal(r.warning, undefined);
});

test("interpolated values carry the display-only warning", () => {
  const rows = rowsFor("ssb", "earth");
  const r = sampleHermite(rows, (rows[0][0] + rows[1][0]) / 2);
  assert.match(r.warning, /Display interpolation only/);
  assert.deepEqual(r.bracketingEpochsJdTdb, [rows[0][0], rows[1][0]]);
});
