// Solar System view on the engine (migration step 2).
//
// Data: data/trajectory-playback.json through the manifest (hash-checked).
// Positions stay in 64-bit numbers; each frame they are made relative to the
// camera's focus point before being handed to the GPU as 32-bit values.

import * as THREE from "three";
import {
  loadManifest, loadArtifact, createLeapSecondTable, tdbToUtc, utcToTdb, utcJdToIso, isoToUtcJd,
  utcCoverage, EngineClock, AU_M, toCameraRelative,
} from "../index.js";
import { viewKeys, describeView, sampleView, densePath, buildFrameRegistry } from "../layers/solar-system.js";
import { scaleBar, auPerPixelPerspective } from "../scale.js";

const $ = (id) => document.getElementById(id);
const KM_PER_AU = AU_M / 1000;
// Mean obliquity of the ecliptic at J2000.0 (IAU 2006), used only to orient the camera.
const OBLIQUITY = (84381.406 / 3600) * (Math.PI / 180);
const ECLIPTIC_NORTH = new THREE.Vector3(0, -Math.sin(OBLIQUITY), Math.cos(OBLIQUITY));
const COLORS = { sun: 0xffd27a, planet: 0xa8c6e7, natural_satellite: 0xb5a8db, dwarf_planet: 0xd2b3e8, other: 0x9aadc3 };
const MARKER_PX = { sun: 9, planet: 7, dwarf_planet: 6, natural_satellite: 5, other: 6 };

const state = {
  manifest: null, data: null, accuracy: null, leap: null, registry: null, view: null, viewKey: "ssb", parent: "earth",
  clock: null, playing: false, lastFrame: 0, selected: "sol", focus: "origin",
  azimuth: -Math.PI / 2, elevation: 0.55, logZoom: 0, baseDistance: 1, ortho: false,
  samples: [], paths: new Map(), dirty: true,
};

