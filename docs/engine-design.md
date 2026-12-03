# Engine design

Status: **approved by the owner on 2026-12-03.**
Date: 2026-12-03.
Roadmap item: 1 (engine design research).

This document recommends one design for the core engine, explains why, and lists the alternatives that were considered. Each section ends with what the engine must do, so the build task can be checked against it.

## Summary of the recommendation

| Area | Recommendation |
|---|---|
| Rendering | three.js, pinned and vendored into the repository, using `WebGLRenderer` (WebGL 2). No bundler or build step for the site. Revisit `WebGPURenderer` once it leaves experimental status. |
| Scale and precision | All positions kept in 64-bit numbers on the CPU, in a tree of reference frames. Each frame, positions are made relative to the camera before they go to the GPU (camera-relative rendering). Logarithmic depth buffer. A permanent on-screen scale panel discloses every exaggeration. |
| Time | One engine clock in TDB, stored as a Julian Date. UTC, TT and TCB are conversions with stated precision. Leap-second and Earth-rotation data ship as validated artifacts. |
| Frames | Frames come from the existing `reference_frame` records. Transforms are registered functions between frame IDs; a missing transform is an error, never a silent guess. |
| Data | The browser loads only prebuilt artifacts listed in a manifest. Each layer is a plug-in with declared coverage, frame and time standard. No scientific model is rebuilt in the browser. |
| Learning content | Topics authored as Markdown with three required tiers, validated and compiled to JSON by a Python tool in CI. A tier switch on every panel changes the text in place. Claims link to one shared source registry, which drives the References tab. |
| Check it yourself | The engine supports observers on a planet's surface, a sky view for any place and time, side-by-side "prediction versus observation" panes, user-entered numbers, and on-screen measuring tools. |
| Migration | The engine is built next to the current viewer, reaches feature parity behind a flag, then replaces it. The current viewer keeps working throughout. |

## 1. Rendering

### Options considered

**three.js with `WebGLRenderer` (recommended).** The most widely used 3D library on the web. It supplies the camera, scene graph, picking, instanced points and lines, a logarithmic depth buffer, and text and label options, all of which would otherwise be written and maintained by this project. `WebGLRenderer` runs on WebGL 2, which works on effectively every current desktop and mobile browser, including iPhones and iPads that are not on iOS 26. The current release is r186. three.js has no semantic versioning and breaking changes land between releases, so the project pins one release, vendors the file into `vendor/three/` and upgrades on purpose, with the parity tests run after each upgrade.

**three.js with `WebGPURenderer`.** The three.js manual still describes it as experimental, possibly missing features and sometimes slower than `WebGLRenderer`, and custom shaders must be rewritten in its node system (TSL). WebGPU now ships in Chrome, Edge, Firefox (Windows, Apple-silicon macOS) and Safari 26, but not yet on Linux or Firefox for Android, and not on older iOS. It falls back to WebGL 2 automatically, so it is not a dead end. Rejected for now because it adds risk without a feature this project needs yet. It becomes worth reconsidering for very large star counts (compute shaders for culling and propagation).

**Custom WebGL 2 or WebGPU renderer.** Full control and a small download. The cost is writing and maintaining camera controls, picking, line rendering, text, resource management and cross-browser fixes, all before any astronomy is shown. The precision techniques below work the same way in three.js, so a custom renderer buys nothing on accuracy. Rejected.

**CesiumJS.** Excellent for Earth: real WGS84 globe, terrain and time-dynamic data, and it already handles precision near the planet. It is built around one globe, so moving out to the Solar System, then to stars and galaxies, works against its design. It is also a large download. Rejected as the core engine. It could still be embedded later for one Earth-focused view if needed.

**Babylon.js.** Comparable to three.js in capability, with a larger runtime and a smaller pool of astronomy examples. No advantage that outweighs that. Rejected.

**Extending the current Canvas 2D viewer.** No depth buffer, no lighting, no surface or horizon views, and drawing thousands of stars per frame in 2D will not scale. It stays only until the engine replaces it.

