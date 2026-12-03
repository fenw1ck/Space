# Space

An evidence-led, interactive overview of what is currently known about space, from the Solar System to the largest scales, built on technically accurate models. Every claim shows how we know it, and failed or superseded ideas are explained alongside the evidence that replaced them.

Live site: https://fenw1ck.github.io/Space/

## Next task

> **For Claude:** read this block first. It is the single source for what to work on now. When a chunk of work ends, replace this block with the next task (see the handoff rule under Project rules).

**Task: Research and propose the engine design (roadmap item 1).**

Write `docs/engine-design.md`: one recommended design for the core engine, with the alternatives considered and their trade-offs. The project owner approves it before any engine code is written. Cover:

- **Rendering:** a library such as three.js versus a custom WebGL/WebGPU renderer, judged on precision, performance, accessibility, mobile support and maintenance.
- **Scale and precision:** how to move from planetary surfaces to galaxy scales without floating-point jitter (for example floating origin, camera-relative rendering, logarithmic depth) and how to disclose scale changes honestly.
- **Time and reference frames:** epochs, time scales (TT, TDB, UTC) and frame transforms (ICRF, barycentric, heliocentric, planet-centred) that respect the existing `model/` schema.
- **Data loading:** reusing the prebuilt, validated artifacts in `data/` without rebuilding them in the browser, and how new layers plug in.
- **Learning content:** a content model in which every topic and object carries the three tiers (Overview, Deep dive, Hard science), switchable in place, with links to the shared source registry behind the References tab.
- **Check it yourself views:** what the engine must support so a skeptical learner can test a claim directly, such as a ship disappearing hull-first over a curved horizon, lunar eclipse shadows, or the parallax behind a star's distance.
- **Migration:** how today's `index.html`/`app.js` viewer moves onto the engine without losing working features.

Done when `docs/engine-design.md` is merged, the owner has approved a design, and this block names the first engine build task.

## Audience

The learner is curious about how space works but has little formal education and no assumed math or physics background. Some arrive skeptical, or even hostile, because of claims such as flat earth. Write plainly and respectfully, without talking down and without forced cheerfulness. Do not avoid math or physics; make them reachable through tiers.

Every topic has three tiers:

1. **Overview:** what we know, in plain language.
2. **Deep dive:** how it works and how we found out, introducing the needed math and physics as it goes.
3. **Hard science:** current best practice for verifying the claim: the observations, methods, uncertainties and primary sources a professional would use.

Failed and superseded theories are covered directly: what each one predicted, which observations broke it, and how a learner can check that for themselves. They are not mocked, and they are not given false balance.

## Roadmap

Ordered by dependency. Engine work comes first, as soon as research shows which design makes the most sense; content areas then build on it.

1. **Engine design research.** Pick the engine design and get it approved. *(Next task.)*
2. **Engine build.** Time and frames, artifact loading, scale transitions, renderer, and the three-tier content model, first proven on the existing Solar System and ten-star layers.
3. **References.** A shared source registry and a References tab that every claim links into.
4. **How we know.** Evidence and assumptions for each major claim, with check-it-yourself views and consistent evidence-status and uncertainty labels.
5. **Archived ideas.** Flat earth, geocentric and other superseded models: what they predicted and what overturned them.
6. **Hubble, Webb and missions.** Real spacecraft trajectories (planned versus reconstructed) and real mission imagery with full instrument and processing metadata.
7. **Constellations.** Cultural sky patterns versus physical star groupings, with sky and 3D depth views.
8. **Origins.** Expansion, the cosmic microwave background, nucleosynthesis, structure formation, dark matter and dark energy, and what is still unresolved.
9. **Phenomena.** Black holes, neutron stars, supernovae, gravitational waves, galaxies, exoplanets and more, separating detections, inferences and predictions.
10. **Larger scales.** Additional stars, clusters, the Milky Way and beyond, added only as validated data allows.
11. **Quality and release review.** Specialist review, accessibility, mobile, performance and reproducibility checks. Review the Pending items in the research notes first.

### Research track (optional, not blocking)

Detailed astrometry research that had been holding up the roadmap. It can resume at any time but no other item waits on it. Until it finishes, the site uses published literature results with citations and keeps the ten-star propagation unchanged. Full notes: [docs/research-notes.md](docs/research-notes.md).

- **61 Cygni A/B independent orbit fit** with orvara. Inputs are validated; the pre-sampling likelihood gate currently blocks a production MCMC run.
- **Epsilon Eridani joint-orbit reproduction.** Waiting on data from the corresponding author.
- **Tau Ceti and Epsilon Eridani astrometric residuals** and the bright-source Gaia error model.
- **Nearby-star layer review and expansion** beyond the initial ten stars.

## Project rules

- **Accuracy over spectacle:** never invent astronomical measurements, trajectories, or observational imagery.
- **Evidence before assertion:** important claims must connect to observations, methods, and traceable sources.
- **Relevant expertise:** evaluate sources by demonstrated expertise in the domain of the claim and by the quality of their evidence.
- **Uncertainty is data:** preserve measurement errors, model uncertainty, assumptions, and method limitations.
- **No false balance:** unsupported claims do not receive equal status with well-supported science.
- **Reference frames matter:** every position and motion must identify its coordinate frame and epoch.
- **Scale must be honest:** disclose schematic views, projection changes, and symbolic marker sizes.
- **Provenance is required:** retain source identifiers, version, units, uncertainty, method, epoch, and license/attribution where applicable.
- **Build once, reuse artifacts:** build and validate scientific models outside the browser. Rebuild only when relevant source data, construction methods, model definitions, or supported coverage change. Playback, zoom, pan, camera movement, and layer toggles must not rebuild the scientific model.
- **No unsupported extrapolation:** runtime interpolation may operate only within validated artifact coverage and must not be presented as a new observation.
- **Three tiers for every topic:** each learning topic provides Overview, Deep dive, and Hard science content for the audience described above.
- **Reproducible computation:** computational runs follow the retention and completion rules in [docs/research-notes.md](docs/research-notes.md#reproducibility-and-completed-work-retention). A green workflow run is not evidence of scientific validity.
- **Every work chunk ends with a documented handoff:** the last step of each chunk is to update the **Next task** block at the top of this README with the next prioritized task, mark progress on the roadmap, and add a dated entry to the completed-work history in `docs/research-notes.md` recording what was done, what validation passed or failed, and known limitations. The final response for the chunk must state the next task. No chunk is complete until this handoff is committed. If no prioritized tasks remain, write "End of Planned Work."

## Project layout

- `index.html`, `app.js`, `styles.css`: the current browser viewer (Solar System and nearby stars).
- `model/`: renderer-independent astronomical data model and JSON schemas ([model/README.md](model/README.md)).
- `src/space_model/`: Python ingestion, dynamics, and validation package.
- `tools/`: data-building and research scripts ([tools/README.md](tools/README.md)).
- `data/`: prebuilt, validated scientific artifacts ([data/README.md](data/README.md)).
- `tests/`: Python test suite.
- `.github/workflows/`: data imports, artifact builds, tests, and deployment.
- `docs/research-notes.md`: research notes, reproducibility policy, parked research, and the full completed-work history.
