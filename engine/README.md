# Engine

The browser engine described in [docs/engine-design.md](../docs/engine-design.md). Plain ES modules, no build step. Steps 1 (foundation) and 2 (the Solar System, at `engine.html`) are built. The current viewer (`index.html`, `app.js`) is unchanged and remains the default; `?engine=1` on the main page opens the engine view.

| Module | Purpose |
|---|---|
| `units.js` | Defined constants (au, parsec, Julian year, J2000) and checked length conversion. |
| `time.js` | Time scales: UTC (with the leap-second artifact), TAI, TT, TDB, TCB, Julian epochs, and the `EngineClock`, which keeps TDB and never leaves the coverage it is given. |
| `frames.js` | `FrameRegistry` built from `reference_frame` records. Transforms are registered with a method and accuracy; combining frames with no registered chain throws. `registerOriginShift` covers frames with parallel axes and a moving origin (barycentric to heliocentric, planet-centred). |
| `interpolation.js` | Cubic Hermite display interpolation, identical in behaviour to `src/space_model/trajectory.py`; refuses extrapolation. |
| `precision.js` | Camera-relative conversion from 64-bit positions to 32-bit GPU positions, and `float32Spacing` for the scale panel. |
| `manifest.js` | Loads `data/manifest.json` and artifacts, checking each artifact's byte size and SHA-256 before use. |
| `layer.js` | The layer plug-in interface and the check that every sampled position names its object, frame, unit and method. |
| `scale.js` | Scale-bar lengths and world size per pixel, for the scale panel. |
| `layers/solar-system.js` | Solar System layer: views, sampling with coverage, interpolated paths, and the frame registry with the barycentric to heliocentric shift. |
| `app/solar-app.js`, `app/engine.css` | The Solar System page (`engine.html`): three.js rendering relative to the camera focus, scale panel, UTC/TDB time controls, object details with measured accuracy, and a table of positions. |
| `index.js` | Re-exports the foundation modules. |

## Accuracy

- A Julian Date in one 64-bit number resolves 2^-31 day (about 40 microseconds) near the present. Tests compare against astropy/ERFA to that resolution.
- TDB − TT uses the USNO Circular 179 series (about 10 microseconds over 1600–2200); tests require agreement with ERFA within 30 microseconds.
- UTC is supported from 1972 onward. After the leap-second table's `valid_until_utc` the engine reports `beyond_table`, because later leap seconds may be missing.
- On a day that ends in a leap second, the engine keeps 86,400-second days; the leap second itself has no distinct UTC Julian Date.

## Generated files

- `data/manifest.json`: `python tools/build-browser-manifest.py` (standard library only). Artifact-building workflows refresh it, and CI fails if it is stale.
- `data/time/leap-seconds.json`: `python tools/build-leap-seconds.py`, from the IERS file bundled in `astropy-iers-data`. Rebuild when IERS issues a new Bulletin C.
- `tests/fixtures/engine/`: `python tools/build-engine-fixtures.py`. Interpolation fixtures come from the Python reference implementation; time fixtures come from astropy.
- `data/validation/horizons-reference-checks.json`: `python tools/fetch-horizons-reference-checks.py`, run by the `horizons-reference-checks` workflow (needs access to JPL).
- `data/validation/viewer-accuracy.json`: `node tools/compare-viewer-accuracy.mjs --json data/validation/viewer-accuracy.json`; then rebuild the manifest. A Node test fails if it is stale.

## Tests

```bash
node --test tests/js/*.test.mjs
pytest tests/test_engine_artifacts.py
```
