// Solar System layer: JPL Horizons state vectors from trajectory-playback.json.
//
// Each view (barycentric, heliocentric, planet-centred) is sampled in its own
// frame from the artifact's rows, which were derived at exact shared epochs in
// the build. Between rows the engine uses display interpolation; outside a
// view's coverage nothing is returned.

import { defineLayer } from "../layer.js";
import { sampleHermite, InterpolationError } from "../interpolation.js";
import { FrameRegistry, registerOriginShift } from "../frames.js";

export const SSB_FRAME = "jpl-horizons-ssb-icrf-tdb";
export const HELIO_FRAME = "jpl-horizons-relative-icrf-tdb-heliocentric";
export const planetFrame = (parent) => `jpl-horizons-relative-icrf-tdb-${parent}`;

/** View keys in the order the UI offers them. */
export function viewKeys(data) {
  return ["ssb", "heliocentric", ...Object.keys(data.views.planet_centered).map((p) => `planet_centered.${p}`)];
}

/** Normalise one artifact view into { key, title, frameId, originId, bodies, start, end, stepDays }. */
export function describeView(data, key) {
  let raw;
  let frameId;
  let originId;
  let title;
  if (key.startsWith("planet_centered.")) {
    const parent = key.split(".")[1];
    raw = data.views.planet_centered[parent];
    if (!raw) throw new RangeError(`Unknown view ${key}`);
    frameId = planetFrame(parent);
    originId = parent;
    title = `${raw.parent_name} system`;
  } else {
    raw = data.views[key];
    if (!raw) throw new RangeError(`Unknown view ${key}`);
    frameId = raw.reference_frame_id;
    originId = raw.origin_id;
    title = raw.title;
  }
  const bodies = raw.bodies.filter((b) => b.states?.length);
  const start = Math.max(...bodies.map((b) => b.states[0][0]));
  const end = Math.min(...bodies.map((b) => b.states[b.states.length - 1][0]));
  let stepDays = Infinity;
  for (const b of bodies) {
    for (let i = 1; i < b.states.length; i += 1) stepDays = Math.min(stepDays, b.states[i][0] - b.states[i - 1][0]);
  }
  return { key, title, frameId, originId, bodies, start, end, stepDays, sampleInterval: raw.sample_interval ?? bodies[0]?.sample_interval };
}

/**
 * Sample every body of a view at jdTdb. Bodies outside their coverage are
 * returned in `hidden` with the reason, never extrapolated.
 */
export function sampleView(view, jdTdb) {
  const samples = [];
  const hidden = [];
  for (const body of view.bodies) {
    try {
      const s = sampleHermite(body.states, jdTdb);
      samples.push({
        objectId: body.id,
        name: body.name,
        objectType: body.object_type,
        frameId: view.frameId,
        unit: "AU",
        jdTdb,
        position: s.position,
        velocity: s.velocity,
        method: s.method,
        bracketingEpochsJdTdb: s.bracketingEpochsJdTdb,
        warning: s.warning,
        sourceIds: body.source_ids || [],
      });
    } catch (error) {
      if (!(error instanceof InterpolationError)) throw error;
      hidden.push({ objectId: body.id, reason: "outside_coverage" });
    }
  }
  return { samples, hidden };
}

/**
 * A path for drawing: the body's source rows plus `perInterval - 1`
 * interpolated points between each pair, so curves are not drawn as straight
 * chords between widely spaced samples. Returns a Float64Array of xyz in AU.
 */
export function densePath(rows, perInterval = 8) {
  const out = new Float64Array(((rows.length - 1) * perInterval + 1) * 3);
  let k = 0;
  for (let i = 0; i < rows.length - 1; i += 1) {
    for (let j = 0; j < perInterval; j += 1) {
      const jd = rows[i][0] + ((rows[i + 1][0] - rows[i][0]) * j) / perInterval;
      const p = j === 0 ? rows[i].slice(1, 4) : sampleHermite(rows, jd).position;
      out[k++] = p[0]; out[k++] = p[1]; out[k++] = p[2];
    }
  }
  const last = rows[rows.length - 1];
  out[k++] = last[1]; out[k++] = last[2]; out[k++] = last[3];
  return out;
}

/** Frame registry for this layer: manifest frame records plus the SSB <-> heliocentric shift. */
export function buildFrameRegistry(manifest, data) {
  const registry = new FrameRegistry();
  for (const record of manifest.reference_frames) registry.addFrame(record);
  const sun = data.views.ssb.bodies.find((b) => b.id === "sol");
  registerOriginShift(registry, {
    from: SSB_FRAME,
    to: HELIO_FRAME,
    method: "same-epoch vector subtraction of the Sun's barycentric state",
    accuracy: "exact at source epochs; display interpolation between them",
    originState: (jd) => ({ ...sampleHermite(sun.states, jd), unit: "AU" }),
  });
  return registry;
}

/** The layer object, for the engine's layer list. */
export function createSolarSystemLayer() {
  let data = null;
  return defineLayer({
    id: "solar-system",
    artifacts: ["trajectory-playback"],
    async load(loadArtifact) {
      data = (await loadArtifact("trajectory-playback")).data;
      return data;
    },
    sample(viewKey, jdTdb) {
      return sampleView(describeView(data, viewKey), jdTdb);
    },
    describe(viewKey) {
      const v = describeView(data, viewKey);
      return `${v.title}: ${v.bodies.length} bodies in frame ${v.frameId}, sampled every ${v.sampleInterval}.`;
    },
    evidence(objectId) {
      const ids = new Set();
      for (const key of viewKeys(data)) {
        for (const b of describeView(data, key).bodies) if (b.id === objectId) (b.source_ids || []).forEach((id) => ids.add(id));
      }
      return data.sources.filter((s) => ids.has(s.source_id));
    },
  });
}
