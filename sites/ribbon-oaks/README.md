# Ribbon Oaks, Avonside NSW

Four flights with a DJI Mini 5 Pro on 27 December 2026. **The photos have not been processed yet**, so there are no trees or measurements here and the site is not in the viewer.

| # | Flight | Time (local) | Camera | Above ground | Speed | Planned time | Planned photos |
|---|---|---|---|---|---|---|---|
| 1 | House pad | 10:48-11:21 | Straight down | 61-64 m | 4 m/s | 12 min | about 270 |
| 2 | Upper farm | 11:22-12:56 | Straight down | 91-103 m | 10 m/s | 7 min | about 130 |
| 3 | Upper farm | 11:22-12:56 | -50° | 67-73 m | 8 m/s | 11 min | about 230 |
| 4 | Upper forest | after 13:20 | -50° | 74-114 m | 6 m/s | 5 min | about 100 |

## What is known and what is not

- The pilot confirmed that all four were flown, in this order.
- Times are the **window** each flight fell in, worked out from messages that day. The windows for 2 and 3 are inferred. Exact times are in the photos.
- Heights, speeds, times and photo counts are from the **plans**, not from the photos. `actual_photos` in [flights.csv](flights.csv) is blank until they are counted.
- Heights above ground use 2018 LiDAR. Height above launch assumes take-off from about 1191 m (cement pad, flights 1-3) and 1129 m (clearing at -36.43473, 148.72074, flight 4).
- Two versions of the house pad plan were loaded that morning. The 34-waypoint one is the likelier, but it is not confirmed. The 147-waypoint one is kept as well.
- Photos were on a 2-second timer. After flight 1 the drone hovered at the last point and kept taking photos, so expect extras. There is also a short scenic video.
- Eva's pond and the lower forest: no flight recorded.

## Processing

1. Read time, GPS, `RelativeAltitude` and `GimbalPitchDegree` from every photo. Split into flights on time gaps, camera pitch and position.
2. Set aside take-off, landing, hovering and hand-flown shots.
3. Fill in `actual_photos` and the exact times in `flights.csv`.
4. Process flights 2 and 3 together. Straight-down and angled photos of the same trees are what gave good crowns at Duffy Ainslie.
5. Add `site.json` (EPSG 32755), `trees.csv` and the survey, then run `scripts/build_index.py`. Do not add `site.json` earlier: the viewer lists every site that has one.

These flights were higher and faster than the settings in [docs/FLIGHTS.md](../../docs/FLIGHTS.md) (about 38 m, 2 m/s), so expect less detail per tree. Crop out the house pad before publishing any point cloud.

## Files

- `flights.csv`: one row per flight
- `missions/`: DJI Fly plans. To fly one again, rename it to match a dummy plan. **Take off from the same place**: heights count from the launch point. Check trees and power lines first.

Terrain and LiDAR for the property: [pylidarterrain](https://github.com/jborevitz/pylidarterrain).
