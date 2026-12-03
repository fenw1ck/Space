// Measure the current viewer (app.js) and the engine view against independent
// JPL Horizons reference states (data/validation/horizons-reference-checks.json).
//
// Two things are measured for every body and view:
//   1. Marker position at a given time: where each viewer places the body.
//   2. Drawn path: distance from the true position to the line each viewer
//      draws for the orbit (app.js draws straight segments between samples;
//      the engine draws interpolated curves).
// The current viewer's own `sample` function is extracted from app.js and run
// unchanged, so the numbers describe the code that is live today.
//
// Usage: node tools/compare-viewer-accuracy.mjs [--json out.json]

import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { sampleView, describeView, densePath } from "../engine/layers/solar-system.js";
import { AU_M } from "../engine/units.js";

const root = new URL("../", import.meta.url);
const read = (p) => readFileSync(new URL(p, root), "utf8");
const KM = AU_M / 1000;

// ---- the live viewer's sampling code, unchanged --------------------------------
function extractFunction(source, name) {
  const start = source.indexOf(`function ${name}(`);
  if (start < 0) throw new Error(`app.js has no function ${name}`);
  let depth = 0;
  for (let i = source.indexOf("{", start); i < source.length; i += 1) {
    if (source[i] === "{") depth += 1;
    else if (source[i] === "}" && --depth === 0) return source.slice(start, i + 1);
  }
  throw new Error(`Unbalanced braces in ${name}`);
}
const appSource = read("app.js");
// eslint-disable-next-line no-new-func
const oldSample = new Function(`${extractFunction(appSource, "sample")}; return sample;`)();

// ---- geometry helpers -----------------------------------------------------------
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const norm = (a) => Math.hypot(a[0], a[1], a[2]);
function distanceToPolyline(p, flat) {
  let best = Infinity;
  for (let i = 0; i + 5 < flat.length; i += 3) {
    const a = [flat[i], flat[i + 1], flat[i + 2]];
    const b = [flat[i + 3], flat[i + 4], flat[i + 5]];
    const ab = sub(b, a);
    const len2 = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2;
    const t = len2 > 0 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1] + (p[2] - a[2]) * ab[2]) / len2)) : 0;
    best = Math.min(best, norm(sub(p, [a[0] + t * ab[0], a[1] + t * ab[1], a[2] + t * ab[2]])));
  }
  return best;
}
const stats = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  return { median: s[Math.floor(s.length / 2)], max: s[s.length - 1], n: s.length };
};

// ---- comparison ---------------------------------------------------------------------
const playback = JSON.parse(read("data/trajectory-playback.json"));
const reference = JSON.parse(read("data/validation/horizons-reference-checks.json"));

// Heliocentric reference states follow from the barycentric ones: Horizons
// returned every barycentric body at the same epochs, so body - Sun is exact.
const sunRef = reference.checks.find((c) => c.view === "ssb" && c.object_id === "sol");
const checks = [...reference.checks];
for (const c of reference.checks) {
  if (c.view !== "ssb" || c.object_id === "sol") continue;
  checks.push({
    view: "heliocentric",
    object_id: c.object_id,
    derived_from: "barycentric reference minus the Sun's barycentric reference at the same epoch",
    rows: c.rows.map((row, i) => {
      if (sunRef.rows[i][0] !== row[0]) throw new Error("Sun and body reference epochs differ");
      return [row[0], ...[1, 2, 3, 4, 5, 6].map((k) => row[k] - sunRef.rows[i][k])];
    }),
  });
}

const results = [];
for (const check of checks) {
  const view = describeView(playback, check.view);
  const body = view.bodies.find((b) => b.id === check.object_id);
  const oldPath = Float64Array.from(body.states.flatMap((r) => r.slice(1, 4)));
  const newPath = densePath(body.states, 8);
  const oldMarker = []; const newMarker = []; const oldLine = []; const newLine = []; const radius = [];
  let identical = true;
  for (const [jd, x, y, z] of check.rows) {
    const truth = [x, y, z];
    const o = oldSample(body, jd);
    const n = sampleView({ ...view, bodies: [body] }, jd).samples[0];
    if (!o || !n) throw new Error(`No sample for ${check.object_id} at ${jd}`);
    if (o.position.some((v, i) => v !== n.position[i])) identical = false;
    oldMarker.push(norm(sub(o.position, truth)) * KM);
    newMarker.push(norm(sub(n.position, truth)) * KM);
    oldLine.push(distanceToPolyline(truth, oldPath) * KM);
    newLine.push(distanceToPolyline(truth, newPath) * KM);
    radius.push(norm(truth) * KM);
  }
  results.push({
    view: check.view, object_id: check.object_id, name: body.name, sample_interval: view.sampleInterval,
    epochs: check.rows.length, typical_distance_km: stats(radius).median,
    marker_positions_identical: identical,
    old_marker_km: stats(oldMarker), new_marker_km: stats(newMarker),
    old_path_km: stats(oldLine), new_path_km: stats(newLine),
  });
}

const fmtKm = (v) => (v < 1 ? v.toFixed(3) : v < 100 ? v.toFixed(1) : Math.round(v).toLocaleString("en-US"));
const lines = [
  "| View | Body | Sampling | Marker error, both viewers (median / max km) | Old path error (median / max km) | New path error (median / max km) |",
  "|---|---|---|---|---|---|",
];
for (const r of results) {
  const marker = r.marker_positions_identical ? `${fmtKm(r.new_marker_km.median)} / ${fmtKm(r.new_marker_km.max)}` : `old ${fmtKm(r.old_marker_km.max)}, new ${fmtKm(r.new_marker_km.max)} (differ)`;
  lines.push(`| ${r.view} | ${r.name} | ${r.sample_interval} | ${marker} | ${fmtKm(r.old_path_km.median)} / ${fmtKm(r.old_path_km.max)} | ${fmtKm(r.new_path_km.median)} / ${fmtKm(r.new_path_km.max)} |`);
}
console.log(lines.join("\n"));
console.log(`\nMarker positions identical in every case: ${results.every((r) => r.marker_positions_identical)}`);

const outIndex = process.argv.indexOf("--json");
if (outIndex > 0) {
  writeFileSync(process.argv[outIndex + 1], JSON.stringify({
    generated_by: "tools/compare-viewer-accuracy.mjs",
    reference: "data/validation/horizons-reference-checks.json",
    reference_epoch_selection: reference.epoch_selection,
    results,
  }, null, 1) + "\n");
}
if (process.argv[1] === fileURLToPath(import.meta.url)) process.exitCode = 0;
