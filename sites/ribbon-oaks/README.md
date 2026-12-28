# Ribbon Oaks, Avonside NSW

Four flights with a DJI Mini 5 Pro on 27 December 2026. **The 2018 LiDAR is in the viewer** on the branch `ribbon-oaks-viewer`. There is no drone cloud yet: that needs the photos from Justin's Mac. What is left is in [HANDOFF.md](HANDOFF.md).

## Lined up with the 2018 LiDAR

Camera positions are solved for 248 of the 259 on-route photos of flights 3 and 4 (166 farm, 82 forest), in one model fitted to the LiDAR ground.

- **Fit on open ground:** typical error about 0.1 m on the farm (59,017 points) and 0.3 m in the forest. The forest has only 453 open-ground points, so it is less certain.
- **Trees:** 730 LiDAR crowns appear in three or more photos, 678 of them from two or more sides.
- The house pad photos were left out because of their 2x zoom.

| # | Flight | Time (local) | Camera | Above ground | Speed | Planned time | Planned photos |
|---|---|---|---|---|---|---|---|
| 1 | House pad | 10:48-11:21 | Straight down | 61-64 m | 4 m/s | 12 min | about 270 |
| 2 | Upper farm | 11:22-12:56 | Straight down | 91-103 m | 10 m/s | 7 min | about 130 |
| 3 | Upper farm | 11:22-12:56 | -50° | 67-73 m | 8 m/s | 11 min | about 230 |
| 4 | Upper forest | after 13:20 | -50° | 74-114 m | 6 m/s | 5 min | about 100 |

## Photos found so far

Sorted on 28 December 2026 from 304 different photos (307 files, three of them duplicates). Times are from the photos.

| # | Flight | On route | Extras set aside | First to last photo |
|---|---|---|---|---|
| 1 | House pad | 39 | 0 | 12:05:45 to 12:07:52 |
| 2 | Upper farm, straight down | none found | | |
| 3 | Upper farm, angled | 170 | 2 | 11:54:33 to 12:00:13 |
| 4 | Upper forest, angled | 89 | 4 | 13:26:28 to 13:29:24 |

- **All three sets are partial.** Photo numbers run from 0449 to 0950, so 0001 to 0448, 0620 to 0693 and 0739 to 0856 may still be on the drone.
- The house pad photos match the **147-waypoint plan** (median 0.7 m from its waypoints, which take a photo each). They were taken after the angled farm flight, not in the morning window, so they may be a second run.
- **38 of the 39 house pad photos were taken at 2x zoom.** Do not process them with the other flights as if they had the same lens setting.
- **The drone's compass was about 16 degrees off on flight 4** and about 5 degrees on flight 3. Use camera directions solved from the photos, not the recorded yaw.
- Full originals are in hand for flight 4 and for 117 of the 170 photos of flight 3 (0449 to 0565). The rest of flight 3 and all of flight 1 are smaller copies, full resolution but without DJI's camera angle and height above launch.
- The drone's absolute height reads about 132 m above LiDAR (AHD) height on flights 3 and 4. Subtract it before comparing with LiDAR.

## Species: what each distance can show

**Species ID needs much closer photos.** The 27 December photos show about 4 cm per pixel, too coarse for bark or leaves. From a distance, and above all from satellite, we see stress and phenology. Those map season and microclimate rather than species (Justin Borevitz, 29 December 2026).

Justin named 12 trees from these photos, in [species_names.csv](species_names.csv). The `basis` column says how sure each name is. None has been checked on the ground.

- **Top farm, above about 1,150 m:** a mix of snow gum (*Eucalyptus pauciflora*) clusters, many died back with small new shoots, and large candlebarks (*E. rubida*).
- **Below about 1,150 m:** mostly ribbon gum (*E. viminalis*), a close relative of candlebark. Most of these names lean on elevation, so they do not test the boundary.
- **The satellite groups in [pylidarterrain](https://github.com/jborevitz/pylidarterrain) are not species.** "North-facing dry woodland" holds both the candlebarks and a likely snow gum cluster.
- **Red stringybark (*E. macrorhyncha*)** grows in the north-facing woodland, outside these flights.

To name a tree, photograph its bark, stem and leaf clusters from about 5 to 10 m, from all sides. Those distances have not been tested yet.

## What is known and what is not

- The pilot confirmed that all four were flown, in this order.
- Times are the **window** each flight fell in, worked out from messages that day. The windows for 2 and 3 are inferred. Exact times are in the photos.
- Heights, speeds, times and photo counts are from the **plans**, not from the photos. `actual_photos` in [flights.csv](flights.csv) counts on-route photos found so far.
- Heights above ground use 2018 LiDAR. Height above launch assumes take-off from about 1191 m (cement pad, flights 1-3) and 1129 m (clearing at -36.43473, 148.72074, flight 4).
- Two versions of the house pad plan were loaded that morning. The photos found so far match the 147-waypoint one.
- Photos were on a 2-second timer. After flight 1 the drone hovered at the last point and kept taking photos, so expect extras. There is also a short scenic video.
- Eva's pond and the lower forest: no flight recorded.

## Processing

1. Read time, GPS, `RelativeAltitude` and `GimbalPitchDegree` from every photo. Split into flights on time gaps, camera pitch and position.
2. Set aside take-off, landing, hovering and hand-flown shots.
3. Fill in `actual_photos` and the exact times in `flights.csv`.
4. Process flights 2 and 3 together. Straight-down and angled photos of the same trees are what gave good crowns at Duffy Ainslie.
5. Add the survey to `site.json`, then run `scripts/build_index.py`. This site is in EPSG 28355, to match the LiDAR.

These flights were higher and faster than the settings in [docs/FLIGHTS.md](../../docs/FLIGHTS.md) (about 38 m, 2 m/s), so expect less detail per tree. Crop out the house pad before publishing any point cloud.

## Files

- `flights.csv`: one row per flight
- `ribbon_oaks_cameras_2026-12-27.csv`: solved camera positions for 248 photos, already fitted to the LiDAR
- `site.json`, `trees.csv`, `measurements.csv`: what the viewer reads. The last two are written by `scripts/ribbon_oaks.py`; tree numbers are pylidarterrain crown rows
- `species_names.csv`: trees named so far, by crown number
- `missions/`: DJI Fly plans. To fly one again, rename it to match a dummy plan. **Take off from the same place**: heights count from the launch point. Check trees and power lines first.

Terrain and LiDAR for the property: [pylidarterrain](https://github.com/jborevitz/pylidarterrain).
