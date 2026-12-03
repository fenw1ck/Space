import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, rmSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { viewKeys, describeView, sampleView, densePath, buildFrameRegistry, HELIO_FRAME, SSB_FRAME } from "../../engine/layers/solar-system.js";
import { scaleBar, auPerPixelPerspective } from "../../engine/scale.js";
import { validateSample } from "../../engine/layer.js";

const path = (p) => fileURLToPath(new URL(p, import.meta.url));
const read = (p) => readFileSync(path(p), "utf8");
const data = JSON.parse(read("../../data/trajectory-playback.json"));
const manifest = JSON.parse(read("../../data/manifest.json"));

// The live viewer's sample() from app.js, unchanged, for parity checks.
function extract(source, name) {
  const start = source.indexOf(`function ${name}(`);
  assert.ok(start >= 0, `app.js has no function ${name}`);
  let depth = 0;
  for (let i = source.indexOf("{", start); i < source.length; i += 1) {
    if (source[i] === "{") depth += 1;
    else if (source[i] === "}" && --depth === 0) return source.slice(start, i + 1);
  }
  throw new Error(`Unbalanced braces in ${name}`);
}
const oldSample = new Function(`${extract(read("../../app.js"), "sample")}; return sample;`)();

test("every view describes its frame, coverage and step", () => {
  const keys = viewKeys(data);
  assert.equal(keys.length, 2 + Object.keys(data.views.planet_centered).length);
  for (const key of keys) {
    const v = describeView(data, key);
    assert.ok(v.end > v.start, key);
    assert.ok(v.stepDays > 0, key);
    assert.ok(manifest.reference_frames.some((f) => f.reference_frame_id === v.frameId), `${key} frame ${v.frameId}`);
  }
});

test("samples carry object, frame, unit and method; nothing outside coverage", () => {
  const v = describeView(data, "ssb");
  const { samples, hidden } = sampleView(v, (v.start + v.end) / 2 + 0.123);
  assert.equal(samples.length, v.bodies.length);
  assert.equal(hidden.length, 0);
  samples.forEach(validateSample);
  const outside = sampleView(v, v.end + 1);
  assert.equal(outside.samples.length, 0);
  assert.ok(outside.hidden.every((h) => h.reason === "outside_coverage"));
});

test("engine marker positions equal the current viewer's at 200 random times in every view", () => {
  let n = 0;
  let seed = 7;
  const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (const key of viewKeys(data)) {
    const v = describeView(data, key);
    for (let k = 0; k < 200; k += 1) {
      const jd = v.start + (v.end - v.start) * rand();
      for (const s of sampleView(v, jd).samples) {
        const body = v.bodies.find((b) => b.id === s.objectId);
        assert.deepEqual(s.position, oldSample(body, jd).position, `${key} ${s.objectId} ${jd}`);
      }
      n += 1;
    }
  }
  assert.equal(n, 200 * viewKeys(data).length);
});

test("dense paths pass exactly through every source sample", () => {
  const rows = describeView(data, "ssb").bodies.find((b) => b.id === "mercury").states;
  const p = densePath(rows, 8);
  assert.equal(p.length, ((rows.length - 1) * 8 + 1) * 3);
  rows.forEach((r, i) => assert.deepEqual(Array.from(p.slice(i * 24, i * 24 + 3)), r.slice(1, 4)));
});

test("frame registry ties the heliocentric view to the barycentric one", () => {
  const registry = buildFrameRegistry(manifest, data);
  const ssb = describeView(data, "ssb");
  const helio = describeView(data, "heliocentric");
  const jd = ssb.start + 1234.567;
  const mars = sampleView(ssb, jd).samples.find((s) => s.objectId === "mars");
  const viaFrames = registry.transform({ ...mars, frameId: SSB_FRAME }, HELIO_FRAME);
  const direct = sampleView(helio, jd).samples.find((s) => s.objectId === "mars");
  for (let i = 0; i < 3; i += 1) assert.ok(Math.abs(viaFrames.position[i] - direct.position[i]) < 1e-12);
});

test("scale bar picks round lengths in km or AU", () => {
  const near = scaleBar(1e-5, 120); // about 1,500 km per pixel
  assert.match(near.label, /km$/);
  assert.ok(near.px <= 120 && near.px > 40);
  assert.equal(scaleBar(0.1, 120).label, "10 AU");
  assert.ok(Math.abs(auPerPixelPerspective(1, 90, 2) - 1) < 1e-12);
});

test("the stored accuracy report matches a fresh run of the comparison", () => {
  const stored = JSON.parse(read("../../data/validation/viewer-accuracy.json"));
  const tmp = path("../../.accuracy-check.tmp.json");
  try {
    execFileSync(process.execPath, [path("../../tools/compare-viewer-accuracy.mjs"), "--json", tmp], { stdio: "ignore" });
    assert.deepEqual(JSON.parse(readFileSync(tmp, "utf8")), stored);
  } finally {
    rmSync(tmp, { force: true });
  }
  assert.ok(stored.results.every((r) => r.marker_positions_identical));
});
