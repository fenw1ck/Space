// Layer interface.
//
// A layer is a plug-in that turns one or more manifest artifacts into
// positions at an engine time, draws them, describes them in text, and
// reports the evidence behind them. Every sampled position names its frame,
// unit, and how it was obtained.

export class LayerError extends Error {
  constructor(message) {
    super(message);
    this.name = "LayerError";
  }
}

const REQUIRED_FUNCTIONS = ["load", "sample", "describe", "evidence"];

/** Methods a sampled position may report. */
export const SAMPLE_METHODS = Object.freeze([
  "exact_source_epoch",
  "cubic_hermite_position_velocity_interpolation",
  "propagated_by_stated_model",
]);

/** Validate and freeze a layer definition. `render` is optional until the renderer exists. */
export function defineLayer(spec) {
  if (typeof spec?.id !== "string" || !/^[a-z][a-z0-9._:-]*$/.test(spec.id)) {
    throw new LayerError("Layer id must be a lowercase identifier");
  }
  if (!Array.isArray(spec.artifacts) || spec.artifacts.length === 0) {
    throw new LayerError(`Layer ${spec.id} must list the manifest artifacts it uses`);
  }
  for (const name of REQUIRED_FUNCTIONS) {
    if (typeof spec[name] !== "function") throw new LayerError(`Layer ${spec.id} is missing ${name}()`);
  }
  if (spec.render !== undefined && typeof spec.render !== "function") {
    throw new LayerError(`Layer ${spec.id} render must be a function`);
  }
  return Object.freeze({ ...spec });
}

/**
 * Check one result of layer.sample(). Each entry must name its object, frame,
 * unit and method, so nothing reaches the screen without that context.
 */
export function validateSample(sample) {
  for (const field of ["objectId", "frameId", "unit", "method"]) {
    if (typeof sample?.[field] !== "string" || sample[field] === "") {
      throw new LayerError(`Sample is missing ${field}`);
    }
  }
  if (!SAMPLE_METHODS.includes(sample.method)) throw new LayerError(`Unknown sample method ${sample.method}`);
  if (!Number.isFinite(sample.jdTdb)) throw new LayerError("Sample is missing jdTdb");
  if (!Array.isArray(sample.position) || sample.position.length !== 3 || !sample.position.every(Number.isFinite)) {
    throw new LayerError(`Sample for ${sample.objectId} has no finite xyz position`);
  }
  return sample;
}
