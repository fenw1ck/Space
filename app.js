(() => {
  "use strict";

  const RAW_FRAME = "jpl-horizons-ssb-icrf-tdb";
  const RELATIVE_PREFIX = "jpl-horizons-relative-icrf-tdb";
  const $ = (id) => document.getElementById(id);
  const ui = {
    canvas: $("orbit-canvas"), loading: $("loading"),
    modeButtons: [...document.querySelectorAll(".mode-button")],
    sceneKicker: $("scene-kicker"), sceneTitle: $("scene-title"), frameChip: $("frame-chip"),
    parentField: $("parent-field"), parentSelect: $("parent-select"),
    date: $("date-input"), timeline: $("timeline"), epoch: $("epoch-readout"),
    rangeStart: $("range-start"), rangeEnd: $("range-end"),
    play: $("play-button"), back: $("step-back"), forward: $("step-forward"),
    speed: $("speed-select"), magnification: $("magnification"),
    magnificationValue: $("magnification-value"), details: $("object-details"),
    bodyList: $("body-list"), sourceSummary: $("source-summary"),
  };

  const state = {
    data: null, mode: "ssb", parent: "earth", selected: null,
    jd: 0, minJD: 0, maxJD: 0, playing: false, raf: 0, lastTick: 0,
    zoom: 1, rotationX: -Math.PI / 4, rotationY: 0.18, hover: null, positions: new Map(), canvasScale: 1, origin: [0, 0],
  };

  const COLORS = {
    sun: "#ffd27a", planet: "#a8c6e7", moon: "#b5a8db",
    dwarf_planet: "#d2b3e8", other: "#9aadc3",
  };

  function activeView() {
    if (!state.data) return null;
    return state.mode === "planet_centered"
      ? state.data.views.planet_centered[state.parent]
      : state.data.views[state.mode];
  }

  function allViews() {
    return state.data?.views?.planet_centered || {};
  }

  function jdToDate(jd) {
    const ms = (jd - 2440587.5) * 86400000;
    return new Date(ms).toISOString().slice(0, 10);
  }

  function dateToJD(value) {
    if (!value) return state.minJD;
    return Date.parse(value + "T00:00:00Z") / 86400000 + 2440587.5;
  }

  function formatJD(jd) {
    return jd.toFixed(5) + " TDB";
  }

  function fmt(value, digits = 6) {
    if (!Number.isFinite(value)) return "—";
    if (Math.abs(value) !== 0 && (Math.abs(value) < 0.0001 || Math.abs(value) >= 10000)) {
      return value.toExponential(3);
    }
    return value.toFixed(digits);
  }

  function colorFor(body) {
    if (body.id === "sol") return COLORS.sun;
    if (body.object_type === "natural_satellite") return COLORS.moon;
    return COLORS[body.object_type] || COLORS.planet;
  }

  function sample(body, jd) {
    const rows = body.states;
    if (!rows?.length) return null;
    if (jd < rows[0][0] - 1e-8 || jd > rows[rows.length - 1][0] + 1e-8) return null;
    let right = rows.findIndex((row) => row[0] >= jd);
    if (right === -1) right = rows.length - 1;
    if (Math.abs(rows[right][0] - jd) < 1e-9) {
      return { position: rows[right].slice(1, 4), velocity: rows[right].slice(4, 7), method: "exact_source_epoch" };
    }
    if (right === 0) return null;
    const a = rows[right - 1], b = rows[right];
    const dt = b[0] - a[0];
    if (!(dt > 0)) return null;
    const u = (jd - a[0]) / dt, u2 = u * u, u3 = u2 * u;
    const h00 = 2*u3 - 3*u2 + 1, h10 = u3 - 2*u2 + u;
    const h01 = -2*u3 + 3*u2, h11 = u3 - u2;
    const dh00 = (6*u2 - 6*u)/dt, dh10 = 3*u2 - 4*u + 1;
    const dh01 = (-6*u2 + 6*u)/dt, dh11 = 3*u2 - 2*u;
    const p = [], v = [];
    for (let i = 0; i < 3; i++) {
      const p0 = a[1+i], p1 = b[1+i], v0 = a[4+i], v1 = b[4+i];
      p.push(h00*p0 + h10*dt*v0 + h01*p1 + h11*dt*v1);
      v.push(dh00*p0 + dh10*v0 + dh01*p1 + dh11*v1);
    }
    return { position: p, velocity: v, method: "cubic_hermite_position_velocity_interpolation" };
  }

  function getBounds(view) {
    const ranges = view.bodies.filter((b) => b.states?.length).map((b) => [b.states[0][0], b.states[b.states.length-1][0]]);
    if (!ranges.length) throw new Error("This view contains no usable trajectory samples.");
    return {
      min: Math.max(...ranges.map((r) => r[0])),
      max: Math.min(...ranges.map((r) => r[1])),
    };
  }

  function populateParents() {
    const parents = Object.values(allViews()).sort((a,b) => a.parent_name.localeCompare(b.parent_name));
    ui.parentSelect.innerHTML = "";
    for (const view of parents) {
      const option = document.createElement("option");
      option.value = view.parent_id;
      option.textContent = view.parent_name;
      ui.parentSelect.append(option);
    }
    if (!parents.some((v) => v.parent_id === state.parent)) state.parent = parents[0]?.parent_id;
  }

  function setMode(mode) {
    stopPlayback();
    state.mode = mode;
    if (mode === "planet_centered" && !allViews()[state.parent]) {
      state.parent = Object.keys(allViews())[0];
    }
    ui.modeButtons.forEach((button) => {
      const active = button.dataset.mode === mode;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    ui.parentField.hidden = mode !== "planet_centered";
    updateView(true);
  }

  function updateView(resetTime) {
    const view = activeView();
    if (!view) return;
    const bounds = getBounds(view);
    state.minJD = bounds.min;
    state.maxJD = bounds.max;
    if (resetTime || state.jd < bounds.min || state.jd > bounds.max) state.jd = bounds.min;
    state.selected = view.bodies.some((b) => b.id === state.selected) ? state.selected :
      (state.mode === "planet_centered" ? state.parent : (state.mode === "heliocentric" ? "earth" : "sol"));
    if (!view.bodies.some((b) => b.id === state.selected)) state.selected = view.bodies[0]?.id;
    ui.sceneTitle.textContent = view.title || (view.parent_name + " moon system");
    ui.sceneKicker.textContent = state.mode === "ssb" ? "REFERENCE FRAME 01" : state.mode === "heliocentric" ? "REFERENCE FRAME 02" : "REFERENCE FRAME 03";
    ui.frameChip.textContent = state.mode === "ssb" ? "SSB origin · ICRF" :
      state.mode === "heliocentric" ? "Sun origin (translating) · ICRF" : view.parent_name + " origin (translating) · ICRF";
    ui.parentSelect.value = state.parent;
    ui.rangeStart.textContent = jdToDate(state.minJD);
    ui.rangeEnd.textContent = jdToDate(state.maxJD);
    ui.date.min = jdToDate(state.minJD);
    ui.date.max = jdToDate(state.maxJD);
    ui.date.value = jdToDate(state.jd);
    ui.timeline.value = String(state.maxJD === state.minJD ? 0 : 1000*(state.jd-state.minJD)/(state.maxJD-state.minJD));
    renderBodyList();
    renderDetails();
    draw();
  }

  function renderBodyList() {
    const view = activeView();
    ui.bodyList.innerHTML = "";
    for (const body of view.bodies) {
      const button = document.createElement("button");
      button.className = "body-item" + (body.id === state.selected ? " selected" : "");
      button.type = "button";
      button.addEventListener("click", () => selectBody(body.id));
      const swatch = document.createElement("i");
      swatch.className = "body-swatch" + (body.id === "sol" ? " sun" : body.object_type === "natural_satellite" ? " moon" : "");
      const label = document.createElement("span");
      label.textContent = body.name;
      button.append(swatch, label);
      ui.bodyList.append(button);
    }
  }

  function selectBody(id) {
    state.selected = id;
    renderBodyList();
    renderDetails();
    draw();
  }

  function renderDetails() {
    const view = activeView();
    const body = view.bodies.find((item) => item.id === state.selected);
    if (!body) return;
    const current = sample(body, state.jd);
    const origin = body.id === view.origin_id || body.sample_interval === "origin";
    const p = current?.position || [0,0,0];
    const v = current?.velocity || [0,0,0];
    const frameText = state.mode === "ssb" ? "Solar System barycentric" :
      state.mode === "heliocentric" ? "Heliocentric" : "Centered on " + view.parent_name;
    const note = origin ? "Coordinate origin for this view." :
      current?.method === "exact_source_epoch" ? "Exact imported Horizons epoch." :
      "Interpolated display state; not a new Horizons measurement.";
    ui.details.innerHTML = "";
    const heading = document.createElement("h3");
    heading.textContent = body.name;
    const sub = document.createElement("p");
    sub.textContent = body.object_type.replaceAll("_", " ") + " · " + frameText;
    const noteEl = document.createElement("p");
    noteEl.textContent = note;
    const coords = document.createElement("div");
    coords.className = "coordinates";
    ["X","Y","Z"].forEach((axis,i) => {
      const cell = document.createElement("div");
      cell.className = "coordinate";
      const label = document.createElement("span");
      label.textContent = axis + " · AU";
      const value = document.createElement("strong");
      value.textContent = fmt(p[i], 7);
      cell.append(label,value);
      coords.append(cell);
    });
    const velocity = document.createElement("p");
    velocity.textContent = "Velocity (AU/day): " + v.map(x => fmt(x,7)).join(" · ");
    const method = document.createElement("p");
    method.textContent = "State epoch: " + formatJD(state.jd);
    const sourceLine = document.createElement("p");
    sourceLine.className = "source-records";
    const sourceIds = body.source_ids || [];
    const sourceRecords = state.data.sources.filter(source => sourceIds.includes(source.source_id) && source.uri);
    if (sourceRecords.length) {
      sourceLine.append(document.createTextNode("Source queries: "));
      sourceRecords.slice(0,3).forEach((source,index) => {
        if (index) sourceLine.append(document.createTextNode(" · "));
        const link=document.createElement("a");
        link.href=source.uri;
        link.target="_blank";
        link.rel="noreferrer";
        link.textContent=source.title.replace("NASA/JPL Horizons state vectors: ","");
        sourceLine.append(link);
      });
    } else {
      sourceLine.textContent="Source query identifier unavailable for this series.";
    }
    ui.details.append(heading,sub,coords,velocity,method,noteEl,sourceLine);
  }

  function project(position) {
    // Rotate the camera view of saved 3D coordinates; model data is unchanged.
    const [x,y,z] = position;
    const cy=Math.cos(state.rotationY), sy=Math.sin(state.rotationY);
    const cx=Math.cos(state.rotationX), sx=Math.sin(state.rotationX);
    const rx=x*cy-y*sy;
    const ry=x*sy+y*cy;
    const rz=ry*sx+z*cx;
    // Orthographic projection preserves the intended foreshortening:
    // a 45-degree camera elevation makes a circular orbital plane appear elliptical.
    return [rx,rz];
  }
  function setupCanvas() {
    const rect = ui.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    ui.canvas.width = Math.max(1, Math.round(rect.width*dpr));
    ui.canvas.height = Math.max(1, Math.round(rect.height*dpr));
    const ctx = ui.canvas.getContext("2d");
    ctx.setTransform(dpr,0,0,dpr,0,0);
    return { ctx, width: rect.width, height: rect.height };
  }

  function drawSunBarycenterInset(ctx, view, width) {
    const sun = view.bodies.find((body) => body.id === "sol");
    if (!sun || sun.states.length < 2) return;
    const boxW = Math.min(158, Math.max(126, width * 0.42));
    const boxH = 124;
    const x0 = width - boxW - 12;
    const y0 = 12;
    const pad = 15;
    const points = sun.states.map((row) => project(row.slice(1,4)));
    const maxRadius = Math.max(1e-12, ...points.map(([x,y]) => Math.hypot(x,y)));
    const insetScale = (boxH - 2*pad) * 0.43 / maxRadius;
    const cx = x0 + boxW/2;
    const cy = y0 + boxH/2 + 4;
    ctx.fillStyle = "rgba(7,15,28,.94)";
    ctx.fillRect(x0,y0,boxW,boxH);
    ctx.strokeStyle = "rgba(142,176,214,.5)";
    ctx.lineWidth = 1;
    ctx.strokeRect(x0+.5,y0+.5,boxW-1,boxH-1);
    ctx.beginPath();
    points.forEach(([px,py],i) => {
      const sx=cx+px*insetScale, sy=cy-py*insetScale;
      if(i===0) ctx.moveTo(sx,sy); else ctx.lineTo(sx,sy);
    });
    ctx.strokeStyle = "rgba(255,210,122,.82)";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.beginPath(); ctx.arc(cx,cy,2.2,0,Math.PI*2);
    ctx.fillStyle = "#a8bdd4"; ctx.fill();
    const current=sample(sun,state.jd);
    if(current) {
      const [px,py]=project(current.position);
      ctx.beginPath(); ctx.arc(cx+px*insetScale,cy-py*insetScale,4,0,Math.PI*2);
      ctx.fillStyle=COLORS.sun; ctx.shadowColor=COLORS.sun; ctx.shadowBlur=8; ctx.fill(); ctx.shadowBlur=0;
    }
    const ratio=insetScale/Math.max(state.canvasScale,1e-12);
    ctx.fillStyle="#e3edf8";
    ctx.font="600 9px system-ui";
    ctx.fillText("SUN / SSB · MAGNIFIED",x0+8,y0+12);
    ctx.fillStyle="#8fa5be";
    ctx.font="8px system-ui";
    ctx.fillText("independent scale · ×"+Math.round(ratio),x0+8,y0+boxH-7);
  }

  function draw() {
    if (!state.data) return;
    const {ctx,width,height} = setupCanvas();
    ctx.clearRect(0,0,width,height);
    const view = activeView();
    const centerX = width/2, centerY = height/2 + 4;
    const projected = [];
    for (const body of view.bodies) {
      for (const row of body.states) {
        const point = project(row.slice(1,4));
        projected.push(point);
      }
    }
    const maxRadius = Math.max(1e-12, ...projected.map(([x,y]) => Math.hypot(x,y)));
    const base = Math.min(width,height)*0.40/maxRadius;
    state.canvasScale = base*state.zoom;
    state.origin = [centerX,centerY];
    ctx.strokeStyle = "rgba(129,160,196,.12)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.arc(centerX,centerY,Math.min(width,height)*.12,0,Math.PI*2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(16,centerY); ctx.lineTo(width-16,centerY); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(centerX,16); ctx.lineTo(centerX,height-16); ctx.stroke();

    state.positions.clear();
    for (const body of view.bodies) {
      const path = body.states.map(row => project(row.slice(1,4)));
      if (path.length > 1) {
        ctx.beginPath();
        path.forEach(([x,y],i) => {
          const sx=centerX+x*state.canvasScale, sy=centerY-y*state.canvasScale;
          if (i===0) ctx.moveTo(sx,sy); else ctx.lineTo(sx,sy);
        });
        ctx.strokeStyle = colorFor(body) + "55";
        ctx.lineWidth = body.id===state.selected ? 1.7 : 1;
        ctx.stroke();
      }
      const current = sample(body,state.jd);
      if (!current) continue;
      const [x,y] = project(current.position);
      const sx=centerX+x*state.canvasScale, sy=centerY-y*state.canvasScale;
      state.positions.set(body.id,[sx,sy]);
      const radius = body.id==="sol" ? 6.5 : body.object_type==="natural_satellite" ? 3.5 : 4.5;
      const selected = body.id===state.selected || body.id===state.hover;
      ctx.beginPath(); ctx.arc(sx,sy,radius+(selected?2:0),0,Math.PI*2);
      ctx.fillStyle=colorFor(body); ctx.shadowColor=colorFor(body); ctx.shadowBlur=selected?14:6; ctx.fill(); ctx.shadowBlur=0;
      ctx.font = selected ? "600 12px system-ui" : "11px system-ui";
      ctx.fillStyle = selected ? "#ffffff" : "#bdcce0";
      ctx.fillText(body.name,sx+radius+5,sy-5);
    }
    const originLabel = state.mode==="ssb" ? "SSB" : state.mode==="heliocentric" ? "SUN" : view.parent_name.toUpperCase();
    ctx.fillStyle="#90a8c2"; ctx.font="10px ui-monospace,monospace";
    ctx.fillText(originLabel,centerX+8,centerY+15);
    if (state.mode === "ssb") drawSunBarycenterInset(ctx, view, width);
    ui.epoch.textContent = formatJD(state.jd);
  }

  function updateTime(value) {
    state.jd = Math.min(state.maxJD,Math.max(state.minJD,value));
    ui.date.value = jdToDate(state.jd);
    ui.timeline.value = String(state.maxJD===state.minJD?0:1000*(state.jd-state.minJD)/(state.maxJD-state.minJD));
    renderDetails();
    draw();
  }

  function stepTime(direction) {
    const view=activeView();
    const intervals = view.bodies.flatMap(b=>b.states.slice(1).map((r,i)=>r[0]-b.states[i][0])).filter(x=>x>0);
    const step = intervals.length ? Math.min(...intervals) : 1;
    updateTime(state.jd + direction*step);
  }

  function stopPlayback() {
    state.playing=false;
    if (state.raf) cancelAnimationFrame(state.raf);
    state.raf=0;
    ui.play.textContent="▶ Play";
    ui.play.setAttribute("aria-label","Play");
  }

  function tick(timestamp) {
    if (!state.playing) return;
    if (!state.lastTick) state.lastTick=timestamp;
    const elapsed=Math.min(250,timestamp-state.lastTick);
    state.lastTick=timestamp;
    const view=activeView();
    const intervals=view.bodies.flatMap(b=>b.states.slice(1).map((r,i)=>r[0]-b.states[i][0])).filter(x=>x>0);
    const baseStep=intervals.length?Math.min(...intervals):1;
    const next=state.jd + (elapsed/1000)*baseStep*Number(ui.speed.value);
    if (next>=state.maxJD) {
      updateTime(state.maxJD);
      stopPlayback();
      return;
    }
    updateTime(next);
    state.raf=requestAnimationFrame(tick);
  }

  function startPlayback() {
    if (state.jd>=state.maxJD) updateTime(state.minJD);
    state.playing=true; state.lastTick=0;
    ui.play.textContent="Ⅱ Pause";
    ui.play.setAttribute("aria-label","Pause");
    state.raf=requestAnimationFrame(tick);
  }

  function bindEvents() {
    ui.modeButtons.forEach(button=>button.addEventListener("click",()=>setMode(button.dataset.mode)));
    ui.parentSelect.addEventListener("change",()=>{
      state.parent=ui.parentSelect.value;
      updateView(true);
    });
    ui.date.addEventListener("change",()=>updateTime(dateToJD(ui.date.value)));
    ui.timeline.addEventListener("input",()=>{
      const fraction=Number(ui.timeline.value)/1000;
      updateTime(state.minJD+(state.maxJD-state.minJD)*fraction);
    });
    ui.play.addEventListener("click",()=>state.playing?stopPlayback():startPlayback());
    ui.back.addEventListener("click",()=>{stopPlayback();stepTime(-1);});
    ui.forward.addEventListener("click",()=>{stopPlayback();stepTime(1);});
    ui.magnification.addEventListener("input",()=>{
      state.zoom=Number(ui.magnification.value);
      ui.magnificationValue.textContent=state.zoom.toFixed(1)+"×";
      draw();
    });
    ui.canvas.addEventListener("click",(event)=>{
      if (state.suppressClick) { state.suppressClick = false; return; }
      const rect=ui.canvas.getBoundingClientRect();
      const x=event.clientX-rect.left,y=event.clientY-rect.top;
      let nearest=null,distance=Infinity;
      for(const [id,[px,py]] of state.positions){
        const d=Math.hypot(x-px,y-py);
        if(d<distance){distance=d;nearest=id;}
      }
      if(nearest&&distance<28) selectBody(nearest);
    });
    ui.canvas.addEventListener("pointerdown",(event)=>{
      if (event.button !== 0) return;
      state.pointerDown = {x:event.clientX,y:event.clientY,lastX:event.clientX,lastY:event.clientY};
      state.dragMoved = false;
      ui.canvas.setPointerCapture(event.pointerId);
    });
    ui.canvas.addEventListener("pointermove",(event)=>{
      if (state.pointerDown && (event.buttons & 1)) {
        const dx=event.clientX-state.pointerDown.lastX, dy=event.clientY-state.pointerDown.lastY;
        if (Math.hypot(event.clientX-state.pointerDown.x,event.clientY-state.pointerDown.y)>3) state.dragMoved=true;
        if (state.dragMoved) {
          state.rotationY += dx*0.008;
          state.rotationX = Math.max(-Math.PI/2,Math.min(Math.PI/2,state.rotationX+dy*0.008));
          state.suppressClick=true;
          draw();
        }
        state.pointerDown.lastX=event.clientX; state.pointerDown.lastY=event.clientY;
        return;
      }
    });
    ui.canvas.addEventListener("mousemove",(event)=>{
      const rect=ui.canvas.getBoundingClientRect();
      const x=event.clientX-rect.left,y=event.clientY-rect.top;
      let nearest=null,distance=Infinity;
      for(const [id,[px,py]] of state.positions){
        const d=Math.hypot(x-px,y-py);
        if(d<distance){distance=d;nearest=id;}
      }
      const next=distance<20?nearest:null;
      if(next!==state.hover){state.hover=next;ui.canvas.style.cursor=next?"pointer":"crosshair";draw();}
    });
    ui.canvas.addEventListener("pointerup",()=>{
      if(state.pointerDown && state.dragMoved) state.suppressClick=true;
      state.pointerDown=null; state.dragMoved=false;
    });
    ui.canvas.addEventListener("pointercancel",()=>{state.pointerDown=null;state.dragMoved=false;});
    ui.canvas.addEventListener("wheel",(event)=>{
      event.preventDefault();
      state.zoom=Math.max(0.5,Math.min(8,state.zoom*Math.exp(-event.deltaY*0.001)));
      ui.magnification.value=String(state.zoom);
      ui.magnificationValue.textContent=state.zoom.toFixed(1)+"×";
      draw();
    },{passive:false});
    ui.canvas.addEventListener("mouseleave",()=>{state.hover=null;draw();});
    window.addEventListener("resize",draw);
  }

  async function init() {
    try {
      bindEvents();
      ui.loading.textContent = "Loading imported Horizons trajectories…";
      const response=await fetch("./data/trajectory-playback.json",{cache:"no-cache"});
      if(!response.ok) throw new Error("Browser trajectory data is not ready yet (HTTP "+response.status+").");
      state.data=await response.json();
      populateParents();
      for(const element of [ui.date,ui.timeline,ui.play,ui.back,ui.forward,ui.speed,ui.magnification,ui.parentSelect]) element.disabled=false;
      ui.sourceSummary.textContent=state.data.sources.length+" JPL Horizons query records are linked to the imported trajectory datasets. Monthly barycentric and heliocentric series, daily outer-moon series, and hourly inner-moon series remain separately sampled.";
      state.jd=0;
      updateView(true);
      ui.loading.classList.add("hidden");
    } catch(error) {
      ui.loading.textContent="Trajectory viewer failed: "+(error?.message || String(error))+". Open the browser console for details.";
      ui.sourceSummary.textContent="Trajectory data unavailable.";
      console.error(error);
    }
  }


  // The Gaia layer is intentionally independent of the Solar System model.
  const stellarState = { data: null, selected: null, positions: new Map(), summaries: new Map(), epoch: 2016 };
  const stellarUI = {
    canvas: $("stellar-canvas"), loading: $("stellar-loading"),
    details: $("stellar-details"), list: $("stellar-list"),
    summary: $("stellar-source-summary"), method: $("stellar-method"),
    epoch: $("stellar-epoch"), epochValue: $("stellar-epoch-value"),
  };

  function stellarProject(vector) {
    const [x,y,z] = vector;
    const yaw = -0.62, elevation = 0.58;
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const ce = Math.cos(elevation), se = Math.sin(elevation);
    const rx = x*cy - y*sy;
    const ry = x*sy + y*cy;
    return [rx, ry*se + z*ce];
  }

  function stellarCanvasContext() {
    const rect = stellarUI.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    stellarUI.canvas.width = Math.max(1, Math.round(rect.width*dpr));
    stellarUI.canvas.height = Math.max(1, Math.round(rect.height*dpr));
    const ctx = stellarUI.canvas.getContext("2d");
    ctx.setTransform(dpr,0,0,dpr,0,0);
    return {ctx,width:rect.width,height:rect.height};
  }

  function stellarSummaryAtEpoch(star, epoch) {
    const dt = epoch - 2016.0;
    const states = star.state_samples_pc_pcyr;
    const count = states.length;
    const mean = [0,0,0];
    const projected = new Array(count);
    const projectedMean = [0,0];
    for (let i=0;i<count;i++) {
      const s = states[i];
      const p = [s[0]+s[3]*dt,s[1]+s[4]*dt,s[2]+s[5]*dt];
      mean[0]+=p[0]; mean[1]+=p[1]; mean[2]+=p[2];
      const q = stellarProject(p);
      projected[i]=[q[0],-q[1]];
      projectedMean[0]+=q[0]; projectedMean[1]+=-q[1];
    }
    for (let k=0;k<3;k++) mean[k]/=count;
    projectedMean[0]/=count; projectedMean[1]/=count;
    const cov3 = [[0,0,0],[0,0,0],[0,0,0]];
    let xx=0,xy=0,yy=0;
    for (let i=0;i<count;i++) {
      const s=states[i], dtp=[s[0]+s[3]*dt-mean[0],s[1]+s[4]*dt-mean[1],s[2]+s[5]*dt-mean[2]];
      for(let r=0;r<3;r++) for(let c=0;c<3;c++) cov3[r][c]+=dtp[r]*dtp[c]/(count-1);
      const dx=projected[i][0]-projectedMean[0],dy=projected[i][1]-projectedMean[1];
      xx+=dx*dx/(count-1); xy+=dx*dy/(count-1); yy+=dy*dy/(count-1);
    }
    return {mean,cov3,projectedMean,cov2:[[xx,xy],[xy,yy]]};
  }

  function renderStellarList() {
    stellarUI.list.innerHTML = "";
    for (const star of stellarState.data.stars) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "stellar-item" + (star.id === stellarState.selected ? " selected" : "");
      button.textContent = star.display_name;
      button.title = star.canonical_name;
      button.addEventListener("click", () => selectStar(star.id));
      stellarUI.list.append(button);
    }
  }

  function selectStar(id) {
    stellarState.selected = id;
    renderStellarList();
    renderStellarDetails();
    drawStellar();
  }

  function renderStellarDetails() {
    const star = stellarState.data.stars.find(item => item.id === stellarState.selected);
    if (!star) return;
    const current = stellarState.summaries.get(star.id) || stellarSummaryAtEpoch(star,stellarState.epoch);
    const root = stellarUI.details;
    root.innerHTML = "";
    const heading = document.createElement("h3");
    heading.textContent = star.display_name;
    const canonical = document.createElement("p");
    canonical.textContent = "SIMBAD identity: " + star.canonical_name + " · OID " + star.simbad_oid;
    const gaia = document.createElement("p");
    gaia.textContent = "Gaia DR3 source_id: " + star.gaia_dr3_source_id;
    const dist = star.distance_posterior;
    const distance = document.createElement("p");
    distance.textContent = "Distance posterior: " + fmt(dist.median_pc,5) + " pc (16–84%: " + fmt(dist.q16_pc,5) + "–" + fmt(dist.q84_pc,5) + " pc)";
    const epochPosition = document.createElement("p");
    epochPosition.textContent = "ICRS Cartesian at Julian year " + stellarState.epoch + ": (" + current.mean.map(v=>fmt(v,6)).join(", ") + ") pc";
    const sigma = current.cov3.map((row,i)=>Math.sqrt(Math.max(0,row[i])));
    const uncertainty = document.createElement("p");
    uncertainty.className = "stellar-uncertainty-note";
    uncertainty.textContent = "1σ Cartesian position spread at this epoch: (" + sigma.map(v=>fmt(v,7)).join(", ") + ") pc. Correlations are retained in the sample cloud.";
    const measurements = document.createElement("div");
    measurements.className = "stellar-measurements";
    const labels = {
      ra:"Right ascension · deg", dec:"Declination · deg", parallax:"Parallax · mas",
      proper_motion:"Proper motion · mas/yr", velocity:"Radial velocity · km/s",
    };
    for (const row of star.astrometric_measurements) {
      let label = row.quantity;
      if (row.measurement_id.endsWith(".ra")) label = "RA · deg";
      else if (row.measurement_id.endsWith(".dec")) label = "Dec · deg";
      else if (row.measurement_id.endsWith(".pmra")) label = "μα cosδ · mas/yr";
      else if (row.measurement_id.endsWith(".pmdec")) label = "μδ · mas/yr";
      else label = labels[row.quantity] || row.quantity;
      const cell = document.createElement("div");
      cell.className = "stellar-measurement";
      const name = document.createElement("span");
      name.textContent = label;
      const value = document.createElement("strong");
      const error = row.uncertainty?.upper;
      value.textContent = fmt(row.value,5) + (Number.isFinite(error) ? " ± " + fmt(error,4) : "") + " " + row.unit;
      cell.append(name,value);
      measurements.append(cell);
    }
    const rv = document.createElement("p");
    rv.className = "stellar-calibration-note";
    rv.textContent = star.radial_velocity.status === "measured"
      ? "Radial velocity: " + fmt(star.radial_velocity.value_km_s,4) + " ± " + fmt(star.radial_velocity.uncertainty_km_s,4) + " km/s. Included in the 3D motion samples."
      : "Radial velocity: unavailable. The display omits the radial component; the resulting epoch path is incomplete in 3D and is not a measured zero velocity.";
    const zp = document.createElement("p");
    zp.className = "stellar-calibration-note";
    const calibration = star.parallax_zero_point;
    zp.textContent = "Parallax zero point: " + calibration.status.replaceAll("_"," ") +
      (calibration.zero_point_mas === null ? "" : " (" + fmt(calibration.zero_point_mas,5) + " mas)") +
      ". Corrected parallax used: " + fmt(star.corrected_parallax_mas,5) + " mas.";
    const frame = document.createElement("p");
    frame.textContent = "Reference: ICRS · J2016.0 · TCB. Epoch propagation uses constant barycentric space velocity; it does not model Galactic acceleration, binary motion, or light-time effects.";
    const links = document.createElement("p");
    links.className = "source-records";
    links.append(document.createTextNode("Source records: "));
    star.sources.forEach((source,index) => {
      if (index) links.append(document.createTextNode(" · "));
      const a = document.createElement("a");
      a.href = source.uri;
      a.target = "_blank";
      a.rel = "noreferrer";
      a.textContent = source.title;
      links.append(a);
    });
    root.append(heading,canonical,gaia,distance,epochPosition,uncertainty,measurements,rv,zp,frame,links);
  }

  function drawStellar() {
    if (!stellarState.data) return;
    const {ctx,width,height} = stellarCanvasContext();
    ctx.clearRect(0,0,width,height);
    const stars = stellarState.data.stars;
    stellarState.summaries.clear();
    const summaries = stars.map(star => {
      const summary = stellarSummaryAtEpoch(star,stellarState.epoch);
      stellarState.summaries.set(star.id,summary);
      return summary;
    });
    const projected = summaries.map(s=>s.projectedMean);
    const maxX = Math.max(...projected.map(p=>Math.abs(p[0])),1e-6);
    const maxY = Math.max(...projected.map(p=>Math.abs(p[1])),1e-6);
    const scale = Math.min(width*0.40/maxX,height*0.38/maxY);
    const cx = width/2, cy = height/2;
    ctx.strokeStyle = "rgba(129,160,196,.16)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(16,cy); ctx.lineTo(width-16,cy); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cx,16); ctx.lineTo(cx,height-16); ctx.stroke();
    stellarState.positions.clear();
    stars.forEach((star,index) => {
      const summary=summaries[index], x=summary.projectedMean[0], y=summary.projectedMean[1];
      const sx=cx+x*scale, sy=cy+y*scale;
      stellarState.positions.set(star.id,[sx,sy]);
      const selected=star.id===stellarState.selected;
      if(selected) {
        const a=summary.cov2[0][0], b=summary.cov2[0][1], d=summary.cov2[1][1];
        const trace=a+d, root=Math.sqrt(Math.max(0,(a-d)*(a-d)+4*b*b));
        const l1=Math.max(0,(trace+root)/2), l2=Math.max(0,(trace-root)/2);
        const angle=.5*Math.atan2(2*b,a-d);
        ctx.save(); ctx.translate(sx,sy); ctx.rotate(angle);
        ctx.beginPath(); ctx.ellipse(0,0,Math.max(.8,Math.sqrt(l1)*scale),Math.max(.8,Math.sqrt(l2)*scale),0,0,Math.PI*2);
        ctx.strokeStyle="rgba(255,210,122,.9)"; ctx.lineWidth=1.3; ctx.setLineDash([4,3]); ctx.stroke(); ctx.setLineDash([]);
        ctx.restore();
      }
      ctx.beginPath(); ctx.arc(sx,sy,selected?6:4,0,Math.PI*2);
      ctx.fillStyle=selected?"#ffd27a":"#b8d4f0";
      ctx.shadowColor=ctx.fillStyle; ctx.shadowBlur=selected?14:6; ctx.fill(); ctx.shadowBlur=0;
      ctx.font=selected?"600 12px system-ui":"10px system-ui";
      ctx.fillStyle=selected?"#ffffff":"#bdcce0";
      ctx.fillText(star.display_name,sx+8,sy-7);
    });
    ctx.fillStyle="#8fa5be";
    ctx.font="9px ui-monospace,monospace";
    ctx.fillText("ICRS Cartesian · pc · epoch " + stellarState.epoch + " · selected 1σ projected ellipse",12,height-12);
  }

  async function initStellarExplorer() {
    try {
      const response=await fetch("./data/stellar-playback.json",{cache:"no-cache"});
      if(!response.ok) throw new Error("Stellar browser artifact unavailable (HTTP "+response.status+").");
      stellarState.data=await response.json();
      if(stellarState.data.stars.length!==10) throw new Error("Expected ten curated stellar records.");
      stellarState.selected=stellarState.data.stars[0].id;
      stellarState.epoch=Number(stellarUI.epoch.value);
      renderStellarList();
      drawStellar();
      renderStellarDetails();
      stellarUI.summary.textContent=stellarState.data.stars.length+" stars · "+stellarState.data.sources.length+" linked provenance records · "+stellarState.data.uncertainty_model.sample_count+" correlated posterior samples per star.";
      const motion=stellarState.data.epoch_motion_model;
      const zp=stellarState.data.parallax_zero_point_model;
      stellarUI.method.textContent=stellarState.data.uncertainty_model.method+". "+motion.method+" "+motion.limitations+" Parallax calibration: "+zp.reference+"; valid-domain-only correction; no extrapolation. "+stellarState.data.uncertainty_model.limitations;
      stellarUI.loading.classList.add("hidden");
      stellarUI.epoch.addEventListener("input",()=>{
        stellarState.epoch=Number(stellarUI.epoch.value);
        stellarUI.epochValue.value=String(stellarState.epoch);
        stellarUI.epochValue.textContent=String(stellarState.epoch);
        drawStellar();
        renderStellarDetails();
      });
      stellarUI.canvas.addEventListener("click",event=>{
        const rect=stellarUI.canvas.getBoundingClientRect();
        const x=event.clientX-rect.left,y=event.clientY-rect.top;
        let nearest=null,distance=Infinity;
        for(const [id,[px,py]] of stellarState.positions) {
          const d=Math.hypot(x-px,y-py);
          if(d<distance){distance=d;nearest=id;}
        }
        if(nearest&&distance<24) selectStar(nearest);
      });
      window.addEventListener("resize",drawStellar);
    } catch(error) {
      stellarUI.loading.textContent="Stellar viewer failed: "+(error?.message||String(error));
      stellarUI.summary.textContent="Stellar browser artifact unavailable; Solar System viewer remains independent.";
      console.error(error);
    }
  }

  init();
  initStellarExplorer();
})();

/* README-driven roadmap tab interaction. */
(function bindRoadmapTabs() {
  const tabs = Array.from(document.querySelectorAll("[data-roadmap-tab]"));
  const panels = Array.from(document.querySelectorAll("[data-roadmap-panel]"));
  if (!tabs.length || !panels.length) return;
  function activate(index, moveFocus) {
    tabs.forEach((tab) => {
      const selected = tab.dataset.roadmapTab === String(index);
      tab.classList.toggle("active", selected);
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
    });
    panels.forEach((panel) => {
      panel.hidden = panel.dataset.roadmapPanel !== String(index);
    });
    if (moveFocus) tabs.find((tab) => tab.dataset.roadmapTab === String(index))?.focus();
  }
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => activate(tab.dataset.roadmapTab, false));
    tab.addEventListener("keydown", (event) => {
      const current = tabs.indexOf(tab);
      let next = null;
      if (event.key === "ArrowRight") next = (current + 1) % tabs.length;
      if (event.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;
      if (event.key === "Home") next = 0;
      if (event.key === "End") next = tabs.length - 1;
      if (next !== null) {
        event.preventDefault();
        activate(tabs[next].dataset.roadmapTab, true);
      }
    });
  });
  activate(tabs[0].dataset.roadmapTab, false);
})();