**Desktop tools (OpenSpace, Gaia Sky, Celestia).** Not embeddable in a web page. They are used as references for technique, notably Gaia Sky's octree level-of-detail star catalogs.

### Why no build step

The site is static on GitHub Pages and today needs no bundler. three.js ships as ES modules, which load directly in the browser through an import map. Keeping no build step means anyone can read the shipped code, the deployed files are the reviewed files, and there is no toolchain to keep current. If the code grows to the point where types or bundling pay for themselves, that becomes a separate decision.

### Accessibility and mobile

A WebGL canvas is invisible to screen readers. The engine therefore keeps the authoritative state (which objects are visible, their positions, the time, the frame, the scale) in plain data, and renders it twice: once to the canvas, and once to HTML (labels, a selectable object list, a data table for the current view, and the text of the active tier). All controls are HTML elements with keyboard support. Motion respects `prefers-reduced-motion`. On mobile the device pixel ratio is capped, layers load only when opened, and touch gestures mirror mouse controls.

**Engine requirements:** pinned, vendored three.js using `WebGLRenderer`; HTML mirror of the scene for labels, lists and tables; keyboard and touch controls; reduced-motion support.

## 2. Scale and precision

### The problem in numbers

GPUs work in 32-bit floats, which hold about 7 significant digits. Near Earth, 1 AU from the Solar System barycenter, adjacent 32-bit values are about 16 km apart; near Neptune they are about 500 km apart. Positions stored that way make the Moon and spacecraft shake visibly and make surface views impossible. JavaScript numbers are 64-bit, with about 16 digits: at 1 kpc the spacing is about 4 km, and at 100 Mpc about 500,000 km, which is far below anything a galaxy-scale view needs to show.

### Design

1. **A tree of reference frames, positions in 64-bit.** Every object's position lives in its own frame (for example the Moon relative to Earth, Earth relative to the barycenter, a star relative to the barycenter in parsecs). Positions are combined along the tree on the CPU in 64-bit numbers. Each frame keeps its native unit (km, AU, pc), with the conversion constants recorded once.
2. **Camera-relative rendering.** Each frame, the engine computes every visible object's position relative to the camera, in 64-bit, and only then converts the small result to 32-bit for the GPU. The camera always sits at the origin of what the GPU sees, so precision is best exactly where the viewer is looking. This is the standard technique (sometimes called floating origin or relative-to-eye rendering) used by planetary and globe engines.
3. **Logarithmic depth buffer.** So that a nearby spacecraft and a distant planet can be in view at once without the far one flickering. three.js provides it on `WebGLRenderer`.
4. **Point sources drawn as points.** Stars and distant planets are drawn as points whose brightness follows their apparent magnitude, not as spheres scaled up to be visible. When a body is too small to see at true size, it becomes a marker, and the scale panel says so.

### Honest scale disclosure

Every view shows a scale panel that cannot be hidden and states:

- the current distance scale (a scale bar in sensible units);
- whether body sizes are true or enlarged, and by what factor;
- whether any distance, angle or time is exaggerated (for example parallax shift enlarged ×1000), and by what factor;
- the projection in use (perspective, orthographic, sky dome).

Moving between scales is a continuous camera move, not a cut. When the move crosses a unit change (AU to light-years to parsecs), the scale panel changes visibly at that moment. Every schematic or exaggerated element carries a visual style (dashed outline) that is never used for true-scale data.

**Engine requirements:** frame tree with 64-bit positions; camera-relative transform each frame; logarithmic depth; point rendering for unresolved objects; a scale panel driven by the same state as the renderer, so it cannot disagree with what is drawn.

## 3. Time and reference frames

### Time

