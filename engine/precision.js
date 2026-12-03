// Camera-relative rendering support.
//
// Positions are held in 64-bit numbers on the CPU. Before drawing, each
// position is made relative to the camera in 64-bit, and only the small
// result is converted to 32-bit for the GPU. Precision is then best where
// the viewer is looking.

/**
 * Convert packed 64-bit positions [x0,y0,z0,x1,...] to camera-relative 32-bit
 * positions. `out` may be passed to avoid allocation each frame.
 */
export function toCameraRelative(positions, camera, out = new Float32Array(positions.length)) {
  if (positions.length % 3 !== 0) throw new RangeError("Positions must be packed xyz triples");
  if (out.length < positions.length) throw new RangeError("Output buffer is too small");
  const [cx, cy, cz] = camera;
  for (let i = 0; i < positions.length; i += 3) {
    out[i] = positions[i] - cx;
    out[i + 1] = positions[i + 1] - cy;
    out[i + 2] = positions[i + 2] - cz;
  }
  return out;
}

/**
 * Gap between adjacent 32-bit floats near |value|: the smallest change a GPU
 * can represent at that magnitude. Used by tests and by the scale panel.
 */
export function float32Spacing(value) {
  const magnitude = Math.abs(value);
  if (magnitude === 0) return 2 ** -149;
  const e = Math.floor(Math.log2(Math.fround(magnitude)));
  return 2 ** (Math.max(e, -126) - 23);
}
