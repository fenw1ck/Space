// Scale disclosure helpers for the scale panel.

import { AU_M } from "./units.js";

const KM_PER_AU = AU_M / 1000;

/**
 * Pick a round scale-bar length. `auPerPixel` is the world size of one screen
 * pixel at the focus; `targetPx` the preferred bar width. Returns the bar's
 * length in AU, its width in pixels and a label in km or AU.
 */
export function scaleBar(auPerPixel, targetPx = 120) {
  if (!(auPerPixel > 0)) throw new RangeError("auPerPixel must be positive");
  const targetAu = auPerPixel * targetPx;
  const useKm = targetAu * KM_PER_AU < 1e7;
  const unitInAu = useKm ? 1 / KM_PER_AU : 1;
  const target = targetAu / unitInAu;
  const power = 10 ** Math.floor(Math.log10(target));
  const nice = [1, 2, 5, 10].map((m) => m * power).filter((v) => v <= target).pop() ?? power;
  const lengthAu = nice * unitInAu;
  const label = useKm ? `${nice.toLocaleString("en-US")} km` : `${nice.toLocaleString("en-US")} AU`;
  return { lengthAu, px: lengthAu / auPerPixel, label };
}

/** World size of one pixel at distance `distanceAu` for a perspective camera. */
export function auPerPixelPerspective(distanceAu, fovDeg, viewportHeightPx) {
  return (2 * distanceAu * Math.tan((fovDeg * Math.PI) / 360)) / viewportHeightPx;
}