const renderer = new THREE.WebGLRenderer({ canvas: $("scene"), antialias: true, logarithmicDepthBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
const scene = new THREE.Scene();
const perspective = new THREE.PerspectiveCamera(45, 1, 1e-9, 1e4);
const orthographic = new THREE.OrthographicCamera(-1, 1, 1, -1, -1e4, 1e4);
let markerObjects = new Map();
// Round marker sprite (points are square by default).
const DOT = (() => {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  g.beginPath(); g.arc(32, 32, 30, 0, Math.PI * 2); g.fillStyle = "#fff"; g.fill();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();
let pathObjects = new Map();

function fmt(value, digits = 7) {
  if (!Number.isFinite(value)) return "—";
  const a = Math.abs(value);
  return a !== 0 && (a < 1e-4 || a >= 1e5) ? value.toExponential(digits - 1) : value.toFixed(digits);
}

function utcString(jdTdb) {
  const jdUtc = tdbToUtc(jdTdb, state.leap);
  const status = utcCoverage(jdUtc, state.leap);
  const iso = utcJdToIso(jdUtc).replace("T", " ").slice(0, 19) + " UTC";
  return status === "valid" ? iso : `${iso} (leap-second table ends ${state.leap.validUntil}; later leap seconds may be missing)`;
}

function categoryOf(body) {
  if (body.id === "sol") return "sun";
  return body.object_type in COLORS ? body.object_type : "other";
}

// ----- view setup -------------------------------------------------------

function setView(key) {
  stop();
  state.viewKey = key;
  state.view = describeView(state.data, key);
  const v = state.view;
  const t = state.clock ? state.clock.jdTdb : v.start;
  state.clock = new EngineClock({ startJdTdb: v.start, endJdTdb: v.end, jdTdb: Math.min(v.end, Math.max(v.start, t)) });
  if (!v.bodies.some((b) => b.id === state.selected)) state.selected = v.originId === "sol" ? "earth" : v.originId;
  if (!v.bodies.some((b) => b.id === state.selected)) state.selected = v.bodies[0].id;
  state.focus = "origin";

  // Fit the whole view: largest distance of any sample from the frame origin.
  let max = 0;
  for (const b of v.bodies) for (const r of b.states) max = Math.max(max, Math.hypot(r[1], r[2], r[3]));
  state.baseDistance = Math.max(max, 1e-6) * 2.2;
  state.logZoom = 0;

  // Paths: source rows plus interpolated points between them.
  state.paths.clear();
  for (const b of v.bodies) if (b.states.length > 1) state.paths.set(b.id, densePath(b.states, 8));
  rebuildSceneObjects();

  const frame = state.registry.getFrame(v.frameId);
  $("view-title").textContent = v.title;
  $("frame-label").textContent = `${frame.name} · sampled every ${v.sampleInterval}`;
  for (const btn of document.querySelectorAll("[data-view]")) {
    const active = btn.dataset.view === (key.startsWith("planet_centered.") ? "planet" : key);
    btn.setAttribute("aria-pressed", String(active));
  }
  $("parent").hidden = !key.startsWith("planet_centered.");
  $("range-start").textContent = utcString(v.start);
  $("range-end").textContent = utcString(v.end);
  $("coverage-note").textContent = `Data coverage of this view`;
  $("utc").min = utcJdToIso(tdbToUtc(v.start, state.leap)).slice(0, 16);
  $("utc").max = utcJdToIso(tdbToUtc(v.end, state.leap)).slice(0, 16);
  const focus = $("focus");
  focus.innerHTML = "";
  const originName = v.originId === "solar-system-barycenter" ? "Solar System barycentre" : (v.bodies.find((b) => b.id === v.originId)?.name ?? v.originId);
  focus.append(new Option(`Frame origin (${originName})`, "origin"));
  for (const b of v.bodies) focus.append(new Option(b.name, b.id));
  focus.value = "origin";
  $("zoom").value = "0";
  renderBodyList();
  state.dirty = true;
}

function rebuildSceneObjects() {
  scene.clear();
  markerObjects = new Map();
  pathObjects = new Map();
  for (const body of state.view.bodies) {
    const cat = categoryOf(body);
    const path = state.paths.get(body.id);
    if (path) {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(path.length), 3));
      const line = new THREE.Line(geometry, new THREE.LineBasicMaterial({ color: COLORS[cat], transparent: true, opacity: 0.35 }));
      line.frustumCulled = false;
      scene.add(line);
      pathObjects.set(body.id, line);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(3), 3));
    const points = new THREE.Points(geometry, new THREE.PointsMaterial({ color: COLORS[cat], size: MARKER_PX[cat], sizeAttenuation: false, map: DOT, alphaTest: 0.5, transparent: true }));
    points.frustumCulled = false;
    scene.add(points);
    markerObjects.set(body.id, points);
  }
}

// ----- per-frame update ---------------------------------------------------

function focusPosition() {
  if (state.focus === "origin") return [0, 0, 0];
  const s = state.samples.find((x) => x.objectId === state.focus);
  return s ? s.position : [0, 0, 0];
}

function cameraDistance() {
  return state.baseDistance * Math.exp(-state.logZoom);
}

function render() {
  const box = $("canvas-box");
  const w = box.clientWidth;
  const h = box.clientHeight;
  if (renderer.domElement.width !== Math.round(w * renderer.getPixelRatio()) || renderer.domElement.height !== Math.round(h * renderer.getPixelRatio())) {
    renderer.setSize(w, h, false);
  }
  const { samples, hidden } = sampleView(state.view, state.clock.jdTdb);
  state.samples = samples;
  const focus = focusPosition();

  // Positions relative to the focus, computed in 64-bit, then stored as 32-bit.
  for (const s of samples) {
    const obj = markerObjects.get(s.objectId);
    toCameraRelative(s.position, focus, obj.geometry.attributes.position.array);
    obj.geometry.attributes.position.needsUpdate = true;
    obj.visible = true;
  }
  for (const hiddenBody of hidden) markerObjects.get(hiddenBody.objectId).visible = false;
  for (const [id, line] of pathObjects) {
    toCameraRelative(state.paths.get(id), focus, line.geometry.attributes.position.array);
    line.geometry.attributes.position.needsUpdate = true;
  }

  // Camera on a sphere around the focus, with the ecliptic plane level.
  const d = cameraDistance();
  const east = new THREE.Vector3(1, 0, 0);
  const north90 = new THREE.Vector3().crossVectors(ECLIPTIC_NORTH, east).normalize();
  const dir = new THREE.Vector3()
    .addScaledVector(east, Math.cos(state.elevation) * Math.cos(state.azimuth))
    .addScaledVector(north90, Math.cos(state.elevation) * Math.sin(state.azimuth))
    .addScaledVector(ECLIPTIC_NORTH, Math.sin(state.elevation));
  const camera = state.ortho ? orthographic : perspective;
  camera.up.copy(ECLIPTIC_NORTH);
  camera.position.copy(dir.multiplyScalar(d));
  camera.lookAt(0, 0, 0);
  if (state.ortho) {
    const halfH = d * Math.tan((perspective.fov * Math.PI) / 360);
    orthographic.left = (-halfH * w) / h; orthographic.right = (halfH * w) / h;
    orthographic.top = halfH; orthographic.bottom = -halfH;
    orthographic.near = -d * 1e3; orthographic.far = d * 1e3;
  } else {
    perspective.aspect = w / h;
    perspective.near = d * 1e-6;
    perspective.far = d * 1e3;
  }
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
  renderer.render(scene, camera);

  updateLabels(camera, w, h, focus);
  updateScalePanel(d, h);
  updateTimeUI();
  renderDetails();
  renderTable();
  $("zoom-value").textContent = `${Math.exp(state.logZoom).toPrecision(3)}×`;
}

function updateLabels(camera, w, h, focus) {
  const layer = $("labels");
  const existing = new Map([...layer.children].map((el) => [el.dataset.id, el]));
  const v = new THREE.Vector3();
  for (const s of state.samples) {
    let el = existing.get(s.objectId);
    if (!el) {
      el = document.createElement("button");
      el.type = "button";
      el.dataset.id = s.objectId;
      el.textContent = s.name;
      el.tabIndex = -1;
      el.addEventListener("click", () => select(s.objectId));
      layer.append(el);
    }
    existing.delete(s.objectId);
    v.set(s.position[0] - focus[0], s.position[1] - focus[1], s.position[2] - focus[2]).project(camera);
    const onScreen = v.z < 1 && Math.abs(v.x) <= 1.05 && Math.abs(v.y) <= 1.05;
    el.hidden = !onScreen;
    el.style.left = `${((v.x + 1) / 2) * w}px`;
    el.style.top = `${((1 - v.y) / 2) * h}px`;
    el.classList.toggle("selected", s.objectId === state.selected);
  }
  for (const el of existing.values()) el.remove();
}

function updateScalePanel(distance, heightPx) {
  const auPerPx = auPerPixelPerspective(distance, perspective.fov, heightPx);
  const bar = scaleBar(auPerPx, 110);
  $("scale-rule").style.width = `${bar.px.toFixed(1)}px`;
  $("scale-label").textContent = state.ortho ? bar.label : `${bar.label} at the focus`;
  $("scale-markers").textContent = "Bodies are fixed-size markers, not to scale: at this zoom one pixel spans " +
    (auPerPx * KM_PER_AU >= 1e4 ? `${fmt(auPerPx, 3)} AU` : `${(auPerPx * KM_PER_AU).toPrecision(3)} km`) + ".";
  $("scale-projection").textContent = state.ortho
    ? "Orthographic projection: equal lengths look equal at every depth."
    : "Perspective projection: nearer objects look larger and farther apart.";
  $("scale-orientation").textContent = "Camera kept level with the ecliptic (J2000 obliquity); coordinates are ICRF. Distances are not stretched.";
}

function updateTimeUI() {
  const v = state.view;
  const jd = state.clock.jdTdb;
  const utcIso = utcJdToIso(tdbToUtc(jd, state.leap));
  if (document.activeElement !== $("utc")) $("utc").value = utcIso.slice(0, 16);
  $("tdb-readout").textContent = `${utcIso.slice(11, 19)} UTC · JD ${jd.toFixed(5)} TDB`;
  if (document.activeElement !== $("timeline")) $("timeline").value = String(v.end === v.start ? 0 : Math.round((10000 * (jd - v.start)) / (v.end - v.start)));
  $("play").textContent = state.playing ? "Pause" : "Play";
}

function renderBodyList() {
  const list = $("body-list");
  list.innerHTML = "";
  for (const b of state.view.bodies) {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = b.name;
    btn.setAttribute("aria-pressed", String(b.id === state.selected));
    btn.addEventListener("click", () => select(b.id));
    li.append(btn);
    list.append(li);
  }
}

function select(id) {
  state.selected = id;
  for (const btn of $("body-list").querySelectorAll("button")) btn.setAttribute("aria-pressed", String(btn.textContent === state.view.bodies.find((b) => b.id === id)?.name));
  state.dirty = true;
}

let lastDetailsKey = "";
function renderDetails() {
  const s = state.samples.find((x) => x.objectId === state.selected);
  const key = `${state.selected}|${state.clock.jdTdb}|${state.viewKey}`;
  if (key === lastDetailsKey) return;
  lastDetailsKey = key;
  const box = $("details");
  box.innerHTML = "";
  if (!s) {
    box.textContent = "This body has no data at the current time.";
    return;
  }
  const frame = state.registry.getFrame(s.frameId);
  const h = document.createElement("h3");
  h.textContent = s.name;
  const r = Math.hypot(...s.position);
  const speed = Math.hypot(...s.velocity);
  const isOrigin = r === 0;
  const rows = [
    ["Type", s.objectType.replaceAll("_", " ")],
    ["Frame", frame.name],
    ["Time", `${utcString(s.jdTdb)}`],
    ["", `JD ${s.jdTdb.toFixed(6)} TDB`],
    ["x, y, z", s.position.map((p) => fmt(p)).join(", ") + " AU"],
    ["Distance", isOrigin ? "Origin of this frame" : `${fmt(r)} AU (${Math.round(r * KM_PER_AU).toLocaleString("en-US")} km)`],
    ["Speed", isOrigin ? "—" : `${fmt(speed)} AU/day (${(speed * KM_PER_AU / 86400).toFixed(3)} km/s)`],
  ];
  const dl = document.createElement("dl");
  for (const [k, val] of rows) {
    const dt = document.createElement("dt"); dt.textContent = k;
    const dd = document.createElement("dd"); dd.textContent = val;
    dl.append(dt, dd);
  }
  const method = document.createElement("p");
  method.className = "note";
  method.textContent = s.method === "exact_source_epoch"
    ? "Exact JPL Horizons state at a source epoch."
    : `Interpolated between source epochs JD ${s.bracketingEpochsJdTdb[0]} and ${s.bracketingEpochsJdTdb[1]} (cubic Hermite from positions and velocities). This is a display value, not a new measurement.`;
  const accuracy = document.createElement("p");
  accuracy.className = "note";
  const check = state.accuracy?.results.find((r) => r.view === state.viewKey && r.object_id === s.objectId);
  const km = (v) => (v < 1 ? v.toFixed(2) : Math.round(v).toLocaleString("en-US"));
  accuracy.textContent = check
    ? `Accuracy check: at ${check.epochs} times between samples, independent JPL Horizons positions were within ${km(check.new_marker_km.max)} km of this marker (median ${km(check.new_marker_km.median)} km). The drawn path passed within ${km(check.new_path_km.max)} km of them.`
    : (s.objectId === state.view.originId ? "" : "No independent accuracy check covers this body in this view.");
  const sources = document.createElement("p");
  sources.className = "note";
  const records = state.data.sources.filter((src) => s.sourceIds.includes(src.source_id));
  if (records.length) {
    sources.append("Sources: ");
    records.forEach((src, i) => {
      if (i) sources.append(" · ");
      const a = document.createElement("a");
      a.href = src.uri; a.target = "_blank"; a.rel = "noreferrer";
      a.textContent = `${src.title.replace("NASA/JPL Horizons state vectors: ", "Horizons: ")} (retrieved ${src.accessed_at.slice(0, 10)})`;
      sources.append(a);
    });
  } else {
    sources.textContent = "No source record is linked to this series.";
  }
  box.append(h, dl, method, accuracy, sources);
}

let lastTableKey = "";
function renderTable() {
  const key = `${state.clock.jdTdb}|${state.viewKey}`;
  if (key === lastTableKey) return;
  lastTableKey = key;
  const body = $("table").querySelector("tbody");
  body.innerHTML = "";
  for (const s of state.samples) {
    const tr = document.createElement("tr");
    for (const v of [s.name, fmt(s.position[0], 6), fmt(s.position[1], 6), fmt(s.position[2], 6), s.method === "exact_source_epoch" ? "source" : "interpolated"]) {
      const td = document.createElement("td"); td.textContent = v; tr.append(td);
    }
    body.append(tr);
  }
}

// ----- time and controls ----------------------------------------------------

function stop() {
  state.playing = false;
  if (state.clock) state.clock.rateDaysPerSecond = 0;
  state.dirty = true;
}

function play() {
  if (state.clock.jdTdb >= state.view.end) state.clock.set(state.view.start);
  state.playing = true;
  state.clock.rateDaysPerSecond = state.view.stepDays * Number($("speed").value);
  state.lastFrame = 0;
}

function loop(timestamp) {
  if (state.playing) {
    const elapsed = state.lastFrame ? Math.min(0.25, (timestamp - state.lastFrame) / 1000) : 0;
    state.lastFrame = timestamp;
    state.clock.rateDaysPerSecond = state.view.stepDays * Number($("speed").value);
    if (state.clock.tick(elapsed) !== "set") state.playing = false;
    state.dirty = true;
  }
  if (state.dirty) {
    state.dirty = false;
    render();
  }
  requestAnimationFrame(loop);
}

function setTime(jdTdb) {
  stop();
  state.clock.set(jdTdb);
  state.dirty = true;
}

function bindControls() {
  for (const btn of document.querySelectorAll("[data-view]")) {
    btn.addEventListener("click", () => {
      const v = btn.dataset.view;
      setView(v === "planet" ? `planet_centered.${$("parent").value}` : v);
    });
  }
  $("parent").addEventListener("change", () => setView(`planet_centered.${$("parent").value}`));
  $("focus").addEventListener("change", () => { state.focus = $("focus").value; state.dirty = true; });
  $("zoom").addEventListener("input", () => { state.logZoom = Number($("zoom").value); state.dirty = true; });
  $("ortho").addEventListener("change", () => { state.ortho = $("ortho").checked; state.dirty = true; });
  $("play").addEventListener("click", () => (state.playing ? stop() : play()));
  $("back").addEventListener("click", () => setTime(state.clock.jdTdb - state.view.stepDays));
  $("forward").addEventListener("click", () => setTime(state.clock.jdTdb + state.view.stepDays));
  $("timeline").addEventListener("input", () => {
    const v = state.view;
    setTime(v.start + ((v.end - v.start) * Number($("timeline").value)) / 10000);
  });
  $("utc").addEventListener("change", () => {
    if (!$("utc").value) return;
    setTime(utcToTdb(isoToUtcJd(`${$("utc").value}:00Z`), state.leap));
  });
  $("speed").addEventListener("change", () => { state.dirty = true; });

  const box = $("canvas-box");
  const zoomBy = (delta) => {
    state.logZoom = Math.max(-1, Math.min(12, state.logZoom + delta));
    $("zoom").value = String(state.logZoom);
    state.dirty = true;
  };
  let drag = null;
  const pointers = new Map();
  box.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".labels button")) return;
    pointers.set(e.pointerId, [e.clientX, e.clientY]);
    drag = { x: e.clientX, y: e.clientY };
    box.setPointerCapture(e.pointerId);
  });
  box.addEventListener("pointermove", (e) => {
    if (!pointers.has(e.pointerId)) return;
    const prev = pointers.get(e.pointerId);
    pointers.set(e.pointerId, [e.clientX, e.clientY]);
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      const other = [...pointers.entries()].find(([id]) => id !== e.pointerId)[1];
      const before = Math.hypot(prev[0] - other[0], prev[1] - other[1]);
      const after = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (before > 0) zoomBy(Math.log(after / before));
      return;
    }
    if (!drag) return;
    state.azimuth -= (e.clientX - drag.x) * 0.008;
    state.elevation = Math.max(-1.55, Math.min(1.55, state.elevation + (e.clientY - drag.y) * 0.008));
    drag = { x: e.clientX, y: e.clientY };
    state.dirty = true;
  });
  const end = (e) => { pointers.delete(e.pointerId); if (!pointers.size) drag = null; };
  box.addEventListener("pointerup", end);
  box.addEventListener("pointercancel", end);
  box.addEventListener("wheel", (e) => { e.preventDefault(); zoomBy(-e.deltaY * 0.0015); }, { passive: false });
  box.addEventListener("keydown", (e) => {
    const step = 0.06;
    if (e.key === "ArrowLeft") state.azimuth += step;
    else if (e.key === "ArrowRight") state.azimuth -= step;
    else if (e.key === "ArrowUp") state.elevation = Math.min(1.55, state.elevation + step);
    else if (e.key === "ArrowDown") state.elevation = Math.max(-1.55, state.elevation - step);
    else if (e.key === "+" || e.key === "=") zoomBy(0.2);
    else if (e.key === "-" || e.key === "_") zoomBy(-0.2);
    else if (e.key === " ") { state.playing ? stop() : play(); }
    else return;
    e.preventDefault();
    state.dirty = true;
  });
  window.addEventListener("resize", () => { state.dirty = true; });
}

