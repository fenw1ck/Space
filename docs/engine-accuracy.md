# Solar System accuracy: current viewer and engine, checked against JPL Horizons

Date: 2026-12-03. Generated numbers: `data/validation/viewer-accuracy.json` (`node tools/compare-viewer-accuracy.mjs`). Reference data: `data/validation/horizons-reference-checks.json`.

## What was measured

Both viewers draw the same data file, `data/trajectory-playback.json`: JPL Horizons positions every 30 days for the Sun and planets, every hour for the moons of Earth, Mars, Jupiter and Saturn, and every day for the moons of Uranus, Neptune and Pluto. Between those samples each viewer has to fill in the motion.

To measure how close that is to the real Solar System, JPL Horizons was queried again for 1,224 new positions at times that are deliberately *between* the samples (seeded random times, at least 1.4 minutes from any sample). The query settings match the original data: geometric positions, ICRF axes, TDB, no light-time correction. Heliocentric reference positions follow exactly from the same query (body minus Sun at the same time), giving 1,872 checks in all, across 40 body-and-view combinations. The query ran in GitHub Actions on 2026-12-03 because this build environment cannot reach JPL.

Two things were compared with those reference positions:

1. **Marker:** where each viewer puts the body at a given time.
2. **Drawn path:** how far the true position is from the orbit line each viewer draws.

The current viewer was measured by running its own `sample` function, taken unchanged from `app.js`.

## Results in short

- **Body positions are identical in both viewers.** At every one of the 1,872 reference times, and at 1,800 further random times in the tests, the engine puts every body at exactly the same coordinates as the current viewer. Both use the same interpolation, so neither is more accurate here.
- **The data's sampling, not either viewer, limits position accuracy.** With 30-day samples, Mercury can be off by up to 9.0 million km (median 1.9 million km), Venus by up to 144,000 km, and Earth by up to 41,000 km. Earth's error comes from the monthly wobble the Moon gives it, which 30-day samples cannot follow. Miranda, sampled daily but orbiting Uranus every 1.4 days, is off by up to 94,000 km. Jupiter and the planets beyond it are within 850 km, except Pluto at 13,000 km (it wobbles around its shared centre with Charon every 6.4 days). Every hourly-sampled moon is within 12 km.
- **The engine draws orbits much closer to the truth.** The current viewer joins samples with straight lines, which cut across curved orbits. The engine draws the interpolated curve. Its line is closer to the true positions in 38 of 40 cases: for example Venus improves from 5.7 million km to 160,000 km at worst, Earth from 1.5 million km to 101,000 km, and Io from 1,137 km to 18 km. The two exceptions are Pluto, barycentric and heliocentric, where the curve exaggerates the 6.4-day wobble between 30-day samples (12,000 km against 6,100 km).
- **Screen precision.** The current viewer computes in 64-bit numbers on a 2D canvas. The engine keeps 64-bit positions and hands the GPU only positions relative to the camera's focus, so rounding is at most about one part in 16 million of an object's distance from the focus, far below a pixel. No loss was found.
- **Time.** Both viewers use TDB for every position. The engine also shows the time in UTC, converted with the leap-second table; that changes the label, not the positions.

## Full table

Errors in km. "Marker" is identical for both viewers in every row.

