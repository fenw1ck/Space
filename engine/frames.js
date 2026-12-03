// Reference-frame registry and transforms.
//
// Frames are the `reference_frame` records of the project data model, keyed by
// `reference_frame_id`. A transform is registered for each supported pair of
// frames, with its method and accuracy. Combining frames that no registered
// chain connects is an error: the engine never guesses a conversion.

import { convertLength } from "./units.js";

export class FrameError extends Error {
  constructor(message) {
    super(message);
    this.name = "FrameError";
  }
}

const REQUIRED_FRAME_FIELDS = ["reference_frame_id", "name", "frame_kind"];

function edgeKey(from, to) {
  return `${from}\u0000${to}`;
}

export class FrameRegistry {
  constructor() {
    this.frames = new Map();
    this.edges = new Map();
    this.adjacency = new Map();
  }

  /** Add a reference_frame record. Re-adding an identical record is a no-op. */
  addFrame(record) {
    for (const field of REQUIRED_FRAME_FIELDS) {
      if (typeof record?.[field] !== "string" || record[field] === "") {
        throw new FrameError(`Frame record is missing ${field}`);
      }
    }
    const id = record.reference_frame_id;
    const existing = this.frames.get(id);
    if (existing && JSON.stringify(existing) !== JSON.stringify(record)) {
      throw new FrameError(`Conflicting records for frame ${id}`);
    }
    this.frames.set(id, Object.freeze(structuredClone(record)));
    if (!this.adjacency.has(id)) this.adjacency.set(id, new Set());
    return this;
  }

  getFrame(id) {
    const frame = this.frames.get(id);
    if (!frame) throw new FrameError(`Unknown reference frame: ${id}`);
    return frame;
  }

  /**
   * Register a one-way transform. `apply(state, context)` returns the state in
   * the target frame. `method` and `accuracy` are carried into every result.
   */
  registerTransform({ from, to, method, accuracy, apply }) {
    this.getFrame(from);
    this.getFrame(to);
    if (typeof apply !== "function") throw new FrameError("Transform needs an apply function");
    if (!method || !accuracy) throw new FrameError(`Transform ${from} -> ${to} must state method and accuracy`);
    const key = edgeKey(from, to);
    if (this.edges.has(key)) throw new FrameError(`Transform ${from} -> ${to} is already registered`);
    this.edges.set(key, Object.freeze({ from, to, method, accuracy, apply }));
    this.adjacency.get(from).add(to);
    return this;
  }

  /** Shortest registered chain of transforms from one frame to another. */
  resolve(from, to) {
    this.getFrame(from);
    this.getFrame(to);
    if (from === to) return [];
    const previous = new Map([[from, null]]);
    const queue = [from];
    while (queue.length) {
      const current = queue.shift();
      for (const next of this.adjacency.get(current)) {
        if (previous.has(next)) continue;
        previous.set(next, current);
        if (next === to) {
          const path = [];
          for (let node = to; previous.get(node) !== null; node = previous.get(node)) {
            path.unshift(this.edges.get(edgeKey(previous.get(node), node)));
          }
          return path;
        }
        queue.push(next);
      }
    }
    throw new FrameError(`No registered transform from ${from} to ${to}`);
  }

  /**
   * Express a state in another frame. The state must name its frame. The
   * result lists every step taken, so the UI can show how a value was obtained.
   */
  transform(state, to, context = {}) {
    if (!state?.frameId) throw new FrameError("State has no frameId");
    let current = { ...state, steps: [...(state.steps || [])] };
    for (const edge of this.resolve(state.frameId, to)) {
      const next = edge.apply(current, context);
      current = {
        ...next,
        frameId: edge.to,
        steps: [...current.steps, { from: edge.from, to: edge.to, method: edge.method, accuracy: edge.accuracy }],
      };
    }
    return current;
  }
}

function add3(a, b, sign) {
  return [a[0] + sign * b[0], a[1] + sign * b[1], a[2] + sign * b[2]];
}

/**
 * Register a pair of transforms between two frames with parallel axes whose
 * origins differ by a time-dependent offset, e.g. barycentric to heliocentric
 * (r_helio = r_ssb - r_sun(t)). `originState(jdTdb)` returns the target
 * frame's origin expressed in the source frame: { position, velocity, unit }.
 */
export function registerOriginShift(registry, { from, to, originState, method, accuracy }) {
  const shift = (sign) => (state) => {
    if (!Number.isFinite(state.jdTdb)) throw new FrameError("Origin shift needs the state's jdTdb");
    const origin = originState(state.jdTdb);
    const scale = convertLength(1, origin.unit, state.unit);
    const offset = origin.position.map((v) => v * scale);
    const result = { ...state, position: add3(state.position, offset, sign) };
    if (state.velocity) {
      if (!origin.velocity) throw new FrameError("Origin state has no velocity to shift a velocity");
      result.velocity = add3(state.velocity, origin.velocity.map((v) => v * scale), sign);
    }
    return result;
  };
  registry.registerTransform({ from, to, method, accuracy, apply: shift(-1) });
  registry.registerTransform({ from: to, to: from, method, accuracy, apply: shift(+1) });
  return registry;
}