async function init() {
  try {
    const base = new URL("./data/", document.baseURI).href;
    state.manifest = await loadManifest(new URL("manifest.json", base).href);
    const leapArtifact = (await loadArtifact(state.manifest, "utc-leap-seconds", { baseUrl: base })).data;
    state.leap = { ...createLeapSecondTable(leapArtifact), validUntil: leapArtifact.valid_until_utc };
    $("status").textContent = "Loading JPL Horizons trajectories…";
    state.data = (await loadArtifact(state.manifest, "trajectory-playback", { baseUrl: base })).data;
    state.registry = buildFrameRegistry(state.manifest, state.data);
    try {
      state.accuracy = (await loadArtifact(state.manifest, "viewer-accuracy", { baseUrl: base })).data;
    } catch (error) {
      console.warn("Accuracy report unavailable", error);
    }
    for (const [parent, v] of Object.entries(state.data.views.planet_centered)) $("parent").append(new Option(v.parent_name, parent));
    $("parent").value = "earth";
    $("provenance").textContent = `${state.data.model} Positions in AU, velocities in AU/day, ICRF axes, TDB. ` +
      `${state.data.sources.length} JPL Horizons query records. Interpolation: ${state.data.interpolation.method}; ` +
      `extrapolation ${state.data.interpolation.extrapolation}; ${state.data.interpolation.status}. ` +
      `Every file was checked against its SHA-256 in data/manifest.json before use.`;
    bindControls();
    setView(viewKeys(state.data)[0]);
    for (const id of ["utc", "back", "play", "forward", "timeline", "speed", "focus", "zoom"]) $(id).disabled = false;
    $("status").hidden = true;
    requestAnimationFrame(loop);
  } catch (error) {
    $("status").textContent = `The engine view could not start: ${error.message}`;
    console.error(error);
  }
}

init();
