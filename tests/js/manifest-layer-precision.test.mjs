import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseManifest, loadArtifact, coverageAt, ManifestError } from "../../engine/manifest.js";
import { defineLayer, validateSample, LayerError } from "../../engine/layer.js";
import { toCameraRelative, float32Spacing } from "../../engine/precision.js";
import { AU_M, PC_M, convertLength } from "../../engine/units.js";

const dataDir = new URL("../../data/", import.meta.url);
const manifest = parseManifest(JSON.parse(readFileSync(new URL("manifest.json", dataDir), "utf8")));

// A fetch stand-in that serves files from data/ and can tamper with bytes.
function fileFetch(tamper = false) {
  return async (url) => {
    const bytes = readFileSync(new URL(url));
    if (tamper) bytes[bytes.length - 2] ^= 1;
    return { ok: true, status: 200, arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) };
  };
}

test("every manifest artifact loads and passes its SHA-256 check", async () => {
  for (const entry of manifest.artifacts) {
    const { data } = await loadArtifact(manifest, entry.id, { baseUrl: dataDir.href, fetchImpl: fileFetch() });
    assert.ok(data, entry.id);
  }
});

test("a modified artifact is rejected", async () => {
  await assert.rejects(
    loadArtifact(manifest, "trajectory-playback", { baseUrl: dataDir.href, fetchImpl: fileFetch(true) }),
    /SHA-256/,
  );
  await assert.rejects(loadArtifact(manifest, "missing", { baseUrl: dataDir.href, fetchImpl: fileFetch() }), ManifestError);
});

test("coverage is reported, not extended", () => {
  const traj = manifest.byId.get("trajectory-playback");
  assert.equal(coverageAt(traj, traj.coverage.start_jd_tdb), "covered");
  assert.equal(coverageAt(traj, traj.coverage.end_jd_tdb + 1), "outside_coverage");
  assert.equal(coverageAt(manifest.byId.get("utc-leap-seconds"), 0), "not_time_bound");
  assert.equal(manifest.byId.get("stellar-playback").coverage.time_standard, "TCB");
});

test("malformed manifests are refused", () => {
  assert.throws(() => parseManifest({ schema_version: "9", artifacts: [] }), ManifestError);
  assert.throws(() => parseManifest({ schema_version: "1.0.0", artifacts: [{ id: "x" }] }), /missing path/);
});

test("layers must declare artifacts and the required functions", () => {
  const ok = defineLayer({
    id: "solar-system", artifacts: ["trajectory-playback"],
    load() {}, sample() {}, describe() {}, evidence() {},
  });
  assert.ok(Object.isFrozen(ok));
  assert.throws(() => defineLayer({ id: "x", artifacts: [], load() {}, sample() {}, describe() {}, evidence() {} }), LayerError);
  assert.throws(() => defineLayer({ id: "x", artifacts: ["a"], load() {}, sample() {}, describe() {} }), /evidence/);
});

test("samples must name object, frame, unit and method", () => {
  const good = { objectId: "earth", frameId: "jpl-horizons-ssb-icrf-tdb", unit: "AU", method: "exact_source_epoch", jdTdb: 1, position: [1, 2, 3] };
  assert.equal(validateSample(good), good);
  assert.throws(() => validateSample({ ...good, frameId: "" }), /frameId/);
  assert.throws(() => validateSample({ ...good, method: "guessed" }), /Unknown sample method/);
  assert.throws(() => validateSample({ ...good, position: [1, NaN, 3] }), /finite/);
});

test("32-bit floats lose Earth's position by kilometres; camera-relative rendering does not", () => {
  // At 1 AU from the barycenter adjacent 32-bit values are 16,384 m apart.
  assert.equal(float32Spacing(AU_M), 16384);
  // A point 1 m from a camera that sits 1 AU from the origin:
  const camera = [AU_M, 0, 0];
  const naive = Math.fround(AU_M + 1) - Math.fround(AU_M);
  assert.notEqual(naive, 1);
  const rel = toCameraRelative(new Float64Array([AU_M + 1, 0.25, -0.5]), camera);
  assert.deepEqual(Array.from(rel), [1, 0.25, -0.5]);
  // 64-bit numbers keep about 4 km resolution even 1 kpc away.
  assert.ok(1000 * PC_M + 4096 !== 1000 * PC_M);
  assert.equal(convertLength(1, "pc", "AU"), 648000 / Math.PI);
  assert.throws(() => convertLength(1, "furlong", "m"), RangeError);
});
