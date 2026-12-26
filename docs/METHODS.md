# Methods

Written 26 December 2026, from the first three surveys.

## 1. Camera positions (`fp2t/cameras.py`)

- COLMAP through `pycolmap`, on the CPU: SIFT features (8,000 requested per photo), exhaustive matching, incremental mapping, one shared camera with the OPENCV lens model.
- The model is placed on the map (EPSG:32755) by a robust fit to the drone's own GPS positions. No ground control points.

| Survey | Photos placed | Tie points | GPS fit, RMS east / north / up |
|---|---|---|---|
| South Oval, 23 Dec | 28 of 28 | 15,691 | 0.30 / 0.38 / 0.17 m |
| Duffy, 23 Dec | 25 of 25 | 10,044 | 0.30 / 0.40 / 0.71 m |
| Duffy, 26 Dec | 134 of 134 | 61,314 | 0.38 / 0.38 / 0.12 m |

These say how well the model fits the drone's GPS, not how accurate the map position is.

**Focal length matters.** With only straight-down photos, focal length and flying height trade off. Left free at South Oval, the solver chose a focal length of about 2,030 px and put the ground 27 m below a drone flying at 40 m. We therefore fixed it at 2,793 px (24 mm equivalent), which gave 36 m. The 26 December set included angled photos, so the focal length could be solved: 2,736 px, against 2,840 px expected from the 24 mm label. Heights from the 23 December surveys may be up to roughly 10% low.

## 2. Dense point cloud (`fp2t/dense.py`)

Standard stereo matching (OpenCV SGBM) recovered grass and paths but almost no crowns, because leaves near the camera change too much between photos. What worked was multi-view plane sweeping:

- photos reduced to 20% size, 208 heights tested, evenly spaced in inverse distance
- normalised cross-correlation in 5, 11 and 21 px windows, averaged
- best 3 of up to 6 neighbouring photos averaged, so an occluded view does no harm
- semi-global smoothing of the cost, then sub-step refinement
- angled photos are matched only with others looking the same way
- a point is kept if at least 3 other photos place it within 0.35 m, then thinned to one point per 6 cm

Settings for the 23 December surveys differed: 224 heights, best 2 of 5 neighbours, agreement within 0.6 m by 2 photos (or 1 where fewer than 3 could see the point), 8 cm thinning.

## 3. Clean-up and ground (`fp2t/cloud.py`)

- Ground: 5th percentile height in 1 m cells, pits removed, then a morphological opening (disc of 9 m radius) to take out crowns, then light smoothing.
- Points more than 1 m below or 24 m above ground are dropped, as are floating clumps of fewer than 40 voxels (0.35 m).
- `fp2t` holds the 26 December version. The 23 December clouds used slightly different settings and an extra filter for points well above their crown.

## 4. Tree measurements (`fp2t/trees.py`)

- Trees were outlined by eye on the photos. Crown width is the geometric mean of the two box sides, projected at an assumed crown height.
- `height_m` in `measurements.csv` is the 99th percentile of height above ground inside the crown circle. **Overlapping neighbours can inflate it.**
- `crown_cover` is the share of 25 cm cells in the crown circle that contain points above 1.5 m. It depends on flight quality as well as leaf cover, so **do not read a rise between two different flight plans as growth.**

## 5. Tree objects

Marching cubes on 24 cm point occupancy, lightly blurred and smoothed. The surfaces are closed, but they wrap only what the photos saw. Undersides and trunks are often missing, and the surface sits slightly outside the foliage. **Not yet suitable for crown volume or biomass.**

## 6. Phenology so far

Judged by eye for each tree: crown state (dense, open, browned, leafless) and notes on colour, bark and flowers. No clear flowering was seen, but small or pale eucalypt flowers could be missed.

## Known problems

- D11 (a dead tree) was mixed up with sloping ground on 23 December, so its measurements are not comparable between surveys.
- S6 at South Oval first came out at 10.9 m. After stray points were removed it was 6.4 m. `measurements.csv` has the corrected value.
- S5, S13, S17 and S18 have points in less than 20% of their crown circle. Treat their heights as very uncertain.
- D13 came out about 0.9 m shorter on 26 December. We have not looked into why.
- The packaged code was tidied from the working scripts. It passes the tests on made-up data, but the published surveys were made with the originals. **Re-running a real survey through `run_survey.py` is still to be done.**

## Viewer data

`docs/data/<site>_<date>.bin` and `.json` hold a sample of each cloud, with extra weight on trees. The format is described in `fp2t/web.py`. At Duffy Ainslie only the reserve is published.
