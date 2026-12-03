# NOW: Space

The quick read: a one-screen summary of README.md (goal, this project's own rules, the top three Road Map items). Read this first; open the README and notes only for the part your work touches.

Updated: 3 Dec 2026

## When the owner says "Space"

Read this file and name the next step from Next up below (Rule 2).

## Goal

Space is the whole project: modern knowledge about space in one place. The site (https://fenw1ck.github.io/Space/) is the part built so far, an evidence-led interactive model for curious laypeople: real motion, how we know what we know, and how sure we are.

## Rules

- The README Rules apply: Road Map first and Completed last, name the next step, pull requests, testing last.
- Never invent measurements, trajectories or imagery. Real images only, with credit and source.
- Every claim gets a confidence label: Known, Confident, Ruled out, Open but knowable, Unknowable in principle.
- Science is built in Python (`src/`, `tools/`) into versioned JSON in `data/`; the browser (`index.html`, `app.js`, `styles.css`, no build step) only changes how it is shown.
- Precision proportional to purpose: skip corrections a visitor can't see. Do not resume the archived 61 Cygni orbit work (`archive/61-cygni-orbit-research`).
- Plain words first; jargon (frames, TDB, units) goes behind a "technical details" fold.
- Bump the `?v=` stamp on `app.js` and `styles.css` in `index.html` when they change. Tests: `pip install -e . && python -m pytest -q`.

## Next up (at most three)

Pending: none.

1. Solar System polish (presentation only): inner planets visible at default zoom, faint full orbits, plain captions, Jupiter as planet-centered default; nearby stars deduplicated links, separated 61 Cyg labels, Sun marked, slider explained.
2. Confidence scale component: one badge style and explainer reused by every area.
3. References tab on the site listing every source.

## Where the rest lives

- README.md: the full rules, the whole Road Map, everything Completed, References, and what is in each folder (Files).
- tools/README.md, data/README.md, model/README.md: how the data pipeline is built.
