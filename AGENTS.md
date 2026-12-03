# Agent quick notes

Read this file first. Open `README.md` only when you need the full roadmap or rules; keep this file under about 60 lines.

## What this is
A static website (no build step) showing an evidence-led model of space for curious laypeople. Live: https://fenw1ck.github.io/Space/ (GitHub Pages from `main`).
- Browser: `index.html`, `app.js`, `styles.css`. Reads only `data/trajectory-playback.json` and `data/stellar-playback.json`.
- Science pipeline (Python): `src/space_model/`, `tools/`, `data/`, `model/`. Builds versioned JSON; the browser never recomputes science.

## Current step
Roadmap step 1: **Solar System polish** (presentation only, no data rebuild). See README "Roadmap" for the full ordered list.
Next: 2 Confidence scale component → 3 How we know (parallax, light) → 4 Hubble and Webb → 5 Constellations → 6 Archived ideas → 7 Missions → 8 Origins/Phenomena → 9 Larger scales.

## Rules that matter most
- Never invent measurements, trajectories, or imagery. Real images only, with credit and source.
- Every claim gets a confidence label: Known / Confident / Ruled out / Open, but knowable / Unknowable in principle.
- **Precision proportional to purpose:** don't chase corrections a visitor can't see. The 61 Cygni orbit research was archived for this reason (branch `archive/61-cygni-orbit-research`); do not resume it.
- Every chunk of work must ship a visible roadmap step. Keep PRs small and focused.
- Write for laypeople first; put jargon (frames, TDB, units) behind a "technical details" fold.

## Commands
- Tests: `pip install -e . && python -m pytest -q`
- Preview: `python -m http.server` in the repo root, open http://localhost:8000/
- Bump the `?v=` query on `app.js`/`styles.css` in `index.html` when changing them (cache busting).

## Known issues (step 1 backlog)
- Inner planets hidden under the Sun label at default zoom.
- Outer planets show short arcs only (data covers 2026–2038); draw faint full orbits.
- Planet-centered view defaults to a sparse Earth–Moon scene.
- Nearby stars: source links repeated 7× per star (duplicated in `data/stellar-playback.json`), 61 Cyg A/B labels overlap, Sun not marked, 1800–2200 slider shows no visible motion.

## When you finish a chunk
Update "Current step" and "Known issues" here, and the roadmap in `README.md` and the roadmap tabs in `index.html` if a step's status changed.