- **One engine clock, in TDB**, stored as a Julian Date in a 64-bit number. Near the present day that has a resolution of about 40 microseconds, which is ample for display. (JPL Horizons artifacts are already in TDB.)
- **Display time** defaults to UTC, which is what learners know. UTC is computed from TDB through TT and TAI using a bundled leap-second table. The TDB to TT difference is periodic and never more than about 1.7 milliseconds; the engine applies the standard series and states its accuracy.
- **TCB** (used by Gaia DR3) differs from TDB by a known linear rate plus a constant, about 19 seconds at J2016.0. Star motion is propagated in Julian years and parsecs, where 19 seconds is immaterial, but the conversion is still applied and recorded so the code never silently mixes time scales.
- **Earth rotation** (for any view from Earth's surface) needs UT1. The engine uses the Earth Rotation Angle from UT1, with UT1−UTC taken from an IERS-derived artifact over its coverage. Outside that coverage it uses UT1 = UTC, whose error is under 0.9 seconds by definition, and says so.
- The clock is limited to the time coverage of the loaded layers. Layers with different coverage are shown with their valid ranges on the timeline, and a layer outside its coverage is hidden with a stated reason, never extrapolated.

### Frames

The model already defines `reference_frame` records with an ID, kind, origin, axes, epoch, time standard and units. The engine adds a **transform registry**: a function is registered for each supported pair of frame IDs (for example `jpl-horizons-ssb-icrf-tdb` to a planet-centred frame, or `gaia-dr3-icrs-j2016-tcb` to the barycentric frame at the current epoch). Rules:

- Every displayed position names its frame and epoch, and the UI shows them.
- If no registered transform connects two frames, the engine refuses to combine them and reports which link is missing.
- Each transform records its method and accuracy (for example "same-epoch vector subtraction, exact" or "rectilinear proper-motion propagation, no acceleration").
- Rotations needed for Earth-based views (ICRS to the true equator and equinox of date, then to the local horizon) use the IAU 2006/2000 precession-nutation model, with polar motion and the small frame-bias terms either applied or explicitly listed as omitted along with the size of the effect.

The first frames to support are those already in `data/`: the barycentric ICRF frame (TDB), the heliocentric and planet-centred derived frames, and the Gaia DR3 ICRS frame at J2016.0 (TCB). The topocentric (observer on a surface) frame is added for the check-it-yourself views.

**Engine requirements:** TDB clock with UTC display; leap-second and UT1 artifacts with validity ranges; transform registry keyed by `reference_frame_id`, refusing unknown links; frame, epoch and method visible in the UI.

## 4. Data loading

### Manifest and layers

The browser loads only prebuilt, validated artifacts, as the project rules require. A new `data/manifest.json`, generated in CI, lists each browser artifact with its path, schema version, SHA-256 hash, byte size, reference frame, time standard, time coverage and the build that produced it. The engine reads the manifest first and loads each artifact only when its layer is switched on.

A **layer** is a plug-in with a fixed interface:

- `id`, the manifest entries it needs, its frame and time coverage;
- `load()`: fetch and check the artifact against its manifest hash;
- `sample(t)`: positions (and velocities where available) at engine time `t`, each tagged with how it was obtained (exact source epoch, interpolated for display, or propagated by a stated model);
- `render(scene)` and `describe()`: draw it, and produce the HTML/text mirror;
- `evidence(objectId)`: the measurements and source IDs behind what is shown.

### Existing artifacts

- `trajectory-playback.json` (Solar System, barycentric, heliocentric and planet-centred views) and `stellar-playback.json` (ten stars with 1,024 correlated posterior samples each) are used as they are. The cubic Hermite interpolation now in `app.js` moves into the engine unchanged in behaviour: exact at source epochs, no extrapolation, results labelled display-only. Tests check the JavaScript against fixtures produced by `src/space_model/trajectory.py`, so the two implementations cannot drift apart.
- The large canonical bundles (`catalog.json`, `moon-dynamics-hourly.json`, `barycentric-cycle.json`) remain the scientific record and are not loaded by the browser directly. The browser gets compact playback artifacts built from them, as today.

### Growth

JSON is fine at current sizes. When a layer grows past a few megabytes (for example a larger Gaia selection), its build step writes a binary file of 64-bit or 32-bit arrays plus a JSON sidecar with the column definitions, units, frame and provenance. For star catalogs in the hundreds of thousands, the build step writes a spatial octree of tiles ordered so that bright and nearby stars load first, the approach used by Gaia Sky, and the engine loads tiles by how large they appear on screen. Selection cuts (for example a parallax quality threshold) are made in the build, recorded in the artifact, and shown to the learner.

### Known data gaps for planned views

- The moon series cover three to seven days. Eclipse views need Sun, Earth and Moon states around specific eclipse dates, so new Horizons artifacts are required before those views.
- Earth's shape (WGS84 ellipsoid constants), the leap-second table and UT1−UTC values need source records and artifacts before surface views ship.

**Engine requirements:** manifest with hashes and coverage; lazy layer loading; layer interface above; JavaScript interpolation tested against the Python reference; no artifact used outside its declared coverage.

## 5. Learning content

### Three tiers, switchable in place

Every topic and every object panel carries three tiers: **Overview**, **Deep dive** and **Hard science**. A three-way switch sits at the top of every panel. Switching changes the text in the same place, without leaving the page or moving the 3D view. The learner's last choice becomes their default for other panels, but each panel can be switched independently. Each tier stands on its own: an Overview reader is never told to read the Deep dive to understand it.

### Format and validation

Content is written as Markdown files in `content/`, one per topic, with a short header listing the topic ID, related object IDs, related check-it-yourself views, and its claims. Each claim has an ID, a confidence label from the scale already on the site (Known, Confident, Ruled out, Open but knowable, Unknowable in principle), and the source IDs that support it.

A Python tool (beside the existing ones in `tools/`) validates and compiles this into `data/content/*.json`, run in CI. It fails the build when:

- any tier is missing or empty;
- a claim has no confidence label, or cites a source ID that is not in the registry;
- a referenced object ID or view ID does not exist.

This keeps the browser free of a Markdown parser and follows the same build-once rule as the scientific data.

### Archived and failed ideas

An archived idea is a topic type with required fields: **what it predicted**, **which observations broke it**, **how you can check that yourself**, and its status (normally Ruled out). The tone rule from the README applies: stated fairly in its own terms, not mocked, and not presented as an equal alternative. Where an idea makes a concrete prediction the engine can draw (for example how high the Sun should appear from different places on a flat Earth, or where Mars should be on a geocentric model), it is drawn as a labelled model, side by side with the observation.

### Source registry and References tab

All source records (from data artifacts and from literature cited in content) are merged at build time into one registry, `data/sources/registry.json`, keyed by the existing `source_id` format. The References tab is generated from it: each source shows its full record and a list of every claim, measurement and view that uses it. Every claim in the text links to its entries.

**Engine requirements:** tier switch component; content loader for compiled topics; claim and source links; References tab generated from the registry; a schema for topics in `model/schema/`.

## 6. Check-it-yourself views

The aim is that a skeptical reader can test a claim with their own observations or their own numbers, not just accept a statement. The engine needs these capabilities, which are deliberately general so that many views can be built from them.

1. **Observer on a surface.** A camera at a given latitude, longitude and eye height on a planet's ellipsoid, looking along the surface. This is what the horizon views need.
2. **Sky view for a place and time.** The sky dome from any location and date, built from the star and Solar System layers through the Earth-rotation and precession transforms.
3. **Side-by-side prediction panes.** Two synchronised views of the same scene, for example "what a flat surface predicts" and "what a sphere of Earth's measured radius predicts", with the observation (a photo or measurement with full source metadata) beside them where one exists. Model panes are always labelled as models.
4. **The learner's own numbers.** Inputs such as eye height, distance, latitude or date feed the scene and the formula shown in the Deep dive tier, so the learner can enter what they saw.
5. **Measurement tools.** An on-screen angle tool for the sky, and a distance tool for the 3D scene, so values can be read off rather than taken on trust.
6. **Disclosed exaggeration.** Effects too small to see at true scale (such as parallax) can be enlarged by a stated factor, shown in the scale panel, with a toggle back to true scale.
7. **Scenario files.** A view is described in a small JSON scenario (observer, time, layers, panes, inputs, annotations, related topic). New views are mostly new scenarios, not new engine code.

Examples these support:

- **Ship over a curved horizon.** The observer stands at a chosen eye height; a ship of known height moves away. The flat-surface pane keeps the whole ship visible as it shrinks; the sphere pane hides it from the hull up. The amount hidden follows from Earth's radius and the eye height, and the view shows it with and without typical atmospheric refraction, as a range, because refraction varies with weather and is a real source of disagreement in amateur observations. Learners enter their own distance and eye height.
- **Polaris and the southern sky.** Polaris's altitude equals the observer's latitude in the north; in the south, stars circle a different pole in the opposite sense. Two observers at different latitudes at the same moment show what each sees.
- **Lunar eclipse shadow.** Earth's shadow on the Moon is always a circular arc, at every eclipse and at every time of night, which only a sphere produces. Requires the eclipse-date Horizons artifacts listed above.
- **Parallax behind a star's distance.** Two observers at Earth's positions six months apart, looking at a nearby star against distant background stars, with the shift enlarged by a stated factor and then shown at true scale. The Hard science tier shows the Gaia measurement, its uncertainty and the distance inference already used in `stellar-playback.json`.
- **Eratosthenes.** Shadow angles at two locations at the same moment, with the learner's own measurements accepted as input.

**Engine requirements:** surface observer camera; sky dome; synchronised multi-pane views; parameter inputs bound to scene and formulas; angle and distance tools; disclosed exaggeration; scenario file format and loader.

## 7. Migration from the current viewer

Today's viewer (`index.html`, `app.js`, `styles.css`) has two working parts: the Solar System viewer (three frames, parent-planet selection, timeline, play and step, magnification, object details, source summary) and the nearby-stars viewer (ten stars, epoch slider, uncertainty ellipses, method text). Neither is removed until the engine matches it.

1. **Foundation.** Vendor three.js; add `engine/` with the time module, frame registry, manifest loader and layer interface; add JavaScript tests run with Node's built-in test runner (no dependencies), including the interpolation parity tests against Python fixtures. No visible change to the site.
2. **Solar System on the engine.** Build the Solar System layer and the scale panel behind a URL flag (`?engine=1`). A parity checklist covers every current feature listed above.
3. **Stars on the engine.** Same for the ten-star layer, including the posterior-sample uncertainty display and the Gaia frame and time-scale handling.
4. **Content and tiers.** Topic schema, content compiler, tier switch, source registry and References tab, first applied to the existing Solar System and star panels.
5. **Switch over.** Make the engine the default, keep the old viewer reachable for one release, then remove it.

The first engine build task is step 1. Steps 1 and 2 are complete (2026-12-03): see [engine/README.md](../engine/README.md) and the accuracy check in [engine-accuracy.md](engine-accuracy.md).

## Risks and open points

- **three.js changes between releases.** Mitigated by pinning and vendoring, and running parity tests on every upgrade.
- **Earth-rotation accuracy for surface views.** Depends on shipping UT1 and leap-second artifacts with clear coverage. Without them, sky views carry an explicit accuracy note.
- **Content effort.** Three tiers per topic is a large writing load. The validator makes gaps visible rather than letting them ship silently.
- **Atmospheric refraction in horizon views.** It changes what people actually observe. Showing a range, not one number, is the honest treatment; it should be reviewed by someone with geodesy or atmospheric optics expertise before release (roadmap item 11).

## Decisions for the owner

1. Approve three.js with `WebGLRenderer`, pinned and vendored, with no site build step.
2. Approve the content format (Markdown with required tiers, compiled to JSON in CI).
3. Approve the migration order, with step 1 as the first engine build task.

## Sources consulted

- three.js releases (r186 current): https://github.com/mrdoob/three.js/releases
- three.js `WebGPURenderer` manual (experimental status, WebGL 2 fallback, TSL requirement): https://threejs.org/manual/en/webgpurenderer
- WebGPU browser support, web.dev, November 2025: https://web.dev/blog/webgpu-supported-major-browsers
- Gaia Sky level-of-detail star catalogs: https://gaia.ari.uni-heidelberg.de/gaiasky/docs/3.7.0/LOD-catalogs.html
- Existing project model and artifacts: `model/README.md`, `model/schema/`, `data/trajectory-playback.json`, `data/stellar-playback.json`.