| View | Body | Sampling | Marker error, both viewers (median / max km) | Old path error (median / max km) | New path error (median / max km) |
|---|---|---|---|---|---|
| ssb | Earth | 30 d | 17,299 / 40,959 | 436,819 / 1,489,554 | 52,478 / 100,850 |
| ssb | Jupiter | 30 d | 389 / 849 | 154,824 / 202,414 | 2,366 / 3,470 |
| ssb | Mars | 30 d | 2,032 / 6,623 | 524,661 / 1,948,334 | 24,967 / 45,652 |
| ssb | Mercury | 30 d | 1,934,221 / 9,014,259 | 602,611 / 2,051,834 | 58,882 / 874,171 |
| ssb | Neptune | 30 d | 287 / 361 | 4,858 / 5,711 | 237 / 429 |
| ssb | Pluto | 30 d | 9,694 / 13,353 | 3,106 / 6,102 | 6,907 / 12,150 |
| ssb | Saturn | 30 d | 448 / 586 | 51,717 / 61,174 | 736 / 1,443 |
| ssb | Sun | 30 d | 0.322 / 1.5 | 131 / 214 | 2.1 / 3.7 |
| ssb | Uranus | 30 d | 76.8 / 191 | 11,803 / 13,934 | 195 / 280 |
| ssb | Venus | 30 d | 103,108 / 144,188 | 1,685,521 / 5,667,685 | 40,568 / 159,814 |
| planet_centered.earth | Moon | 1 h | 0.000 / 0.000 | 3.6 / 4.6 | 0.063 / 0.072 |
| planet_centered.mars | Phobos | 1 h | 8.4 / 12.0 | 162 / 341 | 5.0 / 9.2 |
| planet_centered.mars | Deimos | 1 h | 0.096 / 0.113 | 50.5 / 95.9 | 0.799 / 2.0 |
| planet_centered.jupiter | Io | 1 h | 0.405 / 0.539 | 506 / 1,137 | 14.4 / 18.3 |
| planet_centered.jupiter | Europa | 1 h | 0.040 / 0.052 | 404 / 455 | 6.4 / 7.2 |
| planet_centered.jupiter | Ganymede | 1 h | 0.004 / 0.005 | 157 / 179 | 2.5 / 2.8 |
| planet_centered.jupiter | Callisto | 1 h | 0.000 / 0.000 | 50.0 / 57.9 | 0.800 / 0.900 |
| planet_centered.saturn | Mimas | 1 h | 1.5 / 3.3 | 758 / 1,054 | 25.5 / 31.1 |
| planet_centered.saturn | Enceladus | 1 h | 0.466 / 0.840 | 743 / 1,063 | 9.0 / 17.7 |
| planet_centered.saturn | Tethys | 1 h | 0.164 / 0.284 | 349 / 634 | 7.3 / 11.3 |
| planet_centered.saturn | Dione | 1 h | 0.048 / 0.082 | 279 / 430 | 5.4 / 6.8 |
| planet_centered.saturn | Rhea | 1 h | 0.009 / 0.015 | 169 / 221 | 2.7 / 3.5 |
| planet_centered.saturn | Titan | 1 h | 0.000 / 0.000 | 33.2 / 43.5 | 0.535 / 0.677 |
| planet_centered.saturn | Iapetus | 1 h | 0.173 / 0.377 | 1,992 / 2,631 | 34.0 / 41.5 |
| planet_centered.uranus | Miranda | 1 d | 60,722 / 94,073 | 16,992 / 38,988 | 3,644 / 7,518 |
| planet_centered.uranus | Ariel | 1 d | 11,305 / 17,291 | 49,031 / 86,066 | 3,510 / 8,674 |
| planet_centered.uranus | Umbriel | 1 d | 2,302 / 3,530 | 45,436 / 70,747 | 2,372 / 4,268 |
| planet_centered.uranus | Titania | 1 d | 201 / 306 | 22,719 / 28,089 | 450 / 735 |
| planet_centered.uranus | Oberon | 1 d | 47.3 / 72.0 | 12,810 / 15,821 | 207 / 317 |
| planet_centered.neptune | Triton | 1 d | 739 / 1,185 | 38,893 / 49,499 | 1,205 / 1,646 |
| planet_centered.pluto | Charon | 1 d | 32.8 / 47.1 | 1,852 / 2,323 | 54.1 / 81.2 |
| heliocentric | Earth | 30 d | 17,299 / 40,959 | 327,066 / 1,073,246 | 21,721 / 45,504 |
| heliocentric | Jupiter | 30 d | 390 / 849 | 154,985 / 202,595 | 2,369 / 3,472 |
| heliocentric | Mars | 30 d | 2,032 / 6,623 | 524,618 / 1,713,205 | 6,193 / 33,347 |
| heliocentric | Mercury | 30 d | 1,934,221 / 9,014,261 | 573,878 / 2,223,059 | 67,867 / 254,793 |
| heliocentric | Neptune | 30 d | 287 / 361 | 4,841 / 5,835 | 237 / 431 |
| heliocentric | Pluto | 30 d | 9,694 / 13,353 | 3,127 / 6,162 | 6,911 / 12,150 |
| heliocentric | Saturn | 30 d | 448 / 587 | 51,608 / 61,032 | 737 / 1,441 |
| heliocentric | Uranus | 30 d | 76.8 / 190 | 11,770 / 14,004 | 193 / 279 |
| heliocentric | Venus | 30 d | 103,109 / 144,187 | 1,433,690 / 4,833,991 | 46,568 / 92,762 |

## What would improve accuracy

The remaining errors come from how often the source data is sampled, so the fix is in the data build, not the viewer. Interpolation error falls roughly with the fourth power of the sampling interval, so sampling Mercury, Venus, Earth, Mars and the Sun daily instead of every 30 days should bring their worst error from millions of km to tens of km, and hourly samples for the Uranus moons should do the same for Miranda. That is a rebuild of `trajectory-playback.json` from new Horizons queries, followed by this same check to confirm the improvement.
